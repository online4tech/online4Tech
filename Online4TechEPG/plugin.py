# -*- coding: utf-8 -*-
# Online4Tech EPG - plugin entry point + screens
# v1.1: professional FHD card-style UI (dark navy canvas, gold titles,
# one accent stripe per row, pill badges, full RTL) + EPG scope choice
# (Nilesat only / all sats) alongside the language choice (Arabic /
# English). Same 7 menu items; engine calls updated for the scope.
# Target: OpenATV 8.x, Python 3. Code avoids Python 3-only syntax
# (no f-strings) so a DreamOS port stays easy.
import os

from enigma import eTimer, getDesktop, loadPNG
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

VERSION = "1.2.0"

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
    skin = """<screen name="Online4TechEPGScreen" position="0,0" size="1920,1080" title="Online4Tech EPG" flags="wfNoBorder">
        <eLabel position="0,0" size="1920,1080" backgroundColor="#FF081826" zPosition="-10" />
        <eLabel position="0,0" size="1920,4" backgroundColor="#FFF7B500" zPosition="1" />
        <widget name="icon" position="60,30" size="110,66" />
        <eLabel text="Online4Tech EPG" position="1180,30" size="680,64" font="Regular;44" foregroundColor="#FFFFD21F" backgroundColor="#FF081826" halign="right" transparent="1" />
        <eLabel text="ملف القنوات + دليل البرامج - نايل سات، آموس، بلغاريا سات، هوتبيرد، يوتلسات 16، أسترا 19، عرب سات" position="300,104" size="1580,40" font="Regular;24" foregroundColor="#FFCBD5E1" backgroundColor="#FF081826" halign="right" transparent="1" />
        <eLabel position="120,158" size="1680,3" backgroundColor="#FFF7B500" zPosition="1" />
        <widget source="menu" render="Listbox" position="120,180" size="1680,700" backgroundColor="#FF081826" backgroundColorSelected="#FF0284C7" foregroundColorSelected="#FFFFFFFF" transparent="1" scrollbarMode="showOnDemand">
            <convert type="TemplatedMultiContent">{"template": [MultiContentEntryPixmapAlphaTest(pos=(1664, 0), size=(16, 100), png=4), MultiContentEntryText(pos=(1020, 8), size=(630, 44), font=0, flags=RT_HALIGN_RIGHT|RT_VALIGN_CENTER, text=0, color=0xFFFFD21F), MultiContentEntryText(pos=(1020, 56), size=(630, 36), font=1, flags=RT_HALIGN_RIGHT|RT_VALIGN_CENTER, text=1, color=0xFFCBD5E1), MultiContentEntryText(pos=(850, 30), size=(140, 40), font=1, flags=RT_HALIGN_CENTER|RT_VALIGN_CENTER, text=2, color=0xFFFFFFFF, backColor=0xFF0284C7), MultiContentEntryPixmapAlphaTest(pos=(40, 21), size=(96, 58), png=3)], "fonts": [gFont("Regular", 28), gFont("Regular", 22)], "itemHeight": 100}</convert>
        </widget>
        <eLabel position="120,900" size="1680,56" backgroundColor="#FF0E2238" zPosition="-5" />
        <widget name="status" position="140,912" size="1640,36" font="Regular;24" foregroundColor="#FFFFFFFF" backgroundColor="#FF0E2238" halign="right" transparent="1" />
        <eLabel text="الإصدار 1.2.0" position="120,986" size="200,30" font="Regular;20" foregroundColor="#FF64748B" backgroundColor="#FF081826" halign="left" transparent="1" />
        <eLabel text="أحمر: إغلاق" position="1500,986" size="300,30" font="Regular;22" foregroundColor="#FFFF5252" backgroundColor="#FF081826" halign="right" transparent="1" />
        <eLabel text="أخضر: تنفيذ" position="1150,986" size="300,30" font="Regular;22" foregroundColor="#FF16A34A" backgroundColor="#FF081826" halign="right" transparent="1" />
        <eLabel text="أصفر: الإعدادات" position="800,986" size="300,30" font="Regular;22" foregroundColor="#FFFFD21F" backgroundColor="#FF081826" halign="right" transparent="1" />
        <eLabel text="أزرق: الحالة" position="450,986" size="300,30" font="Regular;22" foregroundColor="#FF0284C7" backgroundColor="#FF081826" halign="right" transparent="1" />
    </screen>"""

    # (key, title, description, pill, accent png) — keys and order are
    # identical to v1.0; only the display text gained descriptions.
    MENU_ITEMS = [
        ("update_all", "حدّث كل حاجة (مصادر الدليل + EPGImport)",
         "ينزّل أحدث مصادر الدليل من GitHub ويفتح EPGImport للاستيراد", "EPG",
         "accent_green.png"),
        ("channels", "تحديث قائمة القنوات (Online4Tech)",
         "ينزّل قايمة القنوات ويحفظ نسخة احتياطية من قنواتك الأول", "قنوات",
         "accent_blue.png"),
        ("install_epg", "تثبيت مصادر الـ EPG فقط",
         "حسب اللغة والنطاق اللي اخترتهم في الإعدادات", "EPG",
         "accent_purple.png"),
        ("settings", "الإعدادات",
         "اللغة والنطاق والتحديث التلقائي اليومي", "إعدادات",
         "accent_amber.png"),
        ("status", "الحالة وتغطية الدليل",
         "كام قناة ليها دليل (MBC وبين وأوسن وروتانا) وآخر تحديث", "حالة",
         "accent_red.png"),
    ]

    def __init__(self, session):
        Screen.__init__(self, session)
        base = os.path.dirname(os.path.abspath(__file__))
        # v1.1.2 fix (EGAMI crash 2026-11-28 09:44): a Pixmap widget has
        # no .instance until the screen is laid out, so setPixmap() in
        # __init__ crashes with "'NoneType' object has no attribute
        # 'setPixmap'" (Components/Pixmap.py line 26). Store the pixmap
        # and apply it in onLayoutFinish, when the instance exists.
        self._icon_pixmap = loadPNG(os.path.join(base, "icon.png"))
        self["icon"] = Pixmap()
        self.onLayoutFinish.append(self._apply_icon)
        self._menu_data = []
        for key, title, desc, pill, accent in self.MENU_ITEMS:
            accent_png = loadPNG(os.path.join(base, "accents", accent))
            self._menu_data.append((title, desc, pill, self._icon_pixmap, accent_png))
        self["menu"] = List(self._menu_data)
        self["status"] = Label(self._status_text())
        self._timer = None
        self._download_result = None
        self._download_kind = ""
        self["actions"] = ActionMap(
            ["OkCancelActions", "ColorActions", "DirectionActions"],
            {
                "ok": self.key_ok,
                "cancel": self.close,
                "green": self.key_ok,
                "yellow": self.key_settings,
                "blue": self.key_status,
                "red": self.close,
                "up": self.key_up,
                "down": self.key_down,
            }, -1)

    def _apply_icon(self):
        # Runs after layout, when self["icon"].instance exists.
        icon_widget = self["icon"]
        if self._icon_pixmap is not None and getattr(icon_widget, "instance", None) is not None:
            icon_widget.setPixmap(self._icon_pixmap)

    def _status_text(self):
        cfg = config.plugins.Online4TechEPG
        lang = "عربي" if cfg.epg_lang.value == "ar" else "English"
        scope = "نايل سات فقط" if cfg.epg_scope.value == "nilesat" else "كل الأقمار"
        last_ch = cfg.last_channels_update.value or "لم يتم بعد"
        last_epg = cfg.last_epg_update.value or "لم يتم بعد"
        auto = "يعمل" if cfg.auto_update.value else "متوقف"
        return "لغة الـ EPG: %s | نطاقه: %s | التحديث التلقائي: %s | آخر قنوات: %s | آخر EPG: %s" % (
            lang, scope, auto, last_ch, last_epg)

    def _refresh_status(self):
        self["status"].setText(self._status_text())

    def key_up(self):
        # Sources.List has no up()/down() on the receiver — move .index.
        menu = self["menu"]
        if menu.index > 0:
            menu.index = menu.index - 1

    def key_down(self):
        menu = self["menu"]
        if menu.index < len(self._menu_data) - 1:
            menu.index = menu.index + 1

    def _selected_key(self):
        index = self["menu"].index
        return self.MENU_ITEMS[index][0]

    def key_ok(self):
        key = self._selected_key()
        if key == "settings":
            self.key_settings()
        elif key == "status":
            self.key_status()
        elif key == "install_epg":
            self._install_epg()
        elif key == "update_all":
            self._update_all()
        elif key == "channels":
            self._confirm_channels()

    def key_settings(self):
        self.session.open(EPGSettingsScreen)

    def key_status(self):
        self.session.open(EPGStatusScreen)

    def _install_epg(self, then_open_epgimport=False):
        # Reading the newest files from GitHub can take a few seconds; do it in a thread and poll.
        cfg = config.plugins.Online4TechEPG
        self._job = None
        self._then_open = then_open_epgimport
        lang, scope = cfg.epg_lang.value, cfg.epg_scope.value

        def _run():
            self._job = engine.install_epg_sources(lang, scope)
        import threading
        t = threading.Thread(target=_run)
        t.daemon = True
        t.start()
        self._wait_box = self.session.open(
            MessageBox, "جاري تنزيل أحدث مصادر الدليل من GitHub...",
            MessageBox.TYPE_INFO, timeout=60)
        self._timer = eTimer()
        self._timer.callback.append(self._check_install)
        self._timer.start(500)

    def _check_install(self):
        if self._job is None:
            return
        self._timer.stop()
        self._timer = None
        try:
            self._wait_box.close()
        except Exception:
            pass
        ok, msg, _installed = self._job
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

    def _confirm_channels(self):
        self.session.openWithCallback(
            self._channels_confirmed, MessageBox,
            "هيتم استبدال بوكيهات القنوات بقايمة Online4Tech.\nهتتحفظ نسخة من قنواتك الحالية الأول، ومش هيتغير lamedb ولا إعدادات الجهاز.\n\nتكمل؟",
            MessageBox.TYPE_YESNO)

    def _channels_confirmed(self, answer):
        if not answer:
            return
        self._download_result = None
        engine.download_in_thread(engine.CHANNEL_ARCHIVE_URL, engine.CHANNEL_ARCHIVE_PATH, self._on_download_done)
        self._timer = eTimer()
        self._timer.callback.append(self._check_download)
        self._timer.start(500)
        self._wait_box = self.session.open(
            MessageBox, "جاري تحميل قايمة القنوات... انتظر.",
            MessageBox.TYPE_INFO, timeout=180)

    def _on_download_done(self, ok, message):
        self._download_result = (ok, message)

    def _check_download(self):
        if self._download_result is None:
            return
        if self._timer is not None:
            self._timer.stop()
            self._timer = None
        try:
            self._wait_box.close()
        except Exception:
            pass
        ok, message = self._download_result
        if not ok:
            self.session.open(
                MessageBox,
                "تعذر تحميل قايمة القنوات.\n%s\n\nتأكد أن النت شغال وجرب تاني." % message,
                MessageBox.TYPE_ERROR, timeout=15)
            return
        ok2, message2, backup = engine.install_channel_archive()
        cfg = config.plugins.Online4TechEPG
        if ok2:
            cfg.last_channels_update.value = self._now_text()
            cfg.last_channels_update.save()
            self._refresh_status()
            self.session.open(
                MessageBox,
                "تم تثبيت قايمة القنوات.\n%s\nالنسخة القديمة: %s\n\nلو القنوات ما ظهرتش اعمل ريستارت للواجهة." % (message2, backup),
                MessageBox.TYPE_INFO, timeout=20)
        else:
            self.session.open(MessageBox, message2 + "\nمفيش حاجة اتغيرت.",
                              MessageBox.TYPE_ERROR, timeout=12)

    def _now_text(self):
        import time
        return time.strftime("%Y-%m-%d %H:%M")


