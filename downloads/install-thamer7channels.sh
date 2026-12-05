#!/bin/sh
# THAMER 7 Channels - smart channel manager - one line installer
# Online4Tech mirror - install from our hosted copy:
# wget -q --no-check-certificate https://raw.githubusercontent.com/online4tech/online4Tech/main/downloads/install-thamer7channels.sh -O - | /bin/sh

VERSION="2.0.0"
PKG="enigma2-plugin-extensions-thamer7channels"
IPK="${PKG}_${VERSION}_all.ipk"
AUTHOR_BASE="https://raw.githubusercontent.com/thamerrahem7-cyber/THAMER7/main"
BASE="https://raw.githubusercontent.com/online4tech/online4Tech/main/downloads"
URL="${BASE}/packages/${IPK}"
URL2="https://github.com/thamerrahem7-cyber/THAMER7/releases/download/channels-v${VERSION}/${IPK}"
TMP="/tmp/${IPK}"
LOG="/tmp/thamer7channels_install.log"
OLD="enigma2-plugin-extensions-thamer7"      # channel manager 1.x used the skin's folder name
SKIN="enigma2-plugin-skins-thamer7"
PLUGDIR="/usr/lib/enigma2/python/Plugins/Extensions/THAMER7CM"
PORT=8787
STEPS=6

# ------------------------------------------------------------------ colours
E=$(printf '\033')
if [ -n "$NO_COLOR" ]; then
	N=""; B=""; DIM=""; RED=""; GRN=""; YEL=""; CYN=""; MAG=""; WHT=""; C1=""; C2=""; C3=""; C4=""; C5=""
else
	N="${E}[0m"; B="${E}[1m"; DIM="${E}[2m"
	RED="${E}[1;31m"; GRN="${E}[1;32m"; YEL="${E}[1;33m"; CYN="${E}[1;36m"; MAG="${E}[1;35m"; WHT="${E}[1;37m"
	C1="${E}[1;38;5;141m"; C2="${E}[1;38;5;105m"; C3="${E}[1;38;5;75m"; C4="${E}[1;38;5;45m"; C5="${E}[1;38;5;43m"
fi
LINE="${C2}  ------------------------------------------------------------${N}"
N_STEP=0

step() { N_STEP=$((N_STEP + 1)); printf "  ${C3}[%d/%d]${N} ${WHT}%-42s${N} " "$N_STEP" "$STEPS" "$1"; }
ok() { printf "${GRN}[  OK  ]${N}"; [ -n "$1" ] && printf " ${DIM}%s${N}" "$1"; printf "\n"; }
warn() { printf "${YEL}[ WARN ]${N}"; [ -n "$1" ] && printf " ${YEL}%s${N}" "$1"; printf "\n"; }
skip() { printf "${CYN}[ SKIP ]${N}"; [ -n "$1" ] && printf " ${DIM}%s${N}" "$1"; printf "\n"; }
fail() {
	printf "${RED}[ FAIL ]${N}\n\n"
	printf "  ${RED}x  %s${N}\n" "$1"
	[ -n "$2" ] && printf "  ${DIM}%s${N}\n" "$2"
	printf "\n"
	rm -f "$TMP"
	exit 1
}
human() { awk -v b="$1" 'BEGIN{ if (b>=1048576) printf "%.1f MB", b/1048576; else printf "%d KB", b/1024 }'; }
installed_version() { opkg status "$1" 2>/dev/null | sed -n 's/^Version: //p' | head -n 1; }

# ------------------------------------------------------------------ banner
clear 2>/dev/null
printf "\n"
printf "${C1}   _____ _   _    _    __  __ _____ ____    _____ ${N}\n"
printf "${C2}  |_   _| | | |  / \\\\  |  \\\\/  | ____|  _ \\\\  |___  |${N}\n"
printf "${C3}    | | | |_| | / _ \\\\ | |\\\\/| |  _| | |_) |    / / ${N}\n"
printf "${C4}    | | |  _  |/ ___ \\\\| |  | | |___|  _ <    / /  ${N}\n"
printf "${C5}    |_| |_| |_/_/   \\\\_\\\\_|  |_|_____|_| \\\\_\\\\  /_/   ${N}\n"
printf "\n"
printf "     ${WHT}${B}C H A N N E L S${N}   ${DIM}smart channel manager${N}   ${MAG}v${VERSION}${N}\n"
printf "${LINE}\n\n"
START=$(date +%s 2>/dev/null || echo 0)

# ------------------------------------------------------------------ 1. system
step "Checking the receiver"
[ -x /usr/bin/enigma2 ] || [ -d /usr/lib/enigma2/python ] || fail "This does not look like an Enigma2 receiver."
command -v opkg >/dev/null 2>&1 || fail "opkg was not found on this image."
PY=$( (python3 -V || python -V) 2>&1 | head -n 1)
case "$PY" in
	*"Python 3"*) ok "$PY" ;;
	*) fail "THAMER 7 Channels needs an image with Python 3." "Found: ${PY:-none} (OpenATV 7+, OpenPLi 9+ ...)" ;;
esac

# ------------------------------------------------------------------ 2. space
step "Checking free space"
FREE=$(df -k /usr 2>/dev/null | awk 'NR==2 {print $4}')
if [ -n "$FREE" ] && [ "$FREE" -lt 12288 ]; then
	fail "Not enough free space in flash (need about 12 MB)." "Free: $(human $((FREE * 1024)))"
