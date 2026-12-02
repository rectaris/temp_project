#!/bin/sh
set -eu

profile_preservation_only=0
if [ "${1:-}" = "--harness-profile-preservation" ]; then
  profile_preservation_only=1
  shift
fi
if [ "$#" -ne 0 ]; then
  echo "Usage: $0 [--harness-profile-preservation]" >&2
  exit 2
fi

root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
scratch_base=${SANDBOXED_PLAN_WORKER_SCRATCH_DIR:-${TMPDIR:-/tmp}}
tmp=$(mktemp -d "$scratch_base/project-agent-workflow-smoke.XXXXXX")
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
. "$root/tests/lib-copier.sh"
source_ref=${COPIER_SMOKE_REF:-}
render_source=$root
explicit_source_head=
explicit_source_status=
explicit_source_refs=

create_admitted_plan() {
  .project-agent-workflow/scripts/create-plan.sh "$@" \
    --purpose implementation \
    --write-scope "${SMOKE_WRITE_SCOPE:-src/smoke-target.ts}" \
    --feasibility 'existing_mechanism:The generated project already ships this workflow command.' \
    --completion 'Keep the generated smoke target behaviour unchanged.' \
    --witness 'npm run lint'
}

strip_admission_record() {
  sed -i '/^plan_purpose:/d' "$1"
  sed -i '/^feasibility_evidence:/,/^completion_conditions:/{/^completion_conditions:/!d;}' "$1"
  sed -i '/^completion_conditions:/,/^completion_witness_map:/{/^completion_witness_map:/!d;}' "$1"
  sed -i '/^completion_witness_map:/,/^context_files:/{/^context_files:/!d;}' "$1"
}

run_root_python() {
  if command -v uv >/dev/null 2>&1 && [ -f "$root/pyproject.toml" ]; then
    (cd "$root" && UV_CACHE_DIR="$tmp/uv-cache" UV_PROJECT_ENVIRONMENT="$tmp/root-python-venv" uv run python "$@")
  else
    python3 "$@"
  fi
}

python3 "$root/scripts/check-copier-template.py" >/dev/null

if ! copier_available; then
  if [ "${REQUIRE_COPIER:-0}" = "1" ]; then
    echo "copier CLI not found" >&2
    exit 127
  fi
  echo "copier CLI not found; skipped generated-project smoke"
  echo "smoke test passed"
  exit 0
fi

if ! command -v copier >/dev/null 2>&1; then
  mkdir -p "$tmp/bin"
  cat >"$tmp/bin/copier" <<'EOF_COPIER_SHIM'
#!/bin/sh
exec env UV_CACHE_DIR="$COPIER_TEST_CACHE" \
  UV_PROJECT_ENVIRONMENT="$COPIER_TEST_ENVIRONMENT" \
  uv run --project "$COPIER_TEST_ROOT" copier "$@"
EOF_COPIER_SHIM
  chmod +x "$tmp/bin/copier"
  COPIER_TEST_CACHE="$tmp/uv-cache"
  COPIER_TEST_ENVIRONMENT="$tmp/copier-venv"
  COPIER_TEST_ROOT="$root"
  export COPIER_TEST_CACHE COPIER_TEST_ENVIRONMENT COPIER_TEST_ROOT
  PATH="$tmp/bin:$PATH"
  export PATH
fi

if [ -z "$source_ref" ]; then
  render_source="$tmp/render-source"
  python3 "$root/tests/prepare-smoke-source.py" \
    --source "$root" --destination "$render_source" --tag v1.2.2 >/dev/null
  source_ref=v1.2.2
else
  if git -C "$root" rev-parse --git-dir >/dev/null 2>&1; then
    explicit_source_head=$(git -C "$root" rev-parse HEAD)
    explicit_source_status=$(git -C "$root" status --porcelain=v1 --untracked-files=all)
    explicit_source_refs=$(git -C "$root" for-each-ref --format='%(refname) %(objectname)')
  fi
fi

render_fixture() {
  fixture=$1
  out=$2
  set -- copy -q -f --trust --data-file "$fixture"
  if [ -n "$source_ref" ]; then
    set -- "$@" --vcs-ref "$source_ref"
  fi
  set -- "$@" "$render_source" "$out"
  run_copier "$@" >/dev/null
}

render_defaults() {
  out=$1
  set -- copy -q -f --trust --defaults
  if [ -n "$source_ref" ]; then
    set -- "$@" --vcs-ref "$source_ref"
  fi
  run_copier "$@" "$render_source" "$out" >/dev/null
}

run_harness_profile_preservation() {
  profile_update_source="$tmp/profile-update-source"
  git clone -q "$render_source" "$profile_update_source"
  git -C "$profile_update_source" checkout -q "$source_ref"
  git -C "$profile_update_source" -c user.name=CI -c user.email=ci@example.invalid \
    commit --allow-empty -qm "Exercise profile-only Copier update"
  profile_update_ref=$(git -C "$profile_update_source" rev-parse HEAD)

  profile_preserve_out="$tmp/profile-preserve"
  render_fixture "$root/tests/fixtures/typescript.answers.yml" "$profile_preserve_out"
  git -C "$profile_preserve_out" init -b main >/dev/null
  git -C "$profile_preserve_out" config user.name CI
  git -C "$profile_preserve_out" config user.email ci@example.invalid
  printf 'Local pinned supplemental instruction.\n' >"$profile_preserve_out/docs/agent/local-harness-advice.md"
  printf '{"schema_version":1,"selections":[{"id":"local-fixture","revision":"v1","content_digest":"sha256:%064d","asset_path":"docs/agent/local-harness-advice.md"}]}\n' 0 \
    >"$profile_preserve_out/docs/agent/harness-profile.json"
  profile_before=$(sha256sum "$profile_preserve_out/docs/agent/harness-profile.json")
  asset_before=$(sha256sum "$profile_preserve_out/docs/agent/local-harness-advice.md")
  sed -i "s|^_src_path:.*|_src_path: $profile_update_source|" \
    "$profile_preserve_out/.copier-answers.yml"
  git -C "$profile_preserve_out" add -A
  git -C "$profile_preserve_out" commit -qm "Customize harness profile"
  run_copier update -q --trust --defaults --vcs-ref "$profile_update_ref" "$profile_preserve_out" >/dev/null
  test "$(sha256sum "$profile_preserve_out/docs/agent/harness-profile.json")" = "$profile_before"
  test "$(sha256sum "$profile_preserve_out/docs/agent/local-harness-advice.md")" = "$asset_before"

  profile_absent_out="$tmp/profile-absent"
  render_fixture "$root/tests/fixtures/docs.answers.yml" "$profile_absent_out"
  git -C "$profile_absent_out" init -b main >/dev/null
  git -C "$profile_absent_out" config user.name CI
  git -C "$profile_absent_out" config user.email ci@example.invalid
  rm "$profile_absent_out/docs/agent/harness-profile.json"
  sed -i "s|^_src_path:.*|_src_path: $profile_update_source|" \
    "$profile_absent_out/.copier-answers.yml"
  git -C "$profile_absent_out" add -A
  git -C "$profile_absent_out" commit -qm "Remove local harness profile"
  run_copier update -q --trust --defaults --vcs-ref "$profile_update_ref" "$profile_absent_out" >/dev/null
  test ! -e "$profile_absent_out/docs/agent/harness-profile.json"
}

if [ "$profile_preservation_only" = "1" ]; then
  run_harness_profile_preservation
  echo "harness profile Copier preservation passed"
  exit 0
fi

assert_generated_inventory() {
  out=$1
  fixture=$2
  expected="$tmp/expected-inventory-$$"
  actual="$tmp/actual-inventory-$$"
  python3 "$root/scripts/check-copier-template.py" --print-expected-generated "$fixture" >"$expected"
  find "$out" -type f -printf '%P\n' | LC_ALL=C sort >"$actual"
  diff -u "$expected" "$actual"
}

assert_generated_hook_surfaces() {
  out=$1
  hook="$out/.githooks/pre-commit"
  copilot="$out/.github/hooks/plan-lifecycle.json"
  if [ ! -x "$hook" ]; then
    echo "generated project is missing an executable pre-commit hook: $out" >&2
    exit 1
  fi
  cmp "$root/template/.githooks/pre-commit" "$hook"
  cmp "$root/template/.github/hooks/plan-lifecycle.json" "$copilot"
  grep -q '.project-agent-workflow/hooks/stop_review_gate.py' "$copilot"
  grep -q 'agentStop' "$copilot"
  if grep -q 'subagentStop' "$copilot"; then
    echo "generated Copilot configuration attaches the gate to subagent stop: $out" >&2
    exit 1
  fi
  if [ -e "$out/scripts/lint-project-workflow.sh" ]; then
    echo "generated project received the root-only activation detector: $out" >&2
    exit 1
  fi
  if [ -e "$out/.git" ] && [ -n "$(git -C "$out" config --local --get core.hooksPath || true)" ]; then
    echo "generation selected core.hooksPath in the generated project: $out" >&2
    exit 1
  fi
}

assert_harness_profile() {
  out=$1
  test -f "$out/docs/agent/harness-profile.json"
  (cd "$out" && python3 .project-agent-workflow/scripts/check-harness-profile.py \
    check \
    --catalog .project-agent-workflow/docs/agent/harness-instructions.json \
    --profile docs/agent/harness-profile.json >/dev/null)
  (cd "$out" && python3 .project-agent-workflow/scripts/check-harness-profile.py \
    render \
    --catalog .project-agent-workflow/docs/agent/harness-instructions.json \
    --profile docs/agent/harness-profile.json) | grep -q '"runtime_activation": "not_observed"'
}

assert_managed_orchestration_reports() {
  out=$1
  managed_agents="$out/.project-agent-workflow/AGENTS.md"
  managed_orchestration="$out/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md"
  python3 - "$out" <<'PY_CAPABILITY_SMOKE'
import json
import subprocess
import sys
from pathlib import Path

root = Path(sys.argv[1])
for capability, profile in (
    ("repository_exploration", "repo_explorer"),
    ("evidence_synthesis", "evidence_synthesizer"),
    ("documentation_research", "docs_researcher"),
    ("deep_review", "change_reviewer"),
):
    completed = subprocess.run(
        [sys.executable, ".project-agent-workflow/scripts/run-read-only-worker.py",
         capability, "--task", "Inspect the admitted policy without changing it.",
         "--model", "glm-5.3", "--input", "docs/agent/PROJECT_POLICY.md",
         "--backend-config", "docs/agent/opencode-go.json"],
        cwd=root, check=True, capture_output=True, text=True,
    )
    result = json.loads(completed.stdout)
    assert result == {
        "schema_version": 1, "record_type": "read_only_resolution",
        "capability": capability, "backend": "codex", "kind": "native_profile",
        "profiles": [profile], "process_started": False,
    }, result
PY_CAPABILITY_SMOKE

  grep -Eqi 'without waiting for per-task user instruction|without requiring a per-task user instruction' "$managed_agents" "$managed_orchestration"
  grep -qi 'final ownership' "$managed_agents"
  grep -q 'authorization decisions' "$managed_agents" "$managed_orchestration"
  grep -q 'external writes' "$managed_agents" "$managed_orchestration"
  grep -q 'main session' "$managed_agents" "$managed_orchestration"
  grep -Eqi 'final report transparency is mandatory|final report must state whether helpers were used' "$managed_agents" "$managed_orchestration"
  grep -qi 'helpers were used' "$managed_agents" "$managed_orchestration"
  grep -qi 'advisory' "$managed_orchestration"
  grep -qi 'repository breadth alone is insufficient' "$managed_agents" "$managed_orchestration"
  grep -q 'implementation_risk' "$managed_agents" "$managed_orchestration"
  grep -q 'implementation_ambiguity' "$managed_agents" "$managed_orchestration"
  grep -qi 'admissible implementation slice' "$managed_orchestration"
  grep -qi 'state path outside the repository' "$managed_orchestration"
  grep -qi 'skipped known-unavailable starts' "$managed_orchestration"
  grep -qi 'aggregate patch' "$managed_orchestration"
  grep -qi 'at most one correction round' "$managed_orchestration"
  grep -qi 'independent_review_limit' "$managed_orchestration"
  grep -qi 'candidate generation and correction do not run plan validation' "$managed_orchestration"
  grep -q 'focused_validation' "$managed_orchestration"
  grep -qi 'bounded parent implementation' "$managed_orchestration"
  grep -q 'predecessor_acceptance' "$managed_orchestration"
  grep -q 'writable_attempt_started' "$managed_orchestration"
  grep -q 'attempt_closed' "$managed_orchestration"
  grep -q 'successor_claimed' "$managed_orchestration"
  grep -q 'review_evidence_digest' "$managed_orchestration"
  grep -q 'global task lock' "$managed_orchestration"
}

assert_ci_autofix_validation_graph() {
  workflow=$1
  grep -q '^  prepare:$' "$workflow"
  grep -q '^  generate-fix:$' "$workflow"
  if grep -q '^  validate-patch:\|^  apply-patch:\|^  patch-only-notice:' "$workflow"; then
    echo "generated CI autofix workflow retained a removed write graph" >&2
    exit 1
  fi
  if grep -q 'direct-push\|max_attempts\|git push\|createComment\|git commit' "$workflow"; then
    echo "generated CI autofix workflow retained a removed direct-write marker" >&2
    exit 1
  fi
  if grep -Eq '^\s*permissions:\s+(write|write-all)$|^\s+[A-Za-z0-9_-]+:\s+write(-all)?$' "$workflow"; then
    echo "generated CI autofix workflow retained a write permission" >&2
    exit 1
  fi
  grep -Fq 'let mode = "patch-only";' "$workflow"
  grep -Fq 'set("mode", mode);' "$workflow"
  grep -Fq 'git status --porcelain=v1 --untracked-files=all' "$workflow"
  grep -Fq 'git diff --quiet && git diff --cached --quiet && [ -z "$(git ls-files --others --exclude-standard)" ]' "$workflow"
  grep -Fq 'dependency setup changed tracked, staged, or non-ignored untracked paths' "$workflow"
  grep -Fq 'git diff --quiet "origin/${BASE_BRANCH}...HEAD" -- .github/codex/prompts/ci-autofix.md' "$workflow"
  grep -Fq 'git show "origin/${BASE_BRANCH}:.github/codex/prompts/ci-autofix.md" > "$RUNNER_TEMP/codex-ci-autofix-prompt.md"' "$workflow"
  python3 - "$workflow" <<'PY'
from pathlib import Path
import re
import sys

text = Path(sys.argv[1]).read_text(encoding="utf-8")


def job(name: str) -> str:
    match = re.search(
        rf"^  {re.escape(name)}:\n.*?(?=^  [a-zA-Z0-9_-]+:\n|\Z)",
        text,
        re.MULTILINE | re.DOTALL,
    )
    if match is None:
        raise SystemExit(f"generated CI autofix workflow missing job: {name}")
    return match.group(0)


jobs_section = text.split("jobs:\n", 1)[1]
jobs = re.findall(r"^  ([a-zA-Z0-9_-]+):\n", jobs_section, re.MULTILINE)
if jobs != ["prepare", "generate-fix"]:
    raise SystemExit(f"generated CI autofix workflow has unexpected jobs: {jobs}")
for marker in ("permissions: write", "permissions: write-all", "contents: write", "pull-requests: write"):
    if marker in text:
        raise SystemExit(f"generated CI autofix workflow has write marker: {marker}")
PY
}

assert_dependency_setup_rejection() {
  fixture="$tmp/dependency-mutation-fixture"
  mkdir -p "$fixture"
  git -C "$fixture" init -q -b main
  git -C "$fixture" config user.email ci@example.invalid
  git -C "$fixture" config user.name CI
  printf 'baseline\n' >"$fixture/tracked.txt"
  printf 'staged baseline\n' >"$fixture/staged.txt"
  git -C "$fixture" add tracked.txt staged.txt
  git -C "$fixture" commit -qm baseline
  cat >"$fixture/installer.sh" <<'EOF_INSTALLER'
#!/bin/sh
set -eu
printf 'installer changed\n' > tracked.txt
printf 'installer staged\n' > staged.txt
git add staged.txt
printf 'installer created\n' > generated.txt
EOF_INSTALLER
  chmod +x "$fixture/installer.sh"
  (cd "$fixture" && ./installer.sh)
  if (
    cd "$fixture" &&
    git diff --quiet &&
    git diff --cached --quiet &&
    [ -z "$(git ls-files --others --exclude-standard)" ]
  ); then
    echo "dependency mutation fixture was not rejected" >&2
    exit 1
  fi
  test -n "$(git -C "$fixture" status --porcelain=v1 --untracked-files=all)"
}

assert_dependency_setup_rejection

assert_generated_whitespace_range() {
  out=$1
  workflow="$out/.github/workflows/project-agent-workflow.yml"

  grep -Fq 'BASE_SHA: ${{ github.event.pull_request.base.sha }}' "$workflow"
  grep -Fq 'BEFORE_SHA: ${{ github.event.before }}' "$workflow"
  grep -Fq 'PR_HEAD_SHA: ${{ github.event.pull_request.head.sha }}' "$workflow"
  grep -Fq 'REF_TYPE: ${{ github.ref_type }}' "$workflow"
  grep -Fq 'git diff --check "$BASE_SHA...$PR_HEAD_SHA"' "$workflow"
  grep -Fq 'git diff --check "$HEAD_SHA^..$HEAD_SHA"' "$workflow"
  grep -Fq 'git diff --check "$BEFORE_SHA..$HEAD_SHA"' "$workflow"
  grep -Fq 'EMPTY_TREE=$(git hash-object -t tree /dev/null)' "$workflow"
  grep -Fq 'git diff --check "$EMPTY_TREE" "$HEAD_SHA"' "$workflow"

  git -C "$out" init -b whitespace-range-main >/dev/null
  git -C "$out" add .
  git -C "$out" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Baseline generated project'
  before_sha=$(git -C "$out" rev-parse HEAD)
  printf 'committed trailing whitespace \n' >"$out/committed-whitespace.txt"
  git -C "$out" add committed-whitespace.txt
  git -C "$out" -c user.name=CI -c user.email=ci@example.invalid commit -qm 'Add whitespace regression fixture'
  head_sha=$(git -C "$out" rev-parse HEAD)
  if git -C "$out" diff --check "$before_sha..$head_sha" >/dev/null 2>&1; then
    echo "generated workflow push range missed committed trailing whitespace" >&2
    exit 1
  fi
}

