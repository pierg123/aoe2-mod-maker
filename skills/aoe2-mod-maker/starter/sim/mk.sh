# checks the script and builds the simulator: sim/play
cd "$(dirname "$0")" || exit 1; rm -f play
which g++ > /dev/null || { echo "g++ is missing, so the simulator cannot be built"; exit 1; }
bash ../mod/lint.sh && python3 conv.py && python3 mkmap.py || exit 1
g++ -std=c++17 -O2 -w -o play play.cpp > cc.txt 2>&1; [ -x play ] || { grep -E "error" cc.txt | head -20; echo "The simulator was not built. A function that is \"not declared\" has to be added to game.hpp"; exit 1; }
rm -f cc.txt; ls play