fi
[ -n "$FREE" ] && ok "$(human $((FREE * 1024))) free" || ok

# ------------------------------------------------------------------ 3. download
step "Downloading v${VERSION}"
rm -f "$TMP"
wget -q --no-check-certificate "$URL" -O "$TMP" 2>/dev/null || curl -s -k -L "$URL" -o "$TMP" 2>/dev/null
if [ ! -s "$TMP" ]; then
	wget -q --no-check-certificate "$URL2" -O "$TMP" 2>/dev/null || curl -s -k -L "$URL2" -o "$TMP" 2>/dev/null
fi
[ -s "$TMP" ] || fail "Download failed." "Check the internet connection / DNS of the receiver."
MAGIC=$(head -c 7 "$TMP" 2>/dev/null)
[ "$MAGIC" = "!<arch>" ] || fail "The downloaded file is not a valid package." "Try again in a minute."
ok "$(human $(wc -c < "$TMP"))"

# ------------------------------------------------------------------ 4. old versions
step "Cleaning older versions"
OLDV=$(installed_version "$OLD")
SKINV=$(installed_version "$SKIN")
FIX_SKIN=""
if [ -n "$OLDV" ]; then
	# the 1.x removal script deleted the whole THAMER7 folder, which the skin also uses: disarm it first
	for d in /var/lib/opkg/info /usr/lib/opkg/info /var/opkg/info /etc/opkg/info; do
		[ -f "$d/$OLD.postrm" ] && printf '#!/bin/sh\nexit 0\n' > "$d/$OLD.postrm"
		[ -f "$d/$OLD.prerm" ] && printf '#!/bin/sh\nexit 0\n' > "$d/$OLD.prerm"
	done
	opkg remove "$OLD" >> "$LOG" 2>&1
	[ -n "$SKINV" ] && FIX_SKIN=1
fi
if [ -d /etc/enigma2/thamer7 ] && [ -f /etc/enigma2/thamer7/state.json ] && [ ! -d /etc/enigma2/thamer7cm ]; then
	mv /etc/enigma2/thamer7 /etc/enigma2/thamer7cm 2>/dev/null
	MOVED=" + settings kept"
fi
if [ -n "$OLDV" ]; then ok "removed $OLDV${MOVED}"; else skip "none found${MOVED}"; fi

# ------------------------------------------------------------------ 5. install
step "Installing THAMER 7 Channels"
opkg install --force-reinstall "$TMP" >> "$LOG" 2>&1
rm -f "$TMP"
NEWV=$(installed_version "$PKG")
if [ "$NEWV" != "$VERSION" ] && [ ! -f "$PLUGDIR/plugin.py" ]; then
	fail "Installation failed." "Details: $LOG"
fi
ok "v${NEWV:-$VERSION}"

# ------------------------------------------------------------------ 6. skin
step "Checking the THAMER 7 skin"
if [ -n "$FIX_SKIN" ]; then
	printf "${YEL}[ FIX  ]${N}\n"
	printf "        ${DIM}restoring the skin setup plugin (old version shared its folder)...${N}\n"
	wget -q --no-check-certificate "$AUTHOR_BASE/installer.sh" -O - 2>/dev/null | sed 's/^killall.*$/:/; s/^clear.*$/:/' | /bin/sh >> "$LOG" 2>&1
	if [ -f /usr/lib/enigma2/python/Plugins/Extensions/THAMER7/plugin.py ]; then
		printf "        ${GRN}skin restored (v$(installed_version "$SKIN"))${N}\n"
	else
		printf "        ${YEL}run the skin installer again to restore its setup plugin${N}\n"
	fi
elif [ -n "$SKINV" ]; then
	ok "skin v$SKINV untouched"
else
	skip "skin not installed"
fi

# ------------------------------------------------------------------ summary
END=$(date +%s 2>/dev/null || echo 0)
IP=$(ip -4 addr show 2>/dev/null | awk '/inet / && $2 !~ /^127\./ {sub(/\/.*/, "", $2); print $2; exit}')
[ -z "$IP" ] && IP=$(ifconfig 2>/dev/null | awk '/inet addr:/ && !/127\.0\.0\.1/ {sub(/addr:/, "", $2); print $2; exit}')
printf "\n${LINE}\n"
printf "   ${GRN}${B}THAMER 7 Channels v${VERSION} installed successfully${N}  ${DIM}(%ss)${N}\n\n" "$((END - START))"
printf "   ${C3}>${N} ${WHT}Open${N}        Plugins / Main menu  ->  ${CYN}THAMER 7 Channels${N}\n"
[ -n "$IP" ] && printf "   ${C3}>${N} ${WHT}Phone panel${N} ${CYN}http://%s:%s${N}  ${DIM}(PIN on the TV screen)${N}\n" "$IP" "$PORT"
printf "   ${C3}>${N} ${WHT}Log${N}         ${DIM}%s${N}\n" "$LOG"
printf "${LINE}\n\n"

if [ -n "$NORESTART" ]; then
	printf "   ${YEL}Restart the GUI to start the plugin.${N}\n\n"
	exit 0
fi
printf "   ${WHT}Restarting the GUI in ${N}"
for i in 5 4 3 2 1; do
	printf "${C4}${B}%s${N} " "$i"
	sleep 1
done
printf "\n\n"
killall -9 enigma2 >/dev/null 2>&1
exit 0