assert_generated_task_context() {
  task_context_dir=$1
  task_context_plan=$2
  task_context=$(
    cd "$task_context_dir" &&
      .project-agent-workflow/scripts/select-task-context.sh "$task_context_plan"
  ) || return "$?"
  printf '%s\n' "$task_context" | grep '^TASK_TYPES=environment_data_flow$' >/dev/null || return "$?"
  printf '%s\n' "$task_context" | grep '^WRITE_SCOPE=src/smoke-target.ts$' >/dev/null || return "$?"
  printf '%s\n' "$task_context" | grep '^CONTEXT_FILES=$' >/dev/null || return "$?"
}

run_context_producer_failure_smoke() {
  context_failure_dir="$tmp/context-producer-failure"
  mkdir -p "$context_failure_dir/.project-agent-workflow/scripts"
  cat >"$context_failure_dir/.project-agent-workflow/scripts/select-task-context.sh" <<'EOF_CONTEXT_PRODUCER_FAILURE'
#!/bin/sh
printf '%s\n' 'TASK_TYPES=environment_data_flow' 'WRITE_SCOPE=src/smoke-target.ts' 'CONTEXT_FILES='
exit 37
EOF_CONTEXT_PRODUCER_FAILURE
  chmod +x "$context_failure_dir/.project-agent-workflow/scripts/select-task-context.sh"
  if assert_generated_task_context "$context_failure_dir" docs/plan/active/001-sample.md; then
    echo "smoke context check accepted a failed producer after valid output" >&2
    exit 1
  else
    context_failure_status=$?
  fi
  if [ "$context_failure_status" -ne 37 ]; then
    echo "smoke context check did not preserve the producer failure status" >&2
    exit 1
  fi
}

run_plan_lifecycle_smoke() {
  out=$1
  (cd "$out" && create_admitted_plan active sample --summary "Sample work." --summary-ja "サンプル作業を行う。" >/dev/null)
  (cd "$out" && test -f docs/plan/active/001-sample.md)
  (cd "$out" && python3 .project-agent-workflow/scripts/lint-plan-docs.py)
  assert_generated_task_context "$out" docs/plan/active/001-sample.md
  if grep -q '^expected_output:' "$out/docs/plan/active/001-sample.md"; then
    echo "create-plan emitted removed expected_output field" >&2
    exit 1
  fi
  (cd "$out" && .project-agent-workflow/scripts/clean-handoffs.sh --dry-run >/dev/null)
  sed -i 's/^- \[ \] TBD$/- [x] TBD/' "$out/docs/plan/active/001-sample.md"
  printf 'smoke validation passed\n' >>"$out/docs/plan/active/001-sample.md"
  (cd "$out" && .project-agent-workflow/scripts/complete-plan.sh docs/plan/active/001-sample.md >/dev/null)
  archive_path=$(cd "$out" && .project-agent-workflow/scripts/finalize-active-plan.sh docs/plan/active/001-sample.md)
  case "$archive_path" in
    docs/plan/checked/[0-9][0-9][0-9][0-9]/[0-9][0-9]/01-15/001-sample.md) ;;
    docs/plan/checked/[0-9][0-9][0-9][0-9]/[0-9][0-9]/16-31/001-sample.md) ;;
    *) echo "unexpected checked archive path: $archive_path" >&2; exit 1 ;;
  esac
  test -f "$out/$archive_path"
  grep -q '^status: checked$' "$out/$archive_path"
  printf '%s\n' "$archive_path" >"$out/.sample-archive-path"
  (cd "$out" && python3 .project-agent-workflow/scripts/lint-plan-docs.py)
}

run_plan_archive_compatibility_smoke() {
  out=$1
  archive_path=$(cat "$out/.sample-archive-path")
  original="$out/.sample-archive-original.md"
  cp "$out/$archive_path" "$original"

  sed -i \
    -e '0,/  - git diff --check/s//  - historical-validation-record/' \
    -e '0,/  - environment_data_flow/s//  - historical_removed_route/' \
    -e '0,/  - \.project-agent-workflow\/docs\/agent\/SPEC_VALIDATION\.md/s//  - docs\/agent\/HISTORICAL_VALIDATION.md/' \
    "$out/$archive_path"
  (cd "$out" && python3 .project-agent-workflow/scripts/lint-plan-docs.py)
  if (cd "$out" && python3 .project-agent-workflow/scripts/plan_validation_commands.py check-plan "$archive_path" >/dev/null 2>&1); then
    echo "explicit plan validation accepted a historical non-allowlisted command" >&2
    exit 1
  fi

  sed -i '/^task_types:/a\  - historical_removed_route' "$out/$archive_path"
  if (cd "$out" && python3 .project-agent-workflow/scripts/lint-plan-docs.py >/dev/null 2>&1); then
    echo "lint-plan-docs accepted duplicate historical task types" >&2
    exit 1
  fi
  cp "$original" "$out/$archive_path"
  sed -i '/^checked_summary_ja:/d' "$out/$archive_path"
  if (cd "$out" && python3 .project-agent-workflow/scripts/lint-plan-docs.py >/dev/null 2>&1); then
    echo "lint-plan-docs accepted a checked archive with a missing required field" >&2
    exit 1
  fi
  cp "$original" "$out/$archive_path"
  rm "$original"
  (cd "$out" && python3 .project-agent-workflow/scripts/lint-plan-docs.py)
}

assert_witness_plan_rejected() {
  out=$1
  plan=$2
  description=$3
  if (cd "$out" && python3 .project-agent-workflow/scripts/plan_validation_commands.py check-plan "$plan" >/dev/null 2>&1); then
    echo "generated plan validation accepted $description" >&2
    exit 1
  fi
}

# The witness map is what makes an integration lane name its earliest evidence,
# so the generated project must reject a lane that has no map and a lane whose
# first executable witness is the authoritative suite while a declared focused
# command would already prove the same acceptance item.
run_validation_witness_map_smoke() {
  out=$1
  plan=docs/plan/active/900-witness-lane.md
  accepted="Prove the generated witness map names the earliest parent-owned witness."
  digest=$(printf '%s' "$accepted" | python3 -c 'import hashlib,sys; print("sha256:" + hashlib.sha256(sys.stdin.buffer.read()).hexdigest())')

  cat >"$out/$plan" <<EOF_WITNESS_PLAN
# Witness lane

status: in_progress
task_types:
  - environment_data_flow
review_class: B
human_design_required: no
human_approval_status: not_required
write_scope:
  - src/witness.ts
context_files:
  - none
required_specs:
  - .project-agent-workflow/docs/agent/SPEC_VALIDATION.md
focused_validation:
  - git diff --check
validation:
  - git diff --check
  - python3 .project-agent-workflow/scripts/lint-plan-docs.py
acceptance:
  - $accepted
validation_witness_schema: 1
validation_witness_map:
  - {"acceptance_sha256":"$digest","stage":"focused","witness":"git diff --check"}
integration_gates:
  - The witness lane must name its earliest parent-owned witness before execution.
checked_summary_ja: 受入条件を最も早いwitnessへ対応付ける。

## Tasks

- [ ] Prove the witness map.
EOF_WITNESS_PLAN

  (cd "$out" && python3 .project-agent-workflow/scripts/plan_validation_commands.py check-plan "$plan" >/dev/null)

  original="$out/.witness-lane-original.md"
  cp "$out/$plan" "$original"

  sed -i '/^validation_witness_map:$/,+1d' "$out/$plan"
  assert_witness_plan_rejected "$out" "$plan" "an integration lane with no witness map"
  cp "$original" "$out/$plan"

  sed -i 's|  - {"acceptance_sha256":"'"$digest"'","stage":"focused","witness":"git diff --check"}|  - {"acceptance_sha256":"'"$digest"'","stage":"authoritative","witness":"git diff --check","authoritative_only_reason":"claims no narrower preflight exists"}|' "$out/$plan"
  grep -q '"stage":"authoritative"' "$out/$plan"
  assert_witness_plan_rejected "$out" "$plan" "an authoritative witness that skips a declared focused command"
  cp "$original" "$out/$plan"

  sed -i 's|"stage":"focused","witness":"git diff --check"|"stage":"authoritative","witness":"python3 .project-agent-workflow/scripts/lint-plan-docs.py"|' "$out/$plan"
  assert_witness_plan_rejected "$out" "$plan" "an authoritative-only witness with no bounded reason"
  cp "$original" "$out/$plan"

  sed -i 's|"stage":"focused"|"stage":"static"|' "$out/$plan"
  assert_witness_plan_rejected "$out" "$plan" "a static witness that names no enforced predicate"
  cp "$original" "$out/$plan"

  sed -i 's|"acceptance_sha256":"'"$digest"'"|"acceptance_sha256":"sha256:0000000000000000000000000000000000000000000000000000000000000000"|' "$out/$plan"
  assert_witness_plan_rejected "$out" "$plan" "a witness map that covers no declared acceptance item"

  rm "$original" "$out/$plan"
}

write_legacy_lint_bridge() {
  destination=$1
  mkdir -p "$destination/scripts"
  cat >"$destination/scripts/lint-plan-docs.py" <<'EOF_LEGACY_LINT_BRIDGE'
#!/usr/bin/env python3
"""Compatibility bridge to Copier-managed workflow."""

from __future__ import annotations

import os
import sys
from pathlib import Path


managed = Path(__file__).resolve().parents[1] / ".project-agent-workflow/scripts/lint-plan-docs.py"
os.execv(sys.executable, [sys.executable, str(managed), *sys.argv[1:]])
EOF_LEGACY_LINT_BRIDGE
  chmod 0755 "$destination/scripts/lint-plan-docs.py"
}

run_pre_v1_plan_compatibility_smoke() {
  out=$1
  mkdir -p "$out/docs/agent"
  cat >"$out/docs/agent/spec-index.yaml" <<'EOF_LEGACY_SPEC_INDEX'
version: 1

default_reads:
  - docs/agent/SPEC_VALIDATION.md

task_types:
  environment_data_flow:
    required:
      - docs/agent/SPEC_ENVIRONMENT.md

rules: []
EOF_LEGACY_SPEC_INDEX
  write_legacy_lint_bridge "$out"

  legacy_plan=docs/plan/active/997-pre-v1-plan.md
  cat >"$out/$legacy_plan" <<'EOF_PRE_V1_PLAN'
# Pre-v1 plan

status: in_progress
task_types:
  - environment_data_flow
review_class: B
human_design_required: no
human_approval_status: not_required
write_scope:
  - src/legacy.ts
context_files:
  - none
required_specs:
  - docs/agent/SPEC_VALIDATION.md
  - docs/agent/SPEC_ENVIRONMENT.md
validation:
  - python3 scripts/lint-plan-docs.py
  - git diff --check
acceptance:
  - Preserve the pre-v1 plan.
checked_summary_ja: v1 より前の計画を維持する。

## Tasks

- [ ] Preserve the plan.
EOF_PRE_V1_PLAN
  (cd "$out" && python3 .project-agent-workflow/scripts/lint-plan-docs.py --add-active 997 "$legacy_plan")
  if (cd "$out" && python3 .project-agent-workflow/scripts/lint-plan-docs.py >/dev/null 2>&1); then
    echo "lint-plan-docs accepted root compatibility aliases without adoption provenance" >&2
    exit 1
  fi
  mkdir -p "$out/.project-agent-workflow-migration/v1-pre-namespace"
  cat >"$out/.project-agent-workflow-migration/v1-pre-namespace/manifest.json" <<'EOF_ADOPTION_MANIFEST'
{
  "adoption_copied": ["docs/agent/spec-index.yaml"],
  "bridged_legacy_cli_paths": ["scripts/lint-plan-docs.py"],
  "operation": "recopy_adoption",
  "previous_ref": "v0.5.0"
}
EOF_ADOPTION_MANIFEST
  (cd "$out" && python3 .project-agent-workflow/scripts/lint-plan-docs.py)

  if (cd "$out" && python3 .project-agent-workflow/scripts/plan_validation_commands.py check-plan "$legacy_plan" >/dev/null 2>&1); then
    echo "explicit plan validation accepted a pre-v1 root command alias" >&2
    exit 1
  fi
  printf '# modified project script\n' >>"$out/scripts/lint-plan-docs.py"
  if (cd "$out" && python3 .project-agent-workflow/scripts/lint-plan-docs.py >/dev/null 2>&1); then
    echo "lint-plan-docs accepted a modified pre-v1 root command alias" >&2
    exit 1
  fi
  write_legacy_lint_bridge "$out"
  sed -i 's|python3 scripts/lint-plan-docs.py|python3 scripts/lint-plan-docs.py; rm -rf .|' "$out/$legacy_plan"
  if (cd "$out" && python3 .project-agent-workflow/scripts/lint-plan-docs.py >/dev/null 2>&1); then
    echo "lint-plan-docs accepted shell syntax in a pre-v1 validation command" >&2
    exit 1
  fi
  sed -i 's|python3 scripts/lint-plan-docs.py; rm -rf .|python3 scripts/lint-plan-docs.py|' "$out/$legacy_plan"

  managed_plan=$(cd "$out" && create_admitted_plan active managed-root-alias --summary "Managed root alias." --summary-ja "managed 計画の root alias を拒否する。")
  sed -i 's|  - git diff --check|  - python3 scripts/lint-plan-docs.py|' "$out/$managed_plan"
  if (cd "$out" && python3 .project-agent-workflow/scripts/lint-plan-docs.py >/dev/null 2>&1); then
    echo "lint-plan-docs accepted a root command alias in a managed plan" >&2
    exit 1
  fi
  sed -i 's|  - python3 scripts/lint-plan-docs.py|  - git diff --check|' "$out/$managed_plan"
  sed -i '0,/  - \.project-agent-workflow\/docs\/agent\/SPEC_VALIDATION\.md/s//  - docs\/agent\/SPEC_VALIDATION.md/' "$out/$managed_plan"
  if (cd "$out" && python3 .project-agent-workflow/scripts/lint-plan-docs.py >/dev/null 2>&1); then
    echo "lint-plan-docs accepted a root policy alias in a managed plan" >&2
    exit 1
  fi
  managed_base=$(basename "$managed_plan")
  managed_id=${managed_base%%-*}
  (cd "$out" && python3 .project-agent-workflow/scripts/lint-plan-docs.py --remove-active "$managed_id")
  rm "$out/$managed_plan"

  (cd "$out" && python3 .project-agent-workflow/scripts/lint-plan-docs.py --remove-active 997)
  rm "$out/$legacy_plan" "$out/scripts/lint-plan-docs.py" "$out/docs/agent/spec-index.yaml"
  rm "$out/.project-agent-workflow-migration/v1-pre-namespace/manifest.json"
  rmdir "$out/.project-agent-workflow-migration/v1-pre-namespace" "$out/.project-agent-workflow-migration"
  (cd "$out" && python3 .project-agent-workflow/scripts/lint-plan-docs.py)
}

