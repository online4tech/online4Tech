#!/bin/sh
# Online4Tech Channels — install the "Ahmed Tharwt" channel list
# Channel package: https://github.com/emilnabil/channel-ahmed-tharwat/raw/refs/heads/main/channels_backup_by-Ahmed-Tharwat-Aelnily.tar.gz
# Channel lists by Emil Nabil (https://github.com/emilnabil)
# (629 KB, checked 2026-12-01)
#
# WARNING: installing replaces the receiver's ENTIRE channel list.
# A backup of the current list is saved first to
# /etc/enigma2/backup_emil_<timestamp>/ (last 5 backups are kept by the plugin).
#
# Run over telnet/SSH as root:
#   wget https://raw.githubusercontent.com/online4tech/online4Tech/main/channels/install-ahmed-tharwt.sh -O /tmp/install-channels.sh && sh /tmp/install-channels.sh

set -e

TARBALL="channels_backup_by-Ahmed-Tharwat-Aelnily.tar.gz"
URL="https://github.com/emilnabil/channel-ahmed-tharwat/raw/refs/heads/main/channels_backup_by-Ahmed-Tharwat-Aelnily.tar.gz"
NAME="Ahmed Tharwt"

echo "=== Online4Tech Channels: installing $NAME channel list ==="

# 1) Back up the current channels
TS=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="/etc/enigma2/backup_emil_$TS"
echo "Backing up current channels to $BACKUP_DIR ..."
mkdir -p "$BACKUP_DIR"
cp /etc/enigma2/lamedb /etc/enigma2/lamedb5 /etc/enigma2/bouquets.tv /etc/enigma2/bouquets.radio /etc/enigma2/userbouquet.* "$BACKUP_DIR/" 2>/dev/null || true

# 2) Download the channel package
echo "Downloading $TARBALL ..."
cd /tmp
wget "$URL" -O "$TARBALL"

# 3) Extract it
echo "Extracting ..."
rm -rf /tmp/emil_extract
mkdir -p /tmp/emil_extract
tar -xzf "/tmp/$TARBALL" -C /tmp/emil_extract

# 4) Validate the package BEFORE deleting the old list
LAMEDB=$(find /tmp/emil_extract -name lamedb | head -n 1)
if [ -z "$LAMEDB" ]; then
  echo "ERROR: lamedb not found in the downloaded package — aborting."
  echo "Your old channel list is untouched. Backup (if any) is in $BACKUP_DIR"
  exit 1
fi
SRC_DIR=$(dirname "$LAMEDB")

# 5) Delete the old channel files (install replaces the whole list)
echo "Removing old channel files ..."
rm -f /etc/enigma2/lamedb /etc/enigma2/lamedb5 /etc/enigma2/blacklist /etc/enigma2/whitelist /etc/enigma2/whitelist_streamrelay
rm -f /etc/enigma2/*.tv /etc/enigma2/*.radio /etc/enigma2/*.del /etc/enigma2/userbouquet.* /etc/enigma2/bouquets.*

# 6) Copy the new channel files into /etc/enigma2
echo "Installing new channel files ..."
cp -r "$SRC_DIR"/* /etc/enigma2/

# 7) satellites.xml, if the package includes one
if [ -f /tmp/emil_extract/etc/tuxbox/satellites.xml ]; then
  echo "Installing satellites.xml ..."
  cp /tmp/emil_extract/etc/tuxbox/satellites.xml /etc/tuxbox/satellites.xml
fi

# 8) Clean up and restart Enigma2 so the new channels load
echo "Cleaning up ..."
rm -rf /tmp/emil_extract "/tmp/$TARBALL"

echo "Restarting Enigma2 ..."
init 4; sleep 2; init 3
echo "Done — $NAME channel list installed."
