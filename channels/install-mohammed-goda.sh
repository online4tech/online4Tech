#!/bin/sh
# Online4Tech Channels - Mohammed Goda Motor (cleaned: adult/test removed)
# WARNING: replaces the receiver's ENTIRE channel list. Backup first.
set -e
URL="https://raw.githubusercontent.com/online4tech/online4Tech/main/channels/clean/channels_mohammed-goda-clean.tar.gz.b64"
TS=$(date +%Y%m%d_%H%M%S); BK="/etc/enigma2/backup_o4t_$TS"; mkdir -p "$BK"
cp /etc/enigma2/lamedb /etc/enigma2/bouquets.tv /etc/enigma2/bouquets.radio /etc/enigma2/userbouquet.* "$BK/" 2>/dev/null || true
cd /tmp; wget "$URL" -O channels-clean.tar.gz.b64
base64 -d channels-clean.tar.gz.b64 > channels-clean.tar.gz
rm -rf /tmp/o4t_extract; mkdir -p /tmp/o4t_extract
tar -xzf channels-clean.tar.gz -C /tmp/o4t_extract
SRC=$(dirname $(find /tmp/o4t_extract -name lamedb | head -n 1))
[ -n "$SRC" ] || { echo "lamedb not found, aborting"; exit 1; }
rm -f /etc/enigma2/lamedb /etc/enigma2/lamedb5 /etc/enigma2/*.tv /etc/enigma2/*.radio /etc/enigma2/userbouquet.* /etc/enigma2/bouquets.*
cp -r "$SRC"/* /etc/enigma2/
[ -f /tmp/o4t_extract/etc/tuxbox/satellites.xml ] && cp /tmp/o4t_extract/etc/tuxbox/satellites.xml /etc/tuxbox/satellites.xml || true
rm -rf /tmp/o4t_extract /tmp/channels-clean.tar.gz*
init 4; sleep 2; init 3
echo "Done - Mohammed Goda Motor cleaned list installed. Backup: $BK"
