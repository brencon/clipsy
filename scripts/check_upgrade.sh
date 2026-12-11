#!/bin/bash
# Verify the clipsy running under the login agent after `pipx upgrade clipsy`.
#   scripts/check_upgrade.sh            # expects the latest version on PyPI
#   scripts/check_upgrade.sh 1.10.1     # expects a specific version
# Read-only: pipx metadata, launchctl list, ps and the log. Never starts, stops or changes clipsy.
# Prints "UPGRADE TO x VERIFIED" and exits 0 when every check passes.
set -uo pipefail

LABEL=com.clipsy.app
VENVS="$(pipx environment --value PIPX_LOCAL_VENVS 2>/dev/null || echo "$HOME/.local/pipx/venvs")"
VENV="$VENVS/clipsy"
BIN="$(pipx environment --value PIPX_BIN_DIR 2>/dev/null || echo "$HOME/.local/bin")/clipsy"
DATA_DIR="${CLIPSY_DATA_DIR:-$HOME/.local/share/clipsy}"
LOG="${CLIPSY_LOG:-$DATA_DIR/clipsy.log}"

fail=0
ok()  { echo "  ok    $1"; }
bad() { echo "  FAIL  $1"; fail=1; }

VER="${1:-$(curl -fsS https://pypi.org/pypi/clipsy/json | python3 -c "import json,sys; print(json.load(sys.stdin)['info']['version'])")}"
echo "Checking the running clipsy against $VER"

echo "1. installed copy"
read -r inst_ver venv_py < <("$VENV/bin/python" -c "import importlib.metadata as m,platform; print(m.version('clipsy'), platform.python_version())" 2>/dev/null)
[ "${inst_ver:-}" = "$VER" ] && ok "pipx has clipsy $inst_ver (Python $venv_py)" || bad "pipx has clipsy ${inst_ver:-none}, expected $VER"
dist=$(ls -d "$VENV"/lib/python*/site-packages/clipsy-"${inst_ver:-x}".dist-info 2>/dev/null | head -1)
installed_at=$([ -n "$dist" ] && stat -f %m "$dist" || echo 0)

echo "2. running process"
pid=$(launchctl list | awk -v l="$LABEL" '$3==l{print $1}')
if [ -z "$pid" ] || [ "$pid" = "-" ]; then
  bad "$LABEL is not running"; pid=""
else
  lstart=$(ps -o lstart= -p "$pid" | xargs)
  ok "$LABEL running as pid $pid (since $lstart)"
  started=$(date -j -f "%a %b %d %T %Y" "$lstart" +%s 2>/dev/null || echo "")
  if [ "$installed_at" != 0 ] && [ -n "$started" ]; then
    [ "$started" -ge "$installed_at" ] && ok "process started after the upgrade" \
      || bad "process started before the upgrade was installed (still running the old code)"
  fi
  ps -o command= -p "$pid" | grep -qF "$BIN run" && ok "runs $BIN" || bad "pid $pid is not $BIN: $(ps -o command= -p "$pid")"
fi
others=$(ps -axo pid=,command= | grep -E '[c]lipsy( run|$)|-m [c]lipsy' | grep -v check_upgrade | awk -v p="$pid" '$1!=p{print}')
[ -z "$others" ] && ok "no other clipsy process" || bad "other clipsy processes: $(echo "$others" | tr '\n' ';')"

echo "3. log for pid ${pid:-?}"
if [ -n "$pid" ] && [ -f "$LOG" ]; then
  start_line="clipsy.lifecycle: Clipsy $VER starting (pid $pid, Python "
  n=$(grep -cF "$start_line" "$LOG")
  if [ "$n" = "1" ]; then
    line=$(grep -nF "$start_line" "$LOG" | cut -d: -f1)
    run_py=$(sed -n "${line}p" "$LOG" | sed -E 's/.*Python ([0-9.]+)\).*/\1/')
    ok "startup line once: Clipsy $VER, pid $pid, Python $run_py"
    [ "$run_py" = "${venv_py:-}" ] && ok "running Python matches the pipx venv" || bad "running Python $run_py, venv Python ${venv_py:-?}"
    since=$(tail -n +"$line" "$LOG")
    status_re='clipsy\.app: Auto-paste ((on|off); Accessibility permission|is on but Accessibility permission is missing)'
    a=$(grep -cE "$status_re" <<<"$since")
    [ "$a" = "1" ] && ok "auto-paste status logged once: $(grep -E "$status_re" <<<"$since" | sed 's/.*clipsy.app: //')" \
      || bad "auto-paste status logged $a times since startup, expected 1"
    grep -qF "Accessibility permission is missing" <<<"$since" && bad "Accessibility permission is missing (auto-paste will copy only)" || ok "no missing-permission warning"
    errs=$(grep -cE "\[ERROR\]|Traceback" <<<"$since")
    [ "$errs" = "0" ] && ok "no errors since startup" || bad "$errs error lines since startup"
  else
    bad "startup line for Clipsy $VER pid $pid appears $n times, expected 1"
  fi
else
  bad "no running pid, or no log at $LOG"
fi

echo
echo "Manual: click an entry in the menu and check that it pastes."
[ $fail = 0 ] && echo "UPGRADE TO $VER VERIFIED" || echo "UPGRADE TO $VER NOT VERIFIED"
exit $fail
