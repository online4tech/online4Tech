# -*- coding: utf-8 -*-
# Online4Tech EPG - engine (downloads + installs)
# Pure logic, no Enigma2 UI imports at module level so it can be
# tested on a plain Python interpreter.
import json
import os
import shutil
import tarfile
import tempfile
import threading
import time
import zipfile

try:
    from urllib.request import urlretrieve, urlopen, Request
    from urllib.error import URLError
except ImportError:  # Python 2 fallback (DreamOS)
    from urllib import urlretrieve
    from urllib2 import urlopen, Request, URLError

PLUGIN_DIR = os.path.dirname(os.path.abspath(__file__))
EPG_BUNDLED_DIR = os.path.join(PLUGIN_DIR, "epg")
EPGIMPORT_DIR = "/etc/epgimport"
ENIGMA2_DIR = "/etc/enigma2"
TMP_DIR = "/tmp"

# Everything below is read from the Online4Tech repository on GitHub, so
# new EPG sources and a new channel list reach the receiver without a new
# plugin release. The bundled copies are only the offline fallback.
REPO_RAW = "https://raw.githubusercontent.com/online4tech/online4Tech/main/"
EPG_REMOTE_DIR = REPO_RAW + "epg/"
COVERAGE_URL = EPG_REMOTE_DIR + "coverage.json"
COVERAGE_CACHE = "/tmp/o4t-epg-coverage.json"
# The Online4Tech channel list (same archive install_channels.sh uses).
CHANNEL_ARCHIVE_URL = ("https://github.com/online4tech/Enigma2-Chanal-List-BYRomeh/raw/refs/heads/main/"
                       "channels_backup_openATV_Enigma2-Chanal-List-BYRomeh.tar.gz")
CHANNEL_ARCHIVE_PATH = "/tmp/o4t-channels.tar.gz"
BACKUP_PREFIX = "/etc/enigma2-backup-online4tech-"

# Which bundled EPG files to install, per language and scope choice.
# Scope "nilesat" installs the Nilesat-only files; scope "allsats"
# installs the all-satellites files (which also cover Nilesat).
EPG_FILES = {
    "ar": {"nilesat": ["o4t-epg-nilesat-ar.sources.xml",
                       "o4t-epg-nilesat-ar.channels.xml"],
           "allsats": ["o4t-epg-allsats.sources.xml",
                       "o4t-epg-allsats.channels.xml"]},
    "en": {"nilesat": ["o4t-epg-nilesat-en.sources.xml",
                       "o4t-epg-nilesat-en.channels.xml"],
           "allsats": ["o4t-epg-allsats.sources.xml",
                       "o4t-epg-allsats.channels.xml"]},
}

EPGIMPORT_PLUGIN_DIR = "/usr/lib/enigma2/python/Plugins/Extensions/EPGImport"


def is_epgimport_installed():
    return os.path.isdir(EPGIMPORT_PLUGIN_DIR)


EPGIMPORT_PACKAGE = "enigma2-plugin-extensions-epgimport"


def ensure_epgimport(run=None):
    """Make sure the EPGImport plugin is installed; install it from the feed when missing.
    Returns (installed, newly_installed, message). `run` is injectable for tests."""
    if is_epgimport_installed():
        return True, False, ""
    import subprocess

    def _run(cmd):
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        out = p.communicate()[0]
        return p.returncode, out.decode("utf-8", "replace")
    runner = run or _run
    try:
        runner(["opkg", "update"])          # a stale feed index is the usual reason an install fails
        code, out = runner(["opkg", "install", EPGIMPORT_PACKAGE])
    except Exception as exc:
        return False, False, "opkg failed: %s" % exc
    if is_epgimport_installed():
        return True, True, ""
    return False, False, ("opkg install %s failed (code %s): %s" % (EPGIMPORT_PACKAGE, code, out[-200:])).strip()


def download(url, dest, timeout=120):
    """Download url to dest. Returns (True, '') or (False, reason)."""
    try:
        req = Request(url, headers={"User-Agent": "Online4TechEPG/1.0"})
        response = urlopen(req, timeout=timeout)
        with open(dest, "wb") as out:
            while True:
                chunk = response.read(65536)
                if not chunk:
                    break
                out.write(chunk)
        response.close()
        return True, ""
    except URLError as e:
        return False, "Download failed: %s" % e
    except (IOError, OSError) as e:
        return False, "File error: %s" % e
    except Exception as e:   # http.client errors, ValueError, ssl... never let a thread die silently
        return False, "Download failed: %s" % e


