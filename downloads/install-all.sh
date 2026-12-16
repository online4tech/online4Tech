#!/bin/sh
# Online4Tech - Install All Our Plugins
# البانل + الفيدات + ملف القنوات + EPG + الكيت + البوابة
# Telnet:
#   wget -q --no-check-certificate https://raw.githubusercontent.com/online4tech/online4Tech/main/downloads/install-all.sh -O - | /bin/sh
# One plugin failing does not stop the others. GUI restarts once at the end.

OK=""; FAIL=""
say() { echo ""; echo "=================================================="; echo ">>> $1"; echo "=================================================="; }

# Detect package type: DreamOS (deb) vs open-source (ipk)
EXT="ipk"
if grep -qi "opendreambox" /etc/issue /etc/os-release /etc/image-version 2>/dev/null; then EXT="deb"; fi
if [ ! -x /usr/bin/opkg ] && [ -x /usr/bin/dpkg ]; then EXT="deb"; fi
echo "Online4Tech - تثبيت كل بلجناتنا / Installing all Online4Tech plugins (package: $EXT)"

dl() { # url outfile
  rm -f "$2"
  if command -v curl >/dev/null 2>&1; then curl -s -k -L "$1" -o "$2"; else wget -q --no-check-certificate -O "$2" "$1"; fi
  [ -s "$2" ]
}

install_pkg() { # name url [b64]
  NAME="$1"; URL="$2"; B64="$3"
  FILE="/tmp/o4t-$(echo "$NAME" | tr ' ' '_').$EXT"
  say "تثبيت $NAME ..."
  if ! dl "$URL" "$FILE.tmp"; then echo "[FAIL] $NAME download"; FAIL="$FAIL $NAME"; return 1; fi
  if [ "$B64" = "b64" ]; then
    if ! base64 -d "$FILE.tmp" > "$FILE" 2>/dev/null; then echo "[FAIL] $NAME decode"; FAIL="$FAIL $NAME"; return 1; fi
    rm -f "$FILE.tmp"
  else mv "$FILE.tmp" "$FILE"; fi
  if [ "$EXT" = "deb" ]; then
    dpkg -i --force-overwrite "$FILE" >/tmp/o4t-install.log 2>&1 || apt-get install -f -y >>/tmp/o4t-install.log 2>&1
  else
    opkg install --force-reinstall --force-overwrite "$FILE" >/tmp/o4t-install.log 2>&1
  fi
  if [ $? -eq 0 ]; then echo "[OK] $NAME"; OK="$OK $NAME"; else echo "[FAIL] $NAME - see /tmp/o4t-install.log"; FAIL="$FAIL $NAME"; fi
  rm -f "$FILE"
}

# Backup settings + channel list first
say "نسخة احتياطية / Backup"
BK="/media/hdd"; [ -d "$BK" ] || BK="/tmp"
BKDIR="$BK/o4t-backup-$(date +%Y%m%d-%H%M%S 2>/dev/null || echo now)"
mkdir -p "$BKDIR" 2>/dev/null
cp -a /etc/enigma2/settings "$BKDIR/" 2>/dev/null
cp -a /etc/enigma2/lamedb /etc/enigma2/lamedb5 "$BKDIR/" 2>/dev/null
cp -a /etc/enigma2/bouquets.tv /etc/enigma2/bouquets.radio "$BKDIR/" 2>/dev/null
echo "Backup: $BKDIR"

RAW="https://raw.githubusercontent.com/online4tech"

# 1) Panel (official installer)
say "تثبيت Panel ..."
if wget -q --no-check-certificate -O - https://raw.githubusercontent.com/online4tech/Online4Tech-Panel1/panel-v2/install.sh | sh; then
  echo "[OK] Panel"; OK="$OK Panel"
else echo "[FAIL] Panel"; FAIL="$FAIL Panel"; fi
# 2) Feeds v1.0.44
install_pkg "Feeds-1.0.44" "$RAW/Online4Tech-Feeds/main/downloads/enigma2-plugin-extensions-online4techfeeds_1.0.44_all.$EXT"
# 3) Channels v1.4.1 (latest tarball, extracts to /usr/lib/enigma2/...)
say "تثبيت Channels-1.4.1 ..."
if dl "$RAW/online4Tech/main/downloads/Online4TechChannels.tar.gz" /tmp/o4t-channels.tar.gz \
   && tar -xzf /tmp/o4t-channels.tar.gz -C /; then
  echo "[OK] Channels-1.4.1"; OK="$OK Channels-1.4.1"
else echo "[FAIL] Channels-1.4.1"; FAIL="$FAIL Channels-1.4.1"; fi
rm -f /tmp/o4t-channels.tar.gz
# 4) EPG v1.10.0
install_pkg "EPG-1.10.0" "$RAW/online4Tech/main/Online4TechEPG/dist/enigma2-plugin-extensions-online4techepg_1.10.0_all.$EXT"
# 5) Toolkit (الكيت) v1.4.0 - ipk only
install_pkg "Toolkit-1.4.0" "$RAW/claude-ipk/main/releases/toolkit/enigma2-plugin-extensions-online4techtoolkit_1.4.0_all.ipk"
# 6) Portal / WebControl (البوابة) - official installer
say "تثبيت Portal ..."
if wget -qO- https://raw.githubusercontent.com/online4tech/webcontrol1/main/install.sh | sh; then
  echo "[OK] Portal"; OK="$OK Portal"
else echo "[FAIL] Portal"; FAIL="$FAIL Portal"; fi

say "النتيجة / Result"
echo "Installed OK:$OK"
[ -n "$FAIL" ] && echo "Failed:$FAIL (log: /tmp/o4t-install.log)"
echo "Online4Tech - https://t.me/Online4tech - WhatsApp: https://wa.me/201006699169"
echo ""
echo ">>> إعادة تشغيل الواجهة بعد 5 ثواني / Restarting GUI in 5 seconds (Ctrl+C to cancel)"
sleep 5
init 4; sleep 2; init 3