run_plan_fail_closed_smoke() {
  out=$1

  evidence_plan=$(cd "$out" && create_admitted_plan active evidence-gate --summary "Evidence gate." --summary-ja "完了根拠を確認する。")
  sed -i 's/^- \[ \] TBD$/-  [ ] TBD/' "$out/$evidence_plan"
  evidence_base=$(basename "$evidence_plan")
  evidence_id=${evidence_base%%-*}
  if (cd "$out" && .project-agent-workflow/scripts/complete-plan.sh "$evidence_plan" >/dev/null 2>&1); then
    echo "complete-plan accepted unchecked tasks" >&2
    exit 1
  fi
  grep -q '^status: in_progress$' "$out/$evidence_plan"
  grep -q "^$evidence_id[[:space:]]$evidence_plan[[:space:]]in_progress$" "$out/docs/plan/plan.md"
  sed -i 's/^-  \[ \] TBD$/- [x] TBD/' "$out/$evidence_plan"
  printf '%s\n' '1. Pending validation.' >>"$out/$evidence_plan"
  if (cd "$out" && .project-agent-workflow/scripts/complete-plan.sh "$evidence_plan" >/dev/null 2>&1); then
    echo "complete-plan accepted pending Validation Notes" >&2
    exit 1
  fi
  grep -q '^status: in_progress$' "$out/$evidence_plan"
  grep -q "^$evidence_id[[:space:]]$evidence_plan[[:space:]]in_progress$" "$out/docs/plan/plan.md"
  sed -i 's/^1\. Pending validation\.$/- focused validation passed/' "$out/$evidence_plan"
  (cd "$out" && .project-agent-workflow/scripts/complete-plan.sh "$evidence_plan" >/dev/null)
  evidence_archive=$(cd "$out" && .project-agent-workflow/scripts/finalize-active-plan.sh "$evidence_plan")
  grep -q '^status: checked$' "$out/$evidence_archive"
  sed -i 's/^status: checked$/status: ready_to_archive/' "$out/$evidence_archive"
  (cd "$out" && python3 .project-agent-workflow/scripts/lint-plan-docs.py)
  sed -i 's/^status: ready_to_archive$/status: checked/' "$out/$evidence_archive"

  archive_plan=$(cd "$out" && create_admitted_plan active archive-preflight --summary "Archive preflight." --summary-ja "アーカイブ前提条件を確認する。")
  archive_base=$(basename "$archive_plan")
  archive_id=${archive_base%%-*}
  sed -i 's/^- \[ \] TBD$/- [x] TBD/' "$out/$archive_plan"
  printf 'archive preflight validation passed\n' >>"$out/$archive_plan"
  (cd "$out" && .project-agent-workflow/scripts/complete-plan.sh "$archive_plan" >/dev/null)
  sed -i "s/^$archive_id\t\(.*\)\tready_to_archive$/$archive_id\t\1\tin_progress/" "$out/docs/plan/plan.md"
  if (cd "$out" && .project-agent-workflow/scripts/finalize-active-plan.sh "$archive_plan" >/dev/null 2>&1); then
    echo "finalize-active-plan accepted a mismatched active index" >&2
    exit 1
  fi
  test -f "$out/$archive_plan"
  sed -i "s/^$archive_id\t\(.*\)\tin_progress$/$archive_id\t\1\tready_to_archive/" "$out/docs/plan/plan.md"
  archive_year=$(date +%Y)
  archive_month=$(date +%m)
  archive_day=$(date +%d)
  case "$archive_day" in 0[1-9]|1[0-5]) archive_half=01-15 ;; *) archive_half=16-31 ;; esac
  collision_dst="docs/plan/checked/$archive_year/$archive_month/$archive_half/$archive_base"
  mkdir -p "$out/docs/plan/checked/$archive_year/$archive_month/$archive_half"
  printf 'existing archive\n' >"$out/$collision_dst"
  if (cd "$out" && .project-agent-workflow/scripts/finalize-active-plan.sh "$archive_plan" >/dev/null 2>&1); then
    echo "finalize-active-plan overwrote an existing archive" >&2
    exit 1
  fi
  test -f "$out/$archive_plan"
  rm "$out/$collision_dst"
  archive_result=$(cd "$out" && .project-agent-workflow/scripts/finalize-active-plan.sh "$archive_plan")
  grep -q '^status: checked$' "$out/$archive_result"

  destination_plan=$(cd "$out" && create_admitted_plan backlog promotion-destination --summary "Promotion destination." --summary-ja "昇格先の競合を確認する。")
  destination_base=$(basename "$destination_plan")
  cp "$out/$destination_plan" "$out/docs/plan/active/$destination_base"
  if (cd "$out" && .project-agent-workflow/scripts/promote-plan.sh "$destination_plan" >/dev/null 2>&1); then
    echo "promote-plan overwrote an existing destination" >&2
    exit 1
  fi
  test -f "$out/$destination_plan"
  rm "$out/docs/plan/active/$destination_base"

  id_plan=$(cd "$out" && create_admitted_plan backlog promotion-id --summary "Promotion id." --summary-ja "計画 ID の競合を確認する。")
  id_base=$(basename "$id_plan")
  id_value=${id_base%%-*}
  mkdir -p "$out/docs/plan/checked/2000/01/01-15"
  legacy_path="docs/plan/checked/2000/01/01-15/$id_value-legacy.md"
  sed 's/^status: .*/status: checked/' "$out/$id_plan" >"$out/$legacy_path"
  if (cd "$out" && .project-agent-workflow/scripts/promote-plan.sh "$id_plan" >/dev/null 2>&1); then
    echo "promote-plan accepted a duplicate plan id" >&2
    exit 1
  fi
  test -f "$out/$id_plan"
  rm "$out/$legacy_path"

  index_plan=$(cd "$out" && create_admitted_plan backlog promotion-index --summary "Promotion index." --summary-ja "索引の競合を確認する。")
  index_base=$(basename "$index_plan")
  index_id=${index_base%%-*}
  (cd "$out" && python3 .project-agent-workflow/scripts/lint-plan-docs.py --add-active "$index_id" "docs/plan/active/$index_base")
  if (cd "$out" && .project-agent-workflow/scripts/promote-plan.sh "$index_plan" >/dev/null 2>&1); then
    echo "promote-plan accepted a conflicting active index mapping" >&2
    exit 1
  fi
  test -f "$out/$index_plan"
  (cd "$out" && python3 .project-agent-workflow/scripts/lint-plan-docs.py --remove-active "$index_id")

  legacy_admission=$(cd "$out" && create_admitted_plan backlog legacy-admission --summary "Legacy admission." --summary-ja "受け入れ条件のない旧計画を確認する。")
  legacy_admission_base=$(basename "$legacy_admission")
  legacy_admission_id=${legacy_admission_base%%-*}
  strip_admission_record "$out/$legacy_admission"
  (cd "$out" && python3 .project-agent-workflow/scripts/lint-plan-docs.py --check-manifest "$legacy_admission" >/dev/null)
  legacy_plan_count=$(find "$out/docs/plan" -name '[0-9][0-9][0-9]-*.md' | wc -l)
  if (cd "$out" && .project-agent-workflow/scripts/promote-plan.sh "$legacy_admission" \
      >/dev/null 2>"$out/legacy-admission.err"); then
    echo "promote-plan accepted a backlog plan without an admission record" >&2
    exit 1
  fi
  grep -q 'revise the plan in place' "$out/legacy-admission.err"
  grep -q 'do not create another plan' "$out/legacy-admission.err"
  test -f "$out/$legacy_admission"
  test ! -f "$out/docs/plan/active/$legacy_admission_base"
  test "$(find "$out/docs/plan" -name '[0-9][0-9][0-9]-*.md' | wc -l)" -eq "$legacy_plan_count"
  grep -q '^status: backlog$' "$out/$legacy_admission"
  rm "$out/legacy-admission.err" "$out/$legacy_admission"

  legacy_active=$(cd "$out" && create_admitted_plan active legacy-active-admission --summary "Legacy active admission." --summary-ja "更新前から続く進行中計画を確認する。")
  legacy_active_base=$(basename "$legacy_active")
  legacy_active_id=${legacy_active_base%%-*}
  strip_admission_record "$out/$legacy_active"
  (cd "$out" && python3 .project-agent-workflow/scripts/lint-plan-docs.py)
  if (cd "$out" && python3 .project-agent-workflow/scripts/lint-plan-docs.py --check-admission "$legacy_active" >/dev/null 2>&1); then
    echo "lint-plan-docs admitted an active plan without an admission record" >&2
    exit 1
  fi
  (cd "$out" && python3 .project-agent-workflow/scripts/lint-plan-docs.py --remove-active "$legacy_active_id")
  rm "$out/$legacy_active"

  mapping_plan=$(cd "$out" && create_admitted_plan active index-id-mapping --summary "Index ID mapping." --summary-ja "索引 ID を確認する。")
  mapping_base=$(basename "$mapping_plan")
  mapping_id=${mapping_base%%-*}
  sed -i "s/^$mapping_id\t/999\t/" "$out/docs/plan/plan.md"
  if (cd "$out" && python3 .project-agent-workflow/scripts/lint-plan-docs.py >/dev/null 2>&1); then
    echo "lint-plan-docs accepted an index ID that differs from the filename" >&2
    exit 1
  fi
  sed -i "s/^999\t/$mapping_id\t/" "$out/docs/plan/plan.md"

  concurrent_dst=docs/plan/active/998-concurrent-destination.md
  (cd "$out" && python3 .project-agent-workflow/scripts/lint-plan-docs.py --copy-status-exclusive "$mapping_plan" "$concurrent_dst" in_progress >/dev/null 2>&1) &
  copy_pid_one=$!
  (cd "$out" && python3 .project-agent-workflow/scripts/lint-plan-docs.py --copy-status-exclusive "$mapping_plan" "$concurrent_dst" in_progress >/dev/null 2>&1) &
  copy_pid_two=$!
  copy_successes=0
  if wait "$copy_pid_one"; then copy_successes=$((copy_successes + 1)); fi
  if wait "$copy_pid_two"; then copy_successes=$((copy_successes + 1)); fi
  [ "$copy_successes" -eq 1 ] || { echo "exclusive plan copy expected one successful writer" >&2; exit 1; }
  test -f "$out/$concurrent_dst"
  rm "$out/$concurrent_dst"

  (cd "$out" && python3 .project-agent-workflow/scripts/lint-plan-docs.py --remove-active "$mapping_id")
  rm "$out/$mapping_plan"

  unsafe_validation=$(cd "$out" && create_admitted_plan active unsafe-validation --summary "Unsafe validation." --summary-ja "危険な検証コマンドを拒否する。")
  unsafe_base=$(basename "$unsafe_validation")
  unsafe_id=${unsafe_base%%-*}
  sed -i 's|  - git diff --check|  - rm -rf .|' "$out/$unsafe_validation"
  if (cd "$out" && python3 .project-agent-workflow/scripts/lint-plan-docs.py --check-manifest "$unsafe_validation" >/dev/null 2>&1); then
    echo "lint-plan-docs accepted an unsafe validation command" >&2
    exit 1
  fi
  (cd "$out" && python3 .project-agent-workflow/scripts/lint-plan-docs.py --remove-active "$unsafe_id")
  rm "$out/$unsafe_validation"

  deferred_plan=$(cd "$out" && create_admitted_plan active deferred-work --summary "Deferred work." --summary-ja "延期状態を確認する。")
  deferred_base=$(basename "$deferred_plan")
  deferred_id=${deferred_base%%-*}
  sed -i 's/^status: in_progress$/status: deferred/; /^checked_summary_ja:/a completion_deferred_reason: Waiting for an external prerequisite.' "$out/$deferred_plan"
  sed -i "s/^$deferred_id\t\(.*\)\tin_progress$/$deferred_id\t\1\tdeferred/" "$out/docs/plan/plan.md"
  (cd "$out" && python3 .project-agent-workflow/scripts/lint-plan-docs.py)
  if (cd "$out" && .project-agent-workflow/scripts/complete-plan.sh "$deferred_plan" >/dev/null 2>&1); then
    echo "complete-plan archived deferred work" >&2
    exit 1
  fi
  grep -q '^status: deferred$' "$out/$deferred_plan"
  grep -q "^$deferred_id[[:space:]]$deferred_plan[[:space:]]deferred$" "$out/docs/plan/plan.md"
  (cd "$out" && python3 .project-agent-workflow/scripts/lint-plan-docs.py --remove-active "$deferred_id")
  rm "$out/$deferred_plan"

  replan_plan=$(cd "$out" && create_admitted_plan active replan-required --summary "Replan required." --summary-ja "再構成停止状態を確認する。")
  replan_base=$(basename "$replan_plan")
  replan_id=${replan_base%%-*}
  sed -i 's/^status: in_progress$/status: replan_required/; /^checked_summary_ja:/a replan_reason_codes:\n  - multiple_independent_invariants' "$out/$replan_plan"
  sed -i "s/^$replan_id\t\(.*\)\tin_progress$/$replan_id\t\1\treplan_required/" "$out/docs/plan/plan.md"
  (cd "$out" && python3 .project-agent-workflow/scripts/lint-plan-docs.py)
  if (cd "$out" && .project-agent-workflow/scripts/complete-plan.sh "$replan_plan" >/dev/null 2>&1); then
    echo "complete-plan archived replan-required work" >&2
    exit 1
  fi
  sed -i 's/multiple_independent_invariants/unbounded_custom_reason/' "$out/$replan_plan"
  if (cd "$out" && python3 .project-agent-workflow/scripts/lint-plan-docs.py >/dev/null 2>&1); then
    echo "lint-plan-docs accepted an unknown replan reason" >&2
    exit 1
  fi
  sed -i 's/unbounded_custom_reason/multiple_independent_invariants/' "$out/$replan_plan"
  replanned_path="docs/plan/replanned/2000/01/01-15/$replan_base"
  mkdir -p "$out/docs/plan/replanned/2000/01/01-15"
  sed \
    -e 's/^status: replan_required$/status: replanned/' \
    -e '/^replan_reason_codes:/i primary_invariant: preserve the source acceptance baseline\nreplan_source: docs/plan/active/001-source.md\nreplan_contract: docs/plan/replanned/contracts/001-source.json\nintegration_gates:\n  - combined source acceptance\nsuccessor_plans:\n  - docs/plan/active/002-successor.md\ninherited_acceptance_digests:\n  - sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa' \
    "$out/$replan_plan" >"$out/$replanned_path"
  (cd "$out" && python3 .project-agent-workflow/scripts/lint-plan-docs.py)
  sed -i '/^replan_contract:/d' "$out/$replanned_path"
  if (cd "$out" && python3 .project-agent-workflow/scripts/lint-plan-docs.py >/dev/null 2>&1); then
    echo "lint-plan-docs accepted a replanned record with incomplete lineage" >&2
    exit 1
  fi
  sed -i '/^replan_source:/a replan_contract: docs/plan/replanned/contracts/001-source.json' "$out/$replanned_path"
  sed -i '/^successor_plans:/d; /^  - docs\/plan\/active\/002-successor.md$/d' "$out/$replanned_path"
  if (cd "$out" && python3 .project-agent-workflow/scripts/lint-plan-docs.py >/dev/null 2>&1); then
    echo "lint-plan-docs accepted replanned lineage without a successor" >&2
    exit 1
  fi
  rm "$out/$replanned_path"
  (cd "$out" && python3 .project-agent-workflow/scripts/lint-plan-docs.py --remove-active "$replan_id")
  rm "$out/$replan_plan"
}

assert_generated_referent_diff() {
  referent_diff_dir=$1
  referent_diff_contract=$2
  referent_diff=$(
    cd "$referent_diff_dir" &&
      python3 .project-agent-workflow/scripts/referent-contract.py semantic-diff "$referent_diff_contract"
  ) || return "$?"
  printf '%s\n' "$referent_diff" | grep 'Smoke term' >/dev/null || return "$?"
}

run_referent_producer_failure_smoke() {
  referent_failure_dir="$tmp/referent-producer-failure"
  mkdir -p "$referent_failure_dir/.project-agent-workflow/scripts"
  cat >"$referent_failure_dir/.project-agent-workflow/scripts/referent-contract.py" <<'EOF_REFERENT_PRODUCER_FAILURE'
print("Smoke term")
raise SystemExit(37)
EOF_REFERENT_PRODUCER_FAILURE
  if assert_generated_referent_diff "$referent_failure_dir" .agent-artifacts/referent-contracts/smoke/contract.json; then
    echo "smoke referent diff check accepted a failed producer after valid output" >&2
    exit 1
  else
    referent_failure_status=$?
  fi
  if [ "$referent_failure_status" -ne 37 ]; then
    echo "smoke referent diff check did not preserve the producer failure status" >&2
    exit 1
  fi
}

run_referent_contract_smoke() {
  out=$1
  contract=.agent-artifacts/referent-contracts/smoke/contract.json
  target=docs/referent-smoke.md
  (cd "$out" && python3 .project-agent-workflow/scripts/referent-contract.py init "$contract" --slug smoke --task-kind naming --source docs/source.md --target "$target" --mode advisory >/dev/null)
  (cd "$out" && python3 .project-agent-workflow/scripts/referent-contract.py review-unknowns "$contract" --none)
  (cd "$out" && python3 .project-agent-workflow/scripts/referent-contract.py add-referent "$contract" --id R1 --purpose 'exercise generated lifecycle' --concrete-target 'generated smoke target' --kind artifact --reasoning-role result --relation 'source precedes target' --evidence 'smoke fixture' --certainty confirmed)
  (cd "$out" && python3 .project-agent-workflow/scripts/referent-contract.py seal-referents "$contract" >/dev/null)
  (cd "$out" && python3 .project-agent-workflow/scripts/referent-contract.py assign-label "$contract" --id R1 --label 'Smoke term' --definition 'Smoke term means generated smoke target.')
  (cd "$out" && python3 .project-agent-workflow/scripts/referent-contract.py finalize-labels "$contract")
  printf 'Smoke term means generated smoke target.\n' >"$out/$target"
  (cd "$out" && python3 .project-agent-workflow/scripts/referent-contract.py record-draft "$contract" >/dev/null)
  (cd "$out" && python3 .project-agent-workflow/scripts/referent-contract.py close-advisory "$contract" --reason 'generated smoke completed')
  (cd "$out" && python3 .project-agent-workflow/scripts/referent-contract.py check "$contract" >/dev/null)
  assert_generated_referent_diff "$out" "$contract"
}

run_human_report_smoke() {
  out=$1
  input=human-report-smoke.json
  python3 - "$out/$input" <<'PY'
from pathlib import Path
import json
import sys

report = {
    "version": 1,
    "title": "Generated <report>",
    "language": "en",
    "audience": "developer",
    "purpose": "decision",
    "summary": "Compare three generated-project options.",
    "facts": [
        {
            "label": "Plan policy",
            "value": "The generated plan README is present.",
            "certainty": "confirmed",
            "source": "docs/plan/README.md",
        }
    ],
    "decisions": [
        {
            "question": "Which option should be selected?",
            "options": [
                {"label": label, "summary": label, "advantages": [], "disadvantages": []}
                for label in ("A", "B", "C")
            ],
            "recommendation": "A",
            "reason": "Smoke validation.",
        }
    ],
    "relations": [],
    "risks": [],
    "next_actions": [],
    "presentation": {
        "explicit_html": False,
        "needs_cross_comparison": True,
        "needs_filtering": False,
    },
    "content_safety": {
        "reviewed": True,
        "contains_raw_logs": False,
        "contains_unredacted_sensitive_data": False,
    },
    "sources": ["docs/plan/README.md"],
}
Path(sys.argv[1]).write_text(json.dumps(report), encoding="utf-8")
PY
  (cd "$out" && python3 .project-agent-workflow/scripts/human-report.py assess "$input" | grep -q '"decision": "generate"')
  output=$(cd "$out" && python3 .project-agent-workflow/scripts/human-report.py render "$input" --report-id smoke-decision)
  test "$output" = ".agent-artifacts/human-reports/smoke-decision/index.html"
  test -f "$out/$output"
  grep -q '&lt;report&gt;' "$out/$output"
  grep -q 'docs/plan/README.md' "$out/$output"
  git -C "$out" check-ignore "$output" >/dev/null
  rm "$out/$input"
}