def download_in_thread(url, dest, callback):
    """Download in a background thread, call callback(ok, message)."""
    def _run():
        ok, msg = download(url, dest)
        callback(ok, msg)
    thread = threading.Thread(target=_run)
    thread.daemon = True
    thread.start()
    return thread


def install_channels_zip(zip_path):
    """Install a channel file zip into /etc/enigma2. Returns (ok, msg)."""
    if not os.path.isfile(zip_path):
        return False, "Channel file not found."
    if not zipfile.is_zipfile(zip_path):
        return False, "Channel file is not a valid zip."
    try:
        zf = zipfile.ZipFile(zip_path)
        names = zf.namelist()
        # Safety: refuse absolute paths or parent-directory escapes.
        for name in names:
            if name.startswith("/") or ".." in name.split("/"):
                return False, "Unsafe entry in channel file: %s" % name
        zf.extractall(ENIGMA2_DIR)
        zf.close()
    except (zipfile.BadZipFile, IOError, OSError) as e:
        return False, "Install failed: %s" % e
    try:
        from enigma import eDVBDB
        eDVBDB.getInstance().reloadBouquets()
    except Exception:
        # Bouquet reload needs a running Enigma2; a GUI restart also
        # picks the new bouquets up. Never fatal for the install.
        pass
    return True, "Installed %d files." % len(names)


def count_channels(xml_path):
    """Count <channel> entries in an EPGImport channels XML file."""
    try:
        import xml.etree.ElementTree as ET
        tree = ET.parse(xml_path)
        return len(tree.getroot().findall("channel"))
    except Exception:
        return 0


def epg_status(language, scope="allsats"):
    """Summarise the installed EPG state for the chosen scope.
    Returns a dict of strings."""
    status = {
        "epgimport": "installed" if is_epgimport_installed() else "missing",
        "language": language,
        "scope": scope,
        "sources": 0,
        "channels": 0,
    }
    lang_files = EPG_FILES.get(language, EPG_FILES["ar"])
    files = lang_files.get(scope, lang_files["allsats"])
    for name in files:
        path = os.path.join(EPGIMPORT_DIR, name)
        if not os.path.isfile(path):
            continue
        if name.endswith(".sources.xml"):
            status["sources"] += 1
        elif name.endswith(".channels.xml"):
            status["channels"] += count_channels(path)
    return status


# ---------------------------------------------------------------- channel list
def _safe_member(member):
    name = member.name
    if name.startswith("/") or ".." in name.split("/"):
        return False
    return member.isfile() or member.isdir()


# Channel list: the live bouquet files of the Online4Tech channel repo (one userbouquet per satellite).
CHANNEL_RAW = "https://raw.githubusercontent.com/online4tech/Enigma2-Chanal-List-BYRomeh/main/"
_NILESAT = ["userbouquet.nilesat.tv", "userbouquet.dbe01.tv", "userbouquet.dbe081_1_1_1_1_1.tv",
            "userbouquet.ec_eutelsat_7w.tv", "userbouquet.osn__tv_.tv"]
CHANNEL_VARIANTS = {
    "nilesat": list(_NILESAT),
    # the 7 fixed satellites: Nilesat 7W, Amos 4W, BulgariaSat 1.9E, Hotbird 13E, Eutelsat 16E,
    # Astra 23.5E, Arabsat/Badr 26E
    "sats7": _NILESAT + [
        "userbouquet.4_0w_amos_3___dror_1___services__tv_.tv",
        "userbouquet.1_9e_bulgariasat_1___services__tv_.tv",
        "userbouquet.13_0e_hotbird_13f_13g___services__tv_.tv",
        "userbouquet.16_0e_ku_band_eutelsat_16a___services__tv_.tv",
        "userbouquet.23_5e_astra_3b_3c___services__tv_.tv",
        "userbouquet.26_0e_ku_band_badr_5_7_8___eshail_2___services__tv_.tv"],
    "motor": None,       # everything listed in the repo's bouquets.tv
}
_ALWAYS_KEEP = ("userbouquet.LastScanned.tv", "userbouquet.favourites.tv")


