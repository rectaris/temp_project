#!/bin/sh
set -eu

# Read-only completion-evidence probe for one active plan.
#
# This probe was the --check-completion-evidence mode of complete-plan.sh.
# Stage D-3 (#136) retired the plan lifecycle entrypoints from the template,
# but the retained completion gate (check-agent-completion.sh) still needs
# the probe for preserved in_progress plans, so the probe survives here on
# its own: it reports whether the plan's completion evidence is present and
# writes nothing.
#
# 0: completion evidence is present, 1: unchecked tasks remain or
# Validation Notes are empty or pending, 2: invalid invocation.

completion_evidence() {
  if grep -Eq '^[[:space:]]*[-*+][[:space:]]+\[ \]' "$1"; then
    return 1
  fi
  awk '
    /^## Validation Notes$/ { in_notes=1; next }
    /^## / { in_notes=0 }
    in_notes {
      line=$0
      sub(/^[[:space:]]*([-*+]|[0-9]+[.)])[[:space:]]+/, "", line)
      sub(/^[[:space:]]+/, "", line)
      if (line != "" && tolower(line) !~ /^pending([ .:]|$)/) found=1
    }
    END { exit(found ? 0 : 1) }
  ' "$1" || return 2
  return 0
}

# Evidence probes preserve pending acceptance holds: a plan that declares an
# unassigned verification witness refuses here instead of reporting evidence.
require_assigned_verification() {
  python3 -B - "$1" "$2" <<'PY_GATE'
import importlib.util
import sys
from pathlib import Path

# Use the same leading-manifest key recognition as the canonical reader.
# A historical plan with no declaration keeps its existing evidence-only path.
declared = False
for raw in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines():
    line = raw.rstrip()
    if line.startswith("## "):
        break
    if ":" in line and not line.startswith(" "):
        if line.split(":", 1)[0].strip() == "validation_witness_unassigned":
            declared = True
            break
if not declared:
    sys.exit(0)

path = Path(sys.argv[2])
if not path.is_file():
    print("missing canonical plan verification authority: planlib.py", file=sys.stderr)
    sys.exit(1)
spec = importlib.util.spec_from_file_location("completion_plan_verification", path)
if spec is None or spec.loader is None:
    print("cannot load canonical plan verification authority", file=sys.stderr)
    sys.exit(1)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
try:
    module.require_assigned_verification(module.parse_manifest(Path(sys.argv[1])))
except module.PlanError as exc:
    print(str(exc), file=sys.stderr)
    sys.exit(1)
PY_GATE
}

if [ "$#" -ne 1 ]; then
  echo "Usage: $0 docs/plan/active/NNN-slug.md" >&2
  exit 2
fi

src=$1
case "$src" in
  docs/plan/active/[0-9][0-9][0-9]-*.md) ;;
  *) echo "expected active plan path" >&2; exit 2 ;;
esac
[ -f "$src" ] || { echo "missing plan: $src" >&2; exit 1; }

require_assigned_verification "$src" ".project-agent-workflow/scripts/planlib.py" || exit 1

completion_evidence "$src" || exit 1
exit 0
