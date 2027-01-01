# everything in one go: script, scenario, checks, package. Stops at the first step that fails and says why
cd "$(dirname "$0")" || exit 1
step() { if ! out=$("$@" 2>&1); then if echo "$out" | grep -q "^PROBLEMS"; then echo "$out" | sed -n '/^PROBLEMS/,$p'; else echo "$out" | tail -15; fi; echo "STOPPED in: $*"; exit 1; fi; }
bash lint.sh | grep -v "^tail:"; [ "${PIPESTATUS[0]}" = 0 ] || { echo "STOPPED in: lint.sh"; exit 1; }
step python3 build.py; echo "$out" | grep "units"
step python3 verify.py; echo "$out" | tail -1
step python3 package.py; echo "$out" | tail -2
