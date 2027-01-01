#!/bin/bash
# Installs what the kit needs. Run it in the unpacked kit.
T=$(mktemp -d)
# First the ordinary way, which is right in a virtual environment. A Python that belongs to the system refuses that: then into this user's own packages,
# which leaves the system's alone. Only if that does not work either, the way it was done before.
get() { python3 -m pip install -q "$@" 2>"$T/pip.txt"; }
need() { python3 -c "import $1" 2>/dev/null || get "$2" || get --user --break-system-packages "$2" || get --break-system-packages "$2"; }
need AoE2ScenarioParser AoE2ScenarioParser==0.9.9; need PIL pillow
if ! python3 -c "import AoE2ScenarioParser, PIL" >"$T/imp.txt" 2>&1; then
    tail -3 "$T/pip.txt" 2>/dev/null; tail -1 "$T/imp.txt"
    echo "NOT READY: the Python packages could not be installed, and without them nothing can be built. They come from pypi.org and files.pythonhosted.org."; exit 1
fi
which g++ > /dev/null || echo "g++ is missing. The mod can be built, but the simulator cannot."
echo ready
