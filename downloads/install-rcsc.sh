#!/bin/sh
#
# RCSC (Remote Channel Stream Converter) - Smart Installer v2.1.2
# Installs RCSC on any Enigma2 receiver.
# Detects the image (DreamOS vs open-source), the CPU architecture and the
# Python version, then downloads and installs the matching package.
# NOTE: the two packages are different versions — open-source images use
# 2.1.2 (.ipk), DreamOS uses 2.0.5 (.deb).
#
# Telnet command:
#   wget -q --no-check-certificate https://raw.githubusercontent.com/online4tech/online4Tech/main/downloads/install-rcsc.sh -O - | /bin/sh
#

# --- Colours ---
RED='\033[1;31m'
GREEN='\033[1;32m'
YELLOW='\033[1;33m'
BLUE='\033[1;34m'
CYAN='\033[1;36m'
NC='\033[0m'

REPO_BASE_URL="https://raw.githubusercontent.com/online4tech/online4Tech/main/downloads"
PLUGIN_VERSION="2.1.2"
PLUGIN_DIR="/usr/lib/enigma2/python/Plugins/Extensions/RemoteChannelStreamConverter"

info()    { echo -e "${BLUE}[ INFO ]${NC} $1"; }
success() { echo -e "${GREEN}[ OK ]${NC} $1"; }
warn()    { echo -e "${YELLOW}[ WARN ]${NC} $1"; }
error()   { echo -e "${RED}[ ERROR ]${NC} $1"; }
divider() { echo -e "${CYAN}========================================================================${NC}"; }

# Download helper: tries curl first, then wget.
# If neither exists, installs one with the right package manager.
download_file() {
    URL="$1"
    OUT_FILE="$2"
    rm -f "$OUT_FILE"

    if command -v curl >/dev/null 2>&1; then
        curl -s -k -L "$URL" -o "$OUT_FILE"
        return $?
    fi

    if command -v wget >/dev/null 2>&1; then
        wget -q --no-check-certificate -O "$OUT_FILE" "$URL"
        return $?
    fi

    warn "Neither curl nor wget found. Trying to install one..."
    if [ "$IS_DREAMOS" = true ]; then
        apt-get update >/dev/null 2>&1
        apt-get install -y wget curl >/dev/null 2>&1
    else
        opkg update >/dev/null 2>&1
        opkg install wget curl >/dev/null 2>&1
    fi

    if command -v wget >/dev/null 2>&1; then
        wget -q --no-check-certificate -O "$OUT_FILE" "$URL"
        return $?
    fi

    if command -v curl >/dev/null 2>&1; then
        curl -s -k -L "$URL" -o "$OUT_FILE"
        return $?
    fi

    return 1
}

clear
divider
echo -e "${GREEN}              Installing RCSC v${PLUGIN_VERSION}              ${NC}"
echo -e "${YELLOW}                        Online4Tech - Ahmed Ramih                    ${NC}"
divider
echo ""

# 1. Detect image type (DreamOS vs open-source)
info "Detecting image type..."
IS_DREAMOS=false
if grep -qi "opendreambox" /etc/issue /etc/os-release /etc/image-version 2>/dev/null; then
    IS_DREAMOS=true
    success "Image type: ${YELLOW}DreamOS (opendreambox)${NC}"
else
    if [ -f /etc/issue ]; then
        IMAGE_NAME=$(sed -n '1p' /etc/issue | sed -e 's/[Ww]elcome to //g' -e 's/\\n//g' -e 's/\\l//g' | awk '{print $1}')
    else
        IMAGE_NAME="Open Source / Others"
    fi
    success "Image type: ${YELLOW}${IMAGE_NAME}${NC}"
fi
echo ""

# 2. Detect architecture (display only - the package is arch-independent)
info "Detecting architecture..."
SYS_ARCH=$(uname -m)
case $SYS_ARCH in
    armv*|aarch32)
        ARCH="arm"
        ;;
    aarch64)
        ARCH="aarch64"
        ;;
    mips*)
        ARCH="mipsel"
        ;;
    *)
        ARCH="$SYS_ARCH"
        warn "Unknown architecture ($SYS_ARCH) - continuing, the package is arch-independent."
        ;;
esac
success "Architecture: ${YELLOW}$ARCH${NC} (package is arch-independent)"
echo ""

# 3. Detect Python version
info "Detecting Python version..."
PY_BIN=""
PY_VER=$(python -c 'import sys; print(str(sys.version_info[0])+"."+str(sys.version_info[1]))' 2>/dev/null)
if [ -n "$PY_VER" ]; then
    PY_BIN="python"
else
    PY_VER=$(python3 -c 'import sys; print(str(sys.version_info[0])+"."+str(sys.version_info[1]))' 2>/dev/null)
    if [ -n "$PY_VER" ]; then
        PY_BIN="python3"
    fi
fi

if [ -z "$PY_VER" ] || [ -z "$PY_BIN" ]; then
    error "Python is not installed or could not be detected on this device!"
    exit 1
fi

