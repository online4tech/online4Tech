# Online4Tech Channels — قوائم قنوات جاهزة / Ready channel lists

سكربتات تثبيت قوائم قنوات جاهزة لأجهزة Enigma2 (Vu+ / Dreambox). قوائم القنوات من مصادر Emil Nabil — شكراً لـ Emil Nabil على القوائم.
Install scripts for ready-made Enigma2 channel lists (Vu+ / Dreambox). Channel lists sourced from Emil Nabil — thanks to Emil Nabil for the lists.

## ⚠️ مهم / Important

التثبيت بيبدّل **قايمة القنوات كلها** — بيمسح القايمة القديمة (lamedb والبوكيهات) وبيحط الجديدة مكانها.
Installing **replaces the receiver's entire channel list** — the old list (lamedb and bouquets) is deleted and replaced.
السكربت بيعمل نسخة احتياطية من القايمة الحالية الأول في `/etc/enigma2/backup_emil_<التاريخ>/`.
Each script first backs up the current list to `/etc/enigma2/backup_emil_<timestamp>/`.

## القوائم / Sources

| # | القايمة / Source | الحجم / Size | أمر التثبيت (تلنت) / Telnet one-liner |
|---|---|---|---|
| 1 | Emil Motor | 2.75 MB | `wget https://raw.githubusercontent.com/online4tech/online4Tech/main/channels/install-emil-motor.sh -O /tmp/install-channels.sh && sh /tmp/install-channels.sh` |
| 2 | Abo Naser | 252 KB | `wget https://raw.githubusercontent.com/online4tech/online4Tech/main/channels/install-abo-naser.sh -O /tmp/install-channels.sh && sh /tmp/install-channels.sh` |
| 3 | Ahmed Mosaad | 1.06 MB | `wget https://raw.githubusercontent.com/online4tech/online4Tech/main/channels/install-ahmed-mosaad.sh -O /tmp/install-channels.sh && sh /tmp/install-channels.sh` |
| 4 | Ahmed Romeh | 1.14 MB | `wget https://raw.githubusercontent.com/online4tech/online4Tech/main/channels/install-ahmed-romeh.sh -O /tmp/install-channels.sh && sh /tmp/install-channels.sh` |
| 5 | Ahmed Tharwt | 629 KB | `wget https://raw.githubusercontent.com/online4tech/online4Tech/main/channels/install-ahmed-tharwt.sh -O /tmp/install-channels.sh && sh /tmp/install-channels.sh` |
| 6 | Hazem Wahba | 1.46 MB | `wget https://raw.githubusercontent.com/online4tech/online4Tech/main/channels/install-hazem-wahba.sh -O /tmp/install-channels.sh && sh /tmp/install-channels.sh` |
| 7 | Khaled Ali | 676 KB | `wget https://raw.githubusercontent.com/online4tech/online4Tech/main/channels/install-khaled-ali.sh -O /tmp/install-channels.sh && sh /tmp/install-channels.sh` |
| 8 | Mohammed Goda | 955 KB | `wget https://raw.githubusercontent.com/online4tech/online4Tech/main/channels/install-mohammed-goda.sh -O /tmp/install-channels.sh && sh /tmp/install-channels.sh` |
| 9 | Mohammed Nasr | 663 KB | `wget https://raw.githubusercontent.com/online4tech/online4Tech/main/channels/install-mohammed-nasr.sh -O /tmp/install-channels.sh && sh /tmp/install-channels.sh` |
| 10 | Sayed Refaey | 372 KB | `wget https://raw.githubusercontent.com/online4tech/online4Tech/main/channels/install-sayed-refaey.sh -O /tmp/install-channels.sh && sh /tmp/install-channels.sh` |
| 11 | Tarek Ashry | 531 KB | `wget https://raw.githubusercontent.com/online4tech/online4Tech/main/channels/install-tarek-ashry.sh -O /tmp/install-channels.sh && sh /tmp/install-channels.sh` |

## ملفات القنوات المثبّتة / Installed channel files

`lamedb`, `lamedb5`, `bouquets.tv`, `bouquets.radio`, `userbouquet.*`, `*.tv`, `*.radio`, `*.del` → `/etc/enigma2/` — و `satellites.xml` → `/etc/tuxbox/satellites.xml` (لو الحزمة فيها واحدة / if the package includes one).

## المصدر / Source

بلجن EmilChannels v1.0 — Emil Nabil. حزم القنوات بتنزل من GitHub بتاع Emil وقت التثبيت (روابط `github.com/emilnabil/...`).
EmilChannels v1.0 plugin by Emil Nabil. Channel packages are downloaded from Emil's GitHub at install time (`github.com/emilnabil/...` links).

