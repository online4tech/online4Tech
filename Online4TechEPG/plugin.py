# -*- coding: utf-8 -*-
# Online4Tech EPG - plugin entry point + screens
# v1.1: professional FHD card-style UI (dark navy canvas, gold titles,
# one accent stripe per row, pill badges, full RTL) + EPG scope choice
# (Nilesat only / all sats) alongside the language choice (Arabic /
# English). Same 7 menu items; engine calls updated for the scope.
# Target: OpenATV 8.x, Python 3. Code avoids Python 3-only syntax
# (no f-strings) so a DreamOS port stays easy.
import os
import threading

from enigma import eTimer, getDesktop, loadPNG, addFont
from Components.ActionMap import ActionMap
from Components.config import (
    ConfigSubsection, ConfigSelection, ConfigYesNo, ConfigClock,
    ConfigText, config, getConfigListEntry,
)
from Components.ConfigList import ConfigList, ConfigListScreen
from Components.Label import Label
from Components.Pixmap import Pixmap
from Components.Sources.List import List
from Plugins.Plugin import PluginDescriptor
from Screens.ChoiceBox import ChoiceBox
from Screens.MessageBox import MessageBox
from Screens.Screen import Screen

try:
    from . import engine
except (ImportError, ValueError):
    # Standalone load (test harness): the plugin folder is not a
    # package here, so import engine as a top-level module instead.
    import sys as _sys
    _dir = os.path.dirname(os.path.abspath(__file__))
    if _dir not in _sys.path:
        _sys.path.insert(0, _dir)
    import engine

VERSION = "1.5.0"

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = BOLD = "Regular"
try:
    for _n, _f in (("O4TE", "Tajawal-Medium.ttf"), ("O4TEB", "Tajawal-Bold.ttf")):
        _fp = os.path.join(HERE, "fonts", _f)
        if os.path.isfile(_fp):
            addFont(_fp, _n, 100, False)
            if _n == "O4TE":
                FONT = _n
            else:
                BOLD = _n
except Exception:
    FONT = BOLD = "Regular"
if BOLD == "Regular":
    BOLD = FONT


def _skin(text):
    """@F = body font, @B = bold font, @I = image folder."""
    return text.replace("@F", FONT).replace("@B", BOLD).replace("@I", os.path.join(HERE, "img"))


def _lbl(name, x, y, w, h, size, color="#EAF0FF", bold=False, align="center", valign="center", z=3):
    return ('<widget name="%s" position="%d,%d" size="%d,%d" font="%s;%d" foregroundColor="%s" halign="%s" valign="%s" '
            'transparent="1" zPosition="%d" />' % (name, x, y, w, h, "@B" if bold else "@F", size, color, align, valign, z))


def _header(pill_w=300):
    # brand: logo + "Online4Tech" + accent word "EPG" (position derived from the bold font width)
    return ('<ePixmap position="48,24" size="84,84" pixmap="@I/logo.png" alphatest="blend" zPosition="2" />'
            + _lbl("brand1", 150, 28, 330, 70, 52, "#EAF0FF", True, "left")
            + _lbl("brand2", 454, 28, 130, 70, 52, "#2DD4BF", True, "left")
            + _lbl("pill", 1152, 38, 300, 48, 22, "#C9D6F2"))

config.plugins.Online4TechEPG = ConfigSubsection()
config.plugins.Online4TechEPG.epg_lang = ConfigSelection(
    choices=[("ar", "عربي"), ("en", "English")], default="ar")
config.plugins.Online4TechEPG.epg_scope = ConfigSelection(
    choices=[("nilesat", "نايل سات فقط"),
             ("allsats", "كل الأقمار")],
    default="allsats")
config.plugins.Online4TechEPG.auto_update = ConfigYesNo(default=True)
config.plugins.Online4TechEPG.update_time = ConfigClock(default=6 * 3600)
config.plugins.Online4TechEPG.last_channels_update = ConfigText(default="")
config.plugins.Online4TechEPG.last_epg_update = ConfigText(default="")
config.plugins.Online4TechEPG.last_refresh = ConfigText(default="")   # epoch seconds of the last background refresh