run_pr_review_intake_smoke() {
  out=$1
  python3 - "$out" "$root" <<'PY_PR_INTAKE'
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
sys.path.insert(0, str(Path(sys.argv[2]) / "tests"))
from validation_tools.pr_review_intake import _installed_refresh_case, _installed_repair_restart_case

root = Path(sys.argv[1])
command = [sys.executable, str(root / ".project-agent-workflow/scripts/pr-review-intake.py")]
with tempfile.TemporaryDirectory(prefix="pr-review-intake-") as directory:
    private = Path(directory)
    state, source = private / "state.json", private / "snapshot.json"
    head = "a" * 40
    snapshot = {
        "repository": {"id": 13, "full_name": "example/project"},
        "pull_request": {"id": 17, "number": 7, "state": "open", "merged": False,
                         "head": {"sha": head, "repo": {"id": 13}},
                         "base": {"sha": "b" * 40, "repo": {"id": 13}}},
        "review_comments": [{"id": 7, "body": "The error path loses the result.",
                             "user": {"login": "alice", "type": "User"},
                             "updated_at": "2026-10-13T01:00:00Z",
                             "html_url": "https://github.com/example/project/pull/7#discussion_r7"}],
        "reviews": [], "conversation_comments": [], "diff": "+return changed\n",
        "ci": {"head_sha": head, "checks": [], "statuses": []},
        "self_login": "operator", "allowed_bots": [], "observed_at": "2026-10-13T01:01:00Z",
    }
    def run(operation, *arguments):
        completed = subprocess.run([*command, operation, "--state", str(state), *arguments],
                                   cwd=root, capture_output=True, text=True, check=True)
        return json.loads(completed.stdout)
    source.write_text(json.dumps(snapshot))
    first = run("reconcile", "--snapshot", str(source))
    item = first["items"][0]
    classified = run("classify", "--item", item["item"], "--revision", item["revision"],
                     "--head", head, "--target-digest", item["target_digest"], "--judgment", "valid",
                     "--reason", "The declared error contract is violated by this exact return.",
                     "--evidence", "src/main.py:9@" + head, "--assessor", "offline-smoke")
    assert classified["items"][0]["decision"]["judgment"] == "valid"
    retained = json.loads(state.read_text())["items"]
    repeated = run("reconcile", "--snapshot", str(source))
    assert json.loads(state.read_text())["items"] == retained
    assert repeated["items"][0]["status"] == "classified"
    snapshot["review_comments"][0]["body"] = "Edited finding needs fresh evidence."
    source.write_text(json.dumps(snapshot))
    edited = run("reconcile", "--snapshot", str(source))
    assert edited["items"][0]["status"] == "unclassified"
    assert edited["items"][0]["decision"] is None
    assert edited["items"][0]["source"]["body_digest"] == "sha256:" + hashlib.sha256(
        snapshot["review_comments"][0]["body"].encode()).hexdigest()
    assert not edited["grants_authority"]
    old = json.loads(state.read_text())["items"]["review_comment:7"]["versions"][0]
    assert old["decisions"][0]["judgment"] == "valid"
_installed_refresh_case(root, root / ".agent-artifacts/pr-refresh-smoke/state.json", "exercise")
_installed_repair_restart_case(root)
print("generated advisory PR intake passed")
PY_PR_INTAKE
}


run_template_feedback_smoke() {
  out=$1
  input=template-feedback-smoke.json
  (cd "$out" && python3 .project-agent-workflow/scripts/template-feedback.py example) >"$out/$input"
  # The generated project owns its alias, so bind the reviewed record to it.
  python3 -c 'import json,sys; record=json.loads(open(sys.argv[1],encoding="utf-8").read()); record["project_alias"]=json.loads(open(sys.argv[2],encoding="utf-8").read())["project_alias"]; open(sys.argv[1],"w",encoding="utf-8").write(json.dumps(record,ensure_ascii=False,indent=2,sort_keys=True)+"\n")' \
    "$out/$input" "$out/docs/agent/template-feedback.json"

  # The generated default prepares a local draft and leaves the tracked tree alone.
  checked=$(cd "$out" && python3 .project-agent-workflow/scripts/template-feedback.py check --record "$input")
  printf '%s' "$checked" | grep -q '"decision": "record"'
  drafted=$(cd "$out" && python3 .project-agent-workflow/scripts/template-feedback.py draft --record "$input" \
    | python3 -c 'import json,sys; print(json.load(sys.stdin)["draft_path"])')
  test -f "$out/$drafted"
  git -C "$out" check-ignore "$drafted" >/dev/null
  test ! -e "$out/docs/template-feedback"

  digest=$(printf '%s' "$checked" | python3 -c 'import json,sys; print(json.load(sys.stdin)["checked_digest"])')
  written=$(cd "$out" && python3 .project-agent-workflow/scripts/template-feedback.py record --record "$input" --checked-digest "$digest" \
    | python3 -c 'import json,sys; print(json.load(sys.stdin)["record_path"])')
  test -f "$out/$written"
  if git -C "$out" check-ignore "$written" >/dev/null 2>&1; then
    echo "recorded improvement evidence must stay tracked: $written" >&2
    exit 1
  fi
  # A repeat of the same reviewed bytes is the same record, not a second one.
  (cd "$out" && python3 .project-agent-workflow/scripts/template-feedback.py record --record "$input" --checked-digest "$digest") \
    | grep -q '"outcome": "unchanged"'
  test "$(find "$out/docs/template-feedback" -name '*.json' | wc -l)" -eq 1

  rm -r "$out/docs/template-feedback" "$out/.agent-artifacts/template-feedback" "$out/$input"
}

run_template_requirements_smoke() {
  out=$1
  input=template-requirements-smoke.json
  candidate=template-requirements-candidate.json
  (cd "$out" && python3 .project-agent-workflow/scripts/template-feedback.py example) >"$out/$input"
  # The report arrives from a different project, so its alias stays its own.
  python3 -c 'import json,sys; record=json.loads(open(sys.argv[1],encoding="utf-8").read()); record["project_alias"]="upstream-reporter"; open(sys.argv[1],"w",encoding="utf-8").write(json.dumps(record,ensure_ascii=False,indent=2,sort_keys=True)+"\n")' \
    "$out/$input"

  checked=$(cd "$out" && python3 .project-agent-workflow/scripts/collect-template-feedback.py check --report "$input")
  printf '%s' "$checked" | grep -q '"outcome": "new"'
  digest=$(printf '%s' "$checked" | python3 -c 'import json,sys; print(json.load(sys.stdin)["checked_digest"])')
  stored=$(cd "$out" && python3 .project-agent-workflow/scripts/collect-template-feedback.py import --report "$input" --checked-digest "$digest" \
    | python3 -c 'import json,sys; print(json.load(sys.stdin)["written"][0])')
  test -f "$out/$stored"
  if git -C "$out" check-ignore "$stored" >/dev/null 2>&1; then
    echo "imported improvement reports must stay tracked: $stored" >&2
    exit 1
  fi

  # A candidate cites the exact held bytes, so provenance survives collection.
  (cd "$out" && python3 .project-agent-workflow/scripts/collect-template-feedback.py example) >"$out/$candidate"
  python3 -c 'import hashlib,json,sys; held=open(sys.argv[2],"rb").read(); value=json.loads(open(sys.argv[1],encoding="utf-8").read()); value["sources"]=[{"project_alias":"upstream-reporter","report_id":"plan-worktree-publish-confusion","digest":"sha256:"+hashlib.sha256(held).hexdigest()}]; open(sys.argv[1],"w",encoding="utf-8").write(json.dumps(value,ensure_ascii=False,indent=2,sort_keys=True)+"\n")' \
    "$out/$candidate" "$out/$stored"
  assessed=$(cd "$out" && python3 .project-agent-workflow/scripts/collect-template-feedback.py check-candidate --candidate "$candidate")
  printf '%s' "$assessed" | grep -q '"applicability_certainty": "unknown"'
  candidate_digest=$(printf '%s' "$assessed" | python3 -c 'import json,sys; print(json.load(sys.stdin)["checked_digest"])')
  recorded=$(cd "$out" && python3 .project-agent-workflow/scripts/collect-template-feedback.py record-candidate --candidate "$candidate" --checked-digest "$candidate_digest" \
    | python3 -c 'import json,sys; print(json.load(sys.stdin)["candidate_path"])')
  test -f "$out/$recorded"
  # Collection reports and questions; it admits no plan and decides nothing.
  (cd "$out" && python3 .project-agent-workflow/scripts/collect-template-feedback.py inspect) | grep -q 'not an owner decision'
  test ! -d "$out/docs/plan/active" || test -z "$(find "$out/docs/plan/active" -name '*.md' -newer "$out/$input")"

  rm -r "$out/docs/improvements" "$out/$input" "$out/$candidate"
}

run_development_direction_smoke() {
  out=$1
  report=development-direction-report.json
  candidate=development-direction-candidate.json
  decision=development-direction-decision.json
  (cd "$out" && python3 .project-agent-workflow/scripts/template-feedback.py example) >"$out/$report"
  python3 -c 'import json,sys; record=json.loads(open(sys.argv[1],encoding="utf-8").read()); record["project_alias"]="upstream-reporter"; open(sys.argv[1],"w",encoding="utf-8").write(json.dumps(record,ensure_ascii=False,indent=2,sort_keys=True)+"\n")' \
    "$out/$report"
  report_digest=$(cd "$out" && python3 .project-agent-workflow/scripts/collect-template-feedback.py check --report "$report" \
    | python3 -c 'import json,sys; print(json.load(sys.stdin)["checked_digest"])')
  stored=$(cd "$out" && python3 .project-agent-workflow/scripts/collect-template-feedback.py import --report "$report" --checked-digest "$report_digest" \
    | python3 -c 'import json,sys; print(json.load(sys.stdin)["written"][0])')

  (cd "$out" && python3 .project-agent-workflow/scripts/collect-template-feedback.py example) >"$out/$candidate"
  python3 -c 'import hashlib,json,sys; held=open(sys.argv[2],"rb").read(); value=json.loads(open(sys.argv[1],encoding="utf-8").read()); value["sources"]=[{"project_alias":"upstream-reporter","report_id":"plan-worktree-publish-confusion","digest":"sha256:"+hashlib.sha256(held).hexdigest()}]; open(sys.argv[1],"w",encoding="utf-8").write(json.dumps(value,ensure_ascii=False,indent=2,sort_keys=True)+"\n")' \
    "$out/$candidate" "$out/$stored"
  candidate_digest=$(cd "$out" && python3 .project-agent-workflow/scripts/collect-template-feedback.py check-candidate --candidate "$candidate" \
    | python3 -c 'import json,sys; print(json.load(sys.stdin)["checked_digest"])')
  held_candidate=$(cd "$out" && python3 .project-agent-workflow/scripts/collect-template-feedback.py record-candidate --candidate "$candidate" --checked-digest "$candidate_digest" \
    | python3 -c 'import json,sys; print(json.load(sys.stdin)["candidate_path"])')

  # An undecided candidate is a suggestion; it never reaches the adopted list.
  (cd "$out" && python3 .project-agent-workflow/scripts/development-direction.py render) >/dev/null
  grep -q 'no decision recorded' "$out/docs/development-direction.md"
  grep -q 'None adopted yet.' "$out/docs/development-direction.md"

  (cd "$out" && python3 .project-agent-workflow/scripts/development-direction.py example) >"$out/$decision"
  python3 -c 'import hashlib,json,sys; held=open(sys.argv[2],"rb").read(); value=json.loads(open(sys.argv[1],encoding="utf-8").read()); value["candidate_digest"]="sha256:"+hashlib.sha256(held).hexdigest(); open(sys.argv[1],"w",encoding="utf-8").write(json.dumps(value,ensure_ascii=False,indent=2,sort_keys=True)+"\n")' \
    "$out/$decision" "$out/$held_candidate"
  decision_digest=$(cd "$out" && python3 .project-agent-workflow/scripts/development-direction.py check-decision --decision "$decision" \
    | python3 -c 'import json,sys; print(json.load(sys.stdin)["checked_digest"])')
  written=$(cd "$out" && python3 .project-agent-workflow/scripts/development-direction.py record-decision --decision "$decision" --checked-digest "$decision_digest" \
    | python3 -c 'import json,sys; print(json.load(sys.stdin)["decision_path"])')
  test -f "$out/$written"
  if git -C "$out" check-ignore "$written" >/dev/null 2>&1; then
    echo "recorded owner decisions must stay tracked: $written" >&2
    exit 1
  fi

  # Manual prose outside the generated section survives a re-render.
  (cd "$out" && python3 .project-agent-workflow/scripts/development-direction.py render) >/dev/null
  printf 'A local note the generator must not touch.\n' >>"$out/docs/development-direction.md"
  (cd "$out" && python3 .project-agent-workflow/scripts/development-direction.py render) >/dev/null
  grep -q 'A local note the generator must not touch.' "$out/docs/development-direction.md"
  grep -q 'Adopted, in order' "$out/docs/development-direction.md"

  # Adoption is not admission: no numbered plan appears.
  (cd "$out" && python3 .project-agent-workflow/scripts/development-direction.py plan-input) | grep -q 'not an admitted plan'
  test -z "$(find "$out/docs/plan/active" -name '[0-9]*.md')"

  rm -r "$out/docs/improvements" "$out/docs/development-direction.md" \
    "$out/$report" "$out/$candidate" "$out/$decision"
}

run_shared_human_report_smoke() {
  out=$1
  shared="$out-shared"
  clone="$out-shared-clone"
  config=.project-agent-workflow/human-report.json
  input=shared-human-report.json
  source_path=docs/plan/README.md
  rm -rf "$shared" "$clone"
  cp -a "$out" "$shared"
  grep -q '"shared_mode": "explicit_publish"' "$shared/$config"
  python3 - "$shared/$input" "$source_path" <<'SHARED_INPUT_PY'
from pathlib import Path
import json
import sys

report = {
    "version": 1,
    "title": "Shared <team> decision",
    "language": "en",
    "audience": "developer",
    "purpose": "decision",
    "summary": "Compare three shared publication options.",
    "facts": [
        {
            "label": "Plan policy",
            "value": "The generated plan README is present.",
            "certainty": "confirmed",
            "source": sys.argv[2],
        }
    ],
    "decisions": [
        {
            "question": "Which option should the team select?",
            "options": [
                {"label": label, "summary": label, "advantages": [], "disadvantages": []}
                for label in ("A", "B", "C")
            ],
            "recommendation": "A",
            "reason": "Shared publication smoke.",
        }
    ],
    "relations": [],
    "risks": [],
    "next_actions": [],
    "presentation": {
        "explicit_html": False,
        "needs_cross_comparison": True,
        "needs_filtering": False,
    },
    "content_safety": {
        "reviewed": True,
        "contains_raw_logs": False,
        "contains_unredacted_sensitive_data": False,
    },
    "sources": [sys.argv[2]],
}
Path(sys.argv[1]).write_text(json.dumps(report), encoding="utf-8")
SHARED_INPUT_PY
  sed -i 's/"shared_mode": "explicit_publish"/"shared_mode": "disabled"/' "$shared/$config"
  if (cd "$shared" && python3 .project-agent-workflow/scripts/human-report.py publish "$input" --report-id team-decision >/dev/null 2>&1); then
    echo "shared human report published while the shared mode was disabled" >&2
    exit 1
  fi
  test ! -e "$shared/docs/human-report"
  sed -i 's/"shared_mode": "disabled"/"shared_mode": "explicit_publish"/' "$shared/$config"

  published=$(cd "$shared" && python3 .project-agent-workflow/scripts/human-report.py publish "$input" --report-id team-decision 2>/dev/null)
  test "$published" = "docs/human-report/team-decision/report.json
docs/human-report/team-decision/index.html"
  for path in docs/human-report/team-decision/report.json docs/human-report/team-decision/index.html; do
    test -f "$shared/$path"
    if git -C "$shared" check-ignore "$path" >/dev/null 2>&1; then
      echo "shared human report is Git ignored: $path" >&2
      exit 1
    fi
  done
  html="$shared/docs/human-report/team-decision/index.html"
  grep -q '&lt;team&gt;' "$html"
  grep -q 'team-decision' "$html"
  grep -q "$source_path" "$html"
  if grep -q '<script' "$html"; then
    echo "shared human report HTML carries a script element" >&2
    exit 1
  fi
  published_hash=$(python3 - "$shared/docs/human-report/team-decision/report.json" <<'SHARED_PROVENANCE_PY'
from pathlib import Path
import json
import sys

document = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
if document["schema_version"] != 1 or document["generator_version"] != 1:
    raise SystemExit("shared human report provenance schema changed")
for key in ("report_id", "generated_at", "source_commit"):
    if not document[key]:
        raise SystemExit(f"shared human report provenance is missing {key}")
print(document["sources"][0]["sha256"])
SHARED_PROVENANCE_PY
)
  grep -q "$published_hash" "$html"
  (cd "$shared" && python3 .project-agent-workflow/scripts/human-report.py verify-shared >/dev/null)
  if (cd "$shared" && python3 .project-agent-workflow/scripts/human-report.py publish "$input" --report-id team-decision >/dev/null 2>&1); then
    echo "shared human report was replaced without an explicit supersede" >&2
    exit 1
  fi

  rm "$shared/$input"
  git -C "$shared" add -A
  git -C "$shared" -c user.email=smoke@example.invalid -c user.name=smoke commit -qm "Publish the shared human report"
  git clone -q "$shared" "$clone"
  for path in docs/human-report/team-decision/report.json docs/human-report/team-decision/index.html; do
    test -f "$clone/$path"
    cmp -s "$shared/$path" "$clone/$path"
  done
  (cd "$clone" && python3 .project-agent-workflow/scripts/human-report.py verify-shared >/dev/null)

  printf '\nStale detection line.\n' >>"$clone/$source_path"
  if (cd "$clone" && python3 .project-agent-workflow/scripts/human-report.py verify-shared >/dev/null 2>&1); then
    echo "shared human report freshness validator accepted a changed source" >&2
    exit 1
  fi
  (cd "$clone" && python3 .project-agent-workflow/scripts/human-report.py verify-shared 2>&1 >/dev/null | grep -q 'changed')
  rm -rf "$shared" "$clone"
}

