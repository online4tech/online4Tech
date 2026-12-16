#!/bin/sh
# Online4Tech Channels v1.3.2 installer (cleaned channel lists)
set -e
cd /tmp
wget https://raw.githubusercontent.com/online4tech/online4Tech/main/downloads/enigma2-plugin-extensions-online4techchannels_1.3.2_all.ipk.b64 -O o4t.ipk.b64
base64 -d o4t.ipk.b64 > o4t.ipk
opkg install --force-reinstall /tmp/o4t.ipk || dpkg -i /tmp/o4t.ipk || true
init 4; sleep 2; init 3
echo "Online4Tech Channels v1.3.2 installed"
