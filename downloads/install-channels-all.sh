#!/bin/sh
# Online4Tech Channels - universal clean channel file installer
# Works on Dreambox (DreamOS) and Vu+ / OpenATV (opkg images)
# wget -q --no-check-certificate https://raw.githubusercontent.com/online4tech/online4Tech/main/downloads/install-channels-all.sh -O - | /bin/sh

BASE="https://raw.githubusercontent.com/online4tech/online4Tech/main/downloads"
TMP="/tmp/o4t-channels-all"
BACKUP="/root/o4t-channels-backup-$(date +%Y%m%d-%H%M%S)"

# Detect image type: DreamOS uses dpkg/apt + systemd, OpenATV uses opkg
if [ -d /etc/dpkg ] || command -v dpkg >/dev/null 2>&1 || grep -qi dreambox /proc/stb/info/model 2>/dev/null; then
    VARIANT="DreamOS"
    FILE="Online4Tech-Channels-DreamOS-2026-12-20.tar.gz.b64"
else
    VARIANT="OpenATV"
    FILE="Online4Tech-Channels-OpenATV-2026-12-20.tar.gz.b64"
fi
URL="$BASE/$FILE"

echo "==============================================="
echo " Online4Tech Channels - $VARIANT"
echo " 9,929 channels - 56 bouquets - clean list"
echo "==============================================="

mkdir -p "$TMP" "$BACKUP" || exit 1

echo "Backing up current channel files to $BACKUP ..."
cp -a /etc/enigma2/lamedb /etc/enigma2/lamedb5 /etc/enigma2/bouquets.tv /etc/enigma2/bouquets.radio "$BACKUP"/ 2>/dev/null
cp -a /etc/enigma2/userbouquet.* "$BACKUP"/ 2>/dev/null
cp -a /etc/tuxbox/satellites.xml "$BACKUP"/ 2>/dev/null

echo "Downloading $VARIANT channel file ..."
if command -v curl >/dev/null 2>&1; then
    curl -k -sL "$URL" -o "$TMP/list.b64" || wget -q --no-check-certificate "$URL" -O "$TMP/list.b64"
else
    wget -q --no-check-certificate "$URL" -O "$TMP/list.b64" || wget -q "$URL" -O "$TMP/list.b64"
fi

if [ ! -s "$TMP/list.b64" ]; then
    echo "ERROR: download failed. Check internet connection."
    exit 1
fi

if command -v base64 >/dev/null 2>&1; then
    base64 -d "$TMP/list.b64" > "$TMP/list.tar.gz" 2>/dev/null || base64 -D "$TMP/list.b64" > "$TMP/list.tar.gz"
elif command -v openssl >/dev/null 2>&1; then
    openssl base64 -d -in "$TMP/list.b64" -out "$TMP/list.tar.gz"
else
    echo "ERROR: no base64 decoder found."
    exit 1
fi

if [ ! -s "$TMP/list.tar.gz" ]; then
    echo "ERROR: decode failed."
    exit 1
fi

mkdir -p "$TMP/extract"
tar -xzf "$TMP/list.tar.gz" -C "$TMP/extract" || { echo "ERROR: extract failed."; exit 1; }

if [ ! -f "$TMP/extract/etc/enigma2/lamedb" ] || [ ! -f "$TMP/extract/etc/enigma2/bouquets.tv" ]; then
    echo "ERROR: package incomplete, nothing changed."
    exit 1
fi

for f in /etc/enigma2/userbouquet.*; do
    [ -e "$f" ] || continue
    base=$(basename "$f")
    if [ ! -e "$TMP/extract/etc/enigma2/$base" ]; then
        rm -f "$f"
    fi
done

cp -a "$TMP/extract/etc/enigma2/." /etc/enigma2/
cp -a "$TMP/extract/etc/tuxbox/." /etc/tuxbox/ 2>/dev/null
rm -rf "$TMP"

echo "Installed successfully ($VARIANT)."
echo "Backup of previous list: $BACKUP"
echo "Restarting Enigma2 GUI ..."

if command -v systemctl >/dev/null 2>&1; then
    systemctl restart enigma2
else
    init 4; sleep 2; init 3
fi

echo "Done - Online4Tech Channels installed."