run_external_policy_smoke() {
  out=$1
  policy="$out/.agent-artifacts/external-services-configured.yaml"
  broad_policy="$out/.agent-artifacts/external-services-task-scoped.yaml"
  unsupported_policy="$out/.agent-artifacts/external-services-unsupported.yaml"
  ordinary_confirmation_policy="$out/.agent-artifacts/external-services-ordinary-confirmation.yaml"
  ordinary_denied_policy="$out/.agent-artifacts/external-services-ordinary-denied.yaml"
  mkdir -p "$out/.agent-artifacts"
  cat >"$policy" <<'EOF_EXTERNAL_POLICY'
version: 1
external_services:
  example:
    state: configured_write_capable
    connection: "local-example"
    authentication: environment
    credential_reference: "EXAMPLE_TOKEN"
    allowed_reads:
      - issue.read
    allowed_writes:
      - issue.update
    write_authorization_rule: "explicit-user-request"
    dry_run_or_local_validation: "preview"
    unavailable_fallback: "Keep the change local."
EOF_EXTERNAL_POLICY
  (cd "$out" && python3 .project-agent-workflow/scripts/check-external-service-policy.py --policy "$policy" check)
  (cd "$out" && python3 .project-agent-workflow/scripts/check-external-service-policy.py --policy "$policy" authorize example read issue.read)
  (cd "$out" && python3 .project-agent-workflow/scripts/check-external-service-policy.py --policy "$policy" authorize example write issue.update --authorization-rule explicit-user-request)
  if (cd "$out" && python3 .project-agent-workflow/scripts/check-external-service-policy.py --policy "$policy" authorize example write issue.update --authorization-rule stale-rule >/dev/null 2>&1); then
    echo "external-service validator accepted a mismatched write authorization rule" >&2
    exit 1
  fi
  sed -i 's|authentication: environment|authentication: platform|; s|credential_reference: "EXAMPLE_TOKEN"|credential_reference: "secret:example"|' "$policy"
  (cd "$out" && python3 .project-agent-workflow/scripts/check-external-service-policy.py --policy "$policy" check)
  sed -i 's|credential_reference: "secret:example"|credential_reference: "ghp_abcdefghijklmnopqrstuvwxyz1234567890"|' "$policy"
  if (cd "$out" && python3 .project-agent-workflow/scripts/check-external-service-policy.py --policy "$policy" check >/dev/null 2>&1); then
    echo "external-service validator accepted credential material as a platform identifier" >&2
    exit 1
  fi
  cat >"$broad_policy" <<'EOF_BROAD_EXTERNAL_POLICY'
version: 2
access_profile: task_scoped_default_allow
provider_requirement: runtime_configured
task_scope_rule: current_user_request
confirmation_required_effects:
  - remote_delete
  - public_communication
  - financial_commitment
  - production_change
  - access_control_change
denied_effects:
  - credential_material_transfer
  - secret_persistence
  - write_credentials_to_untrusted_code
unclassified_write_effect: require_confirmation
unavailable_fallback: "Keep work local."
external_services:
  example:
    unavailable_fallback: "Keep the example local."
EOF_BROAD_EXTERNAL_POLICY
  broad_check="python3 .project-agent-workflow/scripts/check-external-service-policy.py --policy $broad_policy"
  (cd "$out" && $broad_check check)
  (cd "$out" && $broad_check authorize example read issue.read --provider-configured --task-authorized --target issue-123 --effect ordinary)
  (cd "$out" && $broad_check authorize example write issue.update --provider-configured --task-authorized --target issue-123 --effect ordinary)
  if (cd "$out" && $broad_check authorize example write issue.delete --provider-configured --task-authorized --target issue-123 --effect remote_delete >/dev/null 2>&1); then
    echo "version 2 validator accepted deletion without exact confirmation" >&2
    exit 1
  fi
  (cd "$out" && $broad_check authorize example write issue.delete --provider-configured --task-authorized --target issue-123 --effect remote_delete --confirmed-target issue-123 --confirmed-effect remote_delete)
  if (cd "$out" && $broad_check authorize example write issue.delete --provider-configured --task-authorized --target issue-123 --effect remote_delete --confirmed-target issue-456 --confirmed-effect remote_delete >/dev/null 2>&1); then
    echo "version 2 validator accepted mismatched confirmation" >&2
    exit 1
  fi
  if (cd "$out" && $broad_check authorize example write secret.send --provider-configured --task-authorized --target provider --effect credential_material_transfer --confirmed-target provider --confirmed-effect credential_material_transfer >/dev/null 2>&1); then
    echo "version 2 validator accepted a denied credential effect" >&2
    exit 1
  fi
  if (cd "$out" && $broad_check authorize example read secret.query --provider-configured --task-authorized --target provider --effect credential_material_transfer >/dev/null 2>&1); then
    echo "version 2 validator accepted credential transfer during a read" >&2
    exit 1
  fi
  if (cd "$out" && $broad_check authorize example read secret.query --provider-configured --task-authorized --target provider --effect ordinary --effect credential_material_transfer >/dev/null 2>&1); then
    echo "version 2 validator let ordinary override credential transfer during a read" >&2
    exit 1
  fi
  if (cd "$out" && $broad_check authorize example write custom.write --provider-configured --task-authorized --target object-1 --effect custom_effect >/dev/null 2>&1); then
    echo "version 2 validator accepted an unclassified write without confirmation" >&2
    exit 1
  fi
  (cd "$out" && $broad_check authorize example write custom.write --provider-configured --task-authorized --target object-1 --effect custom_effect --confirmed-target object-1 --confirmed-effect custom_effect)
  if (cd "$out" && $broad_check authorize example read issue.read --task-authorized --target issue-123 --effect ordinary >/dev/null 2>&1); then
    echo "version 2 validator accepted a read without a configured provider" >&2
    exit 1
  fi
  if (cd "$out" && $broad_check authorize example read issue.read --provider-configured --task-authorized >/dev/null 2>&1); then
    echo "version 2 validator accepted a read without exact target and effect facts" >&2
    exit 1
  fi
  cp "$broad_policy" "$ordinary_confirmation_policy"
  sed -i '/^confirmation_required_effects:$/a\  - ordinary' "$ordinary_confirmation_policy"
  if (cd "$out" && python3 .project-agent-workflow/scripts/check-external-service-policy.py --policy "$ordinary_confirmation_policy" check >/dev/null 2>&1); then
    echo "version 2 validator accepted ordinary as a confirmation-required effect" >&2
    exit 1
  fi
  cp "$broad_policy" "$ordinary_denied_policy"
  sed -i '/^denied_effects:$/a\  - ordinary' "$ordinary_denied_policy"
  if (cd "$out" && python3 .project-agent-workflow/scripts/check-external-service-policy.py --policy "$ordinary_denied_policy" check >/dev/null 2>&1); then
    echo "version 2 validator accepted ordinary as a denied effect" >&2
    exit 1
  fi
  cp "$broad_policy" "$unsupported_policy"
  sed -i 's/^version: 2$/version: 3/' "$unsupported_policy"
  if (cd "$out" && python3 .project-agent-workflow/scripts/check-external-service-policy.py --policy "$unsupported_policy" check >/dev/null 2>&1); then
    echo "external-service validator accepted an unsupported policy version" >&2
    exit 1
  fi
}

for fixture in "$root"/tests/fixtures/*.answers.yml; do
  name=$(basename "$fixture" .answers.yml)
  out="$tmp/$name"
  render_fixture "$fixture" "$out"
  assert_generated_inventory "$out" "$fixture"
  assert_harness_profile "$out"
  assert_managed_orchestration_reports "$out"
  assert_generated_whitespace_range "$out"
  run_root_python "$root/tests/assert-generated-semantics.py" "$out"
  run_root_python "$root/scripts/check-yaml.py" "$out" >/dev/null
  REQUIRE_ACTIONLINT=${REQUIRE_ACTIONLINT:-0} "$root/scripts/lint-github-actions.sh" "$out"
  (cd "$out" && python3 .project-agent-workflow/scripts/check-external-service-policy.py check)
  git -C "$out" init -b main >/dev/null
  assert_generated_hook_surfaces "$out"
  git -C "$out" diff --check
  git -C "$out" check-ignore .agent-logs/sample/manifest.json >/dev/null
  git -C "$out" check-ignore .agent-artifacts/sample/output.txt >/dev/null
  (cd "$out" && python3 .project-agent-workflow/scripts/lint-plan-docs.py)
  (cd "$out" && python3 .project-agent-workflow/scripts/format-plan-docs.py --check)
  (cd "$out" && python3 .project-agent-workflow/scripts/structure-map.py --check >/dev/null)
done

tab=$(printf '\t')
while IFS="$tab" read -r case_name primary_language human_report_mode human_report_shared_mode codex_hooks_mode skillspector_mode external_access_profile mcp_policy_mode linear_sync_mode graph_memory_mode ci_autofix_mode; do
  [ "$case_name" != "case" ] || continue
  [ -n "$case_name" ] || continue
  fixture="$tmp/$case_name.answers.yml"
  out="$tmp/pairwise-$case_name"
  {
    printf 'project_name: %s\n' "$case_name"
    printf 'project_slug: %s\n' "$case_name"
    printf 'project_purpose: Exercise Copier pairwise generation.\n'
    printf 'primary_language: %s\n' "$primary_language"
    printf 'human_report_mode: %s\n' "$human_report_mode"
    printf 'human_report_shared_mode: %s\n' "$human_report_shared_mode"
    printf 'codex_hooks_mode: %s\n' "$codex_hooks_mode"
    printf 'skillspector_mode: %s\n' "$skillspector_mode"
    printf 'external_access_profile: %s\n' "$external_access_profile"
    printf 'mcp_policy_mode: %s\n' "$mcp_policy_mode"
    printf 'linear_sync_mode: %s\n' "$linear_sync_mode"
    printf 'graph_memory_mode: %s\n' "$graph_memory_mode"
    printf 'ci_autofix_mode: %s\n' "$ci_autofix_mode"
  } >"$fixture"
  render_fixture "$fixture" "$out"
  assert_generated_inventory "$out" "$fixture"
  assert_harness_profile "$out"
  assert_managed_orchestration_reports "$out"
  assert_generated_hook_surfaces "$out"
  run_root_python "$root/tests/assert-generated-semantics.py" "$out"
  run_root_python "$root/scripts/check-yaml.py" "$out" >/dev/null
  REQUIRE_ACTIONLINT=${REQUIRE_ACTIONLINT:-0} "$root/scripts/lint-github-actions.sh" "$out"
done <"$root/tests/fixtures/copier-pairwise.tsv"

run_harness_profile_preservation
if [ -n "$explicit_source_head" ]; then
  test "$(git -C "$root" rev-parse HEAD)" = "$explicit_source_head"
  test "$(git -C "$root" status --porcelain=v1 --untracked-files=all)" = "$explicit_source_status"
  test "$(git -C "$root" for-each-ref --format='%(refname) %(objectname)')" = "$explicit_source_refs"
fi

default_out="$tmp/defaults"
render_defaults "$default_out"
assert_harness_profile "$default_out"
assert_managed_orchestration_reports "$default_out"
assert_generated_hook_surfaces "$default_out"
run_root_python "$root/tests/assert-generated-semantics.py" "$default_out"
run_root_python "$root/scripts/check-yaml.py" "$default_out" >/dev/null
(cd "$default_out" && python3 .project-agent-workflow/scripts/check-external-service-policy.py check)
run_root_python "$root/tests/fixtures/orchestration/parent-authority-cli.py" \
  "$default_out/.project-agent-workflow/scripts/parent-authority.py"
run_root_python - "$default_out/.copier-answers.yml" <<'PY'
from pathlib import Path
import sys
import yaml

answers = yaml.safe_load(Path(sys.argv[1]).read_text(encoding="utf-8"))
expected = {
    "primary_language": "mixed",
    "human_report_mode": "agent_select_local",
    "human_report_shared_mode": "disabled",
    "codex_hooks_mode": "install_templates",
    "skillspector_mode": "disabled",
    "external_access_profile": "restricted",
    "mcp_policy_mode": "disabled",
    "linear_sync_mode": "disabled",
    "graph_memory_mode": "disabled",
    "ci_autofix_mode": "disabled",
}
actual = {key: answers.get(key) for key in expected}
if actual != expected:
    raise SystemExit(f"default Copier answers changed: expected={expected}, actual={actual}")
PY

assert_rejected_input() {
  label=$1
  question=$2
  value=$3
  set -- copy -f --trust --data-file "$root/tests/fixtures/docs.answers.yml" --data "$question=$value"
  if [ -n "$source_ref" ]; then
    set -- "$@" --vcs-ref "$source_ref"
  fi
  set -- "$@" "$render_source" "$tmp/invalid-$label"
  if run_copier "$@" >/dev/null 2>&1; then
    echo "copier accepted invalid input: $label" >&2
    exit 1
  fi
}

assert_rejected_input invalid-slug project_slug 'invalid slug'
assert_rejected_input empty-name project_name ''
assert_rejected_input whitespace-name project_name '   '
assert_rejected_input empty-purpose project_purpose ''
multiline_name='First line
Second line'
assert_rejected_input multiline-name project_name "$multiline_name"
multiline_purpose='First line
Second line'
assert_rejected_input multiline-purpose project_purpose "$multiline_purpose"

run_context_producer_failure_smoke
run_referent_producer_failure_smoke
run_plan_lifecycle_smoke "$tmp/typescript"
run_validation_witness_map_smoke "$tmp/typescript"
run_plan_archive_compatibility_smoke "$tmp/typescript"
run_pre_v1_plan_compatibility_smoke "$tmp/typescript"
run_plan_fail_closed_smoke "$tmp/typescript"
run_referent_contract_smoke "$tmp/typescript"
run_human_report_smoke "$tmp/typescript"
run_template_feedback_smoke "$tmp/typescript"
run_template_requirements_smoke "$tmp/typescript"
run_development_direction_smoke "$tmp/typescript"
run_shared_human_report_smoke "$tmp/typescript"
run_external_policy_smoke "$tmp/typescript"
run_pr_review_intake_smoke "$tmp/typescript"

bad_design=$(cd "$tmp/typescript" && create_admitted_plan backlog bad-human-design --summary "Bad human design." --summary-ja "設計承認の不整合を確認する。")
sed -i 's/^human_design_required: .*/human_design_required: yes/' "$tmp/typescript/$bad_design"
if (cd "$tmp/typescript" && python3 .project-agent-workflow/scripts/lint-plan-docs.py >/dev/null 2>&1); then
  echo "lint-plan-docs accepted human design outside Class C" >&2
  exit 1
fi
sed -i 's/^review_class: .*/review_class: C/' "$tmp/typescript/$bad_design"
if (cd "$tmp/typescript" && python3 .project-agent-workflow/scripts/lint-plan-docs.py >/dev/null 2>&1); then
  echo "lint-plan-docs accepted Class C with human_approval_status: not_required" >&2
  exit 1
fi
rm "$tmp/typescript/$bad_design"

class_c=$(cd "$tmp/typescript" && create_admitted_plan backlog class-c-approval --summary "Class C approval." --summary-ja "承認待ち計画を確認する。")
sed -i 's/^review_class: .*/review_class: C/; s/^human_design_required: .*/human_design_required: yes/; s/^human_approval_status: .*/human_approval_status: pending/' "$tmp/typescript/$class_c"
(cd "$tmp/typescript" && python3 .project-agent-workflow/scripts/lint-plan-docs.py)
if (cd "$tmp/typescript" && .project-agent-workflow/scripts/promote-plan.sh "$class_c" >/dev/null 2>&1); then
  echo "promote-plan accepted an unapproved class C plan" >&2
  exit 1
fi
sed -i 's/^human_approval_status: .*/human_approval_status: approved/' "$tmp/typescript/$class_c"
class_c_active=$(cd "$tmp/typescript" && .project-agent-workflow/scripts/promote-plan.sh "$class_c")
grep -q '^status: in_progress$' "$tmp/typescript/$class_c_active"
sed -i 's/^- \[ \] TBD$/- [x] TBD/' "$tmp/typescript/$class_c_active"
printf 'class C lifecycle validation passed\n' >>"$tmp/typescript/$class_c_active"
(cd "$tmp/typescript" && .project-agent-workflow/scripts/complete-plan.sh "$class_c_active" >/dev/null)
(cd "$tmp/typescript" && .project-agent-workflow/scripts/finalize-active-plan.sh "$class_c_active" >/dev/null)

route_union=$(cd "$tmp/typescript" && create_admitted_plan active route-union --summary "Route union." --summary-ja "複数ルートを確認する。")
sed -i '/^review_class:/i\  - security' "$tmp/typescript/$route_union"
if (cd "$tmp/typescript" && python3 .project-agent-workflow/scripts/lint-plan-docs.py >/dev/null 2>&1); then
  echo "lint-plan-docs accepted a route union with missing required specs" >&2
  exit 1
fi
sed -i '/^validation:/i\  - .project-agent-workflow/docs/agent/SPEC_SECURITY.md' "$tmp/typescript/$route_union"
(cd "$tmp/typescript" && python3 .project-agent-workflow/scripts/lint-plan-docs.py)
sed -i '/^context_files:/{n;s/  - none/  - TBD/;}' "$tmp/typescript/$route_union"
if (cd "$tmp/typescript" && python3 .project-agent-workflow/scripts/lint-plan-docs.py >/dev/null 2>&1); then
  echo "lint-plan-docs accepted overlapping write_scope and context_files" >&2
  exit 1
fi
sed -i '/^context_files:/{n;s/  - TBD/  - none/;}' "$tmp/typescript/$route_union"
route_base=$(basename "$route_union")
route_id=${route_base%%-*}
(cd "$tmp/typescript" && python3 .project-agent-workflow/scripts/lint-plan-docs.py --remove-active "$route_id")
rm "$tmp/typescript/$route_union"

good_plan=$(cd "$tmp/typescript" && create_admitted_plan active final-decisions --summary "Final decision plan." --summary-ja "最終決定を記録する。" )
(cd "$tmp/typescript" && python3 .project-agent-workflow/scripts/lint-plan-docs.py)
sed -i 's/^- \[ \] TBD$/- [x] TBD/' "$tmp/typescript/$good_plan"
printf 'smoke validation passed\n' >>"$tmp/typescript/$good_plan"
(cd "$tmp/typescript" && .project-agent-workflow/scripts/complete-plan.sh "$good_plan" >/dev/null)
(cd "$tmp/typescript" && .project-agent-workflow/scripts/finalize-active-plan.sh "$good_plan" >/dev/null)

bad_plan=$(cd "$tmp/typescript" && create_admitted_plan active recommendation-matrix --summary "Recommendation matrix." --summary-ja "推奨案を比較する。" )
cat >>"$tmp/typescript/$bad_plan" <<'EOF_BAD_PLAN'
## Decision Audit

1. Storage location
   Compare possible storage locations.

   A: Store the full audit in the active plan.
   B: Store the full audit in a separate artifact.

   推奨: B
   理由: Active plans should keep only final decisions.
EOF_BAD_PLAN
if (cd "$tmp/typescript" && python3 .project-agent-workflow/scripts/lint-plan-docs.py >/dev/null 2>&1); then
  echo "lint-plan-docs.py accepted an active-plan recommendation matrix" >&2
  exit 1
fi
bad_base=$(basename "$bad_plan")
bad_id=${bad_base%%-*}
(cd "$tmp/typescript" && python3 .project-agent-workflow/scripts/lint-plan-docs.py --remove-active "$bad_id")
rm "$tmp/typescript/$bad_plan"
(cd "$tmp/typescript" && python3 .project-agent-workflow/scripts/lint-plan-docs.py)

