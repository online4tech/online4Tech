#!/bin/sh
# Online4Tech - OpenMultiboot model alias fix (Vu+ Duo 4K: vuduo4k / vu7376duo)
set -e
wget -q --no-check-certificate https://raw.githubusercontent.com/online4tech/online4Tech/main/downloads/o4t-omb-model-alias_1.0_all.ipk.b64 -O /tmp/o4t-omb-model-alias_1.0_all.ipk.b64
base64 -d /tmp/o4t-omb-model-alias_1.0_all.ipk.b64 > /tmp/o4t-omb-model-alias_1.0_all.ipk
opkg install /tmp/o4t-omb-model-alias_1.0_all.ipk
echo "Done. Restart GUI, then open OpenMultiboot."
