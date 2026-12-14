"""Surviving plan-archive rules, rehomed from the retired plan library.

Stage D-5 (Issue #136, DESIGN-stageD5-revised.md Amendment 3): the
template planlib.py and lint-plan-docs.py retire with the plan machinery,
but the root policy checker still owns four obligations over the frozen
plan archive — the checked-index rules, the plan-id uniqueness backstop,
the owner-return projection, and the unassigned-verification vocabulary.
This module carries exactly that surviving subset, with the same
verdict semantics the shared library and linter had. The living-plan
document grammar does not survive here; it retired with the template
files.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path, PurePosixPath


class PlanError(ValueError):
    """Raised for invalid plan archive data."""


class CheckedIndexError(ValueError):
    """Raised when the checked plan index or one of its targets is not valid."""


ADMISSION_PLACEHOLDER_VALUES = {
    "-",
    "?",
    "n/a",
    "na",
    "none",
    "pending",
    "placeholder",
    "t.b.d.",
    "tbd",
    "todo",
    "unknown",
    "xxx",
}
VALIDATION_WITNESS_REASON_MAX_BYTES = 240

CHECKED_INDEX_PATH = "docs/plan/checked.md"
CHECKED_INDEX_TITLE = "# Checked Plan Index"
CHECKED_INDEX_HEADER = "id\tpath"
CHECKED_INDEX_ROW_RE = re.compile(r"^\d{3}\t")
CHECKED_ARCHIVE_COMPONENTS = ("docs", "plan", "checked")

# Directories whose files are plans in their own right, each owning its
# identifier. Replanned records are lineage records of a source plan: they
# deliberately carry the source plan's identifier and basename while the
# source plan still exists, and the replanned index validates them by
# source, contract, and successors instead. The identifier uniqueness
# check therefore covers only these directories.
PLAN_ID_OWNING_DIRS = (
    "docs/plan/active",
    "docs/plan/backlog",
    "docs/plan/shelved",
    "docs/plan/checked",
)

# Historical record of the one plan-id collision that predates the
# uniqueness check: in October 2026 two independent lines of work each
# completed a plan under 411, 412, and 413, and both checked files were
# kept (the checked index points at the first of each pair). Completed
# records are never renumbered, so the uniqueness check accepts exactly
# these pairs of paths and nothing else: a third file for one of these
# ids, or either path replaced by a different file, is a new collision
# and fails. A project whose tree does not contain these exact paths is
# unaffected.
LEGACY_PLAN_ID_COLLISION_FILES: dict[int, frozenset[str]] = {
    411: frozenset(
        {
            "docs/plan/checked/2026/10/01-15/411-discover-read-only-capabilities-through-registry.md",
            "docs/plan/checked/2026/10/16-31/411-publish-advisory-python-scope-diagnostics.md",
        }
    ),
    412: frozenset(
        {
            "docs/plan/checked/2026/10/01-15/412-add-offline-read-only-evaluation-scoring.md",
            "docs/plan/checked/2026/10/16-31/412-correct-public-scope-diagnostic-runtime-boundary.md",
        }
    ),
    413: frozenset(
        {
            "docs/plan/checked/2026/10/01-15/413-connect-read-only-evaluation-runtime.md",
            "docs/plan/checked/2026/10/16-31/413-resolve-pr43-public-base-conflicts.md",
        }
    ),
}


def parse_checked_index(text: str) -> list[tuple[str, str]]:
    """Return the id and path of every row in one checked plan index document.

    Only the index structure is judged here. Resolving a row to a file is a
    separate step so that a caller can report a structural defect without
    touching the archive.
    """

    if not text.startswith(f"{CHECKED_INDEX_TITLE}\n"):
        raise CheckedIndexError(f"{CHECKED_INDEX_PATH} must start with '{CHECKED_INDEX_TITLE}'")
    if CHECKED_INDEX_HEADER not in text:
        raise CheckedIndexError("checked index must contain TSV header: id path")
    rows: list[tuple[str, str]] = []
    seen_ids: set[str] = set()
    seen_paths: set[str] = set()
    for line in text.splitlines():
        if not CHECKED_INDEX_ROW_RE.match(line):
            continue
        columns = line.split("\t")
        if len(columns) != 2:
            raise CheckedIndexError(f"bad checked index row: {line}")
        plan_id, path = columns
        if plan_id in seen_ids:
            raise CheckedIndexError(f"duplicate checked index id: {plan_id}")
        if path in seen_paths:
            raise CheckedIndexError(f"duplicate checked index path: {path}")
        seen_ids.add(plan_id)
        seen_paths.add(path)
        rows.append((plan_id, path))
    return rows


def checked_index_target(root: Path, plan_id: str, path: str) -> Path:
    """Resolve one checked index row to its archive file beneath an explicit root.

    A row names a repository-relative archive path. Containment is decided on
    the written components and on the resolved target, because a lexical prefix
    alone still permits a parent traversal or a symlink that leaves the archive.
    The symlink walk starts at the repository root, because a symlink at docs,
    docs/plan or docs/plan/checked relocates the whole archive while every path
    below it still looks contained.
    """

    if not path or path != path.strip():
        raise CheckedIndexError(f"checked index path is not normalized: {path!r}")
    if path.startswith("/") or PurePosixPath(path).is_absolute():
        raise CheckedIndexError(f"checked index path must be repository-relative: {path}")
    components = path.split("/")
    if any(component in ("", ".", "..") for component in components):
        raise CheckedIndexError(
            f"checked index path must not contain empty or traversal components: {path}"
        )
    if len(components) < 4 or tuple(components[:3]) != CHECKED_ARCHIVE_COMPONENTS:
        raise CheckedIndexError(f"checked index path is outside checked archive: {path}")
    if not components[-1].startswith(f"{plan_id}-"):
        raise CheckedIndexError(f"checked index id does not match filename: {plan_id}\t{path}")
    archive = root.joinpath(*CHECKED_ARCHIVE_COMPONENTS)
    walked = root
    for component in components:
        walked = walked / component
        if walked.is_symlink():
            raise CheckedIndexError(f"checked index path passes through a symlink: {path}")
    target = root / path
    if not target.is_file():
        raise CheckedIndexError(f"checked index points to missing file: {path}")
    try:
        resolved_archive = archive.resolve(strict=True)
        resolved_target = target.resolve(strict=True)
    except OSError as exc:
        raise CheckedIndexError(f"checked index target is unreadable: {path}") from exc
    if resolved_archive not in resolved_target.parents:
        raise CheckedIndexError(f"checked index path is outside checked archive: {path}")
    return target


def validate_checked_index(root: Path) -> list[tuple[str, str]]:
    """Validate the checked plan index and every archive target beneath root.

    Only the index relationship is judged. Archive content keeps whatever
    manifest vintage it was written with.
    """

    index_path = root / CHECKED_INDEX_PATH
    if not index_path.is_file():
        raise CheckedIndexError(f"missing {CHECKED_INDEX_PATH}")
    try:
        text = index_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise CheckedIndexError(f"{CHECKED_INDEX_PATH} is not readable UTF-8 text: {exc}") from exc
    rows = parse_checked_index(text)
    for plan_id, path in rows:
        checked_index_target(root, plan_id, path)
    return rows


def plan_files_by_id(root: Path) -> dict[int, list[str]]:
    """Map every plan identifier to the distinct plan files carrying it.

    The mapping keeps duplicates visible, unlike a plain id set, so callers can
    refuse a tree where one identifier names two different plans. Paths are
    repository-relative POSIX strings, sorted for stable reporting. Only
    PLAN_ID_OWNING_DIRS are scanned: replanned lineage records share their
    source plan's identifier by design and are excluded.
    """

    files: dict[int, list[str]] = {}
    for relative in PLAN_ID_OWNING_DIRS:
        directory = root / relative
        if not directory.exists():
            continue
        pattern = (
            "**/[0-9][0-9][0-9]-*.md"
            if relative == "docs/plan/checked"
            else "[0-9][0-9][0-9]-*.md"
        )
        for path in directory.glob(pattern):
            files.setdefault(int(path.name[:3]), []).append(
                path.relative_to(root).as_posix()
            )
    return {plan_id: sorted(paths) for plan_id, paths in sorted(files.items())}


def check_plan_id_uniqueness(root: Path) -> None:
    """Refuse a tree where one plan id names two different plan files.

    Allocation serializes linked worktrees of one clone, but independent
    clones can still pick the same id before either branch is visible to the
    other. This check is the merge-time backstop: it runs over the whole tree
    a change would publish, so a duplicate introduced on any branch fails
    before it can be relied on. The only accepted duplicates are the exact
    historical pairs recorded in LEGACY_PLAN_ID_COLLISION_FILES; completed
    records are never renumbered to satisfy this check. Replanned lineage
    records share their source plan's id by design and are not scanned (see
    PLAN_ID_OWNING_DIRS).
    """

    for plan_id, paths in plan_files_by_id(root).items():
        if len(paths) == 1:
            continue
        if set(paths) == LEGACY_PLAN_ID_COLLISION_FILES.get(plan_id, frozenset()):
            continue
        raise PlanError(
            f"plan id {plan_id:03d} names multiple plan files: "
            + ", ".join(paths)
            + "; renumber the unpublished plan and update its references"
        )


def manifest_scalar(values: dict[str, str | list[str]], key: str) -> str:
    value = values.get(key, "")
    if isinstance(value, list):
        return " ".join(value)
    return value


def acceptance_digest(acceptance: str) -> str:
    return "sha256:" + hashlib.sha256(acceptance.encode("utf-8")).hexdigest()


def is_admission_placeholder(text: str) -> bool:
    stripped = text.strip()
    if not stripped:
        return True
    return stripped.lower().strip(" .") in ADMISSION_PLACEHOLDER_VALUES


def validate_unassigned_verification(
    values: dict[str, str | list[str]],
) -> list[dict[str, str]]:
    raw = values.get("validation_witness_unassigned", [])
    if not isinstance(raw, list):
        raise PlanError("validation_witness_unassigned must be a list")
    if not raw:
        return []
    if manifest_scalar(values, "status") != "backlog":
        if values.get("validation_witness_unassigned"):
            raise PlanError("unassigned verification refuses activation, execution and acceptance")
    acceptance = values.get("acceptance", [])
    if not isinstance(acceptance, list):
        raise PlanError("plan acceptance must be a list")
    digests = [acceptance_digest(item) for item in acceptance]
    records = []
    for item in raw:
        try:
            record = json.loads(item)
        except (TypeError, json.JSONDecodeError) as exc:
            raise PlanError("validation_witness_unassigned entry is not valid JSON") from exc
        if not isinstance(record, dict) or set(record) != {"acceptance_sha256", "reason"}:
            raise PlanError("validation_witness_unassigned entry has invalid fields")
        reason = record["reason"]
        try:
            reason_bytes = reason.encode("utf-8") if isinstance(reason, str) else b""
        except UnicodeError as exc:
            raise PlanError("validation_witness_unassigned reason must be UTF-8 text") from exc
        if (not isinstance(reason, str) or not reason or reason != reason.strip()
                or len(reason_bytes) > VALIDATION_WITNESS_REASON_MAX_BYTES
                or any(ord(char) < 0x20 or char == "\x7f" for char in reason)
                or reason.splitlines() != [reason]
                or is_admission_placeholder(reason.replace(".", ""))):
            raise PlanError("validation_witness_unassigned requires a bounded concrete reason")
        if record["acceptance_sha256"] not in digests:
            raise PlanError("validation_witness_unassigned has an unknown acceptance digest")
        records.append(record)
    pending = [record["acceptance_sha256"] for record in records]
    if len(set(pending)) != len(pending) or pending != [item for item in digests if item in pending]:
        raise PlanError("validation_witness_unassigned must be unique and in source order")
    return records


def owner_return_conditions(root: Path, relative: str) -> dict[str, object]:
    """Project one selected normative source, never an operation's authority."""

    path = Path(relative)
    if path.is_absolute() or ".." in path.parts or path == Path("."):
        raise ValueError("owner-return source must be repository-relative")
    source = root
    for part in path.parts:
        source /= part
        if source.is_symlink():
            raise ValueError("owner-return source must not use symlinks")
    if not source.is_file():
        raise ValueError("owner-return source must be a regular file")
    raw = source.read_bytes()
    text = raw.decode("utf-8")
    headings = []
    fence: tuple[str, int] | None = None
    offset = 0
    markers = {"<!-- owner-return-conditions:start -->", "<!-- owner-return-conditions:end -->"}
    seen_markers: list[str] = []
    for line in text.splitlines(keepends=True):
        if fence is not None:
            if re.fullmatch(r" {0,3}" + re.escape(fence[0]) + "{" + str(fence[1]) + r",}[ \t]*\n?", line):
                fence = None
        else:
            if line.strip() in markers:
                seen_markers.append(line.strip())
            opening = re.fullmatch(r" {0,3}(`{3,}|~{3,})([^\n]*)\n?", line)
            header = re.fullmatch(r"( {0,3})(#{1,6})(?:[ \t]+([^\n]*))?\n?", line)
            if opening is not None:
                marker, information = opening.groups()
                if marker[0] == "`" and "`" in information:
                    raise ValueError("owner-return source has ambiguous fence syntax")
                fence = marker[0], len(marker)
            elif ("<!--" in line or re.match(r" {0,3}<[A-Za-z/!?]", line)) and line.strip() not in markers:
                raise ValueError("owner-return source has an opaque HTML context")
            elif re.fullmatch(r" {0,3}(?:=+|-+)[ \t]*\n?", line):
                raise ValueError("owner-return source has ambiguous Setext syntax")
            elif header is not None:
                if header.group(1):
                    raise ValueError("owner-return policy headings must be top-level")
                title = re.sub(r"[ \t]+#+$", "", (header.group(3) or "").rstrip(" \t")).strip(" \t")
                headings.append((len(header.group(2)), title, offset, offset + len(line.rstrip("\n"))))
        offset += len(line)
    if fence is not None:
        raise ValueError("owner-return source has an unfinished fence")
    if seen_markers != ["<!-- owner-return-conditions:start -->", "<!-- owner-return-conditions:end -->"]:
        raise ValueError("owner-return definition markers must be outside enclosing fences")
    matches = [entry for entry in headings if entry[1] == "Owner-approved development boundaries"]
    if len(matches) != 1 or matches[0][0] != 3:
        raise ValueError("owner-return source needs exactly one boundary section")
    level, _title, _start, body_start = matches[0]
    body_start += text[body_start:body_start + 1] == "\n"
    body_end = next(
        (start for depth, _name, start, _end in headings if start >= body_start and depth <= level),
        len(text),
    )
    section = text[body_start:body_end]
    start = "<!-- owner-return-conditions:start -->"
    end = "<!-- owner-return-conditions:end -->"
    if text.count(start) != 1 or text.count(end) != 1:
        raise ValueError("owner-return source needs exactly one definition block")
    block = re.fullmatch(
        r"(?s).*?\n" + re.escape(start) + r"\n```json\n(.*?)\n```\n"
        + re.escape(end) + r"(?:\n.*)?",
        section,
    )
    if block is None:
        raise ValueError("owner-return definitions must be in their boundary section")

    def unique_fields(pairs: list[tuple[str, object]]) -> dict[str, object]:
        fields: dict[str, object] = {}
        for key, value in pairs:
            if key in fields:
                raise ValueError("owner-return definition repeats a field")
            fields[key] = value
        return fields

    try:
        conditions = json.loads(block.group(1), object_pairs_hook=unique_fields)
    except RecursionError:
        raise ValueError("owner-return definitions are not readable JSON") from None
    if not isinstance(conditions, list) or not conditions:
        raise ValueError("owner-return definitions must be a nonempty list")
    seen: set[str] = set()
    for condition in conditions:
        if not isinstance(condition, dict) or set(condition) != {"id", "condition"}:
            raise ValueError("owner-return definition needs only id and condition")
        identifier = condition["id"]
        if not isinstance(identifier, str) or not re.fullmatch(r"[a-z][a-z0-9_]*", identifier):
            raise ValueError("owner-return definition has an invalid identifier")
        if identifier in seen:
            raise ValueError("owner-return definition repeats an identifier")
        seen.add(identifier)
        if not isinstance(condition["condition"], str) or not condition["condition"].strip():
            raise ValueError("owner-return definition needs its condition")
    return {
        "source": path.as_posix(),
        "source_digest": "sha256:" + hashlib.sha256(raw).hexdigest(),
        "conditions": conditions,
    }