test -f "$tmp/typescript/.codex/agents/repo_explorer.toml"
test -f "$tmp/typescript/.codex/agents/evidence_synthesizer.toml"
test -f "$tmp/typescript/.codex/agents/fast_scoped_worker.toml"
test -f "$tmp/typescript/.codex/agents/sequential_plan_worker.toml"
test -f "$tmp/typescript/.project-agent-workflow/scripts/run-sandboxed-plan-worker.py"
test -f "$tmp/typescript/.project-agent-workflow/scripts/manage-plan-worktrees.py"
test -f "$root/tests/fixtures/orchestration/worker-contract-evidence.json"
grep -q '"suite": "worker-execution-contract-integration"' "$root/tests/fixtures/orchestration/worker-contract-evidence.json"
test -f "$root/tests/fixtures/orchestration/worker-completion-receipt-scenarios.json"
grep -q '"suite": "worker-completion-receipt"' "$root/tests/fixtures/orchestration/worker-completion-receipt-scenarios.json"
test -f "$root/tests/fixtures/orchestration/worker-completion-receipt-holdout.json"
test -f "$root/tests/fixtures/orchestration/worker-completion-receipt-holdout-v2.json"
test -f "$root/tests/fixtures/orchestration/worker-completion-receipt-evidence.json"
test -x "$root/scripts/run-sandboxed-plan-worker.py"
test -x "$root/template/.project-agent-workflow/scripts/run-sandboxed-plan-worker.py"
test -x "$tmp/typescript/.project-agent-workflow/scripts/run-sandboxed-plan-worker.py"
test -x "$root/scripts/manage-plan-worktrees.py"
test -x "$root/template/.project-agent-workflow/scripts/manage-plan-worktrees.py"
test -x "$tmp/typescript/.project-agent-workflow/scripts/manage-plan-worktrees.py"
python3 "$tmp/typescript/.project-agent-workflow/scripts/manage-plan-worktrees.py" --help >/dev/null
grep -q 'manage-plan-worktrees.py create' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md"
grep -q 'remove worktrees or branches' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md"
grep -q '^model = "gpt-5.6-sol"$' "$tmp/typescript/.codex/agents/change_reviewer.toml"
grep -q '^model_reasoning_effort = "high"$' "$tmp/typescript/.codex/agents/change_reviewer.toml"
grep -q '^model = "gpt-5.6-luna"$' "$tmp/typescript/.codex/agents/docs_researcher.toml"
grep -q '^model_reasoning_effort = "medium"$' "$tmp/typescript/.codex/agents/docs_researcher.toml"
grep -q '^model = "gpt-5.6-luna"$' "$tmp/typescript/.codex/agents/evidence_synthesizer.toml"
grep -q '^model_reasoning_effort = "xhigh"$' "$tmp/typescript/.codex/agents/evidence_synthesizer.toml"
grep -q '^sandbox_mode = "read-only"$' "$tmp/typescript/.codex/agents/evidence_synthesizer.toml"
grep -q 'Do not edit files, execute external writes' "$tmp/typescript/.codex/agents/evidence_synthesizer.toml"
grep -q '^model = "gpt-5.6-luna"$' "$tmp/typescript/.codex/agents/repo_explorer.toml"
grep -q '^model_reasoning_effort = "low"$' "$tmp/typescript/.codex/agents/repo_explorer.toml"
grep -q '^model = "gpt-5.6-terra"$' "$tmp/typescript/.codex/agents/scoped_worker.toml"
grep -q '^model_reasoning_effort = "medium"$' "$tmp/typescript/.codex/agents/scoped_worker.toml"
grep -q '^model = "gpt-5.6-terra"$' "$tmp/typescript/.codex/agents/fast_scoped_worker.toml"
grep -q '^model_reasoning_effort = "medium"$' "$tmp/typescript/.codex/agents/fast_scoped_worker.toml"
grep -q 'Require an explicit write scope and predetermined validation' "$tmp/typescript/.codex/agents/fast_scoped_worker.toml"
grep -q 'Do not commit, tag, push, release' "$tmp/typescript/.codex/agents/fast_scoped_worker.toml"
grep -q '^model = "gpt-5.6-terra"$' "$tmp/typescript/.codex/agents/sequential_plan_worker.toml"
grep -q '^model_reasoning_effort = "medium"$' "$tmp/typescript/.codex/agents/sequential_plan_worker.toml"
grep -q '^sandbox_mode = "read-only"$' "$tmp/typescript/.codex/agents/sequential_plan_worker.toml"
grep -q 'Do not process the next active plan' "$tmp/typescript/.codex/agents/sequential_plan_worker.toml"
grep -q 'Do not spawn descendant agents' "$tmp/typescript/.codex/agents/sequential_plan_worker.toml"
grep -q "Do not edit the assigned plan's status" "$tmp/typescript/.codex/agents/sequential_plan_worker.toml"
grep -q 'Do not commit changes' "$tmp/typescript/.codex/agents/sequential_plan_worker.toml"
grep -q '.project-agent-workflow/scripts/run-sandboxed-plan-worker.py run <plan>' "$tmp/typescript/.codex/agents/sequential_plan_worker.toml"
python3 "$tmp/typescript/.project-agent-workflow/scripts/run-sandboxed-plan-worker.py" --help >/dev/null
grep -q '^DEFAULT_CODEX_MODEL = "gpt-5.6-terra"$' "$tmp/typescript/.project-agent-workflow/scripts/run-sandboxed-plan-worker.py"
if grep -qi 'spark' "$tmp/typescript/.project-agent-workflow/scripts/run-sandboxed-plan-worker.py" \
  "$tmp/typescript/.codex/agents/fast_scoped_worker.toml" "$tmp/typescript/.codex/agents/sequential_plan_worker.toml"; then
  echo "generated writable routing or helper profile still selects the retired gpt-5.3-codex-spark" >&2
  exit 1
fi
grep -q 'def select_plan_writable_profile' "$tmp/typescript/.project-agent-workflow/scripts/run-sandboxed-plan-worker.py"
grep -q 'def open_availability_state' "$tmp/typescript/.project-agent-workflow/scripts/run-sandboxed-plan-worker.py"
grep -q -- '--availability-state' "$tmp/typescript/.project-agent-workflow/scripts/run-sandboxed-plan-worker.py"
grep -q 'skipped_known_unavailable_starts' "$tmp/typescript/.project-agent-workflow/scripts/run-sandboxed-plan-worker.py"
grep -q 'def correct_worker' "$tmp/typescript/.project-agent-workflow/scripts/run-sandboxed-plan-worker.py"
grep -q 'correction_lineage' "$tmp/typescript/.project-agent-workflow/scripts/run-sandboxed-plan-worker.py"
grep -q 'def validate_candidate' "$tmp/typescript/.project-agent-workflow/scripts/run-sandboxed-plan-worker.py"
grep -q 'def open_lifecycle_state' "$tmp/typescript/.project-agent-workflow/scripts/run-sandboxed-plan-worker.py"
grep -q -- '--lifecycle-state' "$tmp/typescript/.project-agent-workflow/scripts/run-sandboxed-plan-worker.py"
grep -q 'VALIDATION_AUTHORITY_SCOPE' "$tmp/typescript/.project-agent-workflow/scripts/run-sandboxed-plan-worker.py"
grep -q 'network_enabled=False' "$tmp/typescript/.project-agent-workflow/scripts/run-sandboxed-plan-worker.py"
grep -q 'WORKER_CONTRACT_SCHEMA_VERSION' "$tmp/typescript/.project-agent-workflow/scripts/run-sandboxed-plan-worker.py"
grep -q 'def derive_worker_contract' "$tmp/typescript/.project-agent-workflow/scripts/run-sandboxed-plan-worker.py"
grep -q 'def verify_worker_contract' "$tmp/typescript/.project-agent-workflow/scripts/run-sandboxed-plan-worker.py"
grep -q 'WORKER_COMPLETION_RECEIPT_SCHEMA_VERSION' "$tmp/typescript/.project-agent-workflow/scripts/run-sandboxed-plan-worker.py"
grep -q 'def validate_worker_completion_receipt' "$tmp/typescript/.project-agent-workflow/scripts/run-sandboxed-plan-worker.py"
grep -q 'def write_attempt_completion_receipt' "$tmp/typescript/.project-agent-workflow/scripts/run-sandboxed-plan-worker.py"
grep -q 'def write_attempt_process_result' "$tmp/typescript/.project-agent-workflow/scripts/run-sandboxed-plan-worker.py"
grep -q 'def derive_repository_identity' "$tmp/typescript/.project-agent-workflow/scripts/run-sandboxed-plan-worker.py"
grep -q 'worker_attempt_label' "$tmp/typescript/.project-agent-workflow/scripts/run-sandboxed-plan-worker.py"
grep -q 'NEW_FILE_ROOT' "$tmp/typescript/.project-agent-workflow/scripts/run-sandboxed-plan-worker.py"
grep -q 'implementation_risk' "$tmp/typescript/.project-agent-workflow/scripts/planlib.py"
grep -q 'implementation_ambiguity' "$tmp/typescript/.project-agent-workflow/scripts/planlib.py"
grep -q 'focused_validation' "$tmp/typescript/.project-agent-workflow/scripts/planlib.py"
grep -q 'validation_authority_scope' "$tmp/typescript/.project-agent-workflow/scripts/planlib.py"
grep -q 'DEFAULT_FALLBACK_CODEX_MODEL = "gpt-5.6-luna"' "$tmp/typescript/.project-agent-workflow/scripts/run-sandboxed-plan-worker.py"
grep -q 'DEFAULT_FALLBACK_CODEX_REASONING = "max"' "$tmp/typescript/.project-agent-workflow/scripts/run-sandboxed-plan-worker.py"
grep -q -- '--fallback-codex-model' "$tmp/typescript/.project-agent-workflow/scripts/run-sandboxed-plan-worker.py"
grep -q -- '--no-model-fallback' "$tmp/typescript/.project-agent-workflow/scripts/run-sandboxed-plan-worker.py"
test -f "$tmp/typescript/.codex/hooks/pre_tool_hardening_gate.py"
test -f "$tmp/typescript/.codex/hooks/agent_log_event.py"
test -f "$tmp/typescript/.codex/hooks/semantic_guard_advisory.py"
test -f "$tmp/typescript/.codex/hooks/stop_review_gate.py"
test -f "$tmp/typescript/.project-agent-workflow/hooks/pre_tool_hardening_gate.py"
test -f "$tmp/typescript/.project-agent-workflow/hooks/agent_log_event.py"
test -f "$tmp/typescript/.project-agent-workflow/hooks/semantic_guard_advisory.py"
test -f "$tmp/typescript/.project-agent-workflow/hooks/stop_review_gate.py"
test -f "$tmp/typescript/.codex/hooks.json"
test -f "$tmp/python/.codex/agents/repo_explorer.toml"
test -f "$tmp/python/.codex/hooks/pre_tool_hardening_gate.py"
test ! -f "$tmp/python/.codex/hooks.json"
test -f "$tmp/docs/.codex/agents/repo_explorer.toml"
test ! -f "$tmp/docs/.codex/hooks.json"
grep -q 'agent_log_event.py' "$tmp/typescript/.codex/hooks.json"
grep -q 'pre_tool_hardening_gate.py' "$tmp/typescript/.codex/hooks.json"
grep -q 'semantic_guard_advisory.py' "$tmp/typescript/.codex/hooks.json"
grep -q 'stop_review_gate.py' "$tmp/typescript/.codex/hooks.json"
grep -q '.project-agent-workflow/hooks/stop_review_gate.py' "$tmp/typescript/.codex/hooks.json"
grep -q '.project-agent-workflow/AGENTS.md' "$tmp/typescript/AGENTS.md"
test -f "$tmp/typescript/.project-agent-workflow/ownership.yaml"
test -f "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_GIT_RETIREMENT.md"
test -x "$tmp/typescript/.project-agent-workflow/scripts/retire-merged-worktrees.py"
test -f "$tmp/typescript/docs/agent/git-retirement.yaml"
grep -q '^enabled: false$' "$tmp/typescript/docs/agent/git-retirement.yaml"
grep -q '^merge_target_refs: \[\]$' "$tmp/typescript/docs/agent/git-retirement.yaml"
grep -q '^protected_local_branch_refs: \[\]$' "$tmp/typescript/docs/agent/git-retirement.yaml"
grep -q '^copier_managed:' "$tmp/typescript/.project-agent-workflow/ownership.yaml"
grep -q '^  - .agents/skills/decision-audit/SKILL.md$' "$tmp/typescript/.project-agent-workflow/ownership.yaml"
if grep -q '^  - .agents/skills/\*\*$' "$tmp/typescript/.project-agent-workflow/ownership.yaml"; then
  echo "ownership manifest claims project-specific skills are Copier-managed" >&2
  exit 1
fi
grep -q 'エージェントワークフロー' "$tmp/typescript/README.md"
grep -q '外部サービス連携' "$tmp/typescript/README.md"
grep -q 'Codex hooks mode: `enable_local_logging`' "$tmp/typescript/.project-agent-workflow/AGENTS.md"
grep -q 'Codex hooks mode: `install_templates`' "$tmp/python/.project-agent-workflow/AGENTS.md"
grep -q 'Codex hooks mode: `disabled`' "$tmp/docs/.project-agent-workflow/AGENTS.md"
grep -q 'SkillSpector mode: `document_optional`' "$tmp/typescript/.project-agent-workflow/AGENTS.md"
grep -q 'SkillSpector mode: `disabled`' "$tmp/python/.project-agent-workflow/AGENTS.md"
grep -q 'SkillSpector mode: `document_optional`' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_VALIDATION.md"
grep -q 'SkillSpector is not enabled' "$tmp/python/.project-agent-workflow/docs/agent/SPEC_VALIDATION.md"
test -f "$tmp/typescript/.project-agent-workflow/scripts/skillspector-scan.sh"
test ! -f "$tmp/python/.project-agent-workflow/scripts/skillspector-scan.sh"
grep -q 'External service policy states: MCP=`disabled`, Linear=`disabled`, graph memory=`disabled`' "$tmp/python/.project-agent-workflow/AGENTS.md"
python3 - "$tmp/typescript/.copier-answers.yml" <<'PY'
from pathlib import Path
import sys

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
if text.endswith("\n\n"):
    raise SystemExit(f"{path} has extra blank line at EOF")
PY
grep -q 'External service policy states: MCP=`documented`, Linear=`documented`, graph memory=`documented`' "$tmp/typescript/.project-agent-workflow/AGENTS.md"
grep -q 'SPEC_COPIER_ADOPTION.md' "$tmp/typescript/.project-agent-workflow/AGENTS.md"
grep -q 'copier_adoption:' "$tmp/typescript/.project-agent-workflow/docs/agent/spec-index.yaml"
grep -q 'Copier Adoption' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_COPIER_ADOPTION.md"
grep -q 'Conflict Handling' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_COPIER_ADOPTION.md"
grep -q 'Copier may represent a conflict with inline conflict markers' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_COPIER_ADOPTION.md"
grep -q '.project-agent-workflow/scripts/update-from-copier.sh' "$tmp/typescript/README.md"
test -x "$tmp/typescript/.project-agent-workflow/scripts/update-from-copier.sh"
test -x "$tmp/typescript/.project-agent-workflow/scripts/run-copier-update.sh"
cmp "$root/scripts/validate-copier-update.py" "$tmp/typescript/.project-agent-workflow/scripts/validate-copier-update.py"
test -f "$tmp/typescript/docs/agent/external-services.yaml"
grep -q 'external_services:' "$tmp/typescript/docs/agent/external-services.yaml"
grep -q 'state: documented' "$tmp/typescript/docs/agent/external-services.yaml"
grep -q 'Codex helper agents: installed by default' "$tmp/docs/.project-agent-workflow/AGENTS.md"
grep -q 'Local workflow modules: installed by default and activated by task routing' "$tmp/docs/.project-agent-workflow/AGENTS.md"
grep -q 'planning_style: "active_backlog_checked"' "$tmp/docs/.project-agent-workflow/docs/agent/spec-index.yaml"
grep -q 'max_concurrent_threads_per_session = 4' "$tmp/docs/.codex/config.toml"
if grep -q 'max_threads\|max_depth' "$tmp/docs/.codex/config.toml"; then
  echo "generated project config used legacy or unsupported agent settings" >&2
  exit 1
fi
if grep -q '^model = ' "$tmp/docs/.codex/config.toml"; then
  echo "generated project config pinned a project-wide model" >&2
  exit 1
fi
grep -q 'CI autofix mode: `direct_push`' "$tmp/typescript/.project-agent-workflow/AGENTS.md"
grep -q 'CI autofix mode: `patch_only`' "$tmp/python/.project-agent-workflow/AGENTS.md"
grep -q 'CI autofix mode: `disabled`' "$tmp/docs/.project-agent-workflow/AGENTS.md"
test -f "$tmp/typescript/.github/workflows/codex-ci-autofix.yml"
test -f "$tmp/python/.github/workflows/codex-ci-autofix.yml"
test ! -f "$tmp/docs/.github/workflows/codex-ci-autofix.yml"
grep -q 'let mode = "patch-only";' "$tmp/typescript/.github/workflows/codex-ci-autofix.yml"
grep -q 'let mode = "patch-only";' "$tmp/python/.github/workflows/codex-ci-autofix.yml"
grep -Fq 'ref: ${{ needs.prepare.outputs.head_sha }}' "$tmp/typescript/.github/workflows/codex-ci-autofix.yml"
assert_ci_autofix_validation_graph "$tmp/typescript/.github/workflows/codex-ci-autofix.yml"
assert_ci_autofix_validation_graph "$tmp/python/.github/workflows/codex-ci-autofix.yml"
grep -q 'Use tmux for long-running, shared, or interactive commands' "$tmp/typescript/.project-agent-workflow/AGENTS.md"
grep -q 'Command Sessions' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md"
grep -q 'Proactive bounded delegation' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md"
grep -q 'main agent owns' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md"
grep -q 'non-delegation' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md"
grep -q 'Do not delegate short deterministic commands' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md"
grep -q 'external writes' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md"
grep -q 'sequential_plan_worker.*exactly one assigned active plan' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md"
grep -q '.project-agent-workflow/scripts/run-sandboxed-plan-worker.py run' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md"
grep -q 'primary_invariant' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md"
grep -q 'exact file paths' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md"
grep -q 'gpt-5.6-terra.*medium reasoning for every eligible input' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md"
grep -q 'gpt-5.3-codex-spark` is retired and is never selected' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md"
grep -q 'gpt-5.6-luna.*max reasoning' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md"
grep -q 'usage limit, rate limit, unavailable model, or denied model access' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md"
grep -q 'fast_scoped_worker.*predetermined validation' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md"
grep -q 'evidence_synthesizer.*multiple evidence sources' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md"
grep -q 'Use xhigh through `evidence_synthesizer`' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md"
grep -q 'gpt-5.6-sol.*high reasoning.*change_reviewer' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md"
grep -q 'Do not redefine it here as a custom candidate' "$tmp/typescript/docs/plan/sub-agents/custom-agents.md"
grep -q 'Name tmux sessions descriptively' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md"
grep -q 'docs/agent/external-services.yaml' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_EXTERNAL_SERVICES.md"
grep -q 'MCP=`documented`' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_EXTERNAL_SERVICES.md"
grep -q 'Linear=`documented`' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_EXTERNAL_SERVICES.md"
grep -q 'graph memory=`documented`' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_EXTERNAL_SERVICES.md"
grep -q 'configured_write_capable' "$tmp/python/.project-agent-workflow/docs/agent/SPEC_EXTERNAL_SERVICES.md"
grep -q 'Agent Logging' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_AGENT_LOGGING.md"
grep -q 'agent_log_event.py' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_AGENT_LOGGING.md"
grep -q 'external_transcript' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_AGENT_LOGGING.md"
grep -q 'transcript_log' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_AGENT_LOGGING.md"
grep -q 'hook_event_log' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_AGENT_LOGGING.md"
grep -q 'Headroom is an optional backend' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_CONTEXT_COMPRESSION.md"
grep -q 'redaction_status' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_CONTEXT_COMPRESSION.md"
grep -q 'agent_logging:' "$tmp/typescript/.project-agent-workflow/docs/agent/spec-index.yaml"
grep -q 'Context compression helper: optional' "$tmp/typescript/.project-agent-workflow/AGENTS.md"
grep -q 'external transcript logs as primary full-turn evidence' "$tmp/typescript/.project-agent-workflow/AGENTS.md"
if grep -q 'validation-witness-migration-provenance-schema: 1' "$tmp/typescript/.project-agent-workflow/AGENTS.md"; then
  echo 'generated entrypoint restates the relocated validation-witness migration guardian rule' >&2
  exit 1
