#!/bin/bash
# Verify a published clipsy release end to end.
#   scripts/check_release.sh            # the latest version on PyPI
#   scripts/check_release.sh 1.10.1     # a specific version
# Read-only: GitHub API (gh) and PyPI JSON. Prints "RELEASE x VERIFIED" and exits 0 when every check passes,
# exits 1 when a check fails, and exits 3 ("NOT CHECKED") when GitHub's API could not be reached; re-run then.
set -uo pipefail

CLIPSY="${CLIPSY_REPO:-brencon/clipsy}"
TAP="${CLIPSY_TAP_REPO:-brencon/homebrew-clipsy}"
PYTHON_FORMULA="${CLIPSY_PYTHON_FORMULA:-python@3.14}"
RESOURCES=(pyobjc-core pyobjc-framework-Cocoa pyobjc-framework-Quartz rumps)

fail=0
unreachable=0
ok()  { echo "  ok    $1" || true; }
bad() { echo "  FAIL  $1" || true; fail=1; }
# A call that never answers is reported as unreachable, not as a missing item
down() { echo "  ERROR GitHub API unreachable: $1" || true; unreachable=1; }
api() {
  local out delay
  for delay in 2 4 8 16 0; do
    out=$(gh api "$@" 2>/dev/null) && { printf '%s\n' "$out"; return 0; }
    sleep "$delay"
  done
  return 1
}
# GitHub's run and commit listings can trail a fresh push by a minute
LISTING_RETRIES=(10 10 10 10)
raw() { api -H "Accept: application/vnd.github.raw" "repos/$1/contents/$2"; }

command -v gh >/dev/null || { echo "gh (GitHub CLI) is required"; exit 2; }
VER="${1:-$(curl -fsS https://pypi.org/pypi/clipsy/json | python3 -c "import json,sys; print(json.load(sys.stdin)['info']['version'])")}"
[ -n "$VER" ] || { echo "could not determine a version"; exit 2; }
TAG="v$VER"
echo "Checking clipsy $VER"

echo "1. tag and Release workflow"
if ! tag_info=$(api "repos/$CLIPSY/commits/$TAG" -q '"\(.sha) \(.parents[0].sha) \(.commit.message|split("\n")[0])"'); then
  if gh api "repos/$CLIPSY" >/dev/null 2>&1; then
    bad "tag $TAG not found"; echo; echo "RELEASE $VER NOT VERIFIED"; exit 1
  fi
  down "repos/$CLIPSY"; echo; echo "RELEASE $VER NOT CHECKED (GitHub API unreachable; re-run)"; exit 3
fi
read -r tag_sha trigger_sha tag_msg <<<"$tag_info"
ok "tag $TAG at ${tag_sha:0:7} ($tag_msg)"
run=""
for delay in "${LISTING_RETRIES[@]}" 0; do
  if ! run=$(api "repos/$CLIPSY/actions/workflows/release.yml/runs?head_sha=$trigger_sha" \
    -q '.workflow_runs[0] | select(.) | "\(.id) \(.status) \(.conclusion)"'); then
    run="unreachable"; break
  fi
  [[ "$run" == *" completed "* ]] && break
  sleep "$delay"
done
if [ "$run" = "unreachable" ]; then
  down "Release runs"
elif [ -z "$run" ]; then
  bad "no Release run found for ${trigger_sha:0:7} (runs expire after the repo's retention period)"
else
  id=${run%% *}
  [[ "$run" == *" completed success" ]] && ok "Release run $id success" || bad "Release run $id: ${run#* }"
  if jobs=$(api "repos/$CLIPSY/actions/runs/$id/jobs" -q '.jobs[] | "\(.name) \(.conclusion)"'); then
    for job in release update-homebrew; do
      c=$(awk -v j="$job" '$1==j{print $2; exit}' <<<"$jobs")
      [ "$c" = "success" ] && ok "job $job success" || bad "job $job: ${c:-not found}"
    done
  else
    down "jobs of Release run $id"
  fi
fi
if api "repos/$CLIPSY/releases/tags/$TAG" >/dev/null; then
  ok "GitHub release $TAG exists"
elif gh api "repos/$CLIPSY" >/dev/null 2>&1; then
  bad "no GitHub release $TAG"
else
  down "GitHub release $TAG"
fi

echo "2. PyPI"
sdist_sha=""
if pypi=$(curl -fsS --retry 3 "https://pypi.org/pypi/clipsy/$VER/json" 2>/dev/null); then
  ok "clipsy $VER on PyPI"
  sdist_sha=$(python3 -c "import json,sys; d=json.loads(sys.argv[1]); print(next((u['digests']['sha256'] for u in d['urls'] if u['packagetype']=='sdist'), ''))" "$pypi")
  [ -n "$sdist_sha" ] && ok "sdist published" || bad "no sdist for $VER on PyPI"
else
  bad "clipsy $VER not on PyPI"
fi

echo "3. CHANGELOG.md on main"
if changelog=$(raw "$CLIPSY" CHANGELOG.md); then
  first=$(awk '/<!-- version list -->/{f=1;next} f&&NF{print;exit}' <<<"$changelog")
  [[ "$first" == "## v$VER" || "$first" == "## v$VER "* ]] && ok "newest section: $first" \
    || bad "newest section under '<!-- version list -->' is '${first:-none}', expected ## v$VER"
else
  down "CHANGELOG.md"
fi

echo "4. Homebrew tap"
tap_commit=missing
for delay in "${LISTING_RETRIES[@]}" 0; do
  if ! subjects=$(api "repos/$TAP/commits?per_page=30" -q '.[].commit.message|split("\n")[0]'); then
    tap_commit=unreachable; break
  fi
  grep -qxF "Update clipsy to $VER" <<<"$subjects" && { tap_commit=found; break; }
  sleep "$delay"
done
case $tap_commit in
  found) ok "tap commit 'Update clipsy to $VER'" ;;
  unreachable) down "tap commits" ;;
  *) bad "no tap commit 'Update clipsy to $VER' in the last 30" ;;
esac
if ! formula=$(raw "$TAP" Formula/clipsy.rb); then
  down "Formula/clipsy.rb"
else
  grep -qF "clipsy-$VER.tar.gz" <<<"$formula" && ok "url is clipsy-$VER.tar.gz" || bad "url is not clipsy-$VER.tar.gz"
  if [ -n "$sdist_sha" ]; then
    top_sha=$(awk '/^  sha256 "/{gsub(/"/,"",$2); print $2; exit}' <<<"$formula")
    [ "$top_sha" = "$sdist_sha" ] && ok "sha256 matches the PyPI sdist" || bad "sha256 $top_sha does not match PyPI $sdist_sha"
  fi
  grep -qF "depends_on \"$PYTHON_FORMULA\"" <<<"$formula" && ok "$PYTHON_FORMULA" || bad "formula does not depend on $PYTHON_FORMULA"
  for r in "${RESOURCES[@]}"; do
    grep -qF "resource \"$r\"" <<<"$formula" && ok "resource $r" || bad "missing resource $r"
  done
  n=$(grep -c '^  resource "' <<<"$formula")
  [ "$n" = "${#RESOURCES[@]}" ] && ok "exactly ${#RESOURCES[@]} resources" || bad "$n resources, expected ${#RESOURCES[@]}"
fi
echo
if [ $fail = 1 ]; then
  echo "RELEASE $VER NOT VERIFIED"; exit 1
elif [ $unreachable = 1 ]; then
  echo "RELEASE $VER NOT CHECKED (GitHub API unreachable; re-run)"; exit 3
fi
echo "RELEASE $VER VERIFIED"
exit 0