def _is_fhd():
    try:
        return getDesktop(0).size().width() >= 1920
    except Exception:
        return True


class Online4TechEPGScreen(Screen):
    # Card layout (1500x820, centred) in the style of a modern glass UI; every text is a Label widget and
    # every shape is a pre-rendered PNG, so it renders the same on any skin.
    skin = _skin("""<screen name="Online4TechEPGScreen" position="center,center" size="1500,820" title="Online4Tech EPG" flags="wfNoBorder" backgroundColor="#000000">
        <ePixmap position="0,0" size="1500,820" pixmap="@I/bg_main.png" alphatest="blend" zPosition="-10" />"""
        + _header()
        + _lbl("hero", 60, 150, 780, 100, 58, "#EAF0FF", True, "center")
        + _lbl("hint", 60, 262, 780, 120, 26, "#8FA0C8", False, "center", "top")
        + _lbl("dcap", 860, 142, 596, 36, 22, "#8FA0C8")
        + _lbl("dd", 900, 198, 120, 64, 36, "#FFFFFF", True)
        + _lbl("dm", 1040, 198, 120, 64, 36, "#FFFFFF", True)
        + _lbl("dy", 1180, 198, 150, 64, 36, "#FFFFFF", True)
        + _lbl("dpill", 1068, 284, 180, 44, 22, "#D7FFF8")
        + "".join(_lbl("c%dc" % i, x, 424, w, 32, 20, "#8FA0C8") + _lbl("c%dv" % i, x, 462, w, 48, 32, "#FFFFFF", True)
                  for i, (x, w) in enumerate(((44, 454), (522, 454), (1000, 456))))
        + "".join('<widget name="pb%d" position="%d,600" size="330,64" pixmap="@I/btn_%s.png" alphatest="blend" zPosition="2" />'
                  % (i, 60 + i * 350, k) + _lbl("bt%d" % i, 60 + i * 350 + 16, 608, 256, 48, 26, "#EAF0FF", True, "right")
                  for i, k in enumerate(("channels", "epg", "language", "update")))
        + _lbl("status", 60, 696, 1380, 44, 24, "#8FA0C8")
        + _lbl("keys", 60, 758, 1380, 36, 20, "#64748B")
        + "</screen>")

    # (key, button png, title, hint)
    MENU_ITEMS = [
        ("channels", "channels", "تحميل ملف القنوات",
         "اختار: نايل سات فقط، أو الـ 7 أقمار، أو المتحرك. بيتحفظ نسخة من قنواتك الأول."),
        ("install_epg", "epg", "تحميل الـ EPG",
         "بينزّل مصادر دليل البرامج حسب اللغة والنطاق، وبعدها استورد من EPGImport."),
        ("language", "lang", "عربي / English",
         "اختار لغة الدليل: عربي أو إنجليزي، وبيتثبّت على طول."),
        ("update_all", "refresh", "تحديث الـ EPG",
         "بينزّل أحدث المصادر من GitHub ويفتح EPGImport عشان يستورد البرامج."),
    ]

    def __init__(self, session):
        Screen.__init__(self, session)
        self._pix = []
        for key, png, title, hint in self.MENU_ITEMS:
            off = loadPNG(os.path.join(HERE, "img", "btn_%s.png" % self._btn(png)))
            on = loadPNG(os.path.join(HERE, "img", "btn_%s_on.png" % self._btn(png)))
            self._pix.append((off, on))
        for i, item in enumerate(self.MENU_ITEMS):
            self["pb%d" % i] = Pixmap()
            self["bt%d" % i] = Label(item[2])
        for name in ("brand1", "brand2", "pill", "hero", "hint", "dcap", "dd", "dm", "dy", "dpill",
                     "c0c", "c0v", "c1c", "c1v", "c2c", "c2v", "status", "keys"):
            self[name] = Label("")
        self["brand1"].setText("Online4Tech")
        self["brand2"].setText("EPG")
        self._index = 0
        self.onLayoutFinish.append(self._paint)
        self._variant = "motor"
        self._job_box = None
        self._job_done = None
        self._new_version = ""
        self._poll = eTimer()
        self._poll.callback.append(self._poll_tick)
        self._first = eTimer()
        self._first.callback.append(self._check_update)
        self.onLayoutFinish.append(self._schedule_update_check)
        self._fill()
        self["actions"] = ActionMap(
            ["OkCancelActions", "ColorActions", "DirectionActions"],
            {
                "ok": self.key_ok,
                "cancel": self.close,
                "green": self.key_ok,
                "yellow": self.key_settings,
                "blue": self.key_status,
                "red": self.close,
                "left": self.key_next,
                "right": self.key_prev,
                "up": self.key_prev,
                "down": self.key_next,
            }, -1)

    @staticmethod
    def _btn(png):
        return {"channels": "channels", "epg": "epg", "lang": "language", "refresh": "update"}[png]

    def _schedule_update_check(self):
        self._first.start(1500, True)

    def _paint(self):
        # setPixmap needs the widget instance, which exists only after layout.
        for i, (off, on) in enumerate(self._pix):
            widget = self["pb%d" % i]
            png = on if i == self._index else off
            if png is not None and getattr(widget, "instance", None) is not None:
                widget.setPixmap(png)
        self["hero"].setText(self.MENU_ITEMS[self._index][2])
        self["hint"].setText(self.MENU_ITEMS[self._index][3])

    @staticmethod
    def _parse_date(text):
        import time
        try:
            t = time.strptime(text[:10], "%Y-%m-%d")
            days = int((time.time() - time.mktime(t)) // 86400)
            return "%02d" % t.tm_mday, "%02d" % t.tm_mon, "%04d" % t.tm_year, max(days, 0)
        except Exception:
            return None

    def _fill(self):
        cfg = config.plugins.Online4TechEPG
        self["pill"].setText("التحديث التلقائي: %s" % ("يعمل" if cfg.auto_update.value else "متوقف"))
        self["dcap"].setText("آخر تحديث لدليل البرامج")
        d = self._parse_date(cfg.last_epg_update.value or "")
        if d:
            self["dd"].setText(d[0]); self["dm"].setText(d[1]); self["dy"].setText(d[2])
            self["dpill"].setText("النهارده" if d[3] == 0 else "من %d يوم" % d[3])
        else:
            self["dd"].setText("--"); self["dm"].setText("--"); self["dy"].setText("----")
            self["dpill"].setText("لم يتم بعد")
        self["c0c"].setText("لغة الدليل")
        self["c0v"].setText("عربي" if cfg.epg_lang.value == "ar" else "English")
        self["c1c"].setText("نطاق الدليل")
        self["c1v"].setText("نايل سات فقط" if cfg.epg_scope.value == "nilesat" else "كل الأقمار")
        self["c2c"].setText("آخر تحديث للقنوات")
        self["c2v"].setText(cfg.last_channels_update.value[:10] or "لم يتم بعد")
        self["keys"].setText("أحمر: إغلاق   •   أخضر / OK: تنفيذ   •   أصفر: الإعدادات   •   أزرق: الحالة   •   v%s" % VERSION)
        self["status"].setText("جاهز")

    def _refresh_status(self):
        self._fill()

    def key_next(self):
        self._index = (self._index + 1) % len(self.MENU_ITEMS)
        self._paint()

    def key_prev(self):
        self._index = (self._index - 1) % len(self.MENU_ITEMS)
        self._paint()

    def key_ok(self):
        key = self.MENU_ITEMS[self._index][0]
        if key == "channels":
            self._choose_channels()
        elif key == "install_epg":
            self._install_epg()
        elif key == "language":
            self._choose_language()
        elif key == "update_all":
            self._update_all()

    def key_settings(self):
        self.session.open(EPGSettingsScreen)

    def key_status(self):
        self.session.open(EPGStatusScreen)

    # ---- language choice
    def _choose_language(self):
        self.session.openWithCallback(
            self._language_chosen, ChoiceBox, title="لغة دليل البرامج",
            list=[("عربي", "ar"), ("English", "en")])

    def _language_chosen(self, choice):
        if not choice:
            return
        cfg = config.plugins.Online4TechEPG
        cfg.epg_lang.value = choice[1]
        cfg.epg_lang.save()
        self._refresh_status()
        self._install_epg()

    # ---- background jobs: one persistent timer (never deleted inside its own callback)
    def _start_job(self, func, done, busy_text):
        """Run func() in a thread; call done(result) on the GUI thread. Progress shows in the status line."""
        if self._job_box is not None:
            return
        box = {"result": None, "finished": False}

        def _run():
            try:
                box["result"] = func()
            except Exception as e:
                box["result"] = e
            box["finished"] = True
        t = threading.Thread(target=_run)
        t.daemon = True
        t.start()
        self._job_box = box
        self._job_done = done
        self["status"].setText(busy_text)
        self._poll.start(500, False)

    def _poll_tick(self):
        box = self._job_box
        if box is None or not box["finished"]:
            return
        self._poll.stop()
        done, result = self._job_done, box["result"]
        self._job_box = None
        self._job_done = None
        self._refresh_status()
        try:
            done(result)
        except Exception as e:
            self.session.open(MessageBox, "حصل خطأ: %s" % e, MessageBox.TYPE_ERROR, timeout=10)

    def _install_epg(self, then_open_epgimport=False):
        cfg = config.plugins.Online4TechEPG
        self._then_open = then_open_epgimport
        lang, scope = cfg.epg_lang.value, cfg.epg_scope.value
        self._start_job(lambda: engine.install_epg_sources(lang, scope), self._install_done,
                        "جاري تنزيل أحدث مصادر الدليل من GitHub...")

    def _install_done(self, result):
        if isinstance(result, Exception):
            self.session.open(MessageBox, "تعذر تحديث الدليل: %s" % result, MessageBox.TYPE_ERROR, timeout=10)
            return
        ok, msg, _installed = result
        cfg = config.plugins.Online4TechEPG
        if ok:
            cfg.last_epg_update.value = self._now_text()
            cfg.last_epg_update.save()
            self._refresh_status()
            if self._then_open:
                if self._open_epgimport():
                    return
                msg += "\n\nبلجن EPGImport مش متثبت: ثبته من الفيد (opkg install enigma2-plugin-extensions-epgimport)."
            else:
                msg += "\n\nافتح EPGImport واختر مصادر Online4Tech ثم استورد."
            self.session.open(MessageBox, msg, MessageBox.TYPE_INFO, timeout=12)
        else:
            self.session.open(MessageBox, msg, MessageBox.TYPE_ERROR, timeout=10)

    # ---- plugin self-update (checked when the screen opens)
    def _check_update(self):
        self._start_job(lambda: engine.update_available(VERSION), self._update_found,
                        "بشوف لو فيه نسخة جديدة من البلجن...")

    def _update_found(self, result):
        if isinstance(result, Exception) or not result:
            return
        self._new_version = result
        self.session.openWithCallback(
            self._update_confirmed, MessageBox,
            "فيه نسخة جديدة من البلجن: %s (عندك %s).\nتحدّث دلوقتي؟ الواجهة هتعمل ريستارت بعد التحديث." % (result, VERSION),
            MessageBox.TYPE_YESNO)

    def _update_confirmed(self, answer):
        if not answer:
            return
        version = self._new_version
        self._start_job(lambda: engine.install_update(version), self._update_done, "جاري تحديث البلجن...")

    def _update_done(self, result):
        if isinstance(result, Exception):
            self.session.open(MessageBox, "فشل التحديث: %s" % result, MessageBox.TYPE_ERROR, timeout=10)
            return
        ok, msg = result
        if ok:
            self.session.openWithCallback(self._restart_gui, MessageBox,
                                          "تم تحديث البلجن. اعمل ريستارت للواجهة دلوقتي؟", MessageBox.TYPE_YESNO)
        else:
            self.session.open(MessageBox, "فشل التحديث. مفيش حاجة اتغيرت.\n%s" % msg, MessageBox.TYPE_ERROR, timeout=12)

    def _restart_gui(self, answer):
        if answer:
            from Screens.Standby import TryQuitMainloop
            self.session.open(TryQuitMainloop, 3)

    def _update_all(self):
        self._install_epg(then_open_epgimport=True)

    def _open_epgimport(self):
        # Open EPGImport itself (found by plugin descriptor name) so the import runs through the
        # real importer, never a home-made one.
        descriptor = self._find_plugin("EPGImport")
        if descriptor is not None and descriptor.fnc is not None:
            try:
                descriptor.fnc(self.session)
                return True
            except Exception:
                pass
        return False

    def _find_plugin(self, name):
        # Imported lazily: not every image (and not the test harness)
        # provides Components.PluginComponent at module import time.
        try:
            from Components.PluginComponent import plugins
            for descriptor in plugins.getPlugins(PluginDescriptor.WHERE_PLUGINMENU):
                if descriptor.name == name:
                    return descriptor
        except Exception:
            pass
        return None

    # ---- channel list choice (3 files)
    def _choose_channels(self):
        self.session.openWithCallback(
            self._channels_chosen, ChoiceBox, title="اختار ملف القنوات",
            list=[("نايل سات فقط", "nilesat"),
                  ("الـ 7 أقمار (نايل سات، بلغاريا سات، يوتلسات 7، هوتبيرد، يوتلسات 16، أسترا 19، بدر)", "sats7"),
                  ("المتحرك - كل الأقمار", "motor")])

    def _channels_chosen(self, choice):
        if not choice:
            return
        self._variant = choice[1]
        self.session.openWithCallback(
            self._channels_confirmed, MessageBox,
            "هيتم استبدال بوكيهات القنوات بـ «%s».\nهتتحفظ نسخة من قنواتك الحالية الأول، ومش هيتغير lamedb ولا إعدادات الجهاز.\n\nتكمل؟" % choice[0].split(" (")[0],
            MessageBox.TYPE_YESNO)

    def _channels_confirmed(self, answer):
        if not answer:
            return
        variant = self._variant

        def _work():
            ok, msg = engine.download(engine.CHANNEL_ARCHIVE_URL, engine.CHANNEL_ARCHIVE_PATH, timeout=120)
            if not ok:
                return (False, msg, "")
            return engine.install_channel_archive(variant=variant)
        self._start_job(_work, self._channels_done, "جاري تحميل قايمة القنوات وتثبيتها...")

    def _channels_done(self, result):
        if isinstance(result, Exception):
            self.session.open(MessageBox, "تعذر تحميل القنوات: %s" % result, MessageBox.TYPE_ERROR, timeout=12)
            return
        ok, message, backup = result
        cfg = config.plugins.Online4TechEPG
        if ok:
            cfg.last_channels_update.value = self._now_text()
            cfg.last_channels_update.save()
            self._refresh_status()
            self.session.open(
                MessageBox,
                "تم تثبيت قايمة القنوات.\n%s\nالنسخة القديمة: %s\n\nلو القنوات ما ظهرتش اعمل ريستارت للواجهة." % (message, backup),
                MessageBox.TYPE_INFO, timeout=20)
        else:
            self.session.open(MessageBox, "تعذر تحميل/تثبيت القنوات.\n%s\nمفيش حاجة اتغيرت." % message,
                              MessageBox.TYPE_ERROR, timeout=15)

    def _now_text(self):
        import time
        return time.strftime("%Y-%m-%d %H:%M")


class EPGSettingsScreen(Screen, ConfigListScreen):
    skin = _skin("""<screen name="EPGSettingsScreen" position="center,center" size="1500,820" title="إعدادات EPG" flags="wfNoBorder" backgroundColor="#000000">
        <ePixmap position="0,0" size="1500,820" pixmap="@I/bg_settings.png" alphatest="blend" zPosition="-10" />"""
        + _header()
        + '<widget name="config" position="70,160" size="1360,520" font="@F;30" foregroundColor="#EAF0FF" foregroundColorSelected="#FFFFFF" backgroundColorSelected="#16414A" transparent="1" itemHeight="74" scrollbarMode="showOnDemand" zPosition="3" />'
        + _lbl("keys", 60, 730, 1380, 36, 22, "#8FA0C8")
        + "</screen>")

    def __init__(self, session):
        Screen.__init__(self, session)
        for name, text in (("brand1", "Online4Tech"), ("brand2", "EPG"), ("pill", "الإعدادات"),
                           ("keys", "أخضر: حفظ   •   أحمر: إغلاق بدون حفظ   •   التحديث التلقائي يجيب أحدث المصادر يوميًا من GitHub")):
            self[name] = Label(text)
        try:
            ConfigListScreen.__init__(self, self._get_config_list(), session=session)
        except TypeError:
            # Test-harness stub: ConfigListScreen is a bare class there.
            # On a real receiver the call above succeeds and sets
            # self["config"] itself; only the stub path needs this.
            self["config"] = ConfigList(self._get_config_list())
        self["actions"] = ActionMap(
            ["OkCancelActions", "ColorActions"],
            {
                "ok": self.key_save,
                "cancel": self.key_cancel,
                "green": self.key_save,
                "red": self.key_cancel,
            }, -1)

    def _get_config_list(self):
        cfg = config.plugins.Online4TechEPG
        return [
            getConfigListEntry("لغة الـ EPG (نايل سات)", cfg.epg_lang),
            getConfigListEntry("نطاق الـ EPG (قمر واحد / كل الأقمار)", cfg.epg_scope),
            getConfigListEntry("التحديث التلقائي اليومي", cfg.auto_update),
            getConfigListEntry("وقت التحديث التلقائي", cfg.update_time),
        ]

    def key_save(self):
        for entry in self["config"].getList():
            entry[1].save()
        self.close()

    def key_cancel(self):
        for entry in self["config"].getList():
            entry[1].cancel()
        self.close()


class EPGStatusScreen(Screen):
    skin = _skin("""<screen name="EPGStatusScreen" position="center,center" size="1500,820" title="حالة EPG" flags="wfNoBorder" backgroundColor="#000000">
        <ePixmap position="0,0" size="1500,820" pixmap="@I/bg_status.png" alphatest="blend" zPosition="-10" />"""
        + _header()
        + _lbl("info", 90, 160, 1320, 540, 24, "#EAF0FF", False, "right", "top")
        + _lbl("keys", 60, 730, 1380, 36, 22, "#8FA0C8")
        + "</screen>")

    def __init__(self, session):
        Screen.__init__(self, session)
        for name, text in (("brand1", "Online4Tech"), ("brand2", "EPG"), ("pill", "الحالة"),
                           ("keys", "أحمر: إغلاق   •   v%s" % VERSION)):
            self[name] = Label(text)
        self["info"] = Label(self._info_text())
        self["actions"] = ActionMap(
            ["OkCancelActions", "ColorActions"],
            {"cancel": self.close, "red": self.close}, -1)
        self.onLayoutFinish.append(self._load_coverage)

    def _load_coverage(self):
        import threading
        def _run():
            engine.fetch_coverage()
        t = threading.Thread(target=_run)
        t.daemon = True
        t.start()
        self._cov_timer = eTimer()
        self._cov_timer.callback.append(self._cov_done)
        self._cov_timer.start(4000, True)

    def _cov_done(self):
        self["info"].setText(self._info_text())

    def _info_text(self):
        cfg = config.plugins.Online4TechEPG
        status = engine.epg_status(cfg.epg_lang.value, cfg.epg_scope.value)
        lang = "عربي" if cfg.epg_lang.value == "ar" else "English"
        scope = "نايل سات فقط" if cfg.epg_scope.value == "nilesat" else "كل الأقمار"
        lines = [
            "إصدار البلجن: %s" % VERSION,
            "لغة الـ EPG: %s" % lang,
            "نطاق الـ EPG: %s" % scope,
            "بلجن EPGImport: %s" % (
                "مثبت" if status["epgimport"] == "installed" else "مش مثبت"),
            "مصادر EPG مثبتة: %d" % status["sources"],
            "قنوات مربوطة بالـ EPG: %d" % status["channels"],
            "التحديث التلقائي: %s" % (
                "يعمل" if cfg.auto_update.value else "متوقف"),
            "آخر تحميل لملف القنوات: %s" % (
                cfg.last_channels_update.value or "لم يتم بعد"),
            "آخر تثبيت لمصادر EPG: %s" % (
                cfg.last_epg_update.value or "لم يتم بعد"),
        ]
        cov = engine.load_cached_coverage()
        if cov:
            lines.append("")
            lines.append("تغطية الدليل (آخر تقرير من GitHub):")
            try:
                for pack, d in sorted(cov.get("packs", {}).items()):
                    lines.append("%s: %s من %s قناة ليها برامج" % (
                        pack, d.get("with_epg", 0), d.get("channels", 0)))
                    for grp, g in (sorted(d.get("groups", {}).items()) if pack == "nilesat-ar" else []):
                        lines.append("   %s: %s/%s" % (grp, g.get("with_epg", 0), g.get("channels", 0)))
            except Exception:
                pass
        else:
            lines.append("")
            lines.append("تقرير التغطية: بيتحمل أول ما تعمل تحديث")
        return "\n".join(lines)


def _refresh_due(cfg, now=None):
    import time
    now = now if now is not None else time.time()
    if not cfg.auto_update.value:
        return False
    try:
        last = float(cfg.last_refresh.value or 0)
    except ValueError:
        last = 0
    if now - last < 20 * 3600:
        return False
    try:
        hh, mm = cfg.update_time.value[0], cfg.update_time.value[1]
    except Exception:
        hh, mm = 6, 0
    lt = time.localtime(now)
    return (lt.tm_hour, lt.tm_min) >= (hh, mm)


class _AutoRefresh(object):
    """Background daily refresh: re-installs the newest EPG sources and the coverage report.
    The worker thread only downloads; config is written here on the GUI thread."""
    def __init__(self):
        self.timer = eTimer()
        self.timer.callback.append(self.tick)
        self.box = None

    def start(self):
        self.timer.start(60 * 1000, False)

    def tick(self):
        cfg = config.plugins.Online4TechEPG
        if self.box is not None:
            if self.box["finished"]:
                if self.box["ok"]:
                    import time
                    cfg.last_refresh.value = str(int(time.time()))
                    cfg.last_refresh.save()
                    cfg.last_epg_update.value = time.strftime("%Y-%m-%d %H:%M")
                    cfg.last_epg_update.save()
                self.box = None
            return
        if not _refresh_due(cfg):
            return
        lang, scope = cfg.epg_lang.value, cfg.epg_scope.value
        box = {"finished": False, "ok": False}

        def _run():
            try:
                box["ok"] = bool(engine.install_epg_sources(lang, scope)[0])
                engine.fetch_coverage()
            except Exception:
                box["ok"] = False
            box["finished"] = True
        self.box = box
        t = threading.Thread(target=_run)
        t.daemon = True
        t.start()


_auto = None


def autostart(reason, **kwargs):
    global _auto
    if reason == 0 and _auto is None:
        _auto = _AutoRefresh()
        _auto.start()


def main(session, **kwargs):
    session.open(Online4TechEPGScreen)


def Plugins(**kwargs):
    return [PluginDescriptor(
        name="Online4Tech EPG",
        description="ملف القنوات + دليل البرامج EPG - نايل سات و 7 أقمار",
        where=PluginDescriptor.WHERE_PLUGINMENU,
        icon="icon.png",
        fnc=main),
        PluginDescriptor(where=PluginDescriptor.WHERE_AUTOSTART, fnc=autostart)]
