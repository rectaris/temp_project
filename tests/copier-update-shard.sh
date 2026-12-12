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
#
# Stage-2 CI speedup: the former 02-root-fresh section (about 38-62
# minutes, the longest CI job) is split into seven sub-sections along
# the fixture's own case boundaries, and the CI matrix groups them into
# three shards balanced by measured time (run 47988044977: the two
# serial-publication blocks took about 22 minutes each, the two
# parent-timeout blocks about 7 minutes each, and every other block
# under 3 minutes). No case is dropped: the sub-sections partition the
# former section's line range exactly, and the generated CI test checks
# that the matrix shards partition this runner's section list exactly.
# Two sub-sections (02-fresh-serial, 02-fresh-timeout) act on the fresh
# copy the fixture creates at the start of 02-fresh-cases; when either
# runs without 02-fresh-cases, the runner repeats that creation range
# (prefix_of) inside the sub-section, in the sub-section's own scratch
# directory, so the bytes it acts on are the fixture's own.
set -eu

root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
fixture="$root/tests/copier-update.sh"

sections="01-update-boundaries 02-root-cases 02-root-serial 02-root-timeout 02-fresh-cases 02-fresh-serial 02-fresh-timeout 02-opencode 06-future-preservation 07-v145-transition"
selected=${COPIER_UPDATE_SECTIONS:-all}

# Line ranges of the fixture (1-based, inclusive). The prologue (1-192)
# prepares the scratch directory, the update source, and the exit
# handler. The shared definitions (579-1629) hold the installed-case
# helpers the root-and-fresh section calls; the first section does not
# use them. Each range is anchored to the exact text of its first
# line, and the runner refuses to extract when an anchor no longer
# matches, so an edit that moves a boundary fails loudly here instead
# of silently running a different subset.
range_of() {
  case "$1" in
    01-update-boundaries) echo "193 578" ;;
    02-root-cases) echo "1630 1641" ;;
    02-root-serial) echo "1642 1643" ;;
    02-root-timeout) echo "1644 1660" ;;
    02-fresh-cases) echo "1661 1680" ;;
    02-fresh-serial) echo "1681 1682" ;;
    02-fresh-timeout) echo "1683 1699" ;;
    02-opencode) echo "1700 1776" ;;
    06-future-preservation) echo "1779 2302" ;;
    07-v145-transition) echo "2303 2549" ;;
  esac
}

anchor_of() {
  case "$1" in
    01-update-boundaries) echo 'validator="$root/scripts/validate-copier-update.py"' ;;
    02-root-cases) echo '# The declared update witness also exercises a genuinely fresh copy, not only' ;;
    02-root-serial) echo 'run_serial_publication_case "$root"' ;;
    02-root-timeout) echo 'PYTHONDONTWRITEBYTECODE=1 python3 "$root/tests/test-plan-execution-state.py" \' ;;
    02-fresh-cases) echo 'fresh_refresh_out="$tmp/pr-refresh-fresh"' ;;
    02-fresh-serial) echo 'run_serial_publication_case "$fresh_refresh_out"' ;;
    02-fresh-timeout) echo 'PYTHONDONTWRITEBYTECODE=1 python3 "$root/tests/test-plan-execution-state.py" \' ;;
    02-opencode) echo 'assert_capability_distribution() {' ;;
    06-future-preservation) echo 'future_source="$update_source"' ;;
    07-v145-transition) echo '# The synthetic v1.4.4 boundary is this template without the installed' ;;
  esac
}

# Ranges that must precede a section's own range because the section
# acts on state an earlier section created. The fresh-copy creation
# (1661-1664) opens 02-fresh-cases; the two fresh sub-sections that can
# run without it repeat it, in their own scratch directory.
prefix_of() {
  case "$1" in
    02-fresh-serial|02-fresh-timeout) echo "1661 1664" ;;
    *) echo "" ;;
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

emit_section() {
  # $1 = section name
  range=$(range_of "$1")
  first=${range% *}
  last=${range#* }
  check_anchor "$first" "$(anchor_of "$1")"
  echo "echo \"copier-update section $1 started at \$(date +%s)\" >&2"
  prefix=$(prefix_of "$1")
  if [ -n "$prefix" ]; then
    check_anchor 1661 "$(anchor_of 02-fresh-cases)"
    extract ${prefix% *} ${prefix#* }
  fi
  extract "$first" "$last"
  echo "echo \"copier-update section $1 finished at \$(date +%s)\" >&2"
}

slice=$(mktemp "$root/tests/.copier-update-shard.XXXXXX")
trap 'rm -f "$slice"' EXIT HUP INT TERM

{
  extract 1 192
  if section_selected 01-update-boundaries; then
    emit_section 01-update-boundaries
  fi
  needs_helpers=0
  for name in $sections; do
    if [ "$name" != "01-update-boundaries" ] && section_selected "$name"; then
      needs_helpers=1
    fi
  done
  if [ "$needs_helpers" -eq 1 ]; then
    check_anchor 579 'run_pr_refresh_case() {'
    extract 579 1629
  fi
  for name in 02-root-cases 02-root-serial 02-root-timeout 02-fresh-cases 02-fresh-serial 02-fresh-timeout 02-opencode 06-future-preservation 07-v145-transition; do
    if section_selected "$name"; then
      emit_section "$name"
    fi
  done
} >"$slice"

status=0
sh "$slice" "$@" || status=$?
exit "$status"
