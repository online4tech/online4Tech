#!/bin/sh
# Online4Tech - BoxPirates Panel CamManager v2.3.1 - Smart Installer
# Telnet command:
#   wget -q --no-check-certificate https://raw.githubusercontent.com/online4tech/online4Tech/main/downloads/install-boxpirates-cammanager.sh -O - | sh

FILE="enigma2-plugin-extensions-boxpirates-cammanager_2.3.1_all.ipk"
URL="https://raw.githubusercontent.com/online4tech/online4Tech/main/downloads/$FILE"

echo "=============================================="
echo "  Online4Tech - BoxPirates CamManager v2.3.1"
echo "=============================================="
echo ""

if ! command -v opkg >/dev/null 2>&1; then
    echo "ERROR: opkg not found. This package needs an open-source Enigma2 image (OpenATV / OpenPLi / OpenBH)."
    exit 1
fi

echo "Downloading $FILE ..."
if command -v wget >/dev/null 2>&1; then
    wget -q --no-check-certificate -O "/tmp/$FILE" "$URL"
elif command -v curl >/dev/null 2>&1; then
    curl -s -k -L "$URL" -o "/tmp/$FILE"
else
    echo "ERROR: neither wget nor curl found."
    exit 1
fi

if [ ! -s "/tmp/$FILE" ]; then
    echo "ERROR: download failed."
    exit 1
fi

echo "Installing BoxPirates Panel CamManager v2.3.1 ..."
opkg install --force-reinstall --force-overwrite "/tmp/$FILE"
RESULT=$?
rm -f "/tmp/$FILE"

if [ $RESULT -ne 0 ]; then
    echo "ERROR: installation failed."
    exit 1
fi

echo ""
echo "=============================================="
echo "  [OK] BoxPirates CamManager installed!"
echo "  Version: 2.3.1"
echo "  Online4Tech - https://t.me/Online4tech"
echo "=============================================="
echo ""
echo "Restarting Enigma2 in 5 seconds..."
sleep 5
if command -v systemctl >/dev/null 2>&1; then
    systemctl restart enigma2
else
    killall -9 enigma2
fi
exit 0
