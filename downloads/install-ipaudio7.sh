#!/bin/sh
# IPAudio7 v1.0-R3 - ARM build extracted by Online4Tech (developer: Islam Salama / Fury)
# Installs on open images with opkg (OpenATV / OpenBH / OpenViX), ARM receivers.
echo "=============================================="
echo "  IPAudio7 v1.0-R3 - Online4Tech"
echo "  Developer: Islam Salama (Fury)"
echo "=============================================="
if ! command -v opkg >/dev/null 2>&1; then
    echo "opkg not found - this package is for open images (OpenATV/OpenBH/OpenViX), not DreamOS."
    exit 1
fi
BASE="https://raw.githubusercontent.com/online4tech/online4Tech/main/downloads/ipaudio7"
IPK="/tmp/enigma2-plugin-extensions-ipaudio7_1.0-R3_all.ipk"
echo "Downloading IPAudio7..."
rm -f /tmp/ipaudio7.b64
for i in 01 02 03 04 05 06 07 08 09 10 11; do
    wget -q --no-check-certificate "$BASE/enigma2-plugin-extensions-ipaudio7_1.0-R3_all.ipk.b64.$i" -O /tmp/ipaudio7.part || { echo "Download failed (part $i)"; exit 1; }
    cat /tmp/ipaudio7.part >> /tmp/ipaudio7.b64
done
rm -f /tmp/ipaudio7.part
base64 -d /tmp/ipaudio7.b64 > "$IPK" || { echo "Decode failed"; exit 1; }
rm -f /tmp/ipaudio7.b64
if command -v sha256sum >/dev/null 2>&1; then
    echo "88693d765b1232f9689c86241f213a14711063f69c3dcc68fc7b8a563699325c  $IPK" | sha256sum -c - >/dev/null 2>&1 || { echo "Checksum mismatch - download corrupted, try again"; exit 1; }
    echo "Checksum OK"
fi
echo "Installing..."
opkg install --force-reinstall "$IPK"
RC=$?
rm -f "$IPK"
if [ $RC -eq 0 ]; then
    echo "IPAudio7 installed successfully. Restarting GUI..."
    sleep 2
    killall -9 enigma2 2>/dev/null
else
    echo "Install failed (opkg exit $RC). Make sure ffmpeg is available in your image feed."
fi
exit $RC
