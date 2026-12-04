#!/bin/sh
# Run a subset of the scenario sections in tests/copier-update.sh.
#
# The fixture itself stays a single straight-line script: the checked
# fixture validator requires that shape, with its operations bound to
# regions of the one file. CI still needs the sections to run in
# parallel, so this runner extracts the fixture's own bytes -- the
# prologue, the shared definitions, and the requested section ranges --
# into a temporary script inside tests/ and executes that. Every shard
# therefore runs the fixture unchanged, in the original order, and the
# full fixture remains available as tests/copier-update.sh.
#
# Selection is by the COPIER_UPDATE_SECTIONS environment variable: a
# comma-separated list of section names, or "all" (the default) for
# every section. Arguments are passed through to the fixture (for
# example --require-copier).
set -eu

root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
fixture="$root/tests/copier-update.sh"

sections="01-early-updates 02-root-fresh-lanes 03-replanned-prev1 04-adoption-lanes 05-repair-opencode 06-future-preservation 07-v145-transition"
selected=${COPIER_UPDATE_SECTIONS:-all}

# Line ranges of the fixture (1-based, inclusive). The prologue (1-195)
# prepares the scratch directory, the update source, and the exit
# handler. The shared definitions (805-2310) hold the answer files and
# every helper function the later sections call; the first section does
# not use them. One cross-section dependency exists by design of the
# fixture: the capability assertions in 05-repair-opencode run against
# the project that 01-early-updates generated and updated
# (browser_legacy_out), so CI keeps those two sections in one shard.
# Each range is anchored to the exact text of its first
# line, and the runner refuses to extract when an anchor no longer
# matches, so an edit that moves a boundary fails loudly here instead
# of silently running a different subset.
range_of() {
  case "$1" in
    01-early-updates) echo "196 804" ;;
    02-root-fresh-lanes) echo "2311 2455" ;;
    03-replanned-prev1) echo "2456 2791" ;;
    04-adoption-lanes) echo "2792 2999" ;;
    05-repair-opencode) echo "3000 3240" ;;
    06-future-preservation) echo "3241 3627" ;;
    07-v145-transition) echo "3628 3874" ;;
  esac
}

anchor_of() {
  case "$1" in
    01-early-updates) echo 'direct_push_update_out="$tmp/direct-push-to-patch-only"' ;;
    02-root-fresh-lanes) echo '# The declared update witness also exercises a genuinely fresh copy, not only' ;;
    03-replanned-prev1) echo 'replanned_history_out="$tmp/replanned-history-update"' ;;
    04-adoption-lanes) echo 'v100_out=$(prepare_lane v100-repair v1.0.0 "$root/tests/fixtures/python.answers.yml")' ;;
    05-repair-opencode) echo 'repair_out="$tmp/v110-preserved-hooks"' ;;
    06-future-preservation) echo 'future_source="$update_source"' ;;
    07-v145-transition) echo '# The synthetic v1.4.4 boundary is this template without the installed' ;;
  esac
}

if [ "$selected" != "all" ]; then
  oldifs=$IFS
  IFS=,
  for name in $selected; do
    case " $sections " in
      *" $name "*) ;;
      *)
        echo "unknown copier-update section: $name" >&2
        exit 1
        ;;
    esac
  done
  IFS=$oldifs
fi

section_selected() {
  case ",$selected," in
    ",all,"|*",$1,"*) return 0 ;;
    *) return 1 ;;
  esac
}

check_anchor() {
  # $1 = first line number, $2 = expected exact text of that line
  actual=$(sed -n "$1p" "$fixture")
  if [ "$actual" != "$2" ]; then
    echo "copier-update fixture boundary moved: line $1 is now:" >&2
    echo "  $actual" >&2
    echo "expected:" >&2
    echo "  $2" >&2
    echo "update the ranges in tests/copier-update-shard.sh" >&2
    exit 1
  fi
}

extract() {
  # $1 = first line, $2 = last line
  sed -n "$1,$2p" "$fixture"
}

slice=$(mktemp "$root/tests/.copier-update-shard.XXXXXX")
trap 'rm -f "$slice"' EXIT HUP INT TERM

{
  extract 1 195
  if section_selected 01-early-updates; then
    check_anchor 196 "$(anchor_of 01-early-updates)"
    echo "echo \"copier-update section 01-early-updates started at \$(date +%s)\" >&2"
    extract 196 804
    echo "echo \"copier-update section 01-early-updates finished at \$(date +%s)\" >&2"
  fi
  needs_helpers=0
  for name in 02-root-fresh-lanes 03-replanned-prev1 04-adoption-lanes \
    05-repair-opencode 06-future-preservation 07-v145-transition; do
    if section_selected "$name"; then
      needs_helpers=1
    fi
  done
  if [ "$needs_helpers" -eq 1 ]; then
    check_anchor 805 'legacy_answers="$tmp/legacy-activation.answers.yml"'
    extract 805 2310
  fi
  for name in 02-root-fresh-lanes 03-replanned-prev1 04-adoption-lanes \
    05-repair-opencode 06-future-preservation 07-v145-transition; do
    if section_selected "$name"; then
      range=$(range_of "$name")
      first=${range% *}
      last=${range#* }
      check_anchor "$first" "$(anchor_of "$name")"
      echo "echo \"copier-update section $name started at \$(date +%s)\" >&2"
      extract "$first" "$last"
      echo "echo \"copier-update section $name finished at \$(date +%s)\" >&2"
    fi
  done
} >"$slice"

status=0
sh "$slice" "$@" || status=$?
exit "$status"