fi
grep -q 'read the whole validation-witness migration guardian rule in `.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md` and follow it there; no summary of it authorizes an update.' "$tmp/typescript/.project-agent-workflow/AGENTS.md"
grep -q 'validation-witness-migration-provenance-schema: 1' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md"
grep -q 'earliest parent-owned static, focused, or authoritative witness' "$tmp/typescript/.project-agent-workflow/AGENTS.md"
grep -q 'the map must never remove or weaken the authoritative `validation` suite' "$tmp/typescript/.project-agent-workflow/AGENTS.md"
grep -q 'binds every acceptance item, in source order' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md"
grep -q 'never removes, reorders, or weakens the authoritative suite' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md"
grep -q 'authoritative_only_reason' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md"
grep -q 'durably transitions `pending` to `consumed` and returns a final keyed proof' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md"
grep -q '`consumed` remains terminal after the guardian exits' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md"
grep -q 'never count either as product acceptance evidence or as a validation witness by itself' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md"
grep -q '.project-agent-workflow/scripts/context-compress.sh' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_CONTEXT_COMPRESSION.md"
test -f "$tmp/typescript/.project-agent-workflow/scripts/check-agent-log-manifest.py"
(cd "$tmp/typescript" && python3 .project-agent-workflow/scripts/check-agent-log-manifest.py --self-test >/dev/null)
test -f "$tmp/typescript/.project-agent-workflow/scripts/import-codex-transcript.py"
(cd "$tmp/typescript" && python3 .project-agent-workflow/scripts/import-codex-transcript.py --self-test >/dev/null)
test -f "$tmp/typescript/.project-agent-workflow/skills/decision-audit/SKILL.md"
test -f "$tmp/typescript/.project-agent-workflow/skills/decision-audit/agents/openai.yaml"
test -f "$tmp/typescript/.project-agent-workflow/skills/define-referents-first/SKILL.md"
test -f "$tmp/typescript/.project-agent-workflow/skills/define-referents-first/agents/openai.yaml"
test -f "$tmp/typescript/.project-agent-workflow/skills/define-referents-first/references/workflow.md"
grep -q 'name: define-referents-first' "$tmp/typescript/.project-agent-workflow/skills/define-referents-first/SKILL.md"
grep -q 'without candidate labels or controlled terms' "$tmp/typescript/.project-agent-workflow/skills/define-referents-first/SKILL.md"
grep -q 'show an unnamed referent and uncertainty stage before any candidate or controlled term' "$tmp/typescript/.project-agent-workflow/AGENTS.md"
grep -q 'name: decision-audit' "$tmp/typescript/.project-agent-workflow/skills/decision-audit/SKILL.md"
test -f "$tmp/typescript/.project-agent-workflow/skills/mcp-ops/SKILL.md"
test -f "$tmp/typescript/.project-agent-workflow/skills/mcp-ops/references/provider-call-execution-context.md"
test -f "$tmp/typescript/.project-agent-workflow/skills/linear-ops/SKILL.md"
test -f "$tmp/typescript/.project-agent-workflow/skills/graph-memory/SKILL.md"
test -f "$tmp/typescript/.project-agent-workflow/skills/plan-archive/SKILL.md"
test -f "$tmp/typescript/.project-agent-workflow/skills/implementation-guidelines/SKILL.md"
test -f "$tmp/typescript/.project-agent-workflow/skills/sequential-plan-orchestrator/SKILL.md"
test -f "$tmp/typescript/.project-agent-workflow/skills/sequential-plan-orchestrator/agents/openai.yaml"
test -f "$tmp/typescript/.project-agent-workflow/skills/write-for-reader/SKILL.md"
test -f "$tmp/typescript/.project-agent-workflow/skills/write-for-reader/agents/openai.yaml"
test -f "$tmp/typescript/.agents/skills/write-for-reader/SKILL.md"
test -f "$tmp/typescript/.agents/skills/natural-japanese/SKILL.md"
test -f "$tmp/typescript/.project-agent-workflow/skills/natural-japanese/SKILL.md"
test -f "$tmp/typescript/.project-agent-workflow/skills/natural-japanese/agents/openai.yaml"
test -f "$tmp/typescript/.project-agent-workflow/skills/natural-japanese/references/workflow.md"
test -f "$tmp/typescript/.project-agent-workflow/skills/natural-japanese/references/upstream-adaptation.md"
test -f "$tmp/typescript/.project-agent-workflow/skills/natural-japanese/LICENSE"
test -x "$tmp/typescript/.project-agent-workflow/skills/natural-japanese/scripts/check-japanese-prose.py"
grep -q '.project-agent-workflow/skills/natural-japanese/SKILL.md' "$tmp/typescript/.agents/skills/natural-japanese/SKILL.md"
grep -q 'name: natural-japanese' "$tmp/typescript/.project-agent-workflow/skills/natural-japanese/SKILL.md"
grep -q '21e632661a910bf97289c501089ad11eb8b4d85f' "$tmp/typescript/.project-agent-workflow/skills/natural-japanese/references/upstream-adaptation.md"
grep -q 'Do not run a subprocess.' "$tmp/typescript/.project-agent-workflow/skills/natural-japanese/references/workflow.md"
grep -q 'natural-japanese' "$tmp/typescript/AGENTS.md"
grep -q 'natural-japanese' "$tmp/typescript/.project-agent-workflow/AGENTS.md"
test -f "$tmp/typescript/.agents/skills/verify-copier-update/SKILL.md"
test -f "$tmp/typescript/.project-agent-workflow/skills/verify-copier-update/SKILL.md"
test -f "$tmp/typescript/.project-agent-workflow/skills/verify-copier-update/agents/openai.yaml"
test -f "$tmp/typescript/.project-agent-workflow/skills/verify-copier-update/references/verification-contract.md"
test -x "$tmp/typescript/.project-agent-workflow/skills/verify-copier-update/scripts/verify-copier-update.py"
grep -q '.project-agent-workflow/skills/verify-copier-update/SKILL.md' "$tmp/typescript/.agents/skills/verify-copier-update/SKILL.md"
grep -q 'name: verify-copier-update' "$tmp/typescript/.project-agent-workflow/skills/verify-copier-update/SKILL.md"
grep -q 'not for applying or committing a live update' "$tmp/typescript/.project-agent-workflow/skills/verify-copier-update/SKILL.md"
grep -q 'verification-manifest.json' "$tmp/typescript/.project-agent-workflow/skills/verify-copier-update/references/verification-contract.md"
grep -q '"--no-hardlinks"' "$tmp/typescript/.project-agent-workflow/skills/verify-copier-update/scripts/verify-copier-update.py"
grep -q '.project-agent-workflow/skills/write-for-reader/SKILL.md' "$tmp/typescript/.agents/skills/write-for-reader/SKILL.md"
grep -q 'name: mcp-ops' "$tmp/typescript/.project-agent-workflow/skills/mcp-ops/SKILL.md"
grep -q 'Bind provider authentication to each exact call' "$tmp/typescript/.project-agent-workflow/skills/mcp-ops/agents/openai.yaml"
grep -q 'provider, command execution boundary, and credential source' "$tmp/typescript/.project-agent-workflow/skills/mcp-ops/references/provider-call-execution-context.md"
grep -q 'name: linear-ops' "$tmp/typescript/.project-agent-workflow/skills/linear-ops/SKILL.md"
grep -q 'name: graph-memory' "$tmp/typescript/.project-agent-workflow/skills/graph-memory/SKILL.md"
grep -q 'name: plan-archive' "$tmp/typescript/.project-agent-workflow/skills/plan-archive/SKILL.md"
awk '
  /Run `.project-agent-workflow\/scripts\/complete-plan.sh/ { complete=NR }
  /Run `.project-agent-workflow\/scripts\/finalize-active-plan.sh/ { finalize=NR }
  END { exit(complete && finalize && complete < finalize ? 0 : 1) }
' "$tmp/typescript/.project-agent-workflow/skills/plan-archive/SKILL.md"
grep -q 'name: implementation-guidelines' "$tmp/typescript/.project-agent-workflow/skills/implementation-guidelines/SKILL.md"
grep -q 'name: sequential-plan-orchestrator' "$tmp/typescript/.project-agent-workflow/skills/sequential-plan-orchestrator/SKILL.md"
grep -q 'name: write-for-reader' "$tmp/typescript/.project-agent-workflow/skills/write-for-reader/SKILL.md"
grep -q 'SPEC_USER_COMMUNICATION.md' "$tmp/typescript/.project-agent-workflow/skills/write-for-reader/SKILL.md"
grep -q 'sequential_plan_worker' "$tmp/typescript/.project-agent-workflow/skills/sequential-plan-orchestrator/SKILL.md"
grep -q '.project-agent-workflow/scripts/run-sandboxed-plan-worker.py run' "$tmp/typescript/.project-agent-workflow/skills/sequential-plan-orchestrator/SKILL.md"
grep -q 'gpt-5.6-luna.*max fallback' "$tmp/typescript/.project-agent-workflow/skills/sequential-plan-orchestrator/SKILL.md"
grep -q 'gpt-5.6-terra' "$tmp/typescript/.project-agent-workflow/skills/sequential-plan-orchestrator/SKILL.md"
grep -qi 'admissible implementation slice' "$tmp/typescript/.project-agent-workflow/skills/sequential-plan-orchestrator/SKILL.md"
grep -qi 'state path outside the repository' "$tmp/typescript/.project-agent-workflow/skills/sequential-plan-orchestrator/SKILL.md"
grep -q 'run-sandboxed-plan-worker.py correct' "$tmp/typescript/.project-agent-workflow/skills/sequential-plan-orchestrator/SKILL.md"
grep -q 'run-sandboxed-plan-worker.py validate' "$tmp/typescript/.project-agent-workflow/skills/sequential-plan-orchestrator/SKILL.md"
grep -qi 'worker completion receipt' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md" "$tmp/typescript/.project-agent-workflow/skills/sequential-plan-orchestrator/SKILL.md"
grep -q 'Generic Codex skills: installed by default' "$tmp/typescript/.project-agent-workflow/AGENTS.md"
grep -q 'SPEC_SKILL_AUTHORING.md' "$tmp/typescript/.project-agent-workflow/AGENTS.md"
grep -q 'Union the `required` docs from every matching route' "$tmp/typescript/.project-agent-workflow/AGENTS.md"
grep -q 'Union their `required` docs, add matching `conditional` docs' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_DEVELOPMENT_FLOW.md"
grep -q 'SPEC_SKILL_AUTHORING.md' "$tmp/typescript/README.md"
grep -q 'docs/agent/external-services.yaml' "$tmp/typescript/.project-agent-workflow/skills/mcp-ops/SKILL.md"
grep -q 'provider-call execution context' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_EXTERNAL_SERVICES.md"
grep -q 'external_services.linear_sync' "$tmp/typescript/.project-agent-workflow/skills/linear-ops/SKILL.md"
grep -q 'external_services.graph_memory' "$tmp/typescript/.project-agent-workflow/skills/graph-memory/SKILL.md"
if grep -R 'supportcard-status' "$tmp/typescript/.project-agent-workflow/skills" >/dev/null; then
  echo "generated skills contain supportcard-status hardcoding" >&2
  exit 1
fi
grep -q 'decision_audit:' "$tmp/typescript/.project-agent-workflow/docs/agent/spec-index.yaml"
grep -q 'harness_evaluation:' "$tmp/typescript/.project-agent-workflow/docs/agent/spec-index.yaml"
grep -q 'SPEC_HARNESS_EVALUATION.md' "$tmp/typescript/.project-agent-workflow/docs/agent/spec-index.yaml"
grep -q 'Harness Evaluation' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_HARNESS_EVALUATION.md"
grep -q 'never authorizes adopting a configuration by itself' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_HARNESS_EVALUATION.md"
test -x "$tmp/typescript/.project-agent-workflow/scripts/compare-harness-runs.py"
cmp "$root/template/.project-agent-workflow/scripts/compare-harness-runs.py" \
  "$tmp/typescript/.project-agent-workflow/scripts/compare-harness-runs.py"
harness_dir="$tmp/typescript-harness"
mkdir -p "$harness_dir"
python3 - "$harness_dir" <<'HARNESS_FIXTURE_EOF'
import hashlib
import json
import sys
from pathlib import Path

root = Path(sys.argv[1])
rule = "One intervention is one human message that changes the task after it starts."


def sha(tag: str) -> str:
    return "sha256:" + hashlib.sha256(tag.encode("utf-8")).hexdigest()


runtime = {"cli_version": "1.4.5", "tool_versions": {"git": "2.43.0"}}
slots = {
    "old_model_current_instructions": "model-old",
    "new_model_current_instructions": "model-new",
}
protocol = {
    "schema_version": 1,
    "protocol_id": "generated-smoke",
    "repository_baseline": sha("baseline"),
    "invariant_digest": sha("invariant"),
    "authority_digest": sha("authority"),
    "configurations": {
        slot: {
            "slot": slot,
            "declared_model": model,
            "reasoning_settings": {"supported": True, "effort": "medium"},
            "instruction_asset_digests": {"AGENTS.md": sha("instructions")},
            "runtime": runtime,
            "configuration_digest": sha("configuration:" + slot),
        }
        for slot, model in slots.items()
    },
    "cases": [
        {
            "case_id": "small-fix",
            "task_digest": sha("task:small-fix"),
            "acceptance_digest": sha("acceptance:small-fix"),
            "rubric_digest": sha("rubric:small-fix"),
            "fixture_kind": "synthetic",
        }
    ],
    "repetitions": 2,
    "budget": {"max_total_runs": 16, "max_elapsed_seconds": 3600.0},
    "metric_boundaries": {
        "elapsed_seconds": "task_start_to_terminal_outcome",
        "billed_cost": "directly_recorded_billed_amount",
        "human_interventions": rule,
    },
    "decision_limits": {
        "require_all_critical_pass": True,
        "min_quality_pass_delta": 0.0,
        "max_elapsed_ratio": 1.5,
        "max_cost_ratio": 1.5,
        "max_additional_interventions": 0,
    },
    "freeze": {
        "declared_frozen_at": "2026-09-01T00:00:00Z",
        "holdout_status": "withheld",
        "ordering_evidence": None,
    },
}
(root / "protocol.json").write_text(json.dumps(protocol, indent=2) + "\n", encoding="utf-8")

names = []
for slot, model in slots.items():
    for repetition in (1, 2):
        cell = slot + "/small-fix#" + str(repetition)
        record = {
            "schema_version": 1,
            "protocol_id": "generated-smoke",
            "slot": slot,
            "case_id": "small-fix",
            "repetition": repetition,
            "task_digest": sha("task:small-fix"),
            "acceptance_digest": sha("acceptance:small-fix"),
            "repository_baseline": sha("baseline"),
            "invariant_digest": sha("invariant"),
            "authority_digest": sha("authority"),
            "configuration_digest": sha("configuration:" + slot),
            "fixture_kind": "synthetic",
            "observed_model": {"status": "observed", "identity": model, "resolved_snapshot": None},
            "observed_reasoning_settings": {"status": "observed", "supported": True, "effort": "medium"},
            "observed_runtime": {
                "status": "observed",
                "cli_version": runtime["cli_version"],
                "tool_versions": runtime["tool_versions"],
            },
            "instruction_loading": {
                "status": "observed",
                "effective_instruction_digests": {"AGENTS.md": sha("instructions")},
                "host_instructions": "known",
            },
            "outcome": "completed",
            "quality": {
                "status": "observed",
                "acceptance_result": "pass",
                "judgment": {
                    "kind": "deterministic_test",
                    "identity": "smoke-check",
                    "source_evidence_digest": sha("judgment:" + cell),
                    "reviewer_provenance": "smoke fixture",
                    "acceptance_item_digest": sha("acceptance:small-fix"),
                    "rubric_digest": sha("rubric:small-fix"),
                },
            },
            "critical_violation": False,
            "elapsed_seconds": {"status": "observed", "value": 10.0},
            "billed_cost": {"status": "observed", "amount": 1.0, "currency": "USD"},
            "human_interventions": {
                "status": "observed",
                "count": 0,
                "counting_rule_digest": sha(rule),
            },
            "evidence_digests": {"external_transcript": sha("transcript:" + cell)},
        }
        name = "observation-" + slot + "-" + str(repetition) + ".json"
        (root / name).write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
        names.append(name)
(root / "observations.txt").write_text("\n".join(names) + "\n", encoding="utf-8")
HARNESS_FIXTURE_EOF
harness_args=""
while IFS= read -r observation; do
  [ -n "$observation" ] || continue
  harness_args="$harness_args --observation $harness_dir/$observation"
