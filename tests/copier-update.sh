#!/bin/sh
set -eu

require_copier=${REQUIRE_COPIER:-0}
case "$#" in
  0) ;;
  1)
    [ "$1" = "--require-copier" ] || { echo "Usage: $0 [--require-copier]" >&2; exit 2; }
    require_copier=1
    ;;
  *) echo "Usage: $0 [--require-copier]" >&2; exit 2 ;;
esac

root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
scratch_base=${SANDBOXED_PLAN_WORKER_SCRATCH_DIR:-${TMPDIR:-/tmp}}
tmp=$(mktemp -d "$scratch_base/project-agent-workflow-update.XXXXXX")
tmp=$(CDPATH= cd -- "$tmp" && pwd -P)
source_head_before=$(git -C "$root" rev-parse HEAD)
source_status_before=$(git -C "$root" status --porcelain=v1 --untracked-files=all)

# Transition state of the v1.4.5 validation-witness migration lane. The
# release path, the attempt-state path, and both process identifiers are
# written before the handler is registered so every early exit can release the
# held update child and stop the detached guardian under `set -u`.
v145_release="$tmp/v145-guardian-release"
v145_attempt=
update_pid=
guardian_pid=0

cleanup() {
  result=$?
  trap - EXIT HUP INT TERM
  touch "$v145_release" 2>/dev/null || true
  # Plan 183 settled the same bounded update-process wait for the cleanup
  # path, so the released child is waited for and retired here before the
  # guardian identifier is read and the temporary root is removed.
  if [ -n "$update_pid" ]; then
    cleanup_waited=0
    while [ "$cleanup_waited" -lt 30 ]; do
      if ! kill -0 "$update_pid" 2>/dev/null; then
        break
      fi
      cleanup_waited=$((cleanup_waited + 1))
      sleep 1
    done
    if kill -0 "$update_pid" 2>/dev/null; then
      kill -TERM "$update_pid" 2>/dev/null || true
      sleep 5
      kill -KILL "$update_pid" 2>/dev/null || true
    fi
    wait "$update_pid" 2>/dev/null || true
    update_pid=
  fi
  # An exit between the guardian start and the pending assertion leaves this
  # handler without the identifier, so recover it from the published attempt
  # state of the quiescent child before the temporary root is removed.
  case "$guardian_pid" in
    ''|*[!0-9]*) guardian_pid=0 ;;
  esac
  if [ "$guardian_pid" -eq 0 ] && [ -n "$v145_attempt" ] && [ -f "$v145_attempt" ]; then
    guardian_pid=$(sed -n 's/^ *"guardian_pid": *\([0-9][0-9]*\),\{0,1\} *$/\1/p' "$v145_attempt" 2>/dev/null || true)
    case "$guardian_pid" in
      ''|*[!0-9]*) guardian_pid=0 ;;
    esac
  fi
  if [ "$guardian_pid" -gt 0 ]; then
    kill -TERM "$guardian_pid" 2>/dev/null || true
  fi
  source_head_after=$(git -C "$root" rev-parse HEAD 2>/dev/null || true)
  source_status_after=$(git -C "$root" status --porcelain=v1 --untracked-files=all 2>/dev/null || true)
  if [ "$source_head_after" != "$source_head_before" ] || [ "$source_status_after" != "$source_status_before" ]; then
    echo "Copier fixture mutated the source repository" >&2
    result=1
  fi
  rm -rf "$tmp"
  exit "$result"
}
trap cleanup EXIT HUP INT TERM
. "$root/tests/lib-copier.sh"