def filter_bouquets_tv(text, keep):
    """Return bouquets.tv text with only the bouquets in `keep` (plus Last Scanned / Favourites).
    A #DESCRIPTION line stays with the #SERVICE line before it. keep=None returns text unchanged."""
    if keep is None:
        return text
    allowed = set(keep) | set(_ALWAYS_KEEP)
    out, skip_desc = [], False
    for line in text.splitlines():
        if line.startswith("#SERVICE") and "FROM BOUQUET" in line:
            name = line.split('"')[1] if '"' in line else ""
            skip_desc = name not in allowed
            if not skip_desc:
                out.append(line)
        elif line.startswith("#DESCRIPTION") and skip_desc:
            skip_desc = False
        else:
            skip_desc = False
            out.append(line)
    return "\n".join(out) + "\n"


def install_channel_archive(path=CHANNEL_ARCHIVE_PATH, enigma2_dir=ENIGMA2_DIR, backup_prefix=BACKUP_PREFIX,
                            variant="motor"):
    """Install the channel list from a .tar.gz backup (bouquets only, like install_channels.sh):
    bouquets.tv, bouquets.radio and userbouquet.* are copied; lamedb and the receiver settings are NOT
    touched. The current /etc/enigma2 is copied to a backup folder first.
    Returns (ok, message, backup_dir)."""
    if not os.path.isfile(path) or not tarfile.is_tarfile(path):
        return False, "Channel list file is missing or not a valid archive.", ""
    tmp = tempfile.mkdtemp(prefix="o4t-ch-")
    try:
        tf = tarfile.open(path, "r:*")
        members = tf.getmembers()
        for m in members:
            if not _safe_member(m):
                return False, "Unsafe entry in channel list: %s" % m.name, ""
        tf.extractall(tmp, members=[m for m in members if m.isfile() or m.isdir()])
        tf.close()
        src = None
        for root, _dirs, files in os.walk(tmp):
            if "bouquets.tv" in files:
                src = root
                break
        if src is None:
            return False, "bouquets.tv not found in the archive. Nothing was changed.", ""
        keep = CHANNEL_VARIANTS.get(variant)
        bouquets = [f for f in os.listdir(src) if f.startswith("userbouquet.")
                    and (keep is None or f in keep or f in _ALWAYS_KEEP)]
        if not bouquets:
            return False, "No userbouquet files in the archive. Nothing was changed.", ""
        backup = backup_prefix + time.strftime("%Y%m%d-%H%M%S")
        try:
            if os.path.isdir(enigma2_dir):
                shutil.copytree(enigma2_dir, backup)
        except (IOError, OSError, shutil.Error) as e:
            return False, "Could not back up the current channels (%s). Nothing was changed." % e, ""
        count = 0
        for name in ["bouquets.tv", "bouquets.radio"] + bouquets:
            f = os.path.join(src, name)
            if os.path.isfile(f):
                if name == "bouquets.tv":
                    with open(f, "rb") as fh:
                        raw = fh.read().decode("utf-8", "replace")
                    with open(os.path.join(enigma2_dir, name), "wb") as fh:
                        fh.write(filter_bouquets_tv(raw, keep).encode("utf-8"))
                else:
                    shutil.copyfile(f, os.path.join(enigma2_dir, name))
                count += 1
        try:
            from enigma import eDVBDB
            eDVBDB.getInstance().reloadBouquets()
        except Exception:
            pass
        return True, "Installed %d bouquet files." % count, backup
    except (tarfile.TarError, IOError, OSError) as e:
        return False, "Install failed: %s" % e, ""
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _fetch_bytes(name, timeout=30):
    from urllib.parse import quote
    req = Request(CHANNEL_RAW + quote(name), headers={"User-Agent": "Online4TechEPG/1.0"})
    resp = urlopen(req, timeout=timeout)
    try:
        return resp.read()
    finally:
        resp.close()