class EPGSettingsScreen(Screen, ConfigListScreen):
    skin = """<screen name="EPGSettingsScreen" position="0,0" size="1920,1080" title="إعدادات EPG" flags="wfNoBorder">
        <eLabel position="0,0" size="1920,1080" backgroundColor="#FF081826" zPosition="-10" />
        <eLabel position="0,0" size="1920,4" backgroundColor="#FFF7B500" zPosition="1" />
        <eLabel text="إعدادات Online4Tech EPG" position="1180,30" size="680,64" font="Regular;44" foregroundColor="#FFFFD21F" backgroundColor="#FF081826" halign="right" transparent="1" />
        <eLabel text="لغة الدليل ونطاقه والتحديث التلقائي اليومي" position="300,104" size="1580,40" font="Regular;24" foregroundColor="#FFCBD5E1" backgroundColor="#FF081826" halign="right" transparent="1" />
        <eLabel position="120,158" size="1680,3" backgroundColor="#FFF7B500" zPosition="1" />
        <widget name="config" position="120,180" size="1680,470" font="Regular;30" foregroundColor="#FFFFFFFF" backgroundColor="#FF081826" backgroundColorSelected="#FF0284C7" foregroundColorSelected="#FFFFFFFF" transparent="1" itemHeight="90" scrollbarMode="showOnDemand" />
        <eLabel position="120,670" size="1680,140" backgroundColor="#FF0E2238" zPosition="-5" />
        <eLabel text="يتم حفظ الإعدادات عند الضغط على الزر الأخضر." position="140,690" size="1640,40" font="Regular;24" foregroundColor="#FFFFFFFF" backgroundColor="#FF0E2238" halign="right" transparent="1" />
        <eLabel text="التحديث التلقائي بيجيب أحدث مصادر الدليل من GitHub يوميًا في الوقت المحدد، واستيراد الدليل نفسه من EPGImport." position="140,740" size="1640,40" font="Regular;24" foregroundColor="#FFCBD5E1" backgroundColor="#FF0E2238" halign="right" transparent="1" />
        <eLabel text="أخضر: حفظ" position="1500,1010" size="300,40" font="Regular;22" foregroundColor="#FF16A34A" backgroundColor="#FF081826" halign="right" transparent="1" />
        <eLabel text="أحمر: إغلاق بدون حفظ" position="1150,1010" size="300,40" font="Regular;22" foregroundColor="#FFFF5252" backgroundColor="#FF081826" halign="right" transparent="1" />
    </screen>"""

    def __init__(self, session):
        Screen.__init__(self, session)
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
    skin = """<screen name="EPGStatusScreen" position="0,0" size="1920,1080" title="حالة EPG" flags="wfNoBorder">
        <eLabel position="0,0" size="1920,1080" backgroundColor="#FF081826" zPosition="-10" />
        <eLabel position="0,0" size="1920,4" backgroundColor="#FFF7B500" zPosition="1" />
        <eLabel text="حالة Online4Tech EPG" position="1180,30" size="680,64" font="Regular;44" foregroundColor="#FFFFD21F" backgroundColor="#FF081826" halign="right" transparent="1" />
        <eLabel text="آخر تحديث للقنوات ولدليل البرامج" position="300,104" size="1580,40" font="Regular;24" foregroundColor="#FFCBD5E1" backgroundColor="#FF081826" halign="right" transparent="1" />
        <eLabel position="120,158" size="1680,3" backgroundColor="#FFF7B500" zPosition="1" />
        <eLabel position="120,180" size="1680,700" backgroundColor="#FF0E2238" zPosition="-5" />
        <widget name="info" position="160,200" size="1600,660" font="Regular;28" foregroundColor="#FFFFFFFF" backgroundColor="#FF0E2238" halign="right" transparent="1" />
        <eLabel text="الإصدار 1.2.0" position="120,1010" size="200,40" font="Regular;20" foregroundColor="#FF64748B" backgroundColor="#FF081826" halign="left" transparent="1" />
        <eLabel text="أحمر: إغلاق" position="1500,1010" size="300,40" font="Regular;22" foregroundColor="#FFFF5252" backgroundColor="#FF081826" halign="right" transparent="1" />
    </screen>"""

    def __init__(self, session):
        Screen.__init__(self, session)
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
                    for grp, g in sorted(d.get("groups", {}).items()):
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
    """Background daily refresh: re-installs the newest EPG sources and the coverage report."""
    def __init__(self):
        self.timer = eTimer()
        self.timer.callback.append(self.tick)
        self.busy = False

    def start(self):
        self.timer.start(30 * 60 * 1000, False)
        self.tick()

    def tick(self):
        cfg = config.plugins.Online4TechEPG
        if self.busy or not _refresh_due(cfg):
            return
        self.busy = True
        lang, scope = cfg.epg_lang.value, cfg.epg_scope.value
        import threading

        def _run():
            try:
                ok = engine.install_epg_sources(lang, scope)[0]
                engine.fetch_coverage()
                if ok:
                    import time
                    cfg.last_refresh.value = str(int(time.time()))
                    cfg.last_refresh.save()
            except Exception:
                pass
            self.busy = False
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
