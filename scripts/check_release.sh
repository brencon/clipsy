#!/bin/bash
# Verify a published clipsy release end to end.
#   scripts/check_release.sh            # the latest version on PyPI
#   scripts/check_release.sh 1.10.1     # a specific version
# Read-only: GitHub API (gh) and PyPI JSON. Prints "RELEASE x VERIFIED" and exits 0 when every check passes.
set -uo pipefail

CLIPSY="${CLIPSY_REPO:-brencon/clipsy}"
TAP="${CLIPSY_TAP_REPO:-brencon/homebrew-clipsy}"
PYTHON_FORMULA="${CLIPSY_PYTHON_FORMULA:-python@3.14}"
RESOURCES=(pyobjc-core pyobjc-framework-Cocoa pyobjc-framework-Quartz rumps)

fail=0
ok()  { echo "  ok    $1" || true; }
bad() { echo "  FAIL  $1" || true; fail=1; }
api() { local out; for _ in 1 2 3; do out=$(gh api "$@" 2>/dev/null) && { printf '%s\n' "$out"; return 0; }; sleep 3; done; return 1; }
raw() { api -H "Accept: application/vnd.github.raw" "repos/$1/contents/$2"; }

command -v gh >/dev/null || { echo "gh (GitHub CLI) is required"; exit 2; }
VER="${1:-$(curl -fsS https://pypi.org/pypi/clipsy/json | python3 -c "import json,sys; print(json.load(sys.stdin)['info']['version'])")}"
[ -n "$VER" ] || { echo "could not determine a version"; exit 2; }
TAG="v$VER"
echo "Checking clipsy $VER"

echo "1. tag and Release workflow"
if ! tag_info=$(api "repos/$CLIPSY/commits/$TAG" -q '"\(.sha) \(.parents[0].sha) \(.commit.message|split("\n")[0])"'); then
  bad "tag $TAG not found"; echo; echo "RELEASE $VER NOT VERIFIED"; exit 1
fi
read -r tag_sha trigger_sha tag_msg <<<"$tag_info"
ok "tag $TAG at ${tag_sha:0:7} ($tag_msg)"
run=$(api "repos/$CLIPSY/actions/workflows/release.yml/runs?head_sha=$trigger_sha" \
  -q '.workflow_runs[0] | select(.) | "\(.id) \(.status) \(.conclusion)"')
if [ -z "$run" ]; then
  bad "no Release run found for ${trigger_sha:0:7} (runs expire after the repo's retention period)"
else
  id=${run%% *}
  [[ "$run" == *" completed success" ]] && ok "Release run $id success" || bad "Release run $id: ${run#* }"
  for job in release update-homebrew; do
    c=$(api "repos/$CLIPSY/actions/runs/$id/jobs" -q ".jobs[] | select(.name==\"$job\") | .conclusion" | head -1)
    [ "$c" = "success" ] && ok "job $job success" || bad "job $job: ${c:-not found}"
  done
fi
api "repos/$CLIPSY/releases/tags/$TAG" >/dev/null && ok "GitHub release $TAG exists" || bad "no GitHub release $TAG"

echo "2. PyPI"
sdist_sha=""
if pypi=$(curl -fsS "https://pypi.org/pypi/clipsy/$VER/json" 2>/dev/null); then
  ok "clipsy $VER on PyPI"
  sdist_sha=$(python3 -c "import json,sys; d=json.loads(sys.argv[1]); print(next((u['digests']['sha256'] for u in d['urls'] if u['packagetype']=='sdist'), ''))" "$pypi")
  [ -n "$sdist_sha" ] && ok "sdist published" || bad "no sdist for $VER on PyPI"
else
  bad "clipsy $VER not on PyPI"
fi

echo "3. CHANGELOG.md on main"
first=$(raw "$CLIPSY" CHANGELOG.md | awk '/<!-- version list -->/{f=1;next} f&&NF{print;exit}')
[[ "$first" == "## v$VER" || "$first" == "## v$VER "* ]] && ok "newest section: $first" \
  || bad "newest section under '<!-- version list -->' is '${first:-none}', expected ## v$VER"

echo "4. Homebrew tap"
api "repos/$TAP/commits?per_page=30" -q '.[].commit.message|split("\n")[0]' | grep -qxF "Update clipsy to $VER" \
  && ok "tap commit 'Update clipsy to $VER'" || bad "no tap commit 'Update clipsy to $VER' in the last 30"
formula=$(raw "$TAP" Formula/clipsy.rb)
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

echo
[ $fail = 0 ] && echo "RELEASE $VER VERIFIED" || echo "RELEASE $VER NOT VERIFIED"
exit $fail
