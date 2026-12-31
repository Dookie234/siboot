#!/bin/sh
# Tests the loopback VPN from a-Shell and says which part is at fault:
#   curl -fsSL https://raw.githubusercontent.com/Dookie234/siboot/main/ashell/vpntest.sh | sh
# It needs siboot installed, and changes nothing. No exit and no cd, as in install.sh.
FILE="$HOME/Documents/.siboot/vpntest.py"
rm -f "$FILE"
curl -fsSL --connect-timeout 20 -o "$FILE" "${VPNTEST_BASE:-https://raw.githubusercontent.com/Dookie234/siboot/main}/ashell/vpntest.py"
if [ -f "$FILE" ]; then
  python3 "$FILE"
  rm -f "$FILE"
else
  echo "Couldn't download the test. Is siboot installed, and are you online?"
fi
