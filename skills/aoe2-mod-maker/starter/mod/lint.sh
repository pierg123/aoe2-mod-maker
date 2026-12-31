# makes the script and checks it. Only the "tail:" lines should show. An error stops the build, a warning does not
cd "$(dirname "$0")" || exit 1
XC=$(python3 -c "import AoE2ScenarioParser, os; print(os.path.join(os.path.dirname(AoE2ScenarioParser.__file__), 'dependencies/xs-check', 'xs-check.exe' if os.name == 'nt' else 'xs-check'))" 2>/dev/null | tail -1); chmod +x "$XC" 2>/dev/null
python3 gen.py || exit 1
for F in $(python3 -c "import data; print(data.FILE)").xs; do "$XC" $F 2>&1 | sed 's/\x1b\[[0-9;]*m//g' > lint.txt
F=$F python3 - <<'P' || exit 1
import re, os, sys
F=os.environ['F']; t=open('lint.txt').read(); L=open(F).read().split('\n'); bad=0
if 'Finished analysing' not in t:
    print('THE SCRIPT WAS NOT CHECKED, the checker xs-check did not run:', t.strip()[:300] or 'it is not there (pip install AoE2ScenarioParser)'); sys.exit(0 if os.environ.get('NOLINT') else 'Set NOLINT=1 to build without it, at your own risk')
for m in re.finditer(r'\[(\d+)\] (Warning|Error): (\w+)\n\s*╭─\[[^:]*:(\d+):(\d+)\](.*?)───╯',t,re.S):
    msg=re.search(r'╰─+ (.*)',m.group(6)); ln=int(m.group(4)); c=int(m.group(5))
    if m.group(3)=='SwappedParams': continue
    bad+=m.group(2)=='Error'; print(m.group(2)[0],m.group(3),ln,c,'|',(msg.group(1) if msg else '')[:110],'|',L[ln-1][max(0,c-1):c+90].strip())
print('tail:',F,t.strip().split('\n')[-1][:200]); sys.exit(f'{bad} errors in the script' if bad else 0)
P
done
