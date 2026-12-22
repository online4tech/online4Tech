# O4T OpenMultiboot Model Alias v1.0 — Online4Tech (2026-12-22)

## المشكلة
- جهاز Vu+ Duo 4K، الصورة الشغالة OpenATV 8.0.1، اسم الموديل فيها `vuduo4k`.
- صورة OpenATV 8.1.0~beta (build 20261222) اتثبتت كاملة وسليمة على الهارد في OpenMultiboot، لكن ما ظهرتش في قايمة المالتي بوت.
- السبب: OpenATV غيّرت اسم الموديل في 8.1.0 إلى `vu7376duo`، وبلجن OpenMultiboot بيخفي أي صورة اسم موديلها مختلف عن موديل الصورة الشغالة.

## الحل
- حزمة `o4t-omb-model-alias_1.0_all.ipk` (1,260 بايت) تعدّل مقارنة الموديل في بلجن OpenMultiboot بحيث تقبل الاسمين `vuduo4k` و`vu7376duo` كموديل واحد لنفس الجهاز، وأي موديل تاني مختلف يفضل مخفي.
- قبل التعديل بتتعمل نسخة احتياطية `OMBList.py.bak-20261222-o4t`، وفيه فحص compile مع رجوع تلقائي للنسخة الاحتياطية لو الفحص فشل.
- ما بتلمسش أي ملفات جوه صورة 8.1.0 نفسها.

## التحقق
- اتثبتت على جهاز أحمد Vu+ Duo 4K بتاريخ 2026-12-22، وبعد Restart GUI ظهرت صورة OpenATV 8.1.0 في قايمة OpenMultiboot — أحمد أكد: «ظهرت فعلا».
- SHA256 للحزمة: `ad353a9a259f166e1a04c5321242e855820e24b97431a79cf13b0107d923f78d`
- النسخة الأصلية محفوظة: `~/workspace/o4t-omb-model-alias_1.0_all.ipk`

## أمر التثبيت (Telnet) — بعد الرفع على GitHub
```
wget -q --no-check-certificate https://raw.githubusercontent.com/online4tech/online4Tech/main/downloads/o4t-omb-model-alias_1.0_all.ipk -O /tmp/o4t-omb-model-alias_1.0_all.ipk && opkg install /tmp/o4t-omb-model-alias_1.0_all.ipk
```
بعد التثبيت: Restart GUI، وافتح OpenMultiboot هتلاقي الصورة ظهرت.

## الرجوع (Rollback)
- نسخ `OMBList.py.bak-20261222-o4t` فوق `OMBList.py` وحذف الـ`.pyc`، أو إزالة حزمة `o4t-omb-model-alias` ثم استرجاع النسخة الاحتياطية.