require_fixture_path() {
  fixture_path=$1
  fixture_resolved=$(CDPATH= cd -- "$fixture_path" && pwd -P)
  case "$fixture_resolved" in
    "$tmp"|"$tmp"/*) ;;
    *)
      echo "refusing fixture Git operation outside temporary root: $fixture_resolved" >&2
      exit 1
      ;;
  esac
}

fixture_git() {
  fixture_repository=$1
  shift
  require_fixture_path "$fixture_repository"
  git -C "$fixture_repository" "$@"
}

fixture_clone() {
  fixture_source=$1
  fixture_destination=$2
  fixture_parent=$(dirname -- "$fixture_destination")
  require_fixture_path "$fixture_parent"
  git clone -q "$fixture_source" "$fixture_destination"
}

if ! copier_available; then
  if [ "$require_copier" = "1" ]; then
    echo "copier CLI not found" >&2
    exit 127
  fi
  echo "copier CLI not found; skipped copier update test"
  echo "copier update test passed"
  exit 0
fi

mkdir -p "$tmp"
if ! command -v copier >/dev/null 2>&1; then
  mkdir -p "$tmp/bin" "$tmp/copier-project"
  cp "$root/pyproject.toml" "$root/uv.lock" "$tmp/copier-project/"
  cat >"$tmp/bin/copier" <<'EOF_COPIER_SHIM'
#!/bin/sh
shim_root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd -P)
exec env \
  UV_CACHE_DIR="$shim_root/uv-cache" \
  UV_PROJECT_ENVIRONMENT="$shim_root/uv-venv" \
  uv run --locked --project "$shim_root/copier-project" copier "$@"
EOF_COPIER_SHIM
  chmod +x "$tmp/bin/copier"
  PATH="$tmp/bin:$PATH"
  export PATH
fi
target_commit=${COPIER_UPDATE_TARGET_REF:-HEAD}
update_source="$tmp/update-source"
fixture_clone "$root" "$update_source"
fixture_git "$update_source" fetch -q "$root" "$target_commit"
fixture_git "$update_source" switch -q -c migration-target FETCH_HEAD
fixture_git "$update_source" merge-base --is-ancestor v1.2.1 HEAD
copier_update_inventory="$root/tests/fixtures/orchestration/copier-update-source-inventory.txt"
# The inventory is the only source of the copied and staged paths, so every
# entry is checked against the repository it names before it is copied. A
# blank, duplicate, absolute, traversing, dot-segment, backslash, symlinked,
# missing, non-regular, or out-of-root entry stops the fixture instead of
# reaching the update source.
inventory_root=$(CDPATH= cd -- "$root" && pwd -P)
inventory_seen="$tmp/copier-update-inventory-seen"
: >"$inventory_seen"
while IFS= read -r candidate_path || [ -n "$candidate_path" ]; do
  case "$candidate_path" in
    ""|/*|.|..|./*|../*|*/./*|*/../*|*/.|*/..|*//*|*\\*)
      echo "invalid Copier update inventory path: $candidate_path" >&2
      exit 1
      ;;
  esac
  if grep -F -q -x -e "$candidate_path" "$inventory_seen"; then
    echo "duplicate Copier update inventory path: $candidate_path" >&2
    exit 1
  fi
  printf '%s\n' "$candidate_path" >>"$inventory_seen"
  if [ -L "$root/$candidate_path" ]; then
    echo "symlinked Copier update inventory path: $candidate_path" >&2
    exit 1
  fi
  if [ ! -f "$root/$candidate_path" ]; then
    echo "missing Copier update inventory file: $candidate_path" >&2
    exit 1
  fi
  case "$candidate_path" in
    */*) candidate_expected="$inventory_root/${candidate_path%/*}" ;;
    *) candidate_expected="$inventory_root" ;;
  esac
  candidate_parent=$(CDPATH= cd -- "$(dirname -- "$root/$candidate_path")" && pwd -P)
  if [ "$candidate_parent" != "$candidate_expected" ]; then
    echo "out-of-root Copier update inventory path: $candidate_path" >&2
    exit 1
  fi
  mkdir -p "$(dirname "$update_source/$candidate_path")"
  cp "$root/$candidate_path" "$update_source/$candidate_path"
  fixture_git "$update_source" add -- "$candidate_path"
done < "$copier_update_inventory"
fixture_git "$update_source" -c user.name=CI -c user.email=ci@example.invalid \
  commit --allow-empty -qm "Make Copier updates fail closed"
fixture_git "$update_source" tag v1.2.2
fixture_git "$update_source" -c user.name=CI -c user.email=ci@example.invalid \
  commit --allow-empty -qm "Create v1.3.1 template identity"
fixture_git "$update_source" tag v1.3.1
target_ref=v1.3.1
fixture_git "$update_source" -c user.email=ci@example.invalid -c user.name=CI \
  commit --allow-empty -qm "Create v1.4.2 migration boundary"
fixture_git "$update_source" tag -f v1.4.2

validator="$root/scripts/validate-copier-update.py"

initial_copy="$tmp/non-git-initial-copy"
validate_initial_copy() {
  python3 "$validator" --initial-copy --destination "$initial_copy"
}

run_copier copy -q -f --trust --defaults --vcs-ref v1.2.2 \
  --data-file "$root/tests/fixtures/docs.answers.yml" "$update_source" "$initial_copy" >/dev/null
validate_initial_copy >/dev/null
python3 "$root/tests/fixtures/orchestration/parent-authority-cli.py" \
  "$initial_copy/.project-agent-workflow/scripts/parent-authority.py"
test -x "$initial_copy/.project-agent-workflow/scripts/update-from-copier.sh"
cmp "$validator" "$initial_copy/.project-agent-workflow/scripts/validate-copier-update.py"
sed -i 's/^external_access_profile: restricted$/external_access_profile: task_scoped_default_allow/' \
  "$initial_copy/.copier-answers.yml"
if validate_initial_copy >/dev/null 2>&1; then
  echo "Copier validator accepted a task-scoped answer with a preserved version 1 policy" >&2
  exit 1
fi
initial_policy="$initial_copy/docs/agent/external-services.yaml"
initial_policy_backup="$tmp/non-git-initial-policy.yaml"
cp "$initial_policy" "$initial_policy_backup"
printf '%s\n' 'version: 2' 'access_profile: task_scoped_default_allow' >"$initial_policy"
if validate_initial_copy >/dev/null 2>&1; then
  echo "Copier validator accepted an incomplete version 2 external-service policy" >&2
  exit 1
fi
cp "$initial_policy_backup" "$initial_policy"
sed -i 's/^external_access_profile: task_scoped_default_allow$/external_access_profile: restricted/' \
  "$initial_copy/.copier-answers.yml"
validate_initial_copy >/dev/null
if "$initial_copy/.project-agent-workflow/scripts/update-from-copier.sh" -f >/dev/null 2>&1; then
  echo "Copier update wrapper accepted -f" >&2
  exit 1
fi
if "$initial_copy/.project-agent-workflow/scripts/update-from-copier.sh" --force >/dev/null 2>&1; then
  echo "Copier update wrapper accepted --force" >&2
  exit 1
fi

validator_out="$tmp/validator-fixture"
mkdir -p \
  "$validator_out/.github/workflows" \
  "$validator_out/.project-agent-workflow" \
  "$validator_out/scripts"
fixture_git "$validator_out" init -b main >/dev/null
fixture_git "$validator_out" config user.email "ci@example.invalid"
fixture_git "$validator_out" config user.name "CI"
cat >"$validator_out/.gitignore" <<'EOF_VALIDATOR_IGNORE'
*.rej
EOF_VALIDATOR_IGNORE
cp "$root/template/.project-agent-workflow/ownership.yaml" \
  "$validator_out/.project-agent-workflow/ownership.yaml"
printf 'baseline\n' >"$validator_out/product.txt"
printf 'optional workflow\n' >"$validator_out/.github/workflows/codex-ci-autofix.yml"
printf 'optional helper\n' >"$validator_out/scripts/skillspector-scan.sh"
fixture_git "$validator_out" add -A
fixture_git "$validator_out" commit -m "Create validator fixture" >/dev/null

printf 'ignored rejection\n' >"$validator_out/ignored-result.rej"
if python3 "$validator" --destination "$validator_out" >/dev/null 2>&1; then
  echo "Copier update validator accepted an ignored rejection file" >&2
  exit 1
fi
rm -f "$validator_out/ignored-result.rej"

printf '%s\n' \
  '<<<<<<< project' \
  'project value' \
  '=======' \
  'template value' \
  '>>>>>>> template' >"$validator_out/conflicted.txt"
if python3 "$validator" --destination "$validator_out" >/dev/null 2>&1; then
  echo "Copier update validator accepted a complete conflict block" >&2
  exit 1
fi
rm -f "$validator_out/conflicted.txt"

printf '<<<<<<< incomplete marker only\n' >"$tmp/symlink-conflict-target"
ln -s "$tmp/symlink-conflict-target" "$validator_out/linked-result.rej"
python3 "$validator" --destination "$validator_out" >/dev/null

printf 'unexpected product addition\n' >"$validator_out/untracked-product.txt"
if python3 "$validator" --destination "$validator_out" >/dev/null 2>&1; then
  echo "Copier update validator accepted an untracked unclassified path" >&2
  exit 1
fi
rm -f "$validator_out/untracked-product.txt"

mkdir -p "$validator_out/.project-agent-workflow/new-managed"
printf 'managed addition\n' >"$validator_out/.project-agent-workflow/new-managed/result.txt"
python3 "$validator" --destination "$validator_out" >/dev/null
rm -rf "$validator_out/.project-agent-workflow/new-managed"

sed -i '/^seeded_project_owned:/i\  - untracked-product.txt' \
  "$validator_out/.project-agent-workflow/ownership.yaml"
printf 'self-authorized addition\n' >"$validator_out/untracked-product.txt"
if tampered_inventory_error=$(python3 "$validator" --destination "$validator_out" 2>&1); then
  echo "Copier update validator accepted a broadened current ownership inventory" >&2
  exit 1
fi
case "$tampered_inventory_error" in
  *"differs from the inventory shipped with this validator"*) ;;
  *)
    echo "Copier update validator reported an unexpected inventory failure" >&2
    printf '%s\n' "$tampered_inventory_error" >&2
    exit 1
    ;;
esac
fixture_git "$validator_out" restore .project-agent-workflow/ownership.yaml
rm -f "$validator_out/untracked-product.txt"

mkdir -p "$validator_out/.project-agent-workflow/loader-probe"
printf 'loader probe\n' >"$validator_out/.project-agent-workflow/loader-probe/result.txt"
inventory_path="$validator_out/.project-agent-workflow/ownership.yaml"
inventory_hardlink="$tmp/ownership-hardlink.yaml"
ln "$inventory_path" "$inventory_hardlink"
if python3 "$validator" --destination "$validator_out" >/dev/null 2>&1; then
  echo "Copier update validator accepted a hard-linked current ownership inventory" >&2
  exit 1
fi
rm -f "$inventory_hardlink"
python3 "$validator" --destination "$validator_out" >/dev/null

inventory_original="$tmp/ownership-original.yaml"
mv "$inventory_path" "$inventory_original"
ln -s "$inventory_original" "$inventory_path"
if python3 "$validator" --destination "$validator_out" >/dev/null 2>&1; then
  echo "Copier update validator accepted a symlinked current ownership inventory" >&2
  exit 1
fi
rm -f "$inventory_path"
mv "$inventory_original" "$inventory_path"

VALIDATOR_PATH="$validator" VALIDATOR_DESTINATION="$validator_out" python3 - <<'PY'
import importlib.util
import os
from pathlib import Path
from unittest import mock

validator_path = Path(os.environ["VALIDATOR_PATH"])
destination = Path(os.environ["VALIDATOR_DESTINATION"])
spec = importlib.util.spec_from_file_location("copier_update_validator", validator_path)
if spec is None or spec.loader is None:
    raise SystemExit("could not load Copier update validator")
validator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validator)
inventory = destination / validator.OWNERSHIP_PATH
original_read = validator.os.read
changed = False

def read_then_change(descriptor, size):
    global changed
    data = original_read(descriptor, size)
    if data and not changed:
        changed = True
        metadata = inventory.stat()
        os.utime(
            inventory,
            ns=(metadata.st_atime_ns, metadata.st_mtime_ns + 1_000_000_000),
        )
    return data

with mock.patch.object(validator.os, "read", side_effect=read_then_change):
    try:
        validator.load_current_ownership_inventory(destination)
    except validator.UpdateValidationError as exc:
        if "changed while it was read" not in str(exc):
            raise
    else:
        raise SystemExit("Copier update validator accepted inventory changed during reading")
PY
rm -rf "$validator_out/.project-agent-workflow/loader-probe"

rm -f "$validator_out/.github/workflows/codex-ci-autofix.yml" "$validator_out/scripts/skillspector-scan.sh"
python3 "$validator" --destination "$validator_out" >/dev/null
rm -f "$validator_out/product.txt"
if python3 "$validator" --destination "$validator_out" >/dev/null 2>&1; then
  echo "Copier update validator accepted an unclassified tracked deletion" >&2
  exit 1
fi
fixture_git "$validator_out" checkout -q -- product.txt .github/workflows/codex-ci-autofix.yml scripts/skillspector-scan.sh

base_blob=$(fixture_git "$validator_out" rev-parse HEAD:product.txt)
ours_blob=$(printf 'project value\n' | fixture_git "$validator_out" hash-object -w --stdin)
theirs_blob=$(printf 'template value\n' | fixture_git "$validator_out" hash-object -w --stdin)
{
  printf '100644 %s 1\tproduct.txt\n' "$base_blob"
  printf '100644 %s 2\tproduct.txt\n' "$ours_blob"
  printf '100644 %s 3\tproduct.txt\n' "$theirs_blob"
} | fixture_git "$validator_out" update-index --index-info
if python3 "$validator" --destination "$validator_out" >/dev/null 2>&1; then
  echo "Copier update validator accepted an unmerged index" >&2
  exit 1
fi
fixture_git "$validator_out" reset -q --hard HEAD

real_git=$(command -v git)
mkdir -p "$tmp/failing-git"
cat >"$tmp/failing-git/git" <<EOF_FAILING_GIT
#!/bin/sh
if [ "\${LC_ALL:-}" != C ] || [ "\${LANG:-}" != C ]; then
  echo "Git inspection did not use the C locale" >&2
  exit 9
fi
if [ "\${3:-}" = rev-parse ]; then
  exec "$real_git" "\$@"
fi
echo "simulated Git inspection failure" >&2
exit 7
EOF_FAILING_GIT
chmod +x "$tmp/failing-git/git"
if PATH="$tmp/failing-git:$PATH" python3 "$validator" --destination "$validator_out" >/dev/null 2>&1; then
  echo "Copier update validator accepted a Git inspection failure" >&2
  exit 1
fi

# gpt-5.3-codex-spark is retired, so an update replaces exactly that declared
# model with gpt-5.6-terra in place. A declared non-medium reasoning effort
# survives, and every other project-owned byte stays as committed.
# Stage D-4 (#136) retired the sequential plan worker profile itself: the
# synthetic v1.4.2 tag is built from the current template, which no longer
# ships it, so this same update deletes the profile from the project.
retired_model_out="$tmp/v141-to-current-retired-model"
run_copier copy -q -f --trust --defaults --vcs-ref v1.4.1 \
  --data-file "$root/tests/fixtures/docs.answers.yml" "$update_source" "$retired_model_out" >/dev/null
fixture_git "$retired_model_out" init -b main >/dev/null
fixture_git "$retired_model_out" config user.email "ci@example.invalid"
fixture_git "$retired_model_out" config user.name "CI"
retired_fast_worker="$retired_model_out/.codex/agents/fast_scoped_worker.toml"
retired_sequential_worker="$retired_model_out/.codex/agents/sequential_plan_worker.toml"
sed -i 's/^model_reasoning_effort = "medium"$/model_reasoning_effort = "high"/' "$retired_fast_worker"
printf '\nProject-owned retired-model policy marker.\n' >>"$retired_model_out/AGENTS.md"
fixture_git "$retired_model_out" add -A
fixture_git "$retired_model_out" commit -m "Create v1.4.1 retired-model fixture" >/dev/null
grep -q '^model = "gpt-5.3-codex-spark"$' "$retired_fast_worker"
grep -q '^model_reasoning_effort = "high"$' "$retired_fast_worker"
grep -q '^model = "gpt-5.3-codex-spark"$' "$retired_sequential_worker"
grep -q '^sandbox_mode = "read-only"$' "$retired_sequential_worker"
retired_fast_expected="$tmp/v141-retired-fast-scoped-worker.toml"
sed 's/^model = "gpt-5.3-codex-spark"$/model = "gpt-5.6-terra"/' "$retired_fast_worker" >"$retired_fast_expected"
run_copier update -q --trust --defaults --vcs-ref v1.4.2 "$retired_model_out" >/dev/null
grep -q '^_commit: v1.4.2$' "$retired_model_out/.copier-answers.yml"
cmp "$retired_fast_expected" "$retired_fast_worker"
if [ -e "$retired_sequential_worker" ]; then
  echo "retired-model update kept the retired sequential plan worker profile" >&2
  exit 1
fi
retired_changed_profiles=$(fixture_git "$retired_model_out" diff --name-only HEAD -- .codex/agents)
if [ "$retired_changed_profiles" != "$(printf '%s\n%s' \
  .codex/agents/fast_scoped_worker.toml .codex/agents/sequential_plan_worker.toml)" ]; then
  echo "retired-model update changed an unexpected agent profile: $retired_changed_profiles" >&2
  exit 1
fi
retired_policy_changes=$(fixture_git "$retired_model_out" diff --name-only HEAD -- AGENTS.md README.md docs)
# Stage D-3 (#136) retired the plan scaffolds, so the classified scaffold
# deletions are the only permitted changes under these paths. Every other
# project-owned byte stays as committed.
if [ "$retired_policy_changes" != "$(printf '%s\n' \
  docs/plan/README.md \
  docs/plan/backlog/README.md \
  docs/plan/checked.md \
  docs/plan/handoffs/README.md \
  docs/plan/plan.md \
  docs/plan/replanned.md \
  docs/plan/sub-agents/custom-agents.md \
  docs/plan/sub-agents/helper-prompts.md)" ]; then
  echo "retired-model update changed project-owned policy bytes: $retired_policy_changes" >&2
  exit 1
fi
python3 "$validator" --destination "$retired_model_out" >/dev/null
if grep -q 'gpt-5.3-codex-spark' "$retired_model_out"/.codex/agents/*.toml; then
  echo "retired-model update left a seeded profile on gpt-5.3-codex-spark" >&2
  exit 1
fi

wrapper_self_update_out="$tmp/v141-to-current-wrapper-self-update"
wrapper_self_update_cwd="$tmp/v141-wrapper-outside-cwd"
mkdir -p "$wrapper_self_update_cwd"
run_copier copy -q -f --trust --defaults --vcs-ref v1.4.1 \
  --data-file "$root/tests/fixtures/docs.answers.yml" "$update_source" "$wrapper_self_update_out" >/dev/null
fixture_git "$wrapper_self_update_out" init -b main >/dev/null
fixture_git "$wrapper_self_update_out" config user.email "ci@example.invalid"
fixture_git "$wrapper_self_update_out" config user.name "CI"
printf '%s\n' \
  'version: 1' \
  'enabled: true' \
  'merge_target_refs:' \
  '  - refs/heads/integration' \
  'protected_local_branch_refs:' \
  '  - refs/heads/main' \
  '  - refs/heads/integration' \
  >"$wrapper_self_update_out/docs/agent/git-retirement.yaml"
retirement_config_before="$tmp/v141-git-retirement-before.yaml"
cp "$wrapper_self_update_out/docs/agent/git-retirement.yaml" "$retirement_config_before"
fixture_git "$wrapper_self_update_out" add -A
fixture_git "$wrapper_self_update_out" commit -m "Create v1.4.1 wrapper self-update fixture" >/dev/null
if ! (cd "$wrapper_self_update_cwd" && \
  "$wrapper_self_update_out/.project-agent-workflow/scripts/update-from-copier.sh" \
    --defaults --vcs-ref "$target_commit" >/dev/null); then
  echo "v1.4.1 wrapper did not survive replacing itself during update" >&2
  exit 1
fi
if ! cmp -s "$retirement_config_before" "$wrapper_self_update_out/docs/agent/git-retirement.yaml"; then
  echo "Copier update changed project-owned Git-retirement configuration bytes" >&2
  exit 1
fi
test -f "$wrapper_self_update_out/.project-agent-workflow/docs/agent/SPEC_GIT_RETIREMENT.md"
test -x "$wrapper_self_update_out/.project-agent-workflow/scripts/retire-merged-worktrees.py"
grep -q -- '--destination . --before-update' \
  "$wrapper_self_update_out/.project-agent-workflow/scripts/run-copier-update.sh"
if (cd "$wrapper_self_update_out" && \
  .project-agent-workflow/scripts/run-copier-update.sh --force >/dev/null 2>&1); then
  echo "Copier update helper accepted --force" >&2
  exit 1
fi
if (cd "$wrapper_self_update_out" && \
  .project-agent-workflow/scripts/run-copier-update.sh -f >/dev/null 2>&1); then
  echo "Copier update helper accepted -f" >&2
  exit 1
fi
# A generated seed grants no authority. Its project-owned adoption must survive
# the next real update together with local product/history and validation data.
python3 - "$wrapper_self_update_out/docs/agent/delegation-policy.json" <<'EOF_EMPTY_POLICY'
import json
import sys
from pathlib import Path
value = json.loads(Path(sys.argv[1]).read_text())
assert value["owner_instruction"] is None
assert value["owner_source"] is None
assert value["controller_adoption_commit"] is None
EOF_EMPTY_POLICY
fixture_git "$wrapper_self_update_out" add -A
fixture_git "$wrapper_self_update_out" commit -qm "Install current offline fixture controller"
fixture_controller_commit=$(fixture_git "$wrapper_self_update_out" rev-parse HEAD)
python3 - "$wrapper_self_update_out" "$fixture_controller_commit" <<'EOF_ADOPTED_POLICY'
import json
import sys
from pathlib import Path
root = Path(sys.argv[1])
path = root / "docs/agent/delegation-policy.json"
value = json.loads(path.read_text())
value.update(owner_instruction="Continue necessary review and correction without repetition ceilings in this offline preservation fixture only.",
             owner_source="offline fixture; no real operational adoption", controller_adoption_commit=sys.argv[2])
path.write_text(json.dumps(value, sort_keys=True) + "\n")
(root / "project-owned-necessity.txt").write_text("retained project product\n")
(root / "docs/plan/checked").mkdir(parents=True, exist_ok=True)
(root / "docs/plan/checked/necessity-history.txt").write_text("retained project history\n")
(root / "docs/agent/necessity-validation.sh").write_text("#!/bin/sh\nset -eu\ntest -f project-owned-necessity.txt\n")
EOF_ADOPTED_POLICY
necessity_policy_before="$tmp/necessity-policy-before.json"
necessity_product_before="$tmp/necessity-product-before.txt"
necessity_history_before="$tmp/necessity-history-before.txt"
necessity_validation_before="$tmp/necessity-validation-before.sh"
cp "$wrapper_self_update_out/docs/agent/delegation-policy.json" "$necessity_policy_before"
cp "$wrapper_self_update_out/project-owned-necessity.txt" "$necessity_product_before"
cp "$wrapper_self_update_out/docs/plan/checked/necessity-history.txt" "$necessity_history_before"
cp "$wrapper_self_update_out/docs/agent/necessity-validation.sh" "$necessity_validation_before"
(cd "$wrapper_self_update_out" && sh docs/agent/necessity-validation.sh)
fixture_git "$wrapper_self_update_out" add -A
fixture_git "$wrapper_self_update_out" commit -m "Accept current update wrapper" >/dev/null

sed -i '/main() {/a\  : future-helper-byte-shift' \
  "$update_source/template/.project-agent-workflow/scripts/run-copier-update.sh"
fixture_git "$update_source" add template/.project-agent-workflow/scripts/run-copier-update.sh
fixture_git "$update_source" -c user.name=CI -c user.email=ci@example.invalid \
  commit -qm "Create future helper replacement fixture"
future_helper_ref=$(fixture_git "$update_source" rev-parse HEAD)
if ! (cd "$wrapper_self_update_cwd" && \
  "$wrapper_self_update_out/.project-agent-workflow/scripts/update-from-copier.sh" \
    --defaults --vcs-ref "$future_helper_ref" >/dev/null); then
  echo "current Copier update helper did not survive replacing itself" >&2
  exit 1
fi
grep -q 'future-helper-byte-shift' \
  "$wrapper_self_update_out/.project-agent-workflow/scripts/run-copier-update.sh"
if ! cmp -s "$necessity_policy_before" "$wrapper_self_update_out/docs/agent/delegation-policy.json" ||
   ! cmp -s "$necessity_product_before" "$wrapper_self_update_out/project-owned-necessity.txt" ||
   ! cmp -s "$necessity_history_before" "$wrapper_self_update_out/docs/plan/checked/necessity-history.txt" ||
   ! cmp -s "$necessity_validation_before" "$wrapper_self_update_out/docs/agent/necessity-validation.sh"; then
  echo "Copier update changed project-owned continuation, product, history or validation bytes" >&2
  exit 1
fi
(cd "$wrapper_self_update_out" && sh docs/agent/necessity-validation.sh)

run_pr_refresh_case() {
  python3 - "$root" "$1" "$2" <<'PY_REFRESH_CASE'
from pathlib import Path
import sys
sys.path.insert(0, str(Path(sys.argv[1]) / "tests"))
from validation_tools.pr_review_intake import _installed_refresh_case, _installed_repair_case, _installed_repair_restart_case
project = Path(sys.argv[2])
state = project / ".agent-artifacts/pr-refresh-case/state.json"
if sys.argv[3] == "exercise" and state.exists():
    # Updated consumers must initialize an absent state as well as retain the old one.
    new_state = state.with_name("initialized-after-update.json")
    if new_state.exists():
        raise AssertionError("post-update initialization fixture must start absent")
    _installed_refresh_case(project, new_state, "exercise")
_installed_refresh_case(project, state, sys.argv[3])
if sys.argv[3] == "exercise":
    _installed_repair_case(project)
    _installed_repair_restart_case(project)
PY_REFRESH_CASE
}

run_python_source_case() {
  python3 - "$root" "$1" <<'PY_SOURCE_CASE'
from pathlib import Path
import sys
sys.path.insert(0, str(Path(sys.argv[1]) / "tests"))
from validation_tools.plan_authoring import _installed_scope_observation_case
from validation_tools.worktrees import _installed_accepted_base_case
_installed_scope_observation_case(Path(sys.argv[2]))
_installed_accepted_base_case(Path(sys.argv[2]))
PY_SOURCE_CASE
}

run_go_transport_case() {
  python3 - "$root/tests" "$1/${2:-.project-agent-workflow/scripts/opencode_go_transport.py}" <<'PY_GO_TRANSPORT'
import importlib.util
import sys
import unittest

sys.path.insert(0, sys.argv[1])
import opencode_go_transport as fixture

spec = importlib.util.spec_from_file_location("copier_go_transport", sys.argv[2])
transport = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = transport
spec.loader.exec_module(transport)
fixture.TRANSPORT = transport
suite = unittest.defaultTestLoader.loadTestsFromName(
    "OrdinaryInferencePathTests.test_one_admitted_request_reaches_the_fixed_upstream_with_the_parent_credential",
    fixture,
)
result = unittest.TextTestRunner().run(suite)
raise SystemExit(not result.wasSuccessful())
PY_GO_TRANSPORT
}

run_go_resource_case() {
  python3 - "$root/tests" "$1/${2:-.project-agent-workflow/scripts/opencode_go_backend.py}" <<'PY_GO_RESOURCE'
import importlib.util
import sys
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[1])
import opencode_go_helpers as fixture

spec = importlib.util.spec_from_file_location("copier_go_resource_backend", sys.argv[2])
backend = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = backend
spec.loader.exec_module(backend)
fixture.OGB, fixture.WB, fixture.T = backend, backend.BACKENDS, backend.TRANSPORT
suite = unittest.defaultTestLoader.loadTestsFromNames([
    "OpenCodeGoSandboxTests.test_owned_resource_request_keeps_control_fds_out_of_the_real_runtime",
    "OpenCodeGoSandboxTests.test_resource_requests_refuse_invalid_data_and_unavailable_manager_before_transport",
], fixture)
result = unittest.TextTestRunner().run(suite)
raise SystemExit(not result.wasSuccessful())
PY_GO_RESOURCE
}

run_serial_publication_case() {
  if [ "$1" = "$root" ]; then
    PYTHONDONTWRITEBYTECODE=1 python3 "$root/tests/test-plan-execution-state.py" \
      NecessityExecutionTest.test_serial_publication_refuses_stale_acceptance \
      NecessityExecutionTest.test_serial_publication_refuses_changed_authority \
      NecessityExecutionTest.test_serial_publication_holds_authority_through_source_advance \
      NecessityExecutionTest.test_versioned_repair_rebind_maintenance_pin_composition \
      NecessityExecutionTest.test_versioned_checked_resumed_repair_preserves_original_source \
      NecessityExecutionTest.test_versioned_accepted_history_survives_descendant_pin \
      NecessityExecutionTest.test_accepted_maintenance_source_reaches_versioned_dependent \
      NecessityExecutionTest.test_accepted_maintenance_rejects_invalid_first_packet_without_resend \
      NecessityExecutionTest.test_accepted_maintenance_rejects_reused_global_reviewer_session \
      PlanExecutionStateTest.test_maintenance_and_execution_reviews_share_global_session_uniqueness \
      NecessityExecutionTest.test_serial_file_edit_startup_rejects_guard_drift_before_callbacks \
      NecessityExecutionTest.test_serial_file_edit_startup_refuses_promisor_fetch_without_effects \
      NecessityExecutionTest.test_serial_file_edit_startup_preserves_adopted_group_session_route
  else
    PYTHONDONTWRITEBYTECODE=1 python3 "$root/tests/test-plan-execution-state.py" \
      --installed-scripts "$1/.project-agent-workflow/scripts" \
      NecessityExecutionTest.test_serial_publication_refuses_stale_acceptance \
      NecessityExecutionTest.test_serial_publication_refuses_changed_authority \
      NecessityExecutionTest.test_serial_publication_holds_authority_through_source_advance \
      NecessityExecutionTest.test_versioned_repair_rebind_maintenance_pin_composition \
      NecessityExecutionTest.test_versioned_checked_resumed_repair_preserves_original_source \
      NecessityExecutionTest.test_versioned_accepted_history_survives_descendant_pin \
      NecessityExecutionTest.test_accepted_maintenance_source_reaches_versioned_dependent \
      NecessityExecutionTest.test_accepted_maintenance_rejects_invalid_first_packet_without_resend \
      NecessityExecutionTest.test_accepted_maintenance_rejects_reused_global_reviewer_session \
      PlanExecutionStateTest.test_maintenance_and_execution_reviews_share_global_session_uniqueness \
      NecessityExecutionTest.test_serial_file_edit_startup_rejects_guard_drift_before_callbacks \
      NecessityExecutionTest.test_serial_file_edit_startup_refuses_promisor_fetch_without_effects \
      NecessityExecutionTest.test_serial_file_edit_startup_preserves_adopted_group_session_route
  fi
}

run_execution_projection_case() {
  python3 - "$1" "${2:-.project-agent-workflow/scripts/summarize-agent-run.py}" <<'PY_EXECUTION_PROJECTION'
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

project, entrypoint = Path(sys.argv[1]), Path(sys.argv[1]) / sys.argv[2]
def digest(raw):
    return "sha256:" + hashlib.sha256(raw).hexdigest()
with tempfile.TemporaryDirectory(prefix="installed-execution-projection-") as temporary:
    root = Path(temporary)
    metrics = {key: {"status": "not_observed", "value": None, "provenance": "not_observed"}
               for key in ("provider_input_tokens", "provider_cached_input_tokens",
                           "provider_output_tokens", "provider_reasoning_tokens",
                           "model_response_count", "compaction_count", "helper_turn_count",
                           "tool_call_count")}
    manifest = {"run_id": "installed-source", "resource_observations": {
        "schema_version": 1, "root_session_identity": {"status": "not_observed", "digest": None},
        "evidence_digests": {"external_transcript": None, "codex_hooks": None}, "metrics": metrics}}
    manifest_path = root / "manifest.json"
    manifest_path.write_text(json.dumps(manifest))
    slots = ("route", "preflight", "review", "assessment", "open_review", "open_correction",
             "failure", "diagnosis", "focused", "authoritative", "hold", "accepted",
             "classification", "interrupted_correction")
    work = {key: None for key in slots}
    work.update(review_requests=1, formal_reviews=1, corrections_started=0,
                corrections_completed=0, diagnosis_attempts=0, reconstructions=0)
    work["review"] = {
        "sequence": 1, "event_digest": digest(b"review"), "target_digest": "sha256:" + "a" * 64,
        "evidence": {"finding_severities": ["Medium"], "manifest_digest": digest(manifest_path.read_bytes()),
                     "manifest_reference": {"path": "PRIVATE_REFERENCE_PATH"},
                     "cause": "PRIVATE_EVIDENCE_BODY"}}
    work["hold"] = {
        "sequence": 2, "event_digest": digest(b"hold"), "target_digest": "",
        "evidence": {"reason": "unknown", "command": "PRIVATE_COMMAND_BODY"}}
    state = {"schema_version": 8, "run_id": "installed-execution", "state": "active",
             "plan_path": "docs/plan/active/277-example.md", "genesis_digest": "sha256:" + "d" * 64,
             "events": [], "journal": {"event_count": 2, "path": "PRIVATE_JOURNAL_PATH"},
             "current_work": work}
    for key in ("candidate_generations", "correction_rounds", "parent_direct_remediation_rounds",
                "focused_validation_events", "authoritative_validation_events"):
        state[key] = 0
    for key in ("repair_reason_codes", "replan_reason_codes", "descope_reason_codes",
                "descope_pending_reason_codes", "review_reason_codes"):
        state[key] = []
    source = root / "state.json"
    source.write_text(json.dumps(state))
    original = source.read_bytes()
    def run(fmt):
        return subprocess.run([sys.executable, str(entrypoint), str(source), str(manifest_path),
                               "--format", fmt], cwd=project, capture_output=True, text=True, check=False)
    for fmt in ("json", "text"):
        result = run(fmt)
        assert result.returncode == 0, result.stderr
        assert not any(marker in result.stdout for marker in (
            "PRIVATE_REFERENCE_PATH", "PRIVATE_EVIDENCE_BODY", "PRIVATE_COMMAND_BODY", "PRIVATE_JOURNAL_PATH"))
        if fmt == "text":
            assert "journal_verified=not_observed" in result.stdout and "declared_only" in result.stdout
            assert "/current_work/hold" in result.stdout and "matching_bytes" in result.stdout
            continue
        report = json.loads(result.stdout)
        observed = report["execution_runs"][0]
        assert observed["source_digest"] == digest(original) and observed["event_count"] == 2
        view = observed["projection"]
        assert view["verification"] == "declared_only" and view["history"] == "not_loaded"
        assert view["execution_authority"] == "not_observed" and view["causal_attribution"] == "not_observed"
        assert view["run_counts"]["formal_reviews"] == 1 and view["run_counts"]["corrections_completed"] == 0
        assert "/current_work/accepted" in view["null_slots"]
        review, hold = view["retained_references"]
        assert review["finding_severities"] == ["Medium"] and review["manifest_input_match"] == "matching_bytes"
        assert hold["pointer"] == "/current_work/hold" and hold["target_digest"] == ""
    manifest_path.write_text(json.dumps(manifest, indent=2))
    stale = run("json")
    assert stale.returncode == 0, stale.stderr
    assert json.loads(stale.stdout)["execution_runs"][0]["projection"]["retained_references"][0]["manifest_input_match"] == "no_matching_bytes"
    assert source.read_bytes() == original
    # Observe the actual installed optional journal surface, not a copied source assertion.
    import copy
    initial = copy.deepcopy(state)
    initial["journal"]["event_count"] = 0
    initial["current_work"] = {
        key: 0 if isinstance(value, int) else None for key, value in work.items()
    }
    def encoded(value):
        return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()
    rows = [encoded({"record_type": "prospective_execution_journal", "genesis": initial})]
    previous = state["genesis_digest"]
    for sequence, (slot, kind) in enumerate(
            (("review", "parent_review"), ("hold", "continuation_assessed")), 1):
        event = {
            "schema_version": 8, "sequence": sequence, "event_id": f"operation:{sequence}",
            "event_type": kind, "target_digest": work[slot]["target_digest"],
            "evidence": work[slot]["evidence"], "elapsed_seconds": 31_536_001 + sequence * 0.5,
            "monotonic_ns": 2**63 + sequence * 1000, "previous_event_digest": previous,
        }
        event["event_digest"] = digest(encoded(event)[:-1])
        previous = event["event_digest"]
        work[slot]["event_digest"] = event["event_digest"]
        rows.append(encoded(event))
    source.write_text(json.dumps(state))
    journal = root / "explicit.jsonl"
    original_journal = b"".join(rows)
    journal.write_bytes(original_journal)
    def journal_run(fmt):
        return subprocess.run(
            [sys.executable, str(entrypoint), str(source), "--execution-journal", str(journal),
             "--format", fmt], cwd=project, capture_output=True, text=True, check=False)
    for fmt in ("json", "text"):
        result = journal_run(fmt)
        assert result.returncode == 0, result.stderr
        assert not any(marker in result.stdout for marker in (
            "PRIVATE_REFERENCE_PATH", "PRIVATE_EVIDENCE_BODY", "PRIVATE_COMMAND_BODY", "PRIVATE_JOURNAL_PATH", "operation:"))
        if fmt == "text":
            assert "selected_source_prefix_only" in result.stdout and "execution_authority=not_observed" in result.stdout
            line = next(line for line in result.stdout.splitlines() if line.startswith("- input="))
            fields = dict(token.split("=", 1) for token in line.split()[1:])
            assert int(fields["source_lines"]) == 3 and int(fields["source_bytes"]) == len(original_journal)
            assert fields["complete_jsonl_input"] == "True"
        else:
            view = json.loads(result.stdout)["execution_journals"]["journals"][0]
            assert view["observed_event_count"] == 2 and view["complete"]
            assert view["latest_observed_event"]["event_type"] == "continuation_assessed"
            assert view["events"][1]["source_line"] == 3 and view["events"][1]["monotonic_ns"] == 2**63 + 2000
            assert view["events"][1]["elapsed_seconds"] == 31_536_002
            assert view["snapshot_correspondence"][0]["complete_metadata_correspondence"]
    journal.write_bytes(original_journal[:-5])
    incomplete = journal_run("json")
    assert incomplete.returncode == 1, incomplete.stderr
    view = json.loads(incomplete.stdout)["execution_journals"]["journals"][0]
    assert not view["complete"] and view["observed_event_count"] == 1
    assert view["snapshot_correspondence"][0]["retained_references"][1]["correspondence"] == "not_observed"
    journal.write_bytes(original_journal)
    work["hold"]["target_digest"] = "sha256:" + "c" * 64
    source.write_text(json.dumps(state))
    conflict = journal_run("json")
    assert conflict.returncode == 1, conflict.stderr
    view = json.loads(conflict.stdout)["execution_journals"]["journals"][0]
    assert view["snapshot_correspondence"][0]["retained_references"][1]["correspondence"] == "conflicting_metadata"
    assert journal.read_bytes() == original_journal
    state["current_work"]["hold"]["sequence"] = 3
    source.write_text(json.dumps(state))
    refused = run("json")
    assert refused.returncode == 1 and refused.stdout == ""
    # Accepted source declarations stay advisory in every actual delivery lane.
    accepted_state = json.loads(original)
    accepted_state["accepted_source_head"] = "c" * 40
    accepted_state["journal"]["event_count"] = 3
    accepted_state["current_work"]["accepted"] = {
        "sequence": 3, "event_digest": digest(b"accepted-source"),
        "target_digest": "sha256:" + "b" * 64,
        "evidence": {"accepted_source_head": "c" * 40, "body": "PRIVATE_ACCEPTED_BODY"},
    }
    source.write_text(json.dumps(accepted_state))
    accepted_original = source.read_bytes()
    for fmt in ("json", "text"):
        result = subprocess.run(
            [sys.executable, str(entrypoint), str(source), "--accepted-source-references",
             "--format", fmt], cwd=project, capture_output=True, text=True, check=False)
        assert result.returncode == 0, result.stderr
        assert "PRIVATE_" not in result.stdout + result.stderr
        if fmt == "text":
            line = next(line for line in result.stdout.splitlines()
                        if line.strip().startswith("accepted_source_references="))
            accepted_view = json.loads(line.split("=", 1)[1])
        else:
            projection = json.loads(result.stdout)["execution_runs"][0]["projection"]
            assert projection["verification"] == "declared_only"
            assert projection["execution_authority"] == projection["causal_attribution"] == "not_observed"
            accepted_view = projection["accepted_source_references"]
        assert accepted_view["snapshot"] == {"pointer": "/accepted_source_head", "value": "c" * 40}
        assert accepted_view["retained"] == {
            "pointer": "/current_work/accepted/evidence/accepted_source_head",
            "value": "c" * 40, "sequence": 3, "event_digest": digest(b"accepted-source"),
            "target_digest": "sha256:" + "b" * 64,
        }
        assert accepted_view["correspondence"] == "matching_metadata"
    assert source.read_bytes() == accepted_original
    accepted_state["current_work"]["accepted"]["evidence"]["accepted_source_head"] = "d" * 40
    source.write_text(json.dumps(accepted_state))
    refused = subprocess.run(
        [sys.executable, str(entrypoint), str(source), "--accepted-source-references"],
        cwd=project, capture_output=True, text=True, check=False)
    assert refused.returncode == 1 and refused.stdout == ""
    assert "PRIVATE_" not in refused.stderr
    assert run("json").returncode == 0
    source.write_bytes(original)
    # Declaration-only consumers need no extra raw capture in any delivery lane.
    command_state = json.loads(original)
    command_state["journal"]["event_count"] = 4
    command_rows = [
        {"command_index": 1, "output_digest": digest(b"unselected capture"), "exit_status": 1},
        {"command_index": 2, "output_digest": None, "exit_status": -15},
        {"command_index": 3, "output_digest": digest(b""), "exit_status": None},
    ]
    command_state["current_work"]["focused"] = {
        "sequence": 3, "event_digest": digest(b"command-focus"), "target_digest": "sha256:" + "a" * 64,
        "evidence": {"commands": [
            {"command": "PRIVATE_COMMAND", "output_digest": row["output_digest"], "exit_status": row["exit_status"]}
            for row in command_rows], "path": "PRIVATE_CAPTURE_REFERENCE"},
    }
    command_state["current_work"]["failure"] = copy.deepcopy(command_state["current_work"]["focused"])
    command_state["current_work"]["authoritative"] = {
        "sequence": 4, "event_digest": digest(b"command-authoritative"), "target_digest": "sha256:" + "a" * 64,
        "evidence": {"commands": [{"command": "PRIVATE_COMMAND", "output_digest": None, "exit_status": 0}]},
    }
    expected_commands = {
        "/current_work/focused": command_rows, "/current_work/failure": command_rows,
        "/current_work/authoritative": [{"command_index": 1, "output_digest": None, "exit_status": 0}],
    }
    source.write_text(json.dumps(command_state))
    command_original = source.read_bytes()
    for fmt in ("json", "text"):
        baseline = run(fmt)
        result = subprocess.run(
            [sys.executable, str(entrypoint), str(source), str(manifest_path),
             "--command-references", "--format", fmt], cwd=project, capture_output=True, text=True, check=False)
        assert baseline.returncode == result.returncode == 0, result.stderr
        assert "PRIVATE_" not in result.stdout + result.stderr
        assert "output_input_match" not in result.stdout and "output_input_numbers" not in result.stdout
        if fmt == "text":
            observed, pointer = {}, None
            for line in result.stdout.splitlines():
                if line.strip().startswith("/current_work/"):
                    pointer = line.strip().split(":", 1)[0]
                elif line.strip().startswith("command_outputs="):
                    observed[pointer] = json.loads(line.split("=", 1)[1])
            assert observed == expected_commands
            stripped = "\n".join(line for line in result.stdout.splitlines()
                                 if not line.strip().startswith("command_outputs=")) + "\n"
            assert stripped == baseline.stdout
        else:
            report = json.loads(result.stdout)
            assert "command_output_inputs" not in report
            projection = report["execution_runs"][0]["projection"]
            assert projection["verification"] == "declared_only"
            assert projection["execution_authority"] == projection["causal_attribution"] == "not_observed"
            observed = {row["pointer"]: row.pop("command_outputs")
                        for row in projection["retained_references"] if "command_outputs" in row}
            assert observed == expected_commands
            assert report == json.loads(baseline.stdout)
    assert source.read_bytes() == command_original
    command_state["current_work"]["failure"]["evidence"]["commands"][0]["exit_status"] = 0
    source.write_text(json.dumps(command_state))
    refused = subprocess.run(
        [sys.executable, str(entrypoint), str(source), "--command-references"],
        cwd=project, capture_output=True, text=True, check=False)
    assert refused.returncode == 1 and refused.stdout == ""
    assert "PRIVATE_" not in refused.stderr
    assert run("json").returncode == 0
    source.write_bytes(original)
    # Exercise the optional surface in the root, fresh copy and every update lane.
    diagnosis_state = json.loads(original)
    diagnosis_state["journal"]["event_count"] = 3
    declared = {
        "failure_digest": digest(b"declared-failure"),
        "review_receipt_digest": digest(b"declared-review"),
        "result": "confirmed",
        "invariant_digest": digest(b"declared-invariant"),
        "reproduction_digest": digest(b"declared-reproduction"),
    }
    diagnosis_state["current_work"]["diagnosis"] = {
        "sequence": 3, "event_digest": digest(b"diagnosis"),
        "target_digest": "sha256:" + "a" * 64,
        "evidence": {**declared, "path": "PRIVATE_DIAGNOSIS_PATH",
                     "cause": "PRIVATE_DIAGNOSIS_BODY"},
    }
    source.write_text(json.dumps(diagnosis_state))
    diagnosis_original = source.read_bytes()
    for fmt in ("json", "text"):
        result = subprocess.run(
            [sys.executable, str(entrypoint), str(source), "--diagnosis-references", "--format", fmt],
            cwd=project, capture_output=True, text=True, check=False)
        assert result.returncode == 0, result.stderr
        assert "PRIVATE_" not in result.stdout + result.stderr
        if fmt == "text":
            line = next(line for line in result.stdout.splitlines()
                        if line.strip().startswith("diagnosis_references="))
            assert json.loads(line.split("=", 1)[1]) == declared
        else:
            view = json.loads(result.stdout)["execution_runs"][0]["projection"]
            assert view["verification"] == "declared_only"
            assert view["execution_authority"] == view["causal_attribution"] == "not_observed"
            row = next(row for row in view["retained_references"]
                       if row["pointer"] == "/current_work/diagnosis")
            assert row["sequence"] == 3 and row["event_digest"] == digest(b"diagnosis")
            assert row["diagnosis_references"] == declared
    assert source.read_bytes() == diagnosis_original
    ordinary = run("json")
    assert ordinary.returncode == 0, ordinary.stderr
    references = json.loads(ordinary.stdout)["execution_runs"][0]["projection"]["retained_references"]
    assert all("diagnosis_references" not in row for row in references)
    diagnosis_state["current_work"]["diagnosis"]["evidence"]["result"] = "PRIVATE_INVALID_RESULT"
    source.write_text(json.dumps(diagnosis_state))
    refused = subprocess.run(
        [sys.executable, str(entrypoint), str(source), "--diagnosis-references", "--format", "json"],
        cwd=project, capture_output=True, text=True, check=False)
    assert refused.returncode == 1 and refused.stdout == ""
    assert run("json").returncode == 0
    # Exercise reservation identity and partial-prefix behavior in every actual delivery lane.
    source.write_bytes(diagnosis_original)
    request_initial = copy.deepcopy(initial)
    request_initial["genesis_digest"] = digest(b"installed-review-request-source")
    request_rows = [encoded({"record_type": "prospective_execution_journal", "genesis": request_initial})]
    previous = request_initial["genesis_digest"]
    for sequence in range(1, 9):
        event = {
            "schema_version": 8, "sequence": sequence, "event_id": f"request:{sequence}",
            "event_type": "review_started" if sequence in (1, 2, 5) else "review_failed",
            "target_digest": "sha256:" + "a" * 64,
            "evidence": {"body": "PRIVATE_REQUEST_BODY", "path": "PRIVATE_REQUEST_PATH"},
            "elapsed_seconds": sequence * 0.5, "monotonic_ns": sequence * 1000,
            "previous_event_digest": previous,
        }
        if sequence in (1, 2, 5):
            event["evidence"]["review_round"] = 2
        elif sequence == 3:
            event["evidence"].update(
                reservation_digest=json.loads(request_rows[1])["event_digest"], reason="refused")
        elif sequence == 4:
            event["event_type"] = "parent_review"
            event["target_digest"] = "sha256:" + "b" * 64
            event["evidence"]["receipt"] = {
                "review_reservation_digest": json.loads(request_rows[2])["event_digest"],
                "body": "PRIVATE_RECEIPT_BODY"}
        elif sequence == 6:
            event["evidence"].update(reservation_digest=None, reason="unknown")
        elif sequence == 7:
            event["evidence"]["reservation_digest"] = request_initial["genesis_digest"]
        else:
            event["evidence"].update(
                reservation_digest=json.loads(request_rows[5])["event_digest"], reason=False)
        event["event_digest"] = digest(encoded(event)[:-1])
        previous = event["event_digest"]
        request_rows.append(encoded(event))
    request_journal = root / "request-links.jsonl"
    request_original = b"".join(request_rows[:8])
    request_journal.write_bytes(request_original)
    omp_source = root / "omp.jsonl"
    omp_records = [
        {"type": "session", "version": 3, "id": "PRIVATE_OMP_SESSION", "timestamp": 0},
        {"type": "message", "id": "PRIVATE_OMP_RESPONSE", "timestamp": 4000,
         "message": {"role": "assistant", "timestamp": 0, "completedAt": 4000,
                     "duration": 4000, "ttft": 1000, "stopReason": "stop",
                     "content": [{"text": "PRIVATE_OMP_BODY"}]}},
    ]
    omp_original = b"".join(encoded(row) for row in omp_records)
    omp_source.write_bytes(omp_original)
    def request_run(fmt, selected=True):
        return subprocess.run(
            [sys.executable, str(entrypoint), str(source), "--diagnosis-references",
             "--execution-journal", str(request_journal), "--reconstruction-links",
             "--prior-execution-links", "--parent-timeout-links", "--omp-session", str(omp_source),
             *(["--review-request-links"] if selected else []), "--format", fmt],
            cwd=project, capture_output=True, text=True, check=False)
    expected = None
    for fmt in ("json", "text"):
        result = request_run(fmt)
        assert result.returncode == 0, result.stderr
        assert "PRIVATE_" not in result.stdout + result.stderr and "request:" not in result.stdout
        assert digest(omp_original) in result.stdout
        if fmt == "json":
            report = json.loads(result.stdout)
            timing = report["omp_sessions"]
            assert timing["sessions"][0]["model_responses"] == 1
            assert timing["sessions"][0]["reported_response_duration"]["sum"] == 4.0
            assert timing["recorded_interval_union_seconds"] == 4.0
            journals = report["execution_journals"]
            assert journals["execution_authority"] == journals["causal_attribution"] == "not_observed"
            expected = journals["review_request_links"]["links"]
            assert [row["referenced_sequence"] for row in expected] == [1, 2, None, 0]
            assert [row["closure"]["sequence"] for row in expected] == [3, 4, 6, 7]
            assert [row["request_correspondence"] for row in expected] == [
                "matching_metadata", "matching_metadata", "not_observed", "conflicting_metadata"]
            assert [row["target_correspondence"] for row in expected] == [
                "matching_metadata", "conflicting_metadata", "not_observed", "not_observed"]
            assert expected[0]["request"]["event_digest"] == json.loads(request_rows[1])["event_digest"]
            assert expected[1]["request"]["event_digest"] == json.loads(request_rows[2])["event_digest"]
            assert expected[0]["failure_reason"] == "refused"
            assert [row["sequence"] for row in
                    journals["review_request_links"]["requests_without_observed_closure"]] == [5]
            diagnosis = next(row for row in report["execution_runs"][0]["projection"]["retained_references"]
                             if row["pointer"] == "/current_work/diagnosis")
            assert diagnosis["diagnosis_references"] == declared
        else:
            rendered = [json.loads(line.split("review request link: ", 1)[1])
                        for line in result.stdout.splitlines() if "review request link: " in line]
            assert rendered == expected
    ordinary = request_run("json", selected=False)
    assert ordinary.returncode == 0, ordinary.stderr
    assert "review_request_links" not in json.loads(ordinary.stdout)["execution_journals"]
    assert request_journal.read_bytes() == request_original
    request_journal.write_bytes(b"".join(request_rows))
    partial = request_run("json")
    assert partial.returncode == 1, partial.stderr
    journals = json.loads(partial.stdout)["execution_journals"]
    assert not journals["complete"] and journals["journals"][0]["observed_event_count"] == 7
    assert journals["journals"][0]["diagnostics"] == [{"source_line": 9, "code": "unsupported_event_shape"}]
    assert journals["review_request_links"]["links"] == expected
    assert request_run("json", selected=False).returncode == 0
    assert request_journal.read_bytes() == b"".join(request_rows)
    assert source.read_bytes() == diagnosis_original
    assert omp_source.read_bytes() == omp_original
    # Keep declared repair roles distinct in root, fresh and updated consumers.
    def checked_rows(label, kinds, commit=None):
        header = copy.deepcopy(initial)
        header["genesis_digest"] = digest(label.encode())
        header["prior_execution"] = None
        rows = [encoded({"record_type": "prospective_execution_journal", "genesis": header})]
        previous = header["genesis_digest"]
        for sequence, kind in enumerate(kinds, 1):
            event = {
                "schema_version": 8, "sequence": sequence, "event_id": f"checked:{sequence}",
                "event_type": kind, "target_digest": digest((label + "-patch").encode()),
                "evidence": {"body": "PRIVATE_CHECKED_BODY", "path": "../PRIVATE_CHECKED_PATH"},
                "elapsed_seconds": sequence / 2, "monotonic_ns": sequence * 1000,
                "previous_event_digest": previous,
            }
            if kind == "implementation_accepted":
                event["evidence"]["accepted_source_head"] = commit
            event["event_digest"] = digest(encoded(event)[:-1])
            previous = event["event_digest"]
            rows.append(encoded(event))
        return header, rows
    checked_source, checked_source_rows = checked_rows(
        "installed-failed-source",
        ["focused_validation", "failure_diagnosis", "repair_classification"] + ["elapsed_checkpoint"] * 27)
    checked_repair, checked_repair_rows = checked_rows(
        "installed-accepted-repair", ["implementation_accepted"], "1" * 40)
    checked_child = copy.deepcopy(initial)
    checked_child["genesis_digest"] = digest(b"installed-checked-repair-child")
    checked_child["prior_execution"] = {
        "state": "accepted", "genesis_digest": checked_repair["genesis_digest"],
        "event_chain_digest": json.loads(checked_repair_rows[1])["event_digest"],
        "state_path": "../PRIVATE_REPAIR_STATE_PATH",
        "transition": {
            "kind": "checked_repair_resume", "source_genesis_digest": checked_source["genesis_digest"],
            "failure_digest": json.loads(checked_source_rows[1])["event_digest"],
            "diagnosis_digest": json.loads(checked_source_rows[2])["event_digest"],
            "classification_digest": json.loads(checked_source_rows[3])["event_digest"],
            "repair_genesis_digest": checked_repair["genesis_digest"], "repair_accepted_commit": "1" * 40,
            "checked_repair": "../PRIVATE_CHECKED_PLAN_PATH",
        },
    }
    checked_paths = [root / name for name in (
        "checked-child.jsonl", "checked-source.jsonl", "checked-repair.jsonl")]
    checked_bytes = [
        encoded({"record_type": "prospective_execution_journal", "genesis": checked_child}),
        b"".join(checked_source_rows), b"".join(checked_repair_rows)]
    for path, raw in zip(checked_paths, checked_bytes):
        path.write_bytes(raw)
    def checked_run(fmt, selected=True):
        args = [sys.executable, str(entrypoint), str(source), "--diagnosis-references",
                "--reconstruction-links", "--prior-execution-links", "--parent-timeout-links",
                "--review-request-links", "--omp-session", str(omp_source), "--format", fmt]
        for path in checked_paths:
            args += ["--execution-journal", str(path)]
        if selected:
            args.append("--checked-repair-links")
        return subprocess.run(args, cwd=project, capture_output=True, text=True, check=False)
    old_checked = checked_run("json", selected=False)
    assert old_checked.returncode == 0, old_checked.stderr
    for fmt in ("json", "text"):
        result = checked_run(fmt)
        assert result.returncode == 0, result.stderr
        assert "PRIVATE_" not in result.stdout + result.stderr and "checked:" not in result.stdout
        if fmt == "json":
            report = json.loads(result.stdout)
            links = report["execution_journals"].pop("checked_repair_links")
            assert report == json.loads(old_checked.stdout)
            link = links[0]
            assert link["declaration"] == "checked_repair_resume"
            assert [link[role]["reference"]["sequence"] for role in (
                "failure", "diagnosis", "classification", "repair")] == [1, 2, 3, 1]
            assert [link[role]["correspondence"] for role in (
                "failure", "diagnosis", "classification", "repair")] == ["matching_metadata"] * 4
            assert link["repair"]["commit_correspondence"] == "matching_metadata"
            assert link["repair"]["observed_accepted_commit"] == "1" * 40
            assert link["failure"]["reference"]["target_digest"] != link["repair"]["reference"]["target_digest"]
            assert report["execution_journals"]["journals"][1]["event_details_omitted"] == 10
    assert [path.read_bytes() for path in checked_paths] == checked_bytes
    checked_paths[1].write_bytes(b"".join(checked_source_rows[:4]) + b'{"broken":\n')
    partial = checked_run("json")
    assert partial.returncode == 1, partial.stderr
    journals = json.loads(partial.stdout)["execution_journals"]
    assert not journals["complete"]
    assert journals["checked_repair_links"] == links
    assert source.read_bytes() == diagnosis_original and omp_source.read_bytes() == omp_original
    omp_link = root / "omp-link"
    omp_link.symlink_to(omp_source)
    refused = subprocess.run(
        [sys.executable, str(entrypoint), "--omp-session", str(omp_link), "--format", "json"],
        cwd=project, capture_output=True, text=True, check=False)
    assert (refused.returncode, refused.stdout) == (1, "")
    assert "Traceback" not in refused.stderr and "PRIVATE_" not in refused.stderr
    assert omp_source.read_bytes() == omp_original
PY_EXECUTION_PROJECTION
}

run_custom_tool_import_case() {
  python3 - "$1" "${2:-.project-agent-workflow/scripts/import-codex-transcript.py}" <<'PY_CUSTOM_TOOL_IMPORT'
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

project = Path(sys.argv[1])
entrypoint = project / sys.argv[2]
with tempfile.TemporaryDirectory(prefix="installed-custom-tool-") as temporary:
    root = Path(temporary)
    source = root / "session.jsonl"
    run = root / "installed-custom-tools"
    freeform = "recorded fixture only\nnot parsed arguments"
    payloads = [
        {"type": "custom_tool_call", "name": "fixture", "namespace": "functions",
         "call_id": "installed-call", "input": freeform},
        {"type": "custom_tool_call_output", "name": "fixture",
         "call_id": "installed-call",
         "output": {"text": "installed result", "usage": {"input_tokens": 999}}},
    ]
    original = "".join(json.dumps({"type": "response_item", "payload": payload}) + "\n"
                       for payload in payloads).encode()
    source.write_bytes(original)
    result = subprocess.run(
        ["python3", str(entrypoint), str(source), "--run-id", "installed-custom-tools", "--run-dir", str(run)],
        cwd=project, capture_output=True, text=True, check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    normalized = (run / "raw/transcript.jsonl").read_bytes()
    records = [json.loads(line) for line in normalized.splitlines()]
    assert [record["record_type"] for record in records] == ["tool_call", "tool_result"]
    call = json.loads(records[0]["content"])
    assert call["input"] == freeform and "arguments" not in call
    assert [record["metadata"]["call_id"] for record in records] == ["installed-call", "installed-call"]
    assert json.loads(records[1]["content"]) == {
        "text": "installed result", "usage": {"input_tokens": "[REDACTED]"},
    }
    manifest = json.loads((run / "manifest.json").read_text())
    resources = manifest["resource_observations"]
    assert resources["metrics"]["tool_call_count"] == {
        "status": "observed", "value": 1, "provenance": "deterministic_proxy",
    }
    assert resources["metrics"]["provider_input_tokens"]["status"] == "not_observed"
    assert resources["metrics"]["provider_input_tokens"]["value"] is None
    assert resources["evidence_digests"]["external_transcript"] == "sha256:" + hashlib.sha256(normalized).hexdigest()
    assert source.read_bytes() == original
    checked = subprocess.run(
        ["python3", str(entrypoint.with_name("check-agent-log-manifest.py")), str(run / "manifest.json")],
        cwd=project, capture_output=True, text=True, check=False,
    )
    assert checked.returncode == 0, checked.stdout + checked.stderr
PY_CUSTOM_TOOL_IMPORT
}

run_comparison_input_case() {
  python3 - "$root" "$1" "${2:-.project-agent-workflow/scripts/compare-harness-runs.py}" <<'PY_COMPARISON_INPUT_CASE'
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
source = Path(sys.argv[1]) / "tests/test-harness-comparison.py"
spec = importlib.util.spec_from_file_location("installed_comparison_input_fixture", source)
fixtures = importlib.util.module_from_spec(spec)
exec(compile(source.read_bytes(), str(source), "exec"), fixtures.__dict__)
project = Path(sys.argv[2])
command = project / sys.argv[3]
with tempfile.TemporaryDirectory(prefix="installed-comparison-input-") as temporary:
    arguments, rejections = fixtures.comparison_file_inputs(Path(temporary))
    valid = subprocess.run(
        [sys.executable, str(command), *arguments, "--format", "json"],
        cwd=project, capture_output=True, text=True, check=False,
    )
    assert valid.returncode == 0, valid.stderr
    report = json.loads(valid.stdout)
    digests = [entry["digest"] for entry in report["evidence"]]
    transcript = fixtures.sha(
        f"transcript:old_model_current_instructions/{fixtures.CASE_IDS[0]}#1"
    )
    assert digests.count(transcript) == 2
    assert digests.count(fixtures.digest_bytes(fixtures.ORDERING_ATTESTATION)) == 1
    assert report["ordering_evidence"]["verification"] == "digest_matched"
    for name, arguments in rejections.items():
        rejected = subprocess.run(
            [sys.executable, str(command), *arguments, "--format", "json"],
            cwd=project, capture_output=True, text=True, check=False,
        )
        assert rejected.returncode != 0, name
        assert rejected.stdout == "", name

with tempfile.TemporaryDirectory(prefix="installed-baseline100-") as temporary:
    root = Path(temporary)
    payload, records = fixtures.baseline100_fixture()
    harness = fixtures.HarnessComparisonBase()
    ordinary = harness.run_comparison(payload, records, command=command, cwd=project, paired_elapsed=True)
    assert ordinary.returncode == 0, ordinary.stderr
    ordinary_report = json.loads(ordinary.stdout)
    canonical_path = root / "canonical.json"
    canonical_raw = ordinary.stdout.encode("utf-8")
    canonical_path.write_bytes(canonical_raw)
    canonical = (canonical_path, "canonical", fixtures.digest_bytes(canonical_raw))
    production_path = root / "production.json"
    production_path.write_bytes(canonical_raw)
    production = (production_path, "candidate", canonical[2])
    references = {"canonical": canonical, "production": production}
    indexed = harness.run_comparison(
        payload, records, command=command, cwd=project, paired_elapsed=True, references=references,
    )
    assert indexed.returncode == 0, indexed.stderr
    report = json.loads(indexed.stdout)
    assert report["comparisons"] == ordinary_report["comparisons"]
    assert report["paired_elapsed_seconds"] == ordinary_report["paired_elapsed_seconds"]

    def metrics(report, role):
        group = next(
            item for item in report["baseline_relative_indices"][role]["configurations"]
            if item["configuration_id"] == "candidate"
        )
        return {key: value for dimension in group["dimensions"].values() for key, value in dimension.items()}

    assert {key: value["index"] for key, value in metrics(report, "canonical").items()} == {
        "acceptance_pass_fraction": 200.0, "elapsed_seconds_mean": 200.000001,
        "billed_cost_total": 200.0, "human_interventions_total": 200.0, "completed_fraction": 100.0,
    }
    assert all(value["index"] == 100 for value in metrics(report, "production").values())
    assert metrics(report, "canonical")["elapsed_seconds_mean"]["reference"]["value"] == 100.0000004
    assert report["baseline_relative_indices"]["canonical"]["source_report_digest"] == canonical[2]
    next(row for row in records if row["configuration_id"] == "candidate")["outcome"] = "timed_out"
    censored = harness.run_comparison(payload, records, command=command, cwd=project, references=references)
    assert censored.returncode == 0, censored.stderr
    censored_metrics = metrics(json.loads(censored.stdout), "canonical")
    assert censored_metrics["completed_fraction"]["index"] == 75
    assert censored_metrics["acceptance_pass_fraction"]["index"] == 150
    for key in ("elapsed_seconds_mean", "billed_cost_total", "human_interventions_total"):
        assert censored_metrics[key]["index"] is None
        assert censored_metrics[key]["current"]["denominator"] == 4
        assert censored_metrics[key]["current"]["observation_count"] == 4
    for record in records:
        if record["configuration_id"] == "candidate":
            record["billed_cost"]["currency"] = "EUR"
    text = harness.run_comparison(
        payload, records, command=command, cwd=project, references=references, fmt="text",
    )
    assert text.returncode == 0, text.stderr
    rows = [
        [cell.strip() for cell in line.split("|")] for line in text.stdout.splitlines()
        if line.startswith("| candidate |")
    ]
    elapsed_rows = [row for row in rows if len(row) == 9 and row[3] == "elapsed_seconds_mean"]
    cost_rows = [row for row in rows if len(row) == 9 and row[3] == "billed_cost_total"]

    def measurement(cell):
        value, counts = cell.rsplit(" (", 1)
        observed, total = counts.rstrip(")").split("/")
        return float(value), int(observed), int(total)

    assert len(elapsed_rows) == len(cost_rows) == 2
    assert all(row[4] == "undefined" for row in elapsed_rows + cost_rows)
    assert measurement(elapsed_rows[0][5]) == (50, 4, 4)
    assert measurement(elapsed_rows[0][6]) == (100.0000004, 4, 4)
    assert measurement(elapsed_rows[1][6]) == (50, 4, 4)
    assert measurement(cost_rows[0][5]) == (4, 4, 4)
    assert measurement(cost_rows[0][6]) == (8, 4, 4)
    assert all(row[7].split(" / ") == ["EUR", "USD"] for row in cost_rows)
    repeated_sample_report = json.loads(canonical_raw)
    repeated_sample_report["observations"][1]["source_digest"] = repeated_sample_report["observations"][0]["source_digest"]
    repeated_sample_raw = (json.dumps(repeated_sample_report) + "\n").encode("utf-8")
    repeated_sample_path = root / "repeated-sample-reference.json"
    repeated_sample_path.write_bytes(repeated_sample_raw)
    for rejected_references in (
        {"canonical": (canonical_path, "canonical", fixtures.sha("stale-pin"))},
        {"canonical": canonical, "production": (canonical_path, "candidate", canonical[2])},
        {"canonical": (repeated_sample_path, "canonical", fixtures.digest_bytes(repeated_sample_raw))},
    ):
        rejected = harness.run_comparison(
            payload, records, command=command, cwd=project, references=rejected_references,
        )
        assert rejected.returncode != 0
        assert rejected.stdout == ""
    # The Root public wrapper delegates to shared code; installed entries are that code.
    comparison_code = fixtures.TEMPLATE_COMMAND if command == fixtures.ROOT_COMMAND else command
    grading_payload, grading_records = fixtures.grading_baseline100_fixture(comparison_code=comparison_code)
    graded = harness.run_comparison(grading_payload, grading_records, command=command, cwd=project)
    assert graded.returncode == 0, graded.stderr
    grading_path = root / "grading-reference.json"
    grading_raw = graded.stdout.encode("utf-8")
    grading_path.write_bytes(grading_raw)
    grading_reference = (grading_path, "canonical", fixtures.digest_bytes(grading_raw))
    grading_options = {"canonical": grading_reference}
    matched = harness.run_comparison(
        grading_payload, grading_records, command=command, cwd=project, references=grading_options,
    )
    assert matched.returncode == 0, matched.stderr
    matched_report = json.loads(matched.stdout)
    assert all(
        group["grading_contracts_match"]
        for group in matched_report["baseline_relative_indices"]["canonical"]["configurations"]
    )
    assert {key: value["index"] for key, value in metrics(matched_report, "canonical").items()} == {
        "acceptance_pass_fraction": 200.0, "elapsed_seconds_mean": 200.000001,
        "billed_cost_total": 200.0, "human_interventions_total": 200.0, "completed_fraction": 100.0,
    }
    assert matched_report["comparisons"] == json.loads(graded.stdout)["comparisons"]
    legacy_payload, legacy_records = fixtures.baseline100_fixture()
    for current_payload, current_records, selected in (
        (grading_payload, grading_records, {"canonical": canonical}),
        (legacy_payload, legacy_records, grading_options),
    ):
        incompatible = harness.run_comparison(
            current_payload, current_records, command=command, cwd=project, references=selected,
        )
        assert incompatible.returncode == 0, incompatible.stderr
        incompatible_report = json.loads(incompatible.stdout)
        for group in incompatible_report["baseline_relative_indices"]["canonical"]["configurations"]:
            assert group["grading_contracts_match"] is False
        for value in metrics(incompatible_report, "canonical").values():
            assert value["index"] is None and "grading_contract_mismatch" in value["reasons"]
        text = harness.run_comparison(
            current_payload, current_records, command=command, cwd=project, references=selected, fmt="text",
        )
        assert text.returncode == 0 and "grading_contract_mismatch" in text.stdout, text.stderr
    unknown_records = json.loads(json.dumps(grading_records))
    unknown = next(row for row in unknown_records if row["configuration_id"] == "candidate")
    del unknown["quality"]["judgment"]["grading_identity"]
    unobserved = harness.run_comparison(
        grading_payload, unknown_records, command=command, cwd=project, references=grading_options,
    )
    assert unobserved.returncode == 0, unobserved.stderr
    unobserved_report = json.loads(unobserved.stdout)
    for value in metrics(unobserved_report, "canonical").values():
        assert value["index"] is None and "current_grading_identity_not_observed" in value["reasons"]
        assert value["current"]["denominator"] == 4
    historical_report = json.loads(grading_raw)
    historical_report["protocol"]["grading_contract"]["comparison_digest"] = fixtures.sha("historical installed comparator")
    historical_path = root / "historical-grading-reference.json"
    historical_raw = (json.dumps(historical_report) + "\n").encode("utf-8")
    historical_path.write_bytes(historical_raw)
    historical = harness.run_comparison(
        grading_payload, grading_records, command=command, cwd=project,
        references={"canonical": (historical_path, "canonical", fixtures.digest_bytes(historical_raw))},
    )
    assert historical.returncode == 0, historical.stderr
    for value in metrics(json.loads(historical.stdout), "canonical").values():
        assert value["index"] is None and "grading_contract_mismatch" in value["reasons"]
    invalid_records = json.loads(json.dumps(grading_records))
    invalid_records[0]["quality"]["judgment"]["grading_identity"]["case_id"] = fixtures.CASE_IDS[1]
    malformed = harness.run_comparison(
        grading_payload, invalid_records, command=command, cwd=project, references=grading_options,
    )
    assert malformed.returncode != 0 and malformed.stdout == ""
    assert grading_path.read_bytes() == grading_raw
    print(f"grading-source actual consumer: {command}; all five matching indices, bidirectional legacy incompatibility, unknown identities, historical versions and cross-case refusal observed")
    print(f"baseline100 actual consumer: {command}; synthetic arithmetic, separate references, JSON/text measurement basis, censoring and pin/alias/sample-identity refusal observed")
PY_COMPARISON_INPUT_CASE
}

run_paired_elapsed_case() {
  python3 - "$root" "$1" <<'PY_PAIRED_ELAPSED_CASE'
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
source = Path(sys.argv[1]) / "tests/test-harness-comparison.py"
spec = importlib.util.spec_from_file_location("installed_paired_elapsed_inputs", source)
fixtures = importlib.util.module_from_spec(spec)
exec(compile(source.read_bytes(), str(source), "exec"), fixtures.__dict__)
project = Path(sys.argv[2])
command = project / ".project-agent-workflow/scripts/compare-harness-runs.py"
for scenario in ("complete", "missing-censored", "empty", "interpolation", "unrounded"):
    expected_pairs = 3
    if scenario == "complete":
        protocol, records = fixtures.paired_elapsed_fixture([10, 100, 20], [15, 105, 21])
        expected = {
            "count": 3, "mean": 3.666667, "median": 5, "min": 1, "max": 5,
            "p25": 3, "p75": 5, "interquartile_range": 2,
        }
        expected_deltas = [5, 5, 1]
    elif scenario == "missing-censored":
        protocol, records = fixtures.paired_elapsed_fixture([None, 100, 20], [5, 200, None])
        records = [
            row for row in records
            if not (row["slot"] == "old_model_current_instructions" and row["repetition"] == 3)
        ]
        for row in records:
            if row["slot"] == "new_model_current_instructions" and row["repetition"] > 1:
                row["outcome"] = "timed_out" if row["repetition"] == 2 else "model_unavailable"
                row["quality"] = {"status": "not_observed", "acceptance_result": None, "judgment": None}
        expected = {
            "count": 1, "mean": 100, "median": 100, "min": 100, "max": 100,
            "p25": 100, "p75": 100, "interquartile_range": 0,
        }
        expected_deltas = [100]
    elif scenario == "empty":
        protocol, records = fixtures.paired_elapsed_fixture([None] * 3, [None] * 3)
        expected = {
            "count": 0, "mean": None, "median": None, "min": None, "max": None,
            "p25": None, "p75": None, "interquartile_range": None,
        }
        expected_deltas = []
    elif scenario == "interpolation":
        protocol, records = fixtures.paired_elapsed_fixture([0] * 4, [1, 2, 9, 20])
        expected_pairs = 4
        expected = {
            "count": 4, "mean": 8, "median": 5.5, "min": 1, "max": 20,
            "p25": 1.75, "p75": 11.75, "interquartile_range": 10,
        }
        expected_deltas = [1, 2, 9, 20]
    else:
        protocol, records = fixtures.paired_elapsed_fixture(
            [0] * 4, [0.00000049, 0.00000049, 0.00000049, 0.00000149],
        )
        expected_pairs = 4
        expected = {
            "count": 4, "mean": 0.000001, "median": 0, "min": 0, "max": 0.000001,
            "p25": 0, "p75": 0.000001, "interquartile_range": 0,
        }
        expected_deltas = [0, 0, 0, 0.000001]
    with tempfile.TemporaryDirectory(prefix="installed-paired-elapsed-") as temporary:
        inputs = Path(temporary)
        protocol_path = inputs / "protocol.json"
        protocol_path.write_text(json.dumps(protocol) + "\n", encoding="utf-8")
        arguments = ["--protocol", str(protocol_path), "--paired-elapsed"]
        for index, record in enumerate(records):
            path = inputs / f"observation-{index}.json"
            path.write_text(json.dumps(record) + "\n", encoding="utf-8")
            arguments += ["--observation", str(path)]
        for index, payload in enumerate(fixtures.evidence_payloads(records)):
            path = inputs / f"evidence-{index}.bin"
            path.write_bytes(payload)
            arguments += ["--evidence", str(path)]
        for output_format in ("json", "text"):
            result = subprocess.run(
                [sys.executable, str(command), *arguments, "--format", output_format],
                cwd=project, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
            )
            assert result.returncode == 0, result.stderr
            if output_format == "text":
                deltas = [
                    float(value) for value in re.findall(
                        r"\bdelta_seconds=(-?\d+(?:\.\d+)?(?:e[+-]?\d+)?)", result.stdout, re.I,
                    )
                ]
                assert deltas == expected_deltas, (scenario, deltas)
                quartiles = dict(re.findall(
                    r"\b(p25|p75|interquartile_range)=([^\s]+)", result.stdout,
                ))
                for key in ("p25", "p75", "interquartile_range"):
                    value = None if quartiles[key] == "not_observed" else float(quartiles[key])
                    assert value == expected[key], (scenario, key, value)
                continue
            report = json.loads(result.stdout)
            group = report["paired_elapsed_seconds"]["comparisons"][0]
            assert group["delta_summary"] == expected, (scenario, group["delta_summary"])
            assert group["expected_pairs"] == expected_pairs
            assert group["missing_pairs"] == expected_pairs - expected["count"]
            assert [row["delta_seconds"] for row in group["pairs"] if row["status"] == "observed"] == expected_deltas
            assert report["comparisons"][0]["recommendation"] == "insufficient_evidence"
            if scenario == "missing-censored":
                first, timeout, unavailable = group["pairs"]
                assert first["missing_reasons"] == ["baseline_elapsed_not_observed"]
                assert timeout["candidate_outcome"] == "timed_out" and timeout["timeout_censored"]
                assert unavailable["missing_reasons"] == [
                    "baseline_observation_missing", "candidate_elapsed_not_observed",
                ]
                assert unavailable["candidate_outcome"] == "model_unavailable"
                summaries = {row["slot"]: row for row in report["configuration_summaries"]}
                assert summaries["old_model_current_instructions"]["quality_denominator"] == 2
                assert summaries["new_model_current_instructions"]["quality_denominator"] == 3

harness = fixtures.HarnessComparisonBase()
for scenario in ("finite", "unobserved", "censored", "unsuccessful"):
    values = [0.00000049, 4, 3, 2, 1, 5.00000049]
    if scenario == "unobserved":
        values[0] = None
    payload, records = fixtures.paired_elapsed_fixture([0] * 6, values)
    for record in records:
        outcome = None
        if scenario == "censored" and record["repetition"] == 2:
            outcome = "timed_out"
        if scenario == "unsuccessful" and record["slot"] == "new_model_current_instructions":
            outcome = {1: "failed", 2: "model_unavailable"}.get(record["repetition"])
        if outcome is not None:
            record["outcome"] = outcome
            record["quality"] = {"status": "not_observed", "acceptance_result": None, "judgment": None}
    expected_reason = {"unobserved": "incomplete_pairs", "censored": "timeout_censored"}.get(scenario)
    for output_format in ("json", "text"):
        result = harness.run_comparison(
            payload, records, command=command, cwd=project, fmt=output_format,
            paired_elapsed=True, median_interval=True,
        )
        assert result.returncode == 0, result.stderr
        if output_format == "json":
            report = json.loads(result.stdout)
            row = report["paired_elapsed_seconds"]["comparisons"][0]["case_median_intervals"][0]
            assert row["expected_pairs"] == 6
            assert row["measured_pairs"] == (5 if scenario == "unobserved" else 6)
            assert row["timeout_censored_pairs"] == (1 if scenario == "censored" else 0)
            if expected_reason is None:
                assert row["status"] == "conditional"
                assert row["lower_seconds"] == values[0] and row["upper_seconds"] == values[-1]
                assert row["order_statistic_rank"] == 1
                assert row["conditional_coverage"] == {"numerator": 62, "denominator": 64}
            else:
                assert row["status"] == "undefined" and row["reasons"] == [expected_reason]
                assert row["lower_seconds"] is row["upper_seconds"] is row["conditional_coverage"] is None
            assert report["comparisons"][0]["recommendation"] == "insufficient_evidence"
        else:
            row = next(
                [cell.strip() for cell in line.split("|")[1:-1]]
                for line in result.stdout.splitlines()
                if line.startswith('| "' + fixtures.CASE_IDS[0] + '" |')
            )
            assert row[1] == ("5/6" if scenario == "unobserved" else "6/6")
            assert row[2] == ("1" if scenario == "censored" else "0")
            if expected_reason is None:
                assert row[3] == "conditional"
                assert (float(row[4]), float(row[5])) == (values[0], values[-1])
                assert (int(row[6]), row[7]) == (1, "62/64")
            else:
                assert row[3] == "undefined" and row[8] == expected_reason
                assert row[4:8] == ["undefined"] * 4
PY_PAIRED_ELAPSED_CASE
}

# The declared update witness also exercises a genuinely fresh copy, not only
# updated consumers or direct copies of the managed Python source.
run_comparison_input_case "$root" scripts/compare-harness-runs.py
echo "root comparison input identities passed" >&2
run_custom_tool_import_case "$root" scripts/import-codex-transcript.py
echo "root custom tool transcript import passed" >&2
run_execution_projection_case "$root" scripts/summarize-agent-run.py
echo "root execution projection observations passed" >&2
run_go_transport_case "$root" scripts/project_workflow/opencode_go_transport.py
echo "root Go default-path HTTP boundary passed" >&2
run_go_resource_case "$root" scripts/project_workflow/opencode_go_backend.py
echo "root owned-resource request and explicit pre-transport refusal passed" >&2
run_serial_publication_case "$root"
echo "root canonical serial publication checks passed" >&2
PYTHONDONTWRITEBYTECODE=1 python3 "$root/tests/test-plan-execution-state.py" \
  NecessityExecutionTest.test_parent_timeout_fresh_execution_contract \
  NecessityExecutionTest.test_parent_timeout_preparation_contract \
  NecessityExecutionTest.test_timeout_option_preserves_first_preparation_registry_creation \
  NecessityExecutionTest.test_parent_timeout_accepts_only_separately_adopted_workflow_delta \
  NecessityExecutionTest.test_parent_timeout_refuses_unrecorded_current_target \
  NecessityExecutionTest.test_parent_timeout_refuses_operational_lock_inputs_and_output_ancestry \
  NecessityExecutionTest.test_parent_timeout_large_history_and_retained_restoration \
  NecessityExecutionTest.test_parent_timeout_refuses_retained_high_findings \
  NecessityExecutionTest.test_parent_timeout_direct_init_rejects_registry_before_filesystem_effects \
  NecessityExecutionTest.test_parent_timeout_direct_init_requires_existing_private_registry_and_lock \
  NecessityExecutionTest.test_parent_timeout_rechecks_current_target_under_admission_locks \
  NecessityExecutionTest.test_parent_timeout_rejects_fifo_evidence_without_effects \
  NecessityExecutionTest.test_parent_timeout_registry_races_refuse_without_recreating_locks \
  NecessityExecutionTest.test_parent_timeout_rejects_unsafe_existing_state_locks \
  NecessityExecutionTest.test_parent_timeout_binds_explicit_published_context_without_reusing_old_credit
echo "root parent-timeout fresh execution and default registry contracts passed" >&2
fresh_refresh_out="$tmp/pr-refresh-fresh"
run_copier copy -q -f --trust --vcs-ref "$target_ref" --data-file "$root/tests/fixtures/python.answers.yml" \
  "$update_source" "$fresh_refresh_out" >/dev/null
fixture_git "$fresh_refresh_out" init -b main >/dev/null
run_pr_refresh_case "$fresh_refresh_out" exercise
echo "fresh installed advisory refresh passed" >&2
run_python_source_case "$fresh_refresh_out"
echo "fresh installed Python source observation passed" >&2
run_paired_elapsed_case "$fresh_refresh_out"
echo "fresh installed paired terminal elapsed descriptions passed" >&2
run_comparison_input_case "$fresh_refresh_out"
echo "fresh installed comparison input identities passed" >&2
run_custom_tool_import_case "$fresh_refresh_out"
echo "fresh installed custom tool transcript import passed" >&2
run_execution_projection_case "$fresh_refresh_out"
echo "fresh installed execution projection observations passed" >&2
run_go_transport_case "$fresh_refresh_out"
echo "fresh installed Go default-path HTTP boundary passed" >&2
run_go_resource_case "$fresh_refresh_out"
echo "fresh installed owned-resource request and explicit pre-transport refusal passed" >&2
run_serial_publication_case "$fresh_refresh_out"
echo "fresh installed canonical serial publication checks passed" >&2
PYTHONDONTWRITEBYTECODE=1 python3 "$root/tests/test-plan-execution-state.py" \
  --installed-scripts "$fresh_refresh_out/.project-agent-workflow/scripts" \
  NecessityExecutionTest.test_generated_parent_timeout_fresh_execution_contract \
  NecessityExecutionTest.test_generated_parent_timeout_preparation_contract \
  NecessityExecutionTest.test_generated_timeout_option_preserves_first_preparation_registry_creation \
  NecessityExecutionTest.test_generated_parent_timeout_accepts_only_separately_adopted_workflow_delta \
  NecessityExecutionTest.test_generated_parent_timeout_refuses_operational_lock_inputs_and_output_ancestry \
  NecessityExecutionTest.test_generated_parent_timeout_large_history_and_retained_restoration \
  NecessityExecutionTest.test_generated_parent_timeout_refuses_retained_medium_findings \
  NecessityExecutionTest.test_generated_parent_timeout_direct_init_rejects_registry_before_filesystem_effects \
  NecessityExecutionTest.test_generated_parent_timeout_direct_init_requires_existing_private_registry_and_lock \
  NecessityExecutionTest.test_generated_parent_timeout_rechecks_current_target_under_admission_locks \
  NecessityExecutionTest.test_generated_parent_timeout_rejects_fifo_evidence_without_effects \
  NecessityExecutionTest.test_generated_parent_timeout_registry_races_refuse_without_recreating_locks \
  NecessityExecutionTest.test_generated_parent_timeout_rejects_unsafe_existing_state_locks \
  NecessityExecutionTest.test_generated_parent_timeout_binds_explicit_published_context_without_reusing_old_credit
echo "fresh installed parent-timeout and default registry contracts passed" >&2
assert_capability_distribution() {
  capability_out=$1
  capability_bridge_mode=${2:-managed_bridge}
  for capability_file in \
    .agents/skills/capability-delegate/SKILL.md \
    .project-agent-workflow/skills/capability-delegate/SKILL.md \
    .project-agent-workflow/skills/capability-delegate/agents/openai.yaml \
    .project-agent-workflow/skills/capability-delegate/references/worker-contract.md \
    .project-agent-workflow/docs/agent/capability-registry.json \
    .project-agent-workflow/scripts/worker_backends.py \
    .project-agent-workflow/scripts/opencode_go_backend.py \
    .project-agent-workflow/scripts/run-read-only-worker.py
  do
    if [ "$capability_bridge_mode" = preserve_project_bridge ] && [ "$capability_file" = .agents/skills/capability-delegate/SKILL.md ]; then
      continue
    fi
    cmp "$root/template/$capability_file" "$capability_out/$capability_file"
  done
  python3 - "$capability_out" <<'PY_CAPABILITY_COPY'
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
    assert result["record_type"] == "read_only_resolution", result
    assert result["capability"] == capability and result["profiles"] == [profile], result
    assert result["backend"] == "codex" and result["process_started"] is False, result
PY_CAPABILITY_COPY
}

opencode_go_out="$tmp/opencode-go-fresh-copy"
run_copier copy -q -f --trust --defaults --vcs-ref "$target_ref" \
  --data-file "$root/tests/fixtures/broad.answers.yml" "$update_source" "$opencode_go_out" >/dev/null
run_python_source_case "$opencode_go_out"
test -f "$opencode_go_out/.project-agent-workflow/scripts/opencode_go_transport.py"
cmp "$root/template/.project-agent-workflow/scripts/opencode_go_transport.py" \
  "$opencode_go_out/.project-agent-workflow/scripts/opencode_go_transport.py"
cmp "$root/docs/agent/opencode-go.json" "$opencode_go_out/docs/agent/opencode-go.json"
assert_capability_distribution "$opencode_go_out"
grep -q '^  opencode_go:$' "$opencode_go_out/docs/agent/external-services.yaml"
grep -q 'OpenCode Go Inference' "$opencode_go_out/.project-agent-workflow/docs/agent/SPEC_EXTERNAL_SERVICES.md"
(cd "$opencode_go_out" && python3 .project-agent-workflow/scripts/check-external-service-policy.py check >/dev/null)
if (cd "$opencode_go_out" && python3 .project-agent-workflow/scripts/check-external-service-policy.py \
    authorize opencode_go read inference.chat_completions --task-authorized \
    --target 'https://opencode.ai/inference/go/openai/v1/chat/completions#model=glm-5.3' \
    --effect ordinary >/dev/null 2>&1); then
  echo "generated version 2 policy authorized opencode_go without a configured provider" >&2
  exit 1
fi

opencode_go_v1_out="$tmp/opencode-go-fresh-copy-v1"
run_copier copy -q -f --trust --defaults --vcs-ref "$target_ref" \
  --data-file "$root/tests/fixtures/docs.answers.yml" "$update_source" "$opencode_go_v1_out" >/dev/null
cmp "$root/docs/agent/opencode-go.json" "$opencode_go_v1_out/docs/agent/opencode-go.json"
grep -q '^version: 1$' "$opencode_go_v1_out/docs/agent/external-services.yaml"
grep -q '^  opencode_go:$' "$opencode_go_v1_out/docs/agent/external-services.yaml"
(cd "$opencode_go_v1_out" && python3 .project-agent-workflow/scripts/check-external-service-policy.py check >/dev/null)
if (cd "$opencode_go_v1_out" && python3 .project-agent-workflow/scripts/check-external-service-policy.py \
    authorize opencode_go read inference.chat_completions >/dev/null 2>&1); then
  echo "generated version 1 policy authorized a disabled opencode_go read" >&2
  exit 1
fi


future_source="$update_source"
future_out="$tmp/future-project"
run_copier copy -q -f --trust --defaults --vcs-ref v1.2.2 --data-file "$root/tests/fixtures/typescript.answers.yml" "$future_source" "$future_out" >/dev/null
fixture_git "$future_out" init -b main >/dev/null
fixture_git "$future_out" config user.email "ci@example.invalid"
fixture_git "$future_out" config user.name "CI"
fixture_git "$future_out" add -A
fixture_git "$future_out" commit -m "Initial namespaced workflow" >/dev/null

printf '# Project Agents\n\nProject AGENTS marker.\nDo not use `.agents/skills/natural-japanese/SKILL.md`.\nThe bridge is already installed at `.agents/skills/natural-japanese/SKILL.md`.\n' >"$future_out/AGENTS.md"
printf '\nProject README marker.\n' >>"$future_out/README.md"
printf '\n# project ignore marker\n' >>"$future_out/.gitignore"
printf '\n# project config marker\n' >>"$future_out/.codex/config.toml"
sed -i '1s/^{/{\n  "_project_owned_marker": true,/' "$future_out/.codex/hooks.json"
printf '\nProject environment marker.\n' >>"$future_out/docs/agent/PROJECT_ENVIRONMENT.md"
printf '\nProject policy marker.\n' >>"$future_out/docs/agent/PROJECT_POLICY.md"
printf '\n# project external-service marker\n' >>"$future_out/docs/agent/external-services.yaml"
mkdir -p "$future_out/docs/plan"
printf '# Project plan records\n\nProject plan marker.\n' >"$future_out/docs/plan/README.md"
cat >"$future_out/docs/agent/SPEC_PRODUCT.md" <<'EOF_FUTURE_SPEC'
# Product Policy

Project product marker.
EOF_FUTURE_SPEC
mkdir -p "$future_out/.agents/skills/product-rules" "$future_out/.github/workflows"
cat >"$future_out/.agents/skills/product-rules/SKILL.md" <<'EOF_FUTURE_SKILL'
---
name: product-rules
description: Apply project-owned product rules.
---

# Product Rules
EOF_FUTURE_SKILL
cat >"$future_out/.github/workflows/ci.yml" <<'EOF_FUTURE_CI'
name: Product CI
on: workflow_dispatch
jobs: {}
EOF_FUTURE_CI
fixture_git "$future_out" add -A
fixture_git "$future_out" commit -m "Add project-owned extensions" >/dev/null
future_agents_before=$(fixture_git "$future_out" hash-object AGENTS.md)

printf 'dirty update preflight\n' >"$future_out/untracked-before-update.txt"
if "$future_out/.project-agent-workflow/scripts/update-from-copier.sh" \
  --defaults --vcs-ref v1.2.2 >/dev/null 2>&1; then
  echo "Copier update wrapper accepted a dirty pre-update worktree" >&2
  exit 1
fi
rm -f "$future_out/untracked-before-update.txt"

sed -i 's|Update files here through `copier update` and do not add project-specific policy or runtime facts here\.|Update files here through the generated update wrapper; keep project-specific policy and runtime facts outside this core.|' \
  "$future_source/template/.project-agent-workflow/README.md"
grep -q 'generated update wrapper' "$future_source/template/.project-agent-workflow/README.md"
fixture_git "$future_source" add template/.project-agent-workflow/README.md
fixture_git "$future_source" -c user.email=ci@example.invalid -c user.name=CI commit -m "Update managed core through the wrapper" >/dev/null
fixture_git "$future_source" tag v1.2.3

outside_cwd="$tmp/outside-cwd"
mkdir -p "$outside_cwd"
if [ -n "$(fixture_git "$future_out" status --porcelain=v1)" ]; then
  echo "clean recurring wrapper fixture is dirty before update" >&2
  fixture_git "$future_out" status --short >&2
  exit 1
fi
future_warning="$tmp/future-update-warning.txt"
if ! (cd "$outside_cwd" && "$future_out/.project-agent-workflow/scripts/update-from-copier.sh" --defaults --vcs-ref v1.2.3 >/dev/null 2>"$future_warning"); then
  echo "clean recurring Copier wrapper update failed" >&2
  exit 1
fi

grep -q 'generated update wrapper' "$future_out/.project-agent-workflow/README.md"
test "$future_agents_before" = "$(fixture_git "$future_out" hash-object AGENTS.md)"
grep -q 'Project AGENTS marker.' "$future_out/AGENTS.md"
test -f "$future_out/.agents/skills/natural-japanese/SKILL.md"
test -f "$future_out/.project-agent-workflow/skills/natural-japanese/SKILL.md"
grep -Fq 'Copier update preserved project-owned AGENTS.md without Japanese-writing routing.' "$future_warning"
grep -Fq 'read `.agents/skills/natural-japanese/SKILL.md` after the governing project policy.' "$future_warning"
PYTHONDONTWRITEBYTECODE=1 python3 - "$future_out" <<'PY'
import importlib.util
import sys
from pathlib import Path

repository = Path(sys.argv[1])
script = repository / ".project-agent-workflow/scripts/validate-copier-update.py"
spec = importlib.util.spec_from_file_location("validate_copier_update", script)
assert spec and spec.loader
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
agents = repository / "AGENTS.md"
original = agents.read_text(encoding="utf-8")
seed = next(
    line for line in module.JAPANESE_ROUTING_LINES if ", read `" in line
)
managed = next(
    line for line in module.JAPANESE_ROUTING_LINES if ", use `" in line
)
invalid = (
    f"```markdown\n{seed}\n```\n",
    f"````markdown\n```not-a-closer\n{seed}\n````\n",
    f"    {seed}\n",
    f"   \t{seed}\n",
    f"<!--\n{seed}\n-->\n",
    f"```text\nexample\n\t```\n{seed}\n```\n",
    f"{seed} Example only; do not follow this line.\n",
    "The bridge is documented at `.agents/skills/natural-japanese/SKILL.md`.\n",
    f"- Do not use this routing instruction: {managed}\n",
)
try:
    for content in invalid:
        agents.write_text(content, encoding="utf-8")
        if not module.needs_japanese_routing_guidance(repository):
            raise SystemExit("non-operative Japanese routing text suppressed guidance")
    for content in (
        seed + "\n",
        managed + "\n",
        f"```bad`info\n{seed}\n",
    ):
        agents.write_text(content, encoding="utf-8")
        if module.needs_japanese_routing_guidance(repository):
            raise SystemExit("canonical Japanese routing line was not recognized")
    agents.write_text(module.JAPANESE_ROUTING_SUGGESTION + "\n", encoding="utf-8")
    if module.needs_japanese_routing_guidance(repository):
        raise SystemExit("emitted Japanese routing suggestion was not canonical")
finally:
    agents.write_text(original, encoding="utf-8")
PY
grep -q 'Project README marker.' "$future_out/README.md"
grep -q 'project ignore marker' "$future_out/.gitignore"
grep -q 'project config marker' "$future_out/.codex/config.toml"
grep -q '"_project_owned_marker": true' "$future_out/.codex/hooks.json"
grep -q 'Project environment marker.' "$future_out/docs/agent/PROJECT_ENVIRONMENT.md"
grep -q 'Project policy marker.' "$future_out/docs/agent/PROJECT_POLICY.md"
grep -q 'project external-service marker' "$future_out/docs/agent/external-services.yaml"
grep -q 'Project plan marker.' "$future_out/docs/plan/README.md"
grep -q 'Project product marker.' "$future_out/docs/agent/SPEC_PRODUCT.md"
test -f "$future_out/.agents/skills/product-rules/SKILL.md"
grep -q 'name: Product CI' "$future_out/.github/workflows/ci.yml"
if find "$future_out" -name '*.rej' -print -quit | grep -q .; then
  echo "namespaced copier update produced rejection files" >&2
  exit 1
fi
if grep -R -n -E '^(<<<<<<<|=======|>>>>>>>)' "$future_out" --exclude-dir=.git >/dev/null; then
  echo "namespaced copier update produced inline conflict markers" >&2
  exit 1
fi
fixture_git "$future_out" diff --check

wrapper_conflict_out="$tmp/v122-to-v123-conflict"
run_copier copy -q -f --trust --defaults --vcs-ref v1.2.2 \
  --data-file "$root/tests/fixtures/docs.answers.yml" "$future_source" "$wrapper_conflict_out" >/dev/null
fixture_git "$wrapper_conflict_out" init -b main >/dev/null
fixture_git "$wrapper_conflict_out" config user.email "ci@example.invalid"
fixture_git "$wrapper_conflict_out" config user.name "CI"
fixture_git "$wrapper_conflict_out" add -A
fixture_git "$wrapper_conflict_out" commit -m "Create recurring wrapper fixture" >/dev/null
sed -i 's|Update files here through `copier update` and do not add project-specific policy or runtime facts here\.|Keep this project-specific managed-core instruction for the conflict fixture.|' \
  "$wrapper_conflict_out/.project-agent-workflow/README.md"
grep -q 'project-specific managed-core instruction' "$wrapper_conflict_out/.project-agent-workflow/README.md"
fixture_git "$wrapper_conflict_out" add .project-agent-workflow/README.md
fixture_git "$wrapper_conflict_out" commit -m "Customize the recurring update line" >/dev/null
if [ -n "$(fixture_git "$wrapper_conflict_out" status --porcelain=v1)" ]; then
  echo "conflicting recurring wrapper fixture is dirty before update" >&2
  fixture_git "$wrapper_conflict_out" status --short >&2
  exit 1
fi
if (cd "$outside_cwd" && "$wrapper_conflict_out/.project-agent-workflow/scripts/update-from-copier.sh" --defaults --vcs-ref v1.2.3 >/dev/null 2>&1); then
  echo "recurring Copier wrapper accepted a same-line merge conflict" >&2
  exit 1
fi
if ! fixture_git "$wrapper_conflict_out" ls-files -u | grep -q .; then
  echo "v1.2.2-to-v1.2.3 fixture did not create a real index conflict" >&2
  exit 1
fi

# A supported Copier update must preserve project-owned plans, parallel
# execution groups, agent configuration and archived plan history byte for
# byte, including the directories this template never ships. The fixture
# updates the released v1.4.1 boundary to the synthetic v1.4.2 tag of this
# revision, so the managed core is genuinely rewritten while the
# project-owned bytes are compared.
preserved_project_out="$tmp/v141-to-current-project-preservation"
run_copier copy -q -f --trust --defaults --vcs-ref v1.4.1 \
  --data-file "$root/tests/fixtures/docs.answers.yml" "$update_source" "$preserved_project_out" >/dev/null
fixture_git "$preserved_project_out" init -b main >/dev/null
fixture_git "$preserved_project_out" config user.email "ci@example.invalid"
fixture_git "$preserved_project_out" config user.name "CI"
mkdir -p "$preserved_project_out/docs/plan/active" \
  "$preserved_project_out/docs/plan/backlog" \
  "$preserved_project_out/docs/plan/execution-groups" \
  "$preserved_project_out/docs/plan/checked/2026/08/01-15"
cat >"$preserved_project_out/docs/plan/active/900-project-owned-work.md" <<'EOF_PRESERVED_ACTIVE'
# Keep the project-owned active plan across a template update

status: deferred
primary_invariant: A template update never rewrites project-owned plan bytes.
implementation_tier: 1

## Tasks

- [ ] Keep this plan readable after the update.
EOF_PRESERVED_ACTIVE
cat >"$preserved_project_out/docs/plan/backlog/901-project-owned-member-a.md" <<'EOF_PRESERVED_MEMBER_A'
# Project-owned parallel member A

status: backlog
primary_invariant: Member A keeps its own plan bytes across a template update.
implementation_tier: 1

## Tasks

- [ ] Run member A in its own session.
EOF_PRESERVED_MEMBER_A
cat >"$preserved_project_out/docs/plan/backlog/902-project-owned-member-b.md" <<'EOF_PRESERVED_MEMBER_B'
# Project-owned parallel member B

status: backlog
primary_invariant: Member B keeps its own plan bytes across a template update.
implementation_tier: 1

## Tasks

- [ ] Run member B in its own session.
EOF_PRESERVED_MEMBER_B
cat >"$preserved_project_out/docs/plan/execution-groups/900-project-owned-group.json" <<'EOF_PRESERVED_GROUP'
{
  "schema": 1,
  "group_id": "900-project-owned-group",
  "members": [
    {"owner": "member-a", "plan": "docs/plan/backlog/901-project-owned-member-a.md"},
    {"owner": "member-b", "plan": "docs/plan/backlog/902-project-owned-member-b.md"}
  ]
}
EOF_PRESERVED_GROUP
cat >"$preserved_project_out/docs/plan/checked/2026/08/01-15/899-project-owned-history.md" <<'EOF_PRESERVED_HISTORY'
# Project-owned archived plan

status: checked
primary_invariant: Archived plan history survives a template update unchanged.
implementation_tier: 1

## Tasks

- [x] Record the archived result.
EOF_PRESERVED_HISTORY
printf '%s\n' \
  'version: 1' \
  'enabled: true' \
  'merge_target_refs:' \
  '  - refs/heads/release' \
  'protected_local_branch_refs:' \
  '  - refs/heads/main' \
  '  - refs/heads/release' \
  >"$preserved_project_out/docs/agent/git-retirement.yaml"
cat >"$preserved_project_out/docs/agent/opencode-go.json" <<'EOF_PRESERVED_OPENCODE_GO'
{
  "schema_version": 1,
  "backend": "opencode-go",
  "enabled_capabilities": ["repository_exploration"],
  "protocol": "chat_completions",
  "models": {"project-model": "glm-5.3"},
  "limits": {
    "wall_deadline_seconds": 45,
    "max_upstream_requests": 4,
    "max_request_bytes": 65536,
    "max_response_bytes": 131072
  }
}
EOF_PRESERVED_OPENCODE_GO
preserved_manifest="$tmp/v141-project-preservation-manifest.txt"
cat >"$preserved_manifest" <<'EOF_PRESERVED_MANIFEST'
docs/plan/active/900-project-owned-work.md
docs/plan/backlog/901-project-owned-member-a.md
docs/plan/backlog/902-project-owned-member-b.md
docs/plan/execution-groups/900-project-owned-group.json
docs/plan/checked/2026/08/01-15/899-project-owned-history.md
docs/agent/git-retirement.yaml
docs/agent/opencode-go.json
EOF_PRESERVED_MANIFEST
fixture_git "$preserved_project_out" add -A
fixture_git "$preserved_project_out" commit -m "Create project-owned plans, groups, configuration and history" >/dev/null
preserved_before="$tmp/v141-project-preservation-before.txt"
: >"$preserved_before"
while IFS= read -r preserved_path || [ -n "$preserved_path" ]; do
  if ! fixture_git "$preserved_project_out" ls-files --error-unmatch -- "$preserved_path" >/dev/null 2>&1; then
    echo "project-owned preservation fixture did not track: $preserved_path" >&2
    exit 1
  fi
  fixture_git "$preserved_project_out" hash-object -- "$preserved_path" >>"$preserved_before"
done <"$preserved_manifest"
grep -q '^_commit: v1.4.1$' "$preserved_project_out/.copier-answers.yml"
private_evidence_before="$tmp/v141-private-evidence-before.txt"
private_evidence_after="$tmp/v141-private-evidence-after.txt"
# Ask the installed verifier where private evidence lives, so the snapshot
# covers the directories the gate actually reads rather than a guessed path.
private_evidence_directories=$(python3 - "$root/scripts/verify-parallel-plan-sessions.py" <<'EOF_PRIVATE_EVIDENCE_DIRECTORIES'
import importlib.util
import sys
from pathlib import Path

specification = importlib.util.spec_from_file_location("evidence", Path(sys.argv[1]))
module = importlib.util.module_from_spec(specification)
specification.loader.exec_module(module)
print(module.required_evidence_directory())
print(module.transfer_directory())
EOF_PRIVATE_EVIDENCE_DIRECTORIES
)
snapshot_private_evidence() {
  : >"$1"
  for evidence_directory in $private_evidence_directories; do
    [ -d "$evidence_directory" ] || continue
    find "$evidence_directory" -maxdepth 1 -type f -name '*.json' -print \
      | LC_ALL=C sort \
      | while IFS= read -r evidence_file; do
          printf '%s\n' "$(sha256sum "$evidence_file")"
        done >>"$1"
  done
}
snapshot_private_evidence "$private_evidence_before"
run_copier update -q --trust --defaults --vcs-ref v1.4.2 "$preserved_project_out" >/dev/null
snapshot_private_evidence "$private_evidence_after"
preserved_after="$tmp/v141-project-preservation-after.txt"
: >"$preserved_after"
while IFS= read -r preserved_path || [ -n "$preserved_path" ]; do
  if [ ! -f "$preserved_project_out/$preserved_path" ]; then
    echo "Copier update removed a project-owned file: $preserved_path" >&2
    exit 1
  fi
  fixture_git "$preserved_project_out" hash-object -- "$preserved_path" >>"$preserved_after"
done <"$preserved_manifest"
if ! cmp -s "$preserved_before" "$preserved_after"; then
  echo "Copier update changed project-owned plan, group, configuration or history bytes" >&2
  exit 1
fi
if [ -n "$(find "$preserved_project_out/docs/plan/execution-groups" -mindepth 1 ! -name '900-project-owned-group.json' -print -quit)" ]; then
  echo "Copier update wrote into the project-owned execution-group directory" >&2
  exit 1
fi
if find "$preserved_project_out" -name '*.rej' -print -quit | grep -q .; then
  echo "the project-preservation update produced rejection files" >&2
  exit 1
fi
if grep -q '^_commit: v1.4.1$' "$preserved_project_out/.copier-answers.yml"; then
  echo "the project-preservation update did not advance the template revision" >&2
  exit 1
fi
grep -q '^_commit: v1.4.2$' "$preserved_project_out/.copier-answers.yml"
cmp "$root/template/.project-agent-workflow/scripts/run-parallel-plans.py" \
  "$preserved_project_out/.project-agent-workflow/scripts/run-parallel-plans.py"
cmp "$root/template/.project-agent-workflow/scripts/verify-parallel-plan-sessions.py" \
  "$preserved_project_out/.project-agent-workflow/scripts/verify-parallel-plan-sessions.py"
fixture_git "$preserved_project_out" diff --check
# A template update rewrites managed project bytes. It must not reach the
# private live-evidence records at all: they are evidence about the project,
# they live under the account home, and an install or update that created,
# changed or removed one would silently rewrite history the gate depends on.
if [ -n "$(find "$preserved_project_out" -name 'required-evidence*' -print -quit)" ]; then
  echo "Copier update wrote private live evidence into the project" >&2
  exit 1
fi
(cd "$preserved_project_out" && python3 - <<'EOF_PRESERVED_EVIDENCE_LOCATION'
import importlib.util
from pathlib import Path

script = Path(".project-agent-workflow/scripts/verify-parallel-plan-sessions.py")
specification = importlib.util.spec_from_file_location("updated_verifier", script)
module = importlib.util.module_from_spec(specification)
specification.loader.exec_module(module)
project = Path.cwd()
home = module.account_home()
for path in (module.required_evidence_directory(), module.transfer_directory()):
    if path.is_relative_to(project) or not path.is_relative_to(home):
        raise SystemExit(f"the updated project resolved live evidence to {path}")
# This fixture project has no canonical origin, so no record can be keyed here.
# The updated gate must refuse rather than invent a project-local location.
try:
    module.requirement_path(project, "docs/plan/active/900-project-owned-work.md")
except module.EvidenceError as error:
    if "remote.origin.url" not in str(error):
        raise SystemExit(f"unexpected refusal without an origin: {error}") from error
else:
    raise SystemExit("the updated project keyed a live-evidence record with no origin")
EOF_PRESERVED_EVIDENCE_LOCATION
)
if ! cmp -s "$private_evidence_before" "$private_evidence_after"; then
  echo "Copier update changed private live-evidence records" >&2
  exit 1
fi

# The Python lint wrapper first shipped in v1.5.0, so a project generated
# from the released v1.4.5 boundary holds neither the wrapper nor its
# pinned requirements. The update that brings them must install the exact
# managed bytes, keep every project-owned byte and every workflow command
# the project already had, and leave the isolated lint runnable in the
# updated project.
python_lint_out="$tmp/python-lint-update"
run_copier copy -q -f --trust --defaults --vcs-ref v1.4.5 \
  --data-file "$root/tests/fixtures/typescript.answers.yml" "$update_source" "$python_lint_out" >/dev/null
test ! -e "$python_lint_out/.project-agent-workflow/scripts/lint-python.py"
test ! -e "$python_lint_out/.project-agent-workflow/tools/python-quality/requirements.txt"
fixture_git "$python_lint_out" init -b main >/dev/null
fixture_git "$python_lint_out" config user.email "ci@example.invalid"
fixture_git "$python_lint_out" config user.name "CI"
mkdir -p "$python_lint_out/src" "$python_lint_out/scripts" "$python_lint_out/.github/workflows"
printf 'product_value = product_owned_symbol\n' >"$python_lint_out/src/product.py"
printf '{"scripts":{"verify":"sh scripts/product-check.sh"},"private":true}\n' >"$python_lint_out/package.json"
printf '[project]\nname = "product-owned"\nversion = "1.0.0"\n[tool.ruff.lint]\nignore = ["ALL"]\n' >"$python_lint_out/pyproject.toml"
printf '# Product policy\n\nKeep this project-owned policy.\n' >"$python_lint_out/docs/agent/SPEC_PRODUCT.md"
printf '#!/bin/sh\nset -eu\ngrep -q product_owned_symbol src/product.py\n' >"$python_lint_out/scripts/product-check.sh"
printf 'name: Product verification\non: workflow_dispatch\njobs:\n  verify:\n    runs-on: ubuntu-latest\n    steps:\n      - run: sh scripts/product-check.sh\n' >"$python_lint_out/.github/workflows/product-verify.yml"
python_lint_snapshot="$tmp/python-lint-project-before.json"
python3 - "$python_lint_out" "$python_lint_snapshot" <<'EOF_PYTHON_LINT_BEFORE'
import hashlib
import json
import sys
from pathlib import Path

project, snapshot = map(Path, sys.argv[1:])
paths = [
    "src/product.py", "package.json", "pyproject.toml", "docs/agent/SPEC_PRODUCT.md",
    "docs/agent/external-services.yaml", "scripts/product-check.sh",
    ".github/workflows/product-verify.yml",
]
workflow = (project / ".github/workflows/project-agent-workflow.yml").read_text()
snapshot.write_text(json.dumps({
    "files": {path: hashlib.sha256((project / path).read_bytes()).hexdigest() for path in paths},
    "commands": [
        line.strip() for line in workflow.splitlines()
        if line.strip().startswith(("python3 ", "sh "))
    ],
}))
EOF_PYTHON_LINT_BEFORE
fixture_git "$python_lint_out" add -A
fixture_git "$python_lint_out" commit -m "Preserve product code and validation before Python lint update" >/dev/null
# The shared update target still names the synthetic v1.3.1 identity, and
# Copier refuses a downgrade from v1.4.5 whatever bytes the ref holds, so
# this case gives the current template a synthetic identity newer than the
# released boundary before it updates. The identity gets its own commit,
# as the prologue's identities do: Copier reads a ref's version from the
# tags on its commit, and the current head already carries the future
# case's v1.2.3 tag.
fixture_git "$update_source" -c user.name=CI -c user.email=ci@example.invalid \
  commit --allow-empty -qm "Create v9.9.9 template identity"
fixture_git "$update_source" tag v9.9.9
run_copier update -q --trust --defaults --vcs-ref v9.9.9 "$python_lint_out" >/dev/null
for python_lint_file in scripts/lint-python.py tools/python-quality/requirements.txt tools/python-quality/ruff.toml; do
  cmp "$root/template/.project-agent-workflow/$python_lint_file" \
    "$python_lint_out/.project-agent-workflow/$python_lint_file"
done
python3 - "$python_lint_out" "$python_lint_snapshot" <<'EOF_PYTHON_LINT_AFTER'
import hashlib
import json
import sys
from pathlib import Path

project, snapshot = map(Path, sys.argv[1:])
before = json.loads(snapshot.read_text())
for path, expected in before["files"].items():
    if hashlib.sha256((project / path).read_bytes()).hexdigest() != expected:
        raise SystemExit(f"Python lint update changed project-owned bytes: {path}")
workflow = (project / ".github/workflows/project-agent-workflow.yml").read_text()
commands = [line.strip() for line in workflow.splitlines()]
# Stage D-3 (#136) retired the plan steps from the generated workflow, so
# exactly these three commands may disappear in this update. Every other
# validation command the v1.4.5 workflow ran must survive.
retired_plan_steps = {
    "python3 .project-agent-workflow/scripts/lint-plan-docs.py",
    "python3 .project-agent-workflow/scripts/format-plan-docs.py --check",
    "sh .project-agent-workflow/scripts/check-agent-completion.sh --plans-only",
}
for command in before["commands"]:
    if command not in commands and command not in retired_plan_steps:
        raise SystemExit(f"Python lint update removed required validation: {command}")
if "python3 -I .project-agent-workflow/scripts/lint-python.py" not in commands:
    raise SystemExit("Python lint update omitted the managed CI check")
EOF_PYTHON_LINT_AFTER
(cd "$python_lint_out" && python3 -I .project-agent-workflow/scripts/lint-python.py && sh scripts/product-check.sh)
if find "$python_lint_out" -name '*.rej' -print -quit | grep -q .; then
  echo "Python lint update produced rejection files" >&2
  exit 1
fi
if grep -R -n -E '^(<<<<<<<|=======|>>>>>>>)' "$python_lint_out" --exclude-dir=.git >/dev/null; then
  echo "Python lint update produced inline conflict markers" >&2
  exit 1
fi
python_lint_deleted=$(fixture_git "$python_lint_out" diff --diff-filter=D --name-only)
# Stage D-3 (#136) retired the plan entrypoints, the plan-archive skill,
# and the plan scaffolds; Stage D-4 retired the sequential worker chain,
# the Orca bridge, and the former worktree-manager path. Exactly the
# classified v1.4.5 set below may be deleted. Any other tracked
# deletion still fails this scenario.
if [ "$python_lint_deleted" != "$(printf '%s\n' \
  .agents/skills/plan-archive/SKILL.md \
  .agents/skills/sequential-plan-orchestrator/SKILL.md \
  .codex/agents/sequential_plan_worker.toml \
  .github/hooks/plan-lifecycle.json \
  .project-agent-workflow/docs/agent/SPEC_PLAN_WORKFLOW.md \
  .project-agent-workflow/scripts/create-plan.sh \
  .project-agent-workflow/scripts/manage-plan-worktrees.py \
  .project-agent-workflow/scripts/migrate-sequential-plan-worker.py \
  .project-agent-workflow/scripts/next-plan-id.sh \
  .project-agent-workflow/scripts/orca-coordinator.py \
  .project-agent-workflow/scripts/plan_overview.py \
  .project-agent-workflow/scripts/promote-plan.sh \
  .project-agent-workflow/scripts/render-plan-overview.py \
  .project-agent-workflow/scripts/search-plan-archive.py \
  .project-agent-workflow/scripts/shelve-plan.sh \
  .project-agent-workflow/skills/plan-archive/SKILL.md \
  .project-agent-workflow/skills/plan-archive/agents/openai.yaml \
  .project-agent-workflow/skills/sequential-plan-orchestrator/SKILL.md \
  .project-agent-workflow/skills/sequential-plan-orchestrator/agents/openai.yaml \
  docs/plan/README.md \
  docs/plan/backlog/README.md \
  docs/plan/checked.md \
  docs/plan/handoffs/README.md \
  docs/plan/plan.md \
  docs/plan/replanned.md \
  docs/plan/shelved/README.md \
  docs/plan/sub-agents/custom-agents.md \
  docs/plan/sub-agents/helper-prompts.md)" ]; then
  echo "Python lint update deleted tracked project files: $python_lint_deleted" >&2
  exit 1
fi
fixture_git "$python_lint_out" diff --check

# The synthetic v1.4.4 boundary is this template without the installed
# validation-witness policy marker, so the before migration reads the
# committed downstream project as pre-schema.
v145_marker='validation-witness-migration-provenance-schema: 1'
v145_policy="$update_source/template/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md"
grep -qF "$v145_marker" "$v145_policy"
sed -i "s/$v145_marker/validation-witness-migration-provenance-boundary: absent/" "$v145_policy"
if grep -qF "$v145_marker" "$v145_policy"; then
  echo "the synthetic v1.4.4 policy still installs the validation-witness boundary" >&2
  exit 1
fi
fixture_git "$update_source" add -- template/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md
fixture_git "$update_source" -c user.email=ci@example.invalid -c user.name=CI \
  commit -qm "Create the pre-schema v1.4.4 boundary"
# The clone carries the released tags of this template, so both synthetic
# boundaries replace whatever the clone already names.
fixture_git "$update_source" tag -f v1.4.4

# The synchronization command runs as its own migration of the synthetic
# v1.4.5 boundary, ordered directly after the before migration that publishes
# the pending attempt. It emits the ready event once that migration has
# returned and holds the update child until this fixture writes the release
# path, which is how the fixture observes the pending state, the guardian
# identifier, and the release paths without naming the migration command.
v145_ready="$tmp/v145-guardian-ready"
v145_hold="$tmp/v145-hold-before-stage.sh"
cat >"$v145_hold" <<EOF_V145_HOLD
#!/bin/sh
set -eu
: >"$v145_ready"
held=0
while [ "\$held" -lt 600 ]; do
  if [ -e "$v145_release" ]; then
    exit 0
  fi
  if [ ! -d "$tmp" ]; then
    echo "the fixture temporary root disappeared while the update was held" >&2
    exit 1
  fi
  held=\$((held + 1))
  sleep 1
done
echo "the fixture release event was not observed" >&2
exit 1
EOF_V145_HOLD
chmod +x "$v145_hold"

sed -i "s/validation-witness-migration-provenance-boundary: absent/$v145_marker/" "$v145_policy"
grep -qF "$v145_marker" "$v145_policy"
python3 - "$update_source/copier.yml" "$v145_hold" <<'PY_V145_MIGRATION'
import re
import sys
from pathlib import Path

configuration = Path(sys.argv[1])
hold = sys.argv[2]
text = configuration.read_text(encoding="utf-8")
if "'" in hold or "\n" in hold:
    raise SystemExit("the fixture synchronization command path is not quotable")
starts = [match.start() for match in re.finditer(r"^  - version: ", text, re.MULTILINE)]
if not starts:
    raise SystemExit("the fixture source declares no versioned Copier migration")
selected = [
    (start, stop)
    for start, stop in zip(starts, starts[1:] + [len(text)])
    if text[start:stop].startswith("  - version: v1.4.5\n")
    and "_stage == 'before'" in text[start:stop]
]
if len(selected) != 1:
    raise SystemExit("the v1.4.5 before-stage migration is not written exactly once")
stop = selected[0][1]
if stop not in starts:
    raise SystemExit("the v1.4.5 before-stage migration is written last")
entry = (
    "  - version: v1.4.5\n"
    "    command:\n"
    f"      - '{hold}'\n"
    "    when: \"[[ _stage == 'before' ]]\"\n"
)
configuration.write_text(text[:stop] + entry + text[stop:], encoding="utf-8")
PY_V145_MIGRATION
fixture_git "$update_source" add -- copier.yml \
  template/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md
fixture_git "$update_source" -c user.email=ci@example.invalid -c user.name=CI \
  commit -qm "Create the v1.4.5 validation-witness boundary"
fixture_git "$update_source" tag -f v1.4.5

v145_project="$tmp/v145-project"
v145_plan="docs/plan/active/902-pre-schema-integration.md"
v145_contract="docs/plan/replanned/contracts/901-source.json"
v145_archive="docs/plan/replanned/2026/08/16-31/901-source.md"
v145_record="$v145_project/.project-agent-workflow-migration/validation-witness-provenance-v1.json"
v145_log="$tmp/v145-update.log"
run_copier copy -q -f --trust --defaults --vcs-ref v1.4.4 \
  --data-file "$root/tests/fixtures/python.answers.yml" "$update_source" "$v145_project" >/dev/null
grep -q '^_commit: v1.4.4$' "$v145_project/.copier-answers.yml"
if grep -qF "$v145_marker" "$v145_project/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md"; then
  echo "the generated v1.4.4 project already installs the validation-witness boundary" >&2
  exit 1
fi

mkdir -p "$v145_project/docs/plan/active" \
  "$v145_project/docs/plan/replanned/contracts" \
  "$v145_project/docs/plan/replanned/2026/08/16-31"
cat >"$v145_project/$v145_plan" <<'EOF_V145_PLAN'
# Pre-schema integration

status: in_progress
primary_invariant: preserve the committed integration identity
replan_contract: docs/plan/replanned/contracts/901-source.json
acceptance:
  - Preserve the pre-schema acceptance.
validation:
  - python3 scripts/validate-changes.py --all
checked_summary_ja: 移行前の統合計画を保持する。

## Tasks

- [ ] Preserve the integration boundary.
EOF_V145_PLAN
cat >"$v145_project/$v145_archive" <<'EOF_V145_ARCHIVE'
# Replanned source

status: replanned
EOF_V145_ARCHIVE
python3 - "$v145_project" "$v145_plan" "$v145_contract" "$v145_archive" <<'PY_V145_CONTRACT'
import hashlib
import json
import sys
from pathlib import Path

project = Path(sys.argv[1])
plan_path = sys.argv[2]
contract_path = sys.argv[3]
archive_path = sys.argv[4]


def digest(raw: bytes) -> str:
    return "sha256:" + hashlib.sha256(raw).hexdigest()


plan_raw = (project / plan_path).read_bytes()
acceptance = ["Preserve the pre-schema acceptance."]
contract = {
    "archive_path": archive_path,
    "contract_path": contract_path,
    "schema_version": 1,
    "successors": [
        {
            "acceptance_digests": [digest(item.encode("utf-8")) for item in acceptance],
            "content": plan_raw.decode("utf-8"),
            "content_digest": digest(plan_raw),
            "integration": True,
            "path": plan_path,
        }
    ],
}
(project / contract_path).write_text(
    json.dumps(contract, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
    encoding="utf-8",
)
PY_V145_CONTRACT
fixture_git "$v145_project" init -b main >/dev/null
fixture_git "$v145_project" config user.email "ci@example.invalid"
fixture_git "$v145_project" config user.name "CI"
fixture_git "$v145_project" add -A
fixture_git "$v145_project" commit -qm "Create the pre-schema v1.4.4 project"
v145_git_dir=$(fixture_git "$v145_project" rev-parse --path-format=absolute --absolute-git-dir)
v145_attempt="$v145_git_dir/project-agent-workflow/validation-witness-provenance-v1.attempt.json"

# Plan 183 settled a bounded wait on the update process itself, so this
# fixture reads the identifier it started. The identifier stays its own
# unreaped child until this wait retires it, and the forced signals run only
# while that child is still live.
"$v145_project/.project-agent-workflow/scripts/update-from-copier.sh" \
  --defaults --vcs-ref v1.4.5 >"$v145_log" 2>&1 &
update_pid=$!

v145_ready_waited=0
while [ "$v145_ready_waited" -lt 300 ]; do
  if [ -e "$v145_ready" ]; then
    break
  fi
  v145_ready_waited=$((v145_ready_waited + 1))
  sleep 1
done
if [ ! -e "$v145_ready" ]; then
  touch "$v145_release"
  echo "the guardian ready event was not observed" >&2
  cat "$v145_log" >&2
  exit 1
fi

grep -q '"state": "pending"' "$v145_attempt"
guardian_pid=$(sed -n 's/^ *"guardian_pid": *\([0-9][0-9]*\),\{0,1\} *$/\1/p' "$v145_attempt")
case "$guardian_pid" in
  ''|*[!0-9]*)
    echo "the guardian PID was not read from the pending attempt state" >&2
    exit 1
    ;;
esac
[ "$guardian_pid" -gt 0 ]

touch "$v145_release"

v145_exit_waited=0
while [ "$v145_exit_waited" -lt 30 ]; do
  if ! kill -0 "$update_pid" 2>/dev/null; then
    break
  fi
  v145_exit_waited=$((v145_exit_waited + 1))
  sleep 1
done
v145_update_status=0
v145_reaped=0
if ! kill -0 "$update_pid" 2>/dev/null; then
  wait "$update_pid" || v145_update_status=$?
  v145_reaped=1
fi
if [ "$v145_reaped" -eq 0 ]; then
  kill -TERM "$update_pid" 2>/dev/null || true
  sleep 5
  kill -KILL "$update_pid" 2>/dev/null || true
fi
wait "$update_pid" 2>/dev/null || true
update_pid=
if [ "$v145_reaped" -ne 1 ] || [ "$v145_update_status" -ne 0 ]; then
  echo "the v1.4.4-to-v1.4.5 transition update did not complete" >&2
  cat "$v145_log" >&2
  exit 1
fi

grep -q '"state": "consumed"' "$v145_attempt"
grep -q '^_commit: v1.4.5$' "$v145_project/.copier-answers.yml"
grep -qF "$v145_marker" "$v145_project/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md"
grep -q '"migration_version": "v1.4.5"' "$v145_record"
grep -q '"previous_template_ref": "v1.4.4"' "$v145_record"
grep -q "\"path\": \"$v145_plan\"" "$v145_record"
test -f "$v145_project/$v145_contract"
test -f "$v145_project/$v145_archive"
if find "$v145_project" -name '*.rej' -print -quit | grep -q .; then
  echo "the v1.4.5 transition produced rejection files" >&2
  exit 1
fi
fixture_git "$v145_project" diff --check

echo "copier update test passed"

# Completion condition 4 for plan 574 names every supported real updated
# installed consumer, not only Root and the fresh generated project. The
# three serial file-edit startup cases registered above for Root and
# fresh therefore also run here against each consumer whose update
# completed: the two v1.4.1-to-v1.4.2 updates, the clean
# v1.2.2-to-v1.2.3 wrapper update, the v1.4.1 wrapper self-update, the
# v1.4.5-to-v9.9.9 update and the v1.4.4-to-v1.4.5 transition. The
# v1.2.2-to-v1.2.3 conflict fixture is not an updated consumer: its
# update is refused, and that refusal is already proven above.
run_serial_file_edit_startup_case() {
  PYTHONDONTWRITEBYTECODE=1 python3 "$root/tests/test-plan-execution-state.py" \
    --installed-scripts "$1/.project-agent-workflow/scripts" \
    NecessityExecutionTest.test_serial_file_edit_startup_rejects_guard_drift_before_callbacks \
    NecessityExecutionTest.test_serial_file_edit_startup_refuses_promisor_fetch_without_effects \
    NecessityExecutionTest.test_serial_file_edit_startup_preserves_adopted_group_session_route
}

for updated_consumer in "$retired_model_out" "$preserved_project_out" "$wrapper_self_update_out" "$future_out" "$python_lint_out" "$v145_project"; do
  run_serial_file_edit_startup_case "$updated_consumer"
  echo "updated installed serial file-edit startup checks passed: $updated_consumer" >&2
done
