# Online4Tech EPG — بلجن ملف القنوات ودليل البرامج

بلجن لرسيفرات Enigma2 (Vu+ و Dreambox) — يحدّث قايمة القنوات (بنسخة احتياطية)
ويثبّت مصادر دليل البرامج EPG (عربي أو إنجليزي، نايل سات فقط أو كل الأقمار) لبلجن EPGImport.

## التثبيت (أسهل طريقة)

من التلنت على الرسيفر:

```
wget -q --no-check-certificate -O /tmp/enigma2-plugin-extensions-online4techepg_1.2.0_all.ipk https://github.com/online4tech/online4Tech/releases/download/online4tech-epg-v1.2.0/enigma2-plugin-extensions-online4techepg_1.2.0_all.ipk && opkg install /tmp/enigma2-plugin-extensions-online4techepg_1.2.0_all.ipk && init 4 && sleep 2 && init 3
```

## الملفات

- `plugin.py` — الواجهة والقوائم (v1.2.0)
- `engine.py` — التحميل والتثبيت
- `epg/` — ملفات مصادر وقنوات EPGImport (نايل سات عربي/إنجليزي + كل الأقمار)
- `version.txt` — رقم الإصدار

ملحوظة: أيقونة البلجن وشرائط الألوان (ملفات PNG) موجودة في حزمة التثبيت .ipk فقط، وليست في هذا المجلد.

## الاستخدام

من قايمة البلجنات افتح "Online4Tech EPG": حدّث القنوات أو اضغط «حدّث كل حاجة»، وثبّت مصادر الـ EPG حسب اللغة والنطاق من الإعدادات، وحدّث الدليل من EPGImport. الدليل بيتحدث يومياً من جيتهاب.


## الجديد في 1.2.0

- زر «حدّث كل حاجة»: ينزّل أحدث مصادر الدليل من GitHub ويفتح EPGImport.
- تحديث القنوات بنسخة احتياطية وتأكيد قبل الاستبدال.
- تحديث تلقائي يومي في الخلفية.
- شاشة الحالة بتعرض تقرير تغطية الدليل (MBC وbeIN وOSN وروتانا).
- حدود: مفيش مصدر مجاني يغطي beIN وOSN كاملين، والدليل من 2 لـ 4 أيام.