def install_channel_set(variant="motor", enigma2_dir=ENIGMA2_DIR, backup_prefix=BACKUP_PREFIX, fetch=None):
    """Download the chosen channel list (bouquet files) from GitHub and install it. Only bouquets.tv and
    userbouquet.* are written; lamedb and the receiver settings are not touched, and the current
    /etc/enigma2 is copied to a backup folder first. Nothing is changed unless every file arrived.
    Returns (ok, message, backup_dir)."""
    fetch = fetch or _fetch_bytes
    try:
        index = fetch("bouquets.tv")
    except Exception as exc:
        return False, "Could not download the channel index: %s" % exc, ""
    text = index.decode("utf-8", "replace")
    listed = []
    for line in text.splitlines():
        if line.startswith("#SERVICE") and "FROM BOUQUET" in line and '"' in line:
            name = line.split('"')[1]
            if name not in listed:
                listed.append(name)
    wanted = CHANNEL_VARIANTS.get(variant)
    names = listed if wanted is None else list(wanted)
    files, failed = {}, []

    def _one(name):
        try:
            data = fetch(name)
            if data[:5] != b"#NAME" and data[:3] != b"\xef\xbb\xbf":
                raise ValueError("not a bouquet file")
            files[name] = data
        except Exception:
            failed.append(name)
    try:
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=6) as pool:
            list(pool.map(_one, names))
    except ImportError:
        for n in names:
            _one(n)
    if wanted is not None and failed:
        return False, "Could not download: %s. Nothing was changed." % ", ".join(sorted(failed)[:3]), ""
    if wanted is None and (not files or len(failed) > max(2, len(names) // 10)):
        return False, "Too many channel files failed to download (%d of %d). Nothing was changed." % (len(failed), len(names)), ""
    if wanted is None:
        index_text = text
    else:
        index_text = "#NAME User - Bouquets (tv)\n" + "".join(
            '#SERVICE 1:7:1:0:0:0:0:0:0:0:FROM BOUQUET "%s" ORDER BY bouquet\n' % n for n in names)
    backup = backup_prefix + time.strftime("%Y%m%d-%H%M%S")
    n = 1
    while os.path.exists(backup):
        n += 1
        backup = "%s%s-%d" % (backup_prefix, time.strftime("%Y%m%d-%H%M%S"), n)
    try:
        if os.path.isdir(enigma2_dir):
            shutil.copytree(enigma2_dir, backup)
    except (IOError, OSError, shutil.Error) as exc:
        return False, "Could not back up the current channels (%s). Nothing was changed." % exc, ""
    try:
        for name, data in files.items():
            with open(os.path.join(enigma2_dir, name), "wb") as fh:
                fh.write(data)
        with open(os.path.join(enigma2_dir, "bouquets.tv"), "wb") as fh:
            fh.write(index_text.encode("utf-8"))
    except (IOError, OSError) as exc:
        return False, "Install failed: %s" % exc, backup
    try:
        from enigma import eDVBDB
        eDVBDB.getInstance().reloadBouquets()
    except Exception:
        pass
    note = "" if not failed else " (%d file(s) skipped)" % len(failed)
    return True, "Installed %d bouquet files%s." % (len(files), note), backup


# Full channel lists (lamedb + bouquets), one per list author. Same packages as
# https://github.com/online4tech/online4Tech/tree/main/channels (install-*.sh); the lists are
# Emil Nabil's. Unlike the three bouquet-only choices above, installing one of these REPLACES the
# whole channel list (lamedb, lamedb5, bouquets, satellites.xml), exactly like those scripts.
TUXBOX_DIR = "/etc/tuxbox"
CHANNEL_PACK_PATH = "/tmp/o4t-channel-pack.tar.gz"
CHANNEL_PACKS = [
    # (key, name, size, url)
    ("romeh", "Ahmed Romeh", "1.14 MB",
     "https://github.com/emilnabil/channel-romeh/raw/refs/heads/main/channels_backup_by-romeh.tar.gz"),
    ("abo-naser", "Abo Naser", "252 KB",
     "https://github.com/emilnabil/channel-abo-naser/raw/refs/heads/main/channels_backup_by_abo-naser.tar.gz"),
    ("mosaad", "Ahmed Mosaad", "1.06 MB",
     "https://github.com/emilnabil/Channel-Omar2025/raw/refs/heads/main/channels_backup_Omar2025.tar.gz"),
    ("tharwt", "Ahmed Tharwt", "629 KB",
     "https://github.com/emilnabil/channel-ahmed-tharwat/raw/refs/heads/main/channels_backup_by-Ahmed-Tharwat-Aelnily.tar.gz"),
    ("emil-motor", "Emil Motor", "2.75 MB",
     "https://github.com/emilnabil/channel-emil-nabil/raw/refs/heads/main/channels_backup_by_Emil-Nabil.tar.gz"),
    ("hazem-wahba", "Hazem Wahba", "1.46 MB",
     "https://github.com/emilnabil/channel-hazem-wahba/raw/refs/heads/main/channels_hazem-wahba.tar.gz"),
    ("khaled-ali", "Khaled Ali", "676 KB",
     "https://github.com/emilnabil/channel-khaled/raw/refs/heads/main/channels_backup-by-khaled.tar.gz"),
    ("mohammed-goda", "Mohammed Goda", "955 KB",
     "https://github.com/emilnabil/channel-mohamed-goda/raw/refs/heads/main/channels_backup_by-mohamed-goda.tar.gz"),
    ("mohammed-nasr", "Mohammed Nasr", "663 KB",
     "https://github.com/emilnabil/channel-mnasr/raw/refs/heads/main/channels_backup_mnasr.tar.gz"),
    ("sayed-refaey", "Sayed Refaey", "372 KB",
     "https://github.com/emilnabil/channels-sayed-refaey/raw/refs/heads/main/channels_backup_by-sayed-refaey.tar.gz"),
    ("tarek-ashry", "Tarek Ashry", "531 KB",
     "https://github.com/emilnabil/channel-tarek-ashry/raw/refs/heads/main/channels_backup_by_tarek-ashry.tar.gz"),
]


def channel_pack(key):
    """Return (key, name, size, url) for a pack key, or None."""
    for pack in CHANNEL_PACKS:
        if pack[0] == key:
            return pack
    return None


def _is_channel_file(name):
    return (name in ("lamedb", "lamedb5", "blacklist", "whitelist", "whitelist_streamrelay")
            or name.startswith("userbouquet.") or name.startswith("bouquets.")
            or name.endswith((".tv", ".radio", ".del")))


def install_channel_pack(key, enigma2_dir=ENIGMA2_DIR, tuxbox_dir=TUXBOX_DIR, backup_prefix=BACKUP_PREFIX,
                         archive_path=CHANNEL_PACK_PATH, download_fn=None):
    """Download one full channel list and replace the receiver's whole list with it (lamedb, lamedb5,
    bouquets, satellites.xml if the package has one). The package is downloaded and validated (must
    contain lamedb) BEFORE anything is deleted, and /etc/enigma2 is copied to a backup folder first.
    If copying the new files fails, the backed-up channel files are put back.
    Returns (ok, message, backup_dir)."""
    pack = channel_pack(key)
    if pack is None:
        return False, "Unknown channel list: %s" % key, ""
    download_fn = download_fn or download
    ok, reason = download_fn(pack[3], archive_path)
    if not ok:
        return False, reason, ""
    tmp = tempfile.mkdtemp(prefix="o4t-pack-")
    try:
        if not tarfile.is_tarfile(archive_path):
            return False, "The downloaded file is not a valid archive. Nothing was changed.", ""
        tf = tarfile.open(archive_path, "r:*")
        try:
            members = tf.getmembers()
            for m in members:
                if not _safe_member(m):
                    return False, "Unsafe entry in channel list: %s. Nothing was changed." % m.name, ""
            tf.extractall(tmp, members=[m for m in members if m.isfile() or m.isdir()])
        finally:
            tf.close()
        src = None
        for root, _dirs, files in os.walk(tmp):
            if "lamedb" in files:
                src = root
                break
        if src is None:
            return False, "lamedb not found in the package. Nothing was changed.", ""
        new_files = [f for f in os.listdir(src) if os.path.isfile(os.path.join(src, f)) and _is_channel_file(f)]
        backup = backup_prefix + time.strftime("%Y%m%d-%H%M%S")
        n = 1
        while os.path.exists(backup):
            n += 1
            backup = "%s%s-%d" % (backup_prefix, time.strftime("%Y%m%d-%H%M%S"), n)
        try:
            if os.path.isdir(enigma2_dir):
                shutil.copytree(enigma2_dir, backup)
        except (IOError, OSError, shutil.Error) as exc:
            return False, "Could not back up the current channels (%s). Nothing was changed." % exc, ""
        try:
            for f in os.listdir(enigma2_dir):
                if _is_channel_file(f) and os.path.isfile(os.path.join(enigma2_dir, f)):
                    os.remove(os.path.join(enigma2_dir, f))
            for f in new_files:
                shutil.copyfile(os.path.join(src, f), os.path.join(enigma2_dir, f))
            sat = os.path.join(tmp, "etc", "tuxbox", "satellites.xml")
            if os.path.isfile(sat) and os.path.isdir(tuxbox_dir):
                shutil.copyfile(sat, os.path.join(tuxbox_dir, "satellites.xml"))
        except (IOError, OSError, shutil.Error) as exc:
            try:   # put the old channel files back
                for f in os.listdir(enigma2_dir):
                    if _is_channel_file(f):
                        os.remove(os.path.join(enigma2_dir, f))
                for f in os.listdir(backup):
                    if _is_channel_file(f) and os.path.isfile(os.path.join(backup, f)):
                        shutil.copyfile(os.path.join(backup, f), os.path.join(enigma2_dir, f))
            except (IOError, OSError, shutil.Error):
                pass
            return False, "Install failed: %s. The old list was restored from the backup." % exc, backup
        try:
            from enigma import eDVBDB
            db = eDVBDB.getInstance()
            db.reloadServicelist()
            db.reloadBouquets()
        except Exception:
            pass
        return True, "Installed the %s list (%d files)." % (pack[1], len(new_files)), backup
    except (tarfile.TarError, IOError, OSError) as exc:
        return False, "Install failed: %s" % exc, ""
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        try:
            os.remove(archive_path)
        except OSError:
            pass


# ---------------------------------------------------------------- EPG files from GitHub
def _valid_epg_xml(text, kind):
    """kind: 'sources' or 'channels'. True when text parses and has entries."""
    try:
        import xml.etree.ElementTree as ET
        root = ET.fromstring(text)
    except Exception:
        return False
    if kind == "sources":
        return root.tag == "sources" and len(root.findall(".//source")) > 0
    return root.tag == "channels" and len(root.findall("channel")) > 0


def filter_local_sources(text):
    """Drop <source> entries that read a local file which does not exist on this receiver
    (e.g. /etc/epgimport/ziko_epg/*.xml when that package is not installed): they would only
    produce import errors. Returns (new_text, skipped_count)."""
    import xml.etree.ElementTree as ET
    root = ET.fromstring(text)
    skipped = 0
    for cat in root.findall("sourcecat"):
        for src in list(cat.findall("source")):
            url = (src.findtext("url") or "").strip()
            if url.startswith("/") and not os.path.isfile(url):
                cat.remove(src)
                skipped += 1
    out = ET.tostring(root, encoding="utf-8")
    if not isinstance(out, str):
        out = out.decode("utf-8")
    return "<?xml version='1.0' encoding='utf-8'?>\n" + out + "\n", skipped


def _fetch_text(url, timeout=40):
    try:
        req = Request(url, headers={"User-Agent": "Online4TechEPG/1.2"})
        response = urlopen(req, timeout=timeout)
        data = response.read()
        response.close()
        return data.decode("utf-8") if not isinstance(data, str) else data
    except Exception:
        return None


def install_epg_sources(language, scope="allsats", remote=True, epgimport_dir=None):
    """Install the EPGImport sources/channels files for the chosen language and scope into
    /etc/epgimport. With remote=True the newest files are read from GitHub; any file that cannot
    be fetched (or is invalid) falls back to the copy bundled in the plugin. Sources that read a
    missing local file are left out. Removes our other o4t-epg-* files first, so one scope/language
    cannot double-import Nilesat.
    Returns (ok, message, installed_list); the message says where the files came from."""
    target = epgimport_dir or EPGIMPORT_DIR
    lang_files = EPG_FILES.get(language, EPG_FILES["ar"])
    files = lang_files.get(scope)
    if files is None:
        scope = "allsats"
        files = lang_files["allsats"]
    try:
        if not os.path.isdir(target):
            os.makedirs(target)
    except (IOError, OSError) as e:
        return False, "Cannot create %s: %s" % (target, e), []
    for name in os.listdir(target):
        if name.startswith("o4t-epg-") and name not in files:
            try:
                os.remove(os.path.join(target, name))
            except (IOError, OSError):
                pass
    installed, from_web, skipped_total = [], 0, 0
    for name in files:
        kind = "sources" if name.endswith(".sources.xml") else "channels"
        text = None
        if remote:
            text = _fetch_text(EPG_REMOTE_DIR + name)
            if text is not None and _valid_epg_xml(text, kind):
                from_web += 1
            else:
                text = None
        if text is None:
            src = os.path.join(EPG_BUNDLED_DIR, name)
            try:
                with open(src, "rb") as fh:
                    text = fh.read().decode("utf-8")
            except (IOError, OSError):
                return False, "Missing file: %s" % name, installed
        if kind == "sources":
            try:
                text, skipped = filter_local_sources(text)
                skipped_total += skipped
            except Exception:
                pass
        try:
            with open(os.path.join(target, name), "wb") as out:
                out.write(text.encode("utf-8"))
            installed.append(name)
        except (IOError, OSError) as e:
            return False, "Write failed (%s): %s" % (name, e), installed
    msg = "Installed %d EPG files (%d from GitHub, %d bundled)." % (len(installed), from_web, len(installed) - from_web)
    if skipped_total:
        msg += " %d local source(s) left out (not on this receiver)." % skipped_total
    return True, msg, installed


# ---------------------------------------------------------------- coverage report
def fetch_coverage(timeout=25):
    """Download coverage.json (generated daily on GitHub) to the cache. Returns the dict or None."""
    text = _fetch_text(COVERAGE_URL, timeout)
    if text is None:
        return load_cached_coverage()
    try:
        data = json.loads(text)
        with open(COVERAGE_CACHE, "w") as fh:
            fh.write(text)
        return data
    except Exception:
        return load_cached_coverage()


def load_cached_coverage():
    try:
        with open(COVERAGE_CACHE) as fh:
            return json.load(fh)
    except Exception:
        return None


# ---------------------------------------------------------------- plugin self-update
VERSION_URL = REPO_RAW + "Online4TechEPG/version.txt"
IPK_URL = REPO_RAW + "Online4TechEPG/dist/enigma2-plugin-extensions-online4techepg_%s_all.ipk"
IPK_PATH = "/tmp/o4t-epg-update.ipk"


def version_tuple(text):
    parts = []
    for p in str(text).strip().split("."):
        try:
            parts.append(int("".join(ch for ch in p if ch.isdigit()) or 0))
        except ValueError:
            parts.append(0)
    return tuple(parts)


def latest_version(timeout=15):
    """Newest released plugin version string from GitHub, or None."""
    text = _fetch_text(VERSION_URL, timeout)
    if not text:
        return None
    text = text.strip().splitlines()[0].strip()
    return text if text and text[0].isdigit() else None


def update_available(current, timeout=15):
    """Returns the newer version string, or None when up to date / offline."""
    latest = latest_version(timeout)
    if latest and version_tuple(latest) > version_tuple(current):
        return latest
    return None


def install_update(version, ipk_path=IPK_PATH):
    """Download the IPK for `version` and install it with opkg. Returns (ok, message)."""
    ok, msg = download(IPK_URL % version, ipk_path, timeout=120)
    if not ok:
        return False, msg
    try:
        if os.path.getsize(ipk_path) < 10000:
            return False, "Downloaded update looks too small; nothing was changed."
    except OSError:
        return False, "Update file missing."
    try:
        import subprocess
        p = subprocess.Popen(["opkg", "install", "--force-reinstall", ipk_path],
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        out = p.communicate()[0]
        if p.returncode != 0:
            return False, "opkg failed: %s" % out.decode("utf-8", "replace")[-300:]
    except Exception as e:
        return False, "opkg failed: %s" % e
    finally:
        try:
            os.remove(ipk_path)
        except OSError:
            pass
    return True, "Updated to %s." % version