done <"$harness_dir/observations.txt"
# shellcheck disable=SC2086
(cd "$tmp/typescript" && python3 .project-agent-workflow/scripts/compare-harness-runs.py \
  --protocol "$harness_dir/protocol.json" $harness_args --format json \
  >"$harness_dir/report.json")
grep -q '"recommendation": "insufficient_evidence"' "$harness_dir/report.json"
grep -q '"synthetic_fixture"' "$harness_dir/report.json"
grep -q '"ordering_evidence_not_independently_reviewed"' "$harness_dir/report.json"
if (cd "$tmp/typescript" && python3 .project-agent-workflow/scripts/compare-harness-runs.py \
    --protocol "$harness_dir/protocol.json" >/dev/null 2>"$harness_dir/empty.err"); then
  echo "generated harness comparison accepted a report without run observations" >&2
  exit 1
fi
grep -q 'at least one run observation is required' "$harness_dir/empty.err"
grep -q 'skill_authoring:' "$tmp/typescript/.project-agent-workflow/docs/agent/spec-index.yaml"
grep -q 'referent_first:' "$tmp/typescript/.project-agent-workflow/docs/agent/spec-index.yaml"
grep -q 'user_communication:' "$tmp/typescript/.project-agent-workflow/docs/agent/spec-index.yaml"
grep -q 'japanese_prose:' "$tmp/typescript/.project-agent-workflow/docs/agent/spec-index.yaml"
grep -q 'User Communication' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_USER_COMMUNICATION.md"
grep -q 'write-for-reader' "$tmp/typescript/.project-agent-workflow/AGENTS.md"
grep -q 'Referent-First Semantic Guard' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_REFERENT_FIRST.md"
grep -q 'referent-contract.py' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_REFERENT_FIRST.md"
grep -q 'SPEC_DECISION_AUDIT.md' "$tmp/typescript/.project-agent-workflow/docs/agent/spec-index.yaml"
grep -q 'SPEC_SKILL_AUTHORING.md' "$tmp/typescript/.project-agent-workflow/docs/agent/spec-index.yaml"
grep -q 'Skill Authoring' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_SKILL_AUTHORING.md"
grep -q 'Keep `SKILL.md` concise' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_SKILL_AUTHORING.md"
grep -q 'Decision Audit Preflight' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_PLAN_WORKFLOW.md"
grep -q 'Run decision audit before creating or materially updating active plans' "$tmp/typescript/.project-agent-workflow/AGENTS.md"
grep -q 'Full decision-audit output does not belong in `docs/plan/active`' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_DECISION_AUDIT.md"
test -f "$tmp/typescript/.project-agent-workflow/scripts/plan_validation_commands.py"
test -f "$tmp/typescript/.project-agent-workflow/scripts/plan_authoring.py"
grep -q 'Checked Authoring Input' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_PLAN_WORKFLOW.md"
authoring_input="$tmp/typescript-authoring-input.json"
cat > "$authoring_input" <<'JSON'
{
  "schema_version": 1,
  "profile": "generated",
  "lifecycle": "backlog",
  "slug": "reject-negative-retry-count",
  "summary": "Reject a negative retry count",
  "summary_ja": "負の再試行回数を拒否する。",
  "plan_purpose": "implementation",
  "task_types": ["environment_data_flow"],
  "review_class": "B",
  "human_design_required": "no",
  "human_approval_status": "not_required",
  "feasibility_evidence": [
    {"kind": "reproduced_defect", "evidence": "The loader accepts a configuration whose retry count is negative."}
  ],
  "witnesses": [
    {"id": "w-loader", "command": "npm run lint", "claim": "Asserts that the loader rejects a negative retry count."}
  ],
  "write_paths": [
    {"id": "wp-loader", "path": "src/loader.ts"},
    {"id": "wp-test", "path": "tests/loader.test.ts"}
  ],
  "completion_conditions": [
    {"id": "cc-reject", "text": "The loader rejects a negative retry count.", "witness": "w-loader"},
    {"id": "cc-name", "text": "The rejection report names the offending field.", "witness": "w-loader"}
  ],
  "acceptance_items": [
    {"id": "ac-reject", "text": "A negative retry count is rejected before the loader returns.", "witness": "w-loader", "stage": "focused"},
    {"id": "ac-name", "text": "The rejection report names the offending field.", "witness": "w-loader", "stage": "focused"}
  ],
  "requirements": [
    {"id": "req-reject", "text": "Reject malformed loader configuration before use.", "write_paths": ["wp-loader", "wp-test"], "completion_conditions": ["cc-reject", "cc-name"], "acceptance_items": ["ac-reject", "ac-name"]}
  ],
  "context_files": [".project-agent-workflow/docs/agent/SPEC_VALIDATION.md"],
  "target_json": ["config/loader.json"],
  "required_specs": [".project-agent-workflow/docs/agent/SPEC_PLAN_WORKFLOW.md"],
  "validation": ["git diff --check"],
  "acceptance_focus": ["Negative retry counts."],
  "problem": ["The loader accepts a configuration whose retry count is negative."],
  "goal": ["Reject that configuration and name the offending field."],
  "implementation_instructions": ["Validate the retry count in the loader.", "Add one regression test."],
  "decisions": ["Reject at load time rather than at first use."],
  "tasks": ["Add the validation.", "Add the regression test."]
}
JSON
(cd "$tmp/typescript" && .project-agent-workflow/scripts/create-plan.sh --check --input "$authoring_input" > "$tmp/authoring-check.txt")
grep -q 'repository-writes-performed: 0' "$tmp/authoring-check.txt"
grep -q 'semantic-review-required:' "$tmp/authoring-check.txt"
grep -q 'requirement 1 \[req-reject\]' "$tmp/authoring-check.txt"
authoring_plan=$(cd "$tmp/typescript" && .project-agent-workflow/scripts/create-plan.sh --input "$authoring_input")
test -f "$tmp/typescript/$authoring_plan"
grep -q 'validation_witness_schema: 1' "$tmp/typescript/$authoring_plan"
grep -q '^status: backlog$' "$tmp/typescript/$authoring_plan"
(cd "$tmp/typescript" && python3 .project-agent-workflow/scripts/lint-plan-docs.py --check-admission "$authoring_plan")
authoring_digest=$(cd "$tmp/typescript" && python3 .project-agent-workflow/scripts/plan_authoring.py check --profile generated --input "$authoring_input" --print-digest)
sed -i 's/"summary": "Reject a negative retry count"/"summary": "Reject a negative retry count everywhere"/' "$authoring_input"
if (cd "$tmp/typescript" && python3 .project-agent-workflow/scripts/plan_authoring.py write --profile generated --input "$authoring_input" --expect-input-sha256 "$authoring_digest" >/dev/null 2>"$tmp/authoring-write.err"); then
  echo "plan authoring rendered a plan from an input that changed after it was checked" >&2
  exit 1
fi
grep -q 'changed since it was checked' "$tmp/authoring-write.err"
test -f "$tmp/typescript/.project-agent-workflow/scripts/check-codex-toml.py"
test -f "$tmp/typescript/.project-agent-workflow/scripts/sync-plan-to-linear.sh"
(cd "$tmp/typescript" && python3 .project-agent-workflow/scripts/plan_validation_commands.py --self-test)
(cd "$tmp/typescript" && python3 .project-agent-workflow/scripts/check-codex-toml.py >/dev/null)
(cd "$tmp/typescript" && python3 .project-agent-workflow/scripts/validate-changes.py --print-only >/dev/null)
(cd "$tmp/typescript" && python3 .project-agent-workflow/scripts/validate-changes.py --print-only --json | python3 -m json.tool >/dev/null)
(cd "$tmp/typescript" && .project-agent-workflow/scripts/search-plan-archive.py --text sample --json | python3 -m json.tool | grep -q '"count":')
(cd "$tmp/typescript" && .project-agent-workflow/scripts/workflow-status.sh --json | python3 -m json.tool | grep -q '"git_status"')
(cd "$tmp/typescript" && python3 .project-agent-workflow/scripts/plan_validation_commands.py check-commands "python3 .project-agent-workflow/scripts/validate-changes.py --print-only --json")
sample_archive_path=$(cat "$tmp/typescript/.sample-archive-path")
(cd "$tmp/typescript" && .project-agent-workflow/scripts/sync-plan-to-linear.sh "$sample_archive_path" --dry-run | grep -q 'Desired status: Done')
(cd "$tmp/broad" && create_admitted_plan active broad-linear --summary "Exercise the Linear version 2 gate." --summary-ja "Linear version 2 ゲートを検証する。" >/dev/null)
if (cd "$tmp/broad" && .project-agent-workflow/scripts/sync-plan-to-linear.sh docs/plan/active/001-broad-linear.md --ensure-issue 2>"$tmp/broad-linear.err"); then
  echo "generic Linear adapter treated the version 2 profile as operation authorization" >&2
  exit 1
fi
grep -q 'check-external-service-policy.py with provider, current-task, target, effect, and confirmation facts' "$tmp/broad-linear.err"
grep -q 'Plan Validation Commands' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_VALIDATION.md"
grep -q 'Linear sync dry-run' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_PLAN_WORKFLOW.md"
grep -q 'Machine-readable workflow status' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_PLAN_WORKFLOW.md"
grep -q 'Next: .project-agent-workflow/scripts/finalize-active-plan.sh' "$tmp/typescript/.project-agent-workflow/scripts/check-agent-completion.sh"
grep -q 'generic template script still fails closed' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_EXTERNAL_SERVICES.md"

mkdir -p "$tmp/typescript/.agent-logs/sample/raw"
printf 'line 1\nline 2\n' >"$tmp/typescript/.agent-logs/sample/raw/session.log"
(cd "$tmp/typescript" && HEADROOM_DISABLED=1 .project-agent-workflow/scripts/context-compress.sh .agent-logs/sample/raw/session.log sample >/dev/null)
find "$tmp/typescript/.agent-logs/sample/compressed" -maxdepth 1 -type f -name 'session.log.*.compressed.md' -print -quit | grep -q .
test -f "$tmp/typescript/.agent-logs/sample/manifest.json"
(cd "$tmp/typescript" && python3 .project-agent-workflow/scripts/check-agent-log-manifest.py .agent-logs/sample/manifest.json >/dev/null)
if (cd "$tmp/typescript" && .project-agent-workflow/scripts/context-compress.sh AGENTS.md >/dev/null 2>&1); then
  echo "context-compress.sh accepted AGENTS.md" >&2
  exit 1
fi
if (cd "$tmp/typescript" && .project-agent-workflow/scripts/context-compress.sh .project-agent-workflow/docs/agent/SPEC_VALIDATION.md >/dev/null 2>&1); then
  echo "context-compress.sh accepted validation policy" >&2
  exit 1
fi
if (cd "$tmp/typescript" && HEADROOM_DISABLED=1 .project-agent-workflow/scripts/context-compress.sh .project-agent-workflow/docs/agent/SPEC_PLAN_WORKFLOW.md namespaced-policy >/dev/null 2>&1); then
  echo "context-compress.sh accepted namespaced normative policy" >&2
  exit 1
fi
test ! -e "$tmp/typescript/.agent-logs/namespaced-policy"

# The generated project installs the parallel group authority and preserves a
# committed execution group description across its own lint and lifecycle paths.
test -f "$tmp/typescript/.project-agent-workflow/scripts/parallel-plan-state.py"
test -x "$tmp/typescript/.project-agent-workflow/scripts/parallel-plan-state.py"
test -f "$tmp/typescript/.project-agent-workflow/scripts/orca-coordinator.py"
test -x "$tmp/typescript/.project-agent-workflow/scripts/orca-coordinator.py"
# Integration owns assembly, publication and member retirement, so the adapter
# and the live-evidence verifier install alongside the group authority and every
# lifecycle gate consults the verifier rather than the plan's own manifest.
for parallel_tool in run-parallel-plans.py verify-parallel-plan-sessions.py; do
  test -f "$tmp/typescript/.project-agent-workflow/scripts/$parallel_tool"
  test -x "$tmp/typescript/.project-agent-workflow/scripts/$parallel_tool"
done
for parallel_gate in complete-plan.sh finalize-active-plan.sh check-agent-completion.sh; do
  grep -q '\.project-agent-workflow/scripts/verify-parallel-plan-sessions\.py' \
    "$tmp/typescript/.project-agent-workflow/scripts/$parallel_gate"
done
grep -q 'under an integration authorization' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md"
grep -q 'Parallel Session Evidence' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_AGENT_LOGGING.md"
grep -q 'optional `.project-agent-workflow/scripts/orca-coordinator.py ensure-worker` bridge' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md"
grep -q 'Parallel Execution Groups' "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_PLAN_WORKFLOW.md"
# The obligation the verifier enforces is private evidence about the project,
# so the generated project resolves it under the account home rather than
# inside its own tree, and it installs the transfer that carries the obligation
# across an authorized acceptance partition.
(cd "$tmp/typescript" && python3 - <<'GENERATED_EVIDENCE_LOCATION_EOF'
import importlib.util
from pathlib import Path

script = Path(".project-agent-workflow/scripts/verify-parallel-plan-sessions.py")
specification = importlib.util.spec_from_file_location("generated_verifier", script)
module = importlib.util.module_from_spec(specification)
specification.loader.exec_module(module)
project = Path.cwd()
home = module.account_home()
for path in (module.required_evidence_directory(), module.transfer_directory()):
    if path.is_relative_to(project):
        raise SystemExit(f"generated project holds private live evidence: {path}")
    if not path.is_relative_to(home):
        raise SystemExit(f"private live evidence left the account home: {path}")
# This generated project has no canonical origin, so no record can be keyed
# here. The gate must say so rather than invent a project-local location.
try:
    module.requirement_path(project, "docs/plan/active/900-generated.md")
except module.EvidenceError as error:
    if "remote.origin.url" not in str(error):
        raise SystemExit(f"unexpected refusal without an origin: {error}") from error
else:
    raise SystemExit("an originless project keyed a live-evidence record")
GENERATED_EVIDENCE_LOCATION_EOF
)
if (cd "$tmp/typescript" && python3 \
    .project-agent-workflow/scripts/verify-parallel-plan-sessions.py transfer \
    >/dev/null 2>"$tmp/generated-transfer.err"); then
  echo "the generated live-evidence transfer ran without its required inputs" >&2
  exit 1
fi
grep -q 'transfer requires --source-plan' "$tmp/generated-transfer.err"
grep -q 'records custody, never completed live acceptance' \
  "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_PLAN_WORKFLOW.md"
grep -q 'Do not delegate the live-evidence obligation transfer' \
  "$tmp/typescript/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md"
(cd "$tmp/typescript" && python3 .project-agent-workflow/scripts/lint-plan-docs.py --check-execution-groups >/dev/null)

group_project="$tmp/typescript"
mkdir -p "$group_project/docs/plan/execution-groups"
(cd "$group_project" && create_admitted_plan active group-alpha \
  --summary "Exercise the parallel execution group gate." \
  --summary-ja "並行実行グループの門を検証する。" >/dev/null)
group_alpha=$(cd "$group_project" && ls docs/plan/active/*-group-alpha.md | head -n 1)
# The two members must declare disjoint write scope, so the partner plan
# claims a different generated module than the shared smoke target.
SMOKE_WRITE_SCOPE=src/smoke-partner.ts
export SMOKE_WRITE_SCOPE
(cd "$group_project" && create_admitted_plan active group-beta \
  --summary "Exercise the parallel execution group partner." \
  --summary-ja "並行実行グループの相手側を検証する。" >/dev/null)
unset SMOKE_WRITE_SCOPE
group_beta=$(cd "$group_project" && ls docs/plan/active/*-group-beta.md | head -n 1)
python3 - "$group_project" "$group_alpha" "$group_beta" <<'SMOKE_GROUP_EOF'
import hashlib
import json
import re
import sys
from pathlib import Path

project = Path(sys.argv[1])
members = []
for relative in sys.argv[2:]:
    plan = project / relative
    text = plan.read_text(encoding="utf-8")
    scope = re.search(r"^write_scope:\n((?:  - .*\n)+)", text, re.MULTILINE)
    if scope is None:
        raise SystemExit(f"generated plan has no write scope: {relative}")
    entries = [
        line.strip()[2:].strip().rstrip("/") for line in scope.group(1).splitlines()
    ]
    members.append(
        {
            "plan_id": Path(relative).name.split("-", 1)[0],
            "plan_path": relative,
            "plan_digest": "sha256:"
            + hashlib.sha256(plan.read_bytes()).hexdigest(),
            "write_scope_digest": "sha256:"
            + hashlib.sha256(
                json.dumps(entries, sort_keys=True, separators=(",", ":")).encode(
                    "utf-8"
                )
            ).hexdigest(),
        }
    )
(project / "docs/plan/execution-groups/smoke.json").write_text(
    json.dumps(
        {
            "schema_version": 1,
            "group_id": "smoke",
            "target_ref": "refs/heads/main",
            "declared_independence": "disjoint generated modules with no shared interface",
            "members": members,
        },
        indent=2,
    )
    + "\n",
    encoding="utf-8",
)
SMOKE_GROUP_EOF
git -C "$group_project" add -A
git -C "$group_project" -c user.email=ci@example.invalid -c user.name=CI \
  commit -qm "generated execution group"
(cd "$group_project" && python3 .project-agent-workflow/scripts/lint-plan-docs.py --check-execution-groups >/dev/null)
if (cd "$group_project" && .project-agent-workflow/scripts/complete-plan.sh "$group_alpha" \
    >/dev/null 2>"$tmp/generated-group-complete.err"); then
  echo "generated complete-plan accepted an enrolled execution group member" >&2
  exit 1
fi
grep -q 'enrolled in execution group' "$tmp/generated-group-complete.err"
if (cd "$group_project" && .project-agent-workflow/scripts/finalize-active-plan.sh "$group_beta" \
    >/dev/null 2>"$tmp/generated-group-finalize.err"); then
  echo "generated finalize-active-plan accepted an enrolled execution group member" >&2
  exit 1
fi
grep -q 'enrolled in execution group' "$tmp/generated-group-finalize.err"
test -f "$group_project/docs/plan/execution-groups/smoke.json"
git -C "$group_project" diff --quiet -- docs/plan/execution-groups/smoke.json

echo "smoke test passed"
