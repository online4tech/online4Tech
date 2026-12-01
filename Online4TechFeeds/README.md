# 📡 Online4Tech Feeds

**بلجن الفيدات المباشرة لأجهزة Enigma2 — Vu+ و Dreambox**

عرض الفيدات الرياضية والحدثية المباشرة مع مفاتيح BISS، من ملف فيدات محدّث كل ساعة من مصادر متعددة — كل ده بواجهة أنيقة وسهلة على الرسيفر.

> **Online4Tech Feeds** — Live satellite feeds with BISS keys for Enigma2 receivers.

---

## ✨ المميزات

- 📋 **قايمة فيدات حية** — القمر، التردد، الاستقطاب، معدل الترميز، ومعرّف الفيد (ID)
- 🛰️ **مسح (SCAN)** — ضبط الرسيفر على الفيد المختار مباشرة
- 🔄 **تحديث (Update)** — إعادة تحميل ملف الفيدات بضغطة واحدة
- 🧹 **مسح المفاتيح (Clear)** — حذف مفاتيح البلجن فقط من `SoftCam.Key` (مع نسخة احتياطية)
- 📄 **تصدير M3U** — تصدير قايمة الفيدات لملف M3U على الهارد
- 🖼️ **PiG** — معاينة الصورة داخل الشاشة مع تفاصيل الفيد (القمر، التردد، الـ ID، ومفتاح CW)
- 🚫 **بدون تسجيل دخول** — البلجن بيفتح على القايمة على طول، مفيش بوابة دخول ولا حساب
- 🇪🇬 **بهوية Online4Tech** — تطوير Online4Tech — أحمد رميح

---

## 📦 التثبيت

### الطريقة السهلة — سكربت التثبيت الذكي (مُستحسن)

بيكتشف نوع الصورة (DreamOS أو مفتوحة المصدر) وبيثبّت الحزمة المناسبة لوحده:

```sh
wget -q --no-check-certificate https://raw.githubusercontent.com/online4tech/online4Tech/main/downloads/install-feeds.sh -O - | /bin/sh
```

### التثبيت المباشر

**للصور مفتوحة المصدر (.ipk) — OpenATV / OpenPLi / OBH / EGAMI:**

```sh
wget -q --no-check-certificate https://raw.githubusercontent.com/online4tech/online4Tech/main/downloads/enigma2-plugin-extensions-online4techfeeds_1.0.0_all.ipk -O /tmp/feeds.ipk && opkg install /tmp/feeds.ipk && init 4 && sleep 2 && init 3
```

**لـ DreamOS (.deb) — Dreambox Two / One:**

```sh
wget -q --no-check-certificate https://raw.githubusercontent.com/online4tech/online4Tech/main/downloads/enigma2-plugin-extensions-online4techfeeds_1.0.0_all.deb -O /tmp/feeds.deb && dpkg -i /tmp/feeds.deb && apt-get install -f -y && init 4 && sleep 2 && init 3
```

بعد التثبيت، هتلاقي البلجن في قايمة الإضافات باسم **Online4Tech Feeds**.

---

## 📡 مصدر الفيدات

البلجن بيقرأ ملف الفيدات من مستودعنا (بيتحدّث كل ساعة):

```
https://raw.githubusercontent.com/online4tech/online4Tech/main/feeds/feeds.txt
```

الملف ده بيتجمّع من مصادر متعددة (ملف PomBissFeeds، قنوات تلجرام مخصصة للفيدات، ومواقع الفيدات) عن طريق بوت التجميع بتاعنا — فيدات أكتر من أي مصدر لوحده.

---

## 🗂️ الملفات

| الملف | الوصف |
|---|---|
| `enigma2-plugin-extensions-online4techfeeds_1.0.0_all.ipk` | حزمة التثبيت للصور مفتوحة المصدر |
| `enigma2-plugin-extensions-online4techfeeds_1.0.0_all.deb` | حزمة التثبيت لـ DreamOS |
| `install-feeds.sh` | سكربت التثبيت الذكي (بيختار الحزمة المناسبة) |

كل الملفات موجودة في مجلد [`downloads/`](../downloads/) في المستودع.

---

## ℹ️ معلومات

- **الإصدار:** 1.0.0
- **التوافق:** Enigma2 — Python 3
- **المطوّر:** Online4Tech — أحمد رميح

---

## 🔗 تابعنا

- 📢 **قناة التلجرام:** [@Online4tech](https://t.me/Online4tech)
- 💬 **الدعم الفني:** [@O4TSUPPORT_BOT](https://t.me/O4TSUPPORT_BOT)
- 👤 **المطوّر:** [@ARomeh](https://t.me/ARomeh)
- 🌐 **الموقع:** [online4tech.github.io/online4Tech](https://online4tech.github.io/online4Tech/)
- 🛒 **المتجر:** [sllr.co/online4tech](https://sllr.co/online4tech)
- 💬 **واتساب:** [wa.me/201006699169](https://wa.me/201006699169)
