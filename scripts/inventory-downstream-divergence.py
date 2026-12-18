#!/usr/bin/env python3
"""Inventory how far each downstream project has diverged from the template.

The baseline verification answers whether a candidate template ref can update
each recorded project. It does not answer which template-managed files in a
project no longer match the template version that project has adopted, or the
candidate version it has not adopted yet. This command answers that second
question as an inventory, not as a gate: a divergence is something to align or
to track as an open downstream issue, never a reason this command fails.

For every recorded baseline the command renders the template twice with the
project's own answers, once at the version the project records as adopted
(layer A) and once at a candidate ref (layer B), and compares the rendered
template-managed files with the project's checkout. Rendering goes through
Copier itself, so the answer-dependent file set and the Jinja-templated files
are interpreted exactly as an update would interpret them.

Exit codes follow the baseline verification's convention: 0 when every
baseline was inventoried (divergences do not affect this), 1 when at least
one baseline was blocked, and 2 for unusable caller input.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
from importlib.machinery import SourceFileLoader
import io
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parents[1]
BASELINES = ROOT / "docs/downstream-baselines.yaml"
BASELINE_RUNNER = ROOT / "scripts/verify-downstream-baselines.py"
ANSWERS_PATH = ".copier-answers.yml"
OWNERSHIP_PATH = ".project-agent-workflow/ownership.yaml"
NOISE_BASENAMES = {"__pycache__"}
NOISE_SUFFIXES = (".pyc",)

STATE_MATCH = "match"
STATE_CONTENT_DIVERGENCE = "content_divergence"
STATE_ABSENT_CONDITIONAL = "absent_conditional"
STATE_ABSENT_UNEXPLAINED = "absent_unexplained"
STATE_DOWNSTREAM_ONLY = "downstream_only"
STATE_IGNORED_UNTRACKED = "ignored_untracked"
DIVERGENCE_STATES = frozenset(
    {
        STATE_CONTENT_DIVERGENCE,
        STATE_ABSENT_UNEXPLAINED,
        STATE_DOWNSTREAM_ONLY,
    }
)


class InventoryError(Exception):
    """Caller input that leaves the whole inventory unproven."""


@dataclass(frozen=True)
class BaselineRecord:
    identifier: str
    path: Path
    unification_issue: str


@dataclass
class Divergence:
    path: str
    state: str
    layer: str
    note: str = ""
    issue: str | None = None

    @property
    def unaddressed(self) -> bool:
        return self.state in DIVERGENCE_STATES and self.issue is None

    def as_dict(self, unification_issue: str) -> dict[str, object]:
        return {
            "path": self.path,
            "state": self.state,
            "layer": self.layer,
            "note": self.note,
            "issue": self.issue,
            "unification_issue": unification_issue,
            "unaddressed": self.unaddressed,
        }


@dataclass
class BaselineReport:
    identifier: str
    path: str
    unification_issue: str
    adopted_ref: str = ""
    candidate_ref: str = ""
    blocked_reason: str = ""
    entries: list[Divergence] = field(default_factory=list)

    @property
    def blocked(self) -> bool:
        return bool(self.blocked_reason)

    def counts(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for entry in self.entries:
            counts[entry.state] = counts.get(entry.state, 0) + 1
        counts["unaddressed"] = sum(1 for entry in self.entries if entry.unaddressed)
        return counts

    def as_dict(self) -> dict[str, object]:
        return {
            "baseline": self.identifier,
            "path": self.path,
            "unification_issue": self.unification_issue,
            "adopted_ref": self.adopted_ref,
            "candidate_ref": self.candidate_ref,
            "blocked": self.blocked,
            "blocked_reason": self.blocked_reason,
            "counts": self.counts(),
            "entries": [
                entry.as_dict(self.unification_issue) for entry in self.entries
            ],
        }


def load_baseline_runner():
    """Reuse the baseline record loader so both commands read one record."""

    try:
        return SourceFileLoader(
            "verify_downstream_baselines", str(BASELINE_RUNNER)
        ).load_module()
    except Exception as exc:  # noqa: BLE001 - reported as one bounded failure
        raise InventoryError(f"baseline verification module is unavailable: {exc}") from exc


def load_records(path: Path, root: Path) -> list[BaselineRecord]:
    """Read the recorded baselines plus the optional unification issue links.

    The baseline verification reads only the fields it needs and ignores the
    rest, so the optional ``unification_issue`` field added for this inventory
    does not change its behaviour. This loader validates that the same record
    loads cleanly through the verification's own loader before trusting it.
    """

    runner = load_baseline_runner()
    try:
        import yaml
    except ModuleNotFoundError as exc:
        raise InventoryError("reading the baseline record requires the YAML library") from exc
    try:
        loaded = yaml.safe_load(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise InventoryError(f"baseline record is unavailable: {exc}") from exc
    except yaml.YAMLError as exc:
        raise InventoryError(f"baseline record is not valid YAML: {exc}") from exc
    if not isinstance(loaded, dict):
        raise InventoryError("baseline record must hold a mapping")
    raw_entries = loaded.get("baselines")
    if not isinstance(raw_entries, list):
        raise InventoryError("baseline record must declare a baselines list")
    links: dict[str, str] = {}
    for entry in raw_entries:
        if not isinstance(entry, dict):
            continue
        identifier = entry.get("id")
        link = entry.get("unification_issue")
        if isinstance(identifier, str) and isinstance(link, str) and link.strip():
            links[identifier] = link.strip()
    try:
        _, baselines = runner.load_baselines(path, root)
    except Exception as exc:  # noqa: BLE001 - the record is caller input here
        raise InventoryError(f"baseline record is unusable: {exc}") from exc
    return [
        BaselineRecord(baseline.identifier, baseline.path, links.get(baseline.identifier, ""))
        for baseline in baselines
    ]


def checkout_root() -> Path:
    runner = load_baseline_runner()
    try:
        return runner.checkout_root()
    except Exception as exc:  # noqa: BLE001 - reported as caller input failure
        raise InventoryError(str(exc)) from exc


def parse_ownership_inventory(text: str) -> tuple[str, ...]:
    """Read the copier_managed entries of one ownership inventory.

    The line format is the one the shipped update validator parses; this
    template-side command keeps its own small reader because the validator is
    a generated file that downstream projects own a copy of, and importing it
    from here would couple the template's inventory to a generated path.
    """

    if not re.search(r"^version:\s*1\s*$", text, re.MULTILINE):
        raise InventoryError("ownership inventory is not supported version 1")
    values: list[str] = []
    current = False
    for line in text.splitlines():
        root = re.fullmatch(r"([a-z_]+):(?:\s.*)?", line)
        if root is not None:
            current = root.group(1) == "copier_managed"
            continue
        if current and (item := re.fullmatch(r"  - (\S.*)", line)) is not None:
            values.append(item.group(1))
    if not values:
        raise InventoryError("ownership inventory declares no copier_managed paths")
    return tuple(values)


def ownership_pattern_matches(path: str, pattern: str) -> bool:
    if pattern.endswith("/**"):
        prefix = pattern[:-3].rstrip("/")
        return path == prefix or path.startswith(prefix + "/")
    expression = re.escape(pattern).replace(r"\*", "[^/]*")
    return re.fullmatch(expression, path) is not None


def is_noise(path: str) -> bool:
    name = path.rsplit("/", 1)[-1]
    return name in NOISE_BASENAMES or name.endswith(NOISE_SUFFIXES)


def tree_files(root: Path) -> dict[str, Path]:
    found: dict[str, Path] = {}
    for directory, dirnames, filenames in os.walk(root):
        dirnames[:] = [name for name in dirnames if name != ".git"]
        for name in dirnames:
            full = Path(directory) / name
            if full.is_symlink():
                relative = full.relative_to(root).as_posix()
                if not is_noise(relative):
                    found[relative] = full
        for name in filenames:
            full = Path(directory) / name
            relative = full.relative_to(root).as_posix()
            if not is_noise(relative):
                found[relative] = full
    return found


def executable(path: Path) -> bool:
    return bool(path.stat().st_mode & stat.S_IXUSR)


def compare_trees(
    rendered: Path,
    downstream: Path,
    managed: tuple[str, ...],
    layer: str,
    tracked: set[str],
    ignored: set[str],
    downstream_modes: dict[str, bool] | None = None,
) -> list[Divergence]:
    """Classify every managed path of one rendered layer against a checkout.

    ``rendered`` already reflects the project's answers, so a fixed managed
    path the rendering does not produce is conditionally unshipped for that
    project, while a fixed path the rendering produces but the checkout lacks
    on disk and in Git is an unexplained absence.
    """

    rendered_files = tree_files(rendered)
    downstream_files = tree_files(downstream)
    fixed = [entry for entry in managed if "*" not in entry]
    patterns = [entry for entry in managed if "*" in entry]
    entries: list[Divergence] = []
    seen: set[str] = set()

    def classify(path: str) -> None:
        seen.add(path)
        rendered_file = rendered_files.get(path)
        downstream_file = downstream_files.get(path)
        if downstream_file is not None and path in ignored and path not in tracked:
            entries.append(
                Divergence(
                    path,
                    STATE_IGNORED_UNTRACKED,
                    layer,
                    "reference only: handled by the update validator (Issue #134)",
                )
            )
            return
        if rendered_file is not None and downstream_file is not None:
            if rendered_file.is_symlink() or downstream_file.is_symlink():
                if (
                    rendered_file.is_symlink()
                    and downstream_file.is_symlink()
                    and os.readlink(rendered_file) == os.readlink(downstream_file)
                ):
                    entries.append(Divergence(path, STATE_MATCH, layer))
                else:
                    entries.append(
                        Divergence(
                            path, STATE_CONTENT_DIVERGENCE, layer, "symlink differs"
                        )
                    )
                return
            try:
                rendered_bytes = rendered_file.read_bytes()
                downstream_bytes = downstream_file.read_bytes()
            except OSError as exc:
                entries.append(
                    Divergence(
                        path, STATE_CONTENT_DIVERGENCE, layer, f"unreadable: {exc}"
                    )
                )
                return
            if rendered_bytes == downstream_bytes:
                # A tracked file's mode is read from the Git index when it is
                # known, because a checkout's filesystem modes can carry the
                # local umask and would report differences Git does not hold.
                downstream_exec = (
                    downstream_modes[path]
                    if downstream_modes is not None and path in downstream_modes
                    else executable(downstream_file)
                )
                if executable(rendered_file) == downstream_exec:
                    entries.append(Divergence(path, STATE_MATCH, layer))
                else:
                    entries.append(
                        Divergence(path, STATE_CONTENT_DIVERGENCE, layer, "mode differs")
                    )
            else:
                entries.append(Divergence(path, STATE_CONTENT_DIVERGENCE, layer))
            return
        if rendered_file is not None:
            entries.append(Divergence(path, STATE_ABSENT_UNEXPLAINED, layer))
            return
        if downstream_file is not None:
            entries.append(Divergence(path, STATE_DOWNSTREAM_ONLY, layer))
            return
        entries.append(Divergence(path, STATE_ABSENT_CONDITIONAL, layer))

    for path in fixed:
        classify(path)
    for path in sorted(set(rendered_files) | set(downstream_files)):
        if path in seen:
            continue
        if any(ownership_pattern_matches(path, pattern) for pattern in patterns):
            classify(path)
    return entries


def read_answers(checkout: Path) -> dict[str, object]:
    try:
        import yaml
    except ModuleNotFoundError as exc:
        raise InventoryError("reading a project's answers requires the YAML library") from exc
    try:
        loaded = yaml.safe_load((checkout / ANSWERS_PATH).read_text(encoding="utf-8"))
    except OSError as exc:
        raise InventoryError(f"answers are unavailable: {exc}") from exc
    except yaml.YAMLError as exc:
        raise InventoryError(f"{ANSWERS_PATH} is not valid YAML: {exc}") from exc
    if not isinstance(loaded, dict):
        raise InventoryError(f"{ANSWERS_PATH} must hold a mapping")
    return loaded


def git(repository: Path, *arguments: str) -> tuple[int, str]:
    completed = subprocess.run(
        ["git", "-C", str(repository), *arguments],
        check=False,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    return completed.returncode, completed.stdout


def git_paths(repository: Path, *arguments: str) -> set[str]:
    status, output = git(repository, *arguments)
    if status != 0:
        return set()
    return {line for line in output.splitlines() if line}


def extract_ref(template_root: Path, ref: str, destination: Path) -> Path:
    """Extract the template repository at one ref into a scratch directory."""

    completed = subprocess.run(
        ["git", "-C", str(template_root), "archive", ref],
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if completed.returncode != 0:
        raise InventoryError(
            f"template ref {ref!r} could not be read: "
            + completed.stderr.decode("utf-8", errors="replace").strip()
        )
    source = destination / "source"
    source.mkdir(parents=True)
    with tarfile.open(fileobj=io.BytesIO(completed.stdout)) as archive:
        archive.extractall(source, filter="data")
    return source


def render_template(source: Path, answers: dict[str, object], destination: Path) -> Path:
    """Render the template at one extracted source with a project's answers.

    Copier itself performs the rendering, so Jinja-templated files and the
    answer-dependent exclusions are interpreted exactly as an update would
    interpret them. Every recorded scalar answer is passed, not only the
    ones that name a currently declared question: defaults in ``copier.yml``
    still read legacy answers that are no longer declared questions (for
    example ``use_skillspector`` selects the ``skillspector_mode`` default
    and ``use_hooks`` the ``codex_hooks_mode`` default), and dropping them
    would render a different configuration than the project's own update
    would. Only the underscore-prefixed metadata (``_commit``, ``_src_path``)
    is withheld, because it describes the adoption, not the rendering.
    """

    try:
        import copier
    except ModuleNotFoundError as exc:
        raise InventoryError("rendering requires the Copier library") from exc
    data = {
        key: value
        for key, value in answers.items()
        if not key.startswith("_") and isinstance(value, (str, int, float, bool))
    }
    rendered = destination / "rendered"
    copier.run_copy(
        str(source),
        str(rendered),
        data=data,
        defaults=True,
        unsafe=True,
        quiet=True,
        overwrite=True,
    )
    return rendered


def latest_tag(template_root: Path) -> str:
    status, output = git(template_root, "tag", "--sort=-v:refname")
    tags = [line for line in output.splitlines() if line]
    if status != 0 or not tags:
        raise InventoryError("the template repository records no release tag")
    return tags[0]


def inventory_baseline(
    record: BaselineRecord,
    template_root: Path,
    candidate_ref: str | None,
    issue_links: dict[str, dict[str, str]],
    scratch: Path,
) -> BaselineReport:
    report = BaselineReport(record.identifier, str(record.path), record.unification_issue)
    checkout = record.path
    if not checkout.is_dir():
        report.blocked_reason = f"checkout is unavailable: {checkout}"
        return report
    try:
        answers = read_answers(checkout)
    except InventoryError as exc:
        report.blocked_reason = str(exc)
        return report
    adopted = answers.get("_commit")
    if not isinstance(adopted, str) or not adopted.strip():
        report.blocked_reason = f"{ANSWERS_PATH} records no _commit"
        return report
    report.adopted_ref = adopted.strip()
    report.candidate_ref = candidate_ref or ""
    tracked = git_paths(checkout, "ls-files")
    downstream_modes: dict[str, bool] = {}
    status, listing = git(checkout, "ls-files", "-s")
    if status == 0:
        for line in listing.splitlines():
            mode, _, rest = line.partition(" ")
            _, _, path = rest.partition("\t")
            if path:
                downstream_modes[path] = mode == "100755"
    ignored = git_paths(
        checkout, "ls-files", "--others", "--ignored", "--exclude-standard"
    )
    links = issue_links.get(record.identifier, {})
    layers = [("A", report.adopted_ref)]
    if report.candidate_ref and report.candidate_ref != report.adopted_ref:
        layers.append(("B", report.candidate_ref))
    for layer, ref in layers:
        work = scratch / f"{record.identifier}-{layer}"
        work.mkdir(parents=True)
        try:
            source = extract_ref(template_root, ref, work)
            rendered = render_template(source, answers, work)
            ownership_file = rendered / OWNERSHIP_PATH
            if not ownership_file.is_file():
                raise InventoryError(f"rendering at {ref} produced no ownership inventory")
            managed = parse_ownership_inventory(ownership_file.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001 - one baseline blocks, others continue
            report.blocked_reason = f"layer {layer} at {ref}: {exc}"
            report.entries = []
            return report
        try:
            compared = compare_trees(
                rendered, checkout, managed, layer, tracked, ignored, downstream_modes
            )
        except Exception as exc:  # noqa: BLE001 - one baseline blocks, others continue
            report.blocked_reason = f"layer {layer} at {ref}: {exc}"
            report.entries = []
            return report
        for entry in compared:
            if entry.path in links:
                entry.issue = links[entry.path]
            report.entries.append(entry)
    return report


def load_issue_links(path: Path | None) -> dict[str, dict[str, str]]:
    if path is None:
        return {}
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise InventoryError(f"issue link record is unusable: {exc}") from exc
    if not isinstance(loaded, dict):
        raise InventoryError("issue link record must map baseline ids to path links")
    links: dict[str, dict[str, str]] = {}
    for identifier, mapping in loaded.items():
        if not isinstance(identifier, str) or not isinstance(mapping, dict):
            raise InventoryError("issue link record must map baseline ids to path links")
        parsed: dict[str, str] = {}
        for item_path, url in mapping.items():
            if not isinstance(item_path, str) or not isinstance(url, str):
                raise InventoryError("issue link entries must map a path to a URL string")
            parsed[item_path] = url
        links[identifier] = parsed
    return links


def render_markdown(reports: list[BaselineReport]) -> str:
    lines = ["# Downstream divergence inventory", ""]
    lines.append("| Baseline | Unification issue | Adopted | Candidate |")
    lines.append("| --- | --- | --- | --- |")
    for report in reports:
        lines.append(
            f"| {report.identifier} | {report.unification_issue or '-'} "
            f"| {report.adopted_ref or '-'} | {report.candidate_ref or '-'} |"
        )
    lines.append("")
    lines.append(
        "Field overrides (`.codex/agents/*.toml`) are compared field by field by the"
        " update path and are not covered by this file-level inventory."
    )
    for report in reports:
        lines.append("")
        lines.append(f"## {report.identifier}")
        lines.append("")
        if report.blocked:
            lines.append(f"Blocked: {report.blocked_reason}")
            continue
        counts = report.counts()
        summary = ", ".join(f"{name}={count}" for name, count in sorted(counts.items()))
        lines.append(f"Counts: {summary}")
        lines.append("")
        lines.append("| Path | State | Layer | Issue | Unaddressed | Note |")
        lines.append("| --- | --- | --- | --- | --- | --- |")
        for entry in report.entries:
            if entry.state == STATE_MATCH:
                continue
            issue = entry.issue or "-"
            unaddressed = "yes" if entry.unaddressed else "no"
            lines.append(
                f"| {entry.path} | {entry.state} | {entry.layer} | {issue} "
                f"| {unaddressed} | {entry.note} |"
            )
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--template-root", type=Path, default=ROOT)
    parser.add_argument("--baselines", type=Path, default=BASELINES)
    parser.add_argument("--candidate-ref", default=None,
                        help="layer B ref (default: the template's latest release tag)")
    parser.add_argument("--only", action="append", default=[], help="inventory one baseline")
    parser.add_argument("--checkout-root", type=Path, default=None)
    parser.add_argument("--issue-links", type=Path, default=None,
                        help="JSON mapping of baseline id to {path: issue URL}")
    parser.add_argument("--format", choices=("markdown", "json"), default="markdown")
    parser.add_argument("--output-dir", type=Path, default=None)
    args = parser.parse_args(argv)

    try:
        root = args.checkout_root.resolve() if args.checkout_root else checkout_root()
        records = load_records(args.baselines, root)
        issue_links = load_issue_links(args.issue_links)
        candidate = args.candidate_ref
        if candidate is None:
            candidate = latest_tag(args.template_root)
    except InventoryError as exc:
        print(f"divergence inventory failed: {exc}", file=sys.stderr)
        return 2
    if args.only:
        known = {record.identifier for record in records}
        unknown = sorted(set(args.only) - known)
        if unknown:
            print(
                f"divergence inventory failed: unrecorded baseline: {', '.join(unknown)}",
                file=sys.stderr,
            )
            return 2
        records = [record for record in records if record.identifier in set(args.only)]

    with tempfile.TemporaryDirectory(prefix="divergence-inventory-") as raw:
        scratch = Path(raw)
        reports = [
            inventory_baseline(record, args.template_root, candidate, issue_links, scratch)
            for record in records
        ]

    markdown = render_markdown(reports)
    payload = {
        "baselines": [report.as_dict() for report in reports],
    }
    if args.output_dir is not None:
        try:
            args.output_dir.mkdir(parents=True, exist_ok=True)
            (args.output_dir / "divergence-inventory.md").write_text(
                markdown, encoding="utf-8"
            )
            (args.output_dir / "divergence-inventory.json").write_text(
                json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8"
            )
        except OSError as exc:
            print(f"divergence inventory failed: {exc}", file=sys.stderr)
            return 2
    if args.format == "json":
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        print(markdown, end="")
    return 1 if any(report.blocked for report in reports) else 0


if __name__ == "__main__":
    raise SystemExit(main())