case $PY_VER in
    2.7)
        error "RCSC ${PLUGIN_VERSION} needs Python 3."
        error "Your receiver runs Python 2.7, which is not supported by this version."
        error "Please use an image with Python 3 (for example OpenATV 7.x, OpenBH 5.x or DreamOS 5.x) and try again."
        exit 1
        ;;
    3.9|3.10|3.11|3.12|3.13|3.14|3.15)
        success "Python version: ${YELLOW}$PY_VER${NC}"
        ;;
    *)
        error "Python $PY_VER is not supported by RCSC ${PLUGIN_VERSION}."
        exit 1
        ;;
esac
echo ""

# 4. Pick the package for this image (different versions per image!)
if [ "$IS_DREAMOS" = true ]; then
    FILE_NAME="enigma2-plugins-remotechannelconverter-dreamos_2.0.5_all.deb"
    DISPLAY_VERSION="2.0.5"
else
    FILE_NAME="enigma2-plugin-extensions-rcsc-settvbox4u_2.1.2_all.ipk"
    DISPLAY_VERSION="2.1.2"
fi
DOWNLOAD_URL="${REPO_BASE_URL}/${FILE_NAME}"

# 5. Download
info "Downloading ${YELLOW}${FILE_NAME}${NC} ..."
download_file "$DOWNLOAD_URL" "/tmp/${FILE_NAME}"

if [ ! -s "/tmp/${FILE_NAME}" ] || [ "$(stat -c%s "/tmp/${FILE_NAME}")" -lt 1000 ]; then
    error "Download failed or the file is corrupted: ${FILE_NAME}"
    rm -f "/tmp/${FILE_NAME}"
    exit 1
fi
success "Download completed."
echo ""

# 6. Install
info "Installing RCSC ${DISPLAY_VERSION} ..."
INSTALL_LOG="/tmp/o4t_rcsc_install.log"

if [ "$IS_DREAMOS" = true ]; then
    dpkg -i "/tmp/${FILE_NAME}" > "$INSTALL_LOG" 2>&1
    apt-get install -f -y >> "$INSTALL_LOG" 2>&1
    INSTALL_RESULT=$?
else
    opkg install --force-reinstall --force-overwrite "/tmp/${FILE_NAME}" > "$INSTALL_LOG" 2>&1
    INSTALL_RESULT=$?
fi

if [ $INSTALL_RESULT -ne 0 ]; then
    error "Installation failed."
    cat "$INSTALL_LOG"
    rm -f "/tmp/${FILE_NAME}"
    rm -f "$INSTALL_LOG"
    exit 1
fi

rm -f "/tmp/${FILE_NAME}"
rm -f "$INSTALL_LOG"
success "Temporary files cleaned."
echo ""

# 7. Post-install success banner
FILES_COUNT=$(find "$PLUGIN_DIR" -type f 2>/dev/null | wc -l)
divider
echo -e "${GREEN}[OK] RCSC installed successfully!${NC}"
echo "Version: ${DISPLAY_VERSION}"
echo "Path: ${PLUGIN_DIR}"
echo "Files: ${FILES_COUNT}"
echo ""
echo "    #####          ##  ##                  ###  #######             #"
echo "   ##  ###         ##                      ###    ##                #"
echo "  ##    ##  #####  ##  ## ######  #####   # ##    ##   ####   ####  #####"
echo "  ##    ##  ## ##  ##  ## ### ##  ##  ## ## ##    ##  ##  ## ##     ## ##"
echo "  ##    ##  #   #  ##  ## ##  ##  ###### #  ##    ##  ###### ##     #   #"
echo "   ##  ###  #   #  ##  ## ##  ##  ##     ######   ##  ##     ##     #   #"
echo "    #####   #   #  ##  ## ##  ##  #####     ##    ##   #####  ####  #   #"
echo ""
echo "╔══════════════════════════════════════════════════════╗"
echo "║                                                      ║"
echo "║              JOIN US ON TELEGRAM                     ║"
echo "║                                                      ║"
echo "╠══════════════════════════════════════════════════════╣"
echo "║                                                      ║"
echo "║   Main Channel:      @Online4tech                    ║"
echo "║                      https://t.me/Online4tech       ║"
echo "║                                                      ║"
echo "║   Support:           @O4TSUPPORT_BOT                 ║"
echo "║                      https://t.me/O4TSUPPORT_BOT    ║"
echo "║                                                      ║"
echo "║   Developer:         @ARomeh                         ║"
echo "║                      https://t.me/ARomeh             ║"
echo "║                                                      ║"
echo "╚══════════════════════════════════════════════════════╝"
echo ""
divider

# 8. Restart Enigma2 (10-second countdown)
echo ">>> Restarting Enigma2 in 10 seconds:"
for i in 10 9 8 7 6 5 4 3 2 1; do
    echo "   $i..."
    sleep 1
done
echo "   Restarting now!"
echo ""

if command -v systemctl >/dev/null 2>&1; then
    systemctl restart enigma2
else
    killall -9 enigma2
fi

exit 0
