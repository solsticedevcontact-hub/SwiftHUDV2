# -*- coding: utf-8 -*-
"""
SwiftHUD - PC Swift & Gaming HUD
Author : SoslticeDeveloper
License: MIT
"""
import os, sys, re, glob, json, time, shutil, socket, ctypes, threading, subprocess, platform
import datetime, collections, webbrowser, urllib.request, urllib.parse
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox
import psutil
import customtkinter as ctk
from PIL import Image

try:
    import winreg
except ImportError:           # not on Windows (only matters for tests)
    winreg = None
try:
    import keyboard           # optional: global hotkey for the Mini-HUD
except Exception:
    keyboard = None

APP_NAME = "SwiftHUD"
VERSION = "1.3.0"
AUTHOR = "Solstice Developer"
REPO = "solsticedevcontact-hub/SwiftHUD"
YOUTUBE = "https://youtube.com/@dev.solstice"
NOWIN = 0x08000000                       # CREATE_NO_WINDOW
HIGH_PERF = "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c"

# ----------------------------------------------------------------- resources / config
def asset(name):
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return str(base / "assets" / name)

CONFIG_DIR = Path(os.environ.get("APPDATA") or Path.home()) / "SwiftHUD"
CONFIG_FILE = CONFIG_DIR / "config.json"
DEFAULTS = {
    "lang": "ar", "theme": "Dark", "hud_alpha": 0.9, "hud_x": 60, "hud_y": 60,
    "hud_hotkey": "ctrl+alt+h", "city": "Cairo", "lat": 30.0444, "lon": 31.2357,
    "accent": "Blue", "alerts": True, "autostart": False,
}

def load_config():
    cfg = dict(DEFAULTS)
    try:
        cfg.update(json.loads(CONFIG_FILE.read_text(encoding="utf-8")))
    except Exception:
        pass
    return cfg

def save_config(cfg):
    try:
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        CONFIG_FILE.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass

# ----------------------------------------------------------------- translations  (English, Arabic)
S = {
    "nav_dashboard": ("Dashboard", "لوحة التحكم"), "nav_specs": ("System Specs", "مواصفات الجهاز"),
    "nav_clean": ("Cleaner", "التنظيف"), "nav_procs": ("Processes", "العمليات"),
    "nav_startup": ("Startup Apps", "برامج بدء التشغيل"), "nav_move": ("Game Mover", "نقل الألعاب والملفات"),
    "nav_tools": ("Tools", "أدوات"), "nav_settings": ("Settings", "الإعدادات"),
    "sub_dashboard": ("Live performance at a glance", "أداء جهازك لحظة بلحظة"),
    "sub_specs": ("Hardware details and OS advice", "تفاصيل الجهاز ونصيحة النظام"),
    "sub_clean": ("Free disk space and speed up your PC", "وفّر مساحة وسرّع جهازك"),
    "sub_procs": ("See what is eating your RAM", "اعرف إيه اللي بياكل الرام"),
    "sub_startup": ("Control what launches with Windows", "تحكم في اللي بيشتغل مع الويندوز"),
    "sub_move": ("Move big folders to another drive safely", "انقل المجلدات الكبيرة لدرايف تاني بأمان"),
    "sub_tools": ("Handy one-click utilities", "أدوات سريعة بضغطة زر"),
    "sub_settings": ("Language, theme, HUD and weather", "اللغة والمظهر والنافذة العائمة والطقس"),
    "open_hud": ("🪟  Open Mini-HUD", "🪟  فتح النافذة العائمة"),
    "admin_ok": ("✔ Administrator", "✔ صلاحيات المسؤول"), "admin_no": ("⚠ Not admin", "⚠ بدون صلاحيات"),
    "cpu": ("CPU", "المعالج"), "gpu": ("GPU", "كرت الشاشة"), "ram": ("RAM", "الرام"), "disk": ("System drive", "درايف النظام"),
    "network": ("Network", "الشبكة"), "temp": ("Temperature", "الحرارة"), "weather": ("Weather", "الطقس"),
    "uptime": ("Uptime", "مدة التشغيل"), "history": ("Live usage - last 60 seconds", "الاستخدام المباشر - آخر 60 ثانية"),
    "free": ("free", "فاضي"), "na": ("N/A", "غير متاح"), "charging": ("charging", "بيشحن"), "battery": ("Battery", "البطارية"),
    "gpu_temp": ("GPU", "الكارت"), "wind": ("wind", "رياح"),
    "game_mode": ("🎮  Game Mode", "🎮  وضع الألعاب"),
    "game_on": ("Game Mode ON: high-performance plan + RAM boosted (%s)", "وضع الألعاب شغال: خطة أداء عالي + تحسين الرام (%s)"),
    "game_on_noplan": ("RAM boosted (%s). High-performance plan is not available on this PC.",
                       "تم تحسين الرام (%s). خطة الأداء العالي مش متاحة على الجهاز ده."),
    "game_off": ("Game Mode OFF: previous power plan restored.", "تم إيقاف وضع الألعاب ورجوع خطة الطاقة السابقة."),
    "clean_boost": ("🧹  Clean + Boost", "🧹  تنظيف + تحسين"), "working": ("Working...", "جاري التنفيذ..."),
    "done_cb": ("Done: %s freed, %s of RAM reclaimed.", "تم: تحرير %s من القرص و %s من الرام."),
    "rescan": ("🔄  Rescan", "🔄  إعادة الفحص"), "export": ("📄  Export report", "📄  تصدير تقرير"),
    "scanning": ("Scanning hardware...", "جاري فحص الجهاز..."),
    "s_os": ("Operating system", "نظام التشغيل"), "s_cpu": ("Processor", "المعالج"), "s_gpu": ("Graphics", "كرت الشاشة"),
    "s_ram": ("Memory", "الذاكرة"), "s_disks": ("Storage", "التخزين"), "s_advice": ("OS Advisor", "مستشار النظام"),
    "cores": ("cores", "نواة"), "threads": ("threads", "مسار"),
    "adv_lt4": ("Windows 10 (lightweight, 64-bit if possible). Windows 11 is NOT recommended.",
                "ويندوز 10 (خفيف، ويفضل 64-bit). ويندوز 11 غير مناسب."),
    "adv_lt8": ("Windows 10 64-bit 22H2 is the sweet spot. Windows 11 runs but will feel tight.",
                "ويندوز 10 64-bit 22H2 هو الأنسب. ويندوز 11 هيشتغل بس هيبقى تقيل شوية."),
    "adv_lt16": ("Windows 11 (or Windows 10) both run smoothly.", "ويندوز 11 أو 10 هيشتغلوا كويس."),
    "adv_ge16": ("Any modern Windows (11 recommended). Your RAM is plenty.", "أي ويندوز حديث (ويفضل 11). الرام عندك كافية جدًا."),
    "adv_os": ("Recommended OS: %s", "النظام المقترح: %s"),
    "adv_cores": ("Low core count: avoid heavy background apps while gaming.", "عدد الأنوية قليل: تجنب البرامج الثقيلة في الخلفية وقت اللعب."),
    "adv_hdd": ("System drive looks like an HDD: moving Windows to an SSD is the biggest speed upgrade.",
                "درايف النظام شكله HDD: نقل الويندوز لـ SSD هو أكبر ترقية للسرعة."),
    "adv_ssd": ("SSD detected: boot and load times will be fast.", "تم اكتشاف SSD: الإقلاع والتحميل سريعين."),
    "adv_w11": ("Windows 11 needs TPM 2.0 + Secure Boot + a supported CPU.", "ويندوز 11 محتاج TPM 2.0 و Secure Boot ومعالج مدعوم."),
    "cat_user_temp": ("User temp files", "ملفات المستخدم المؤقتة"), "cat_win_temp": ("Windows temp", "ملفات ويندوز المؤقتة"),
    "cat_prefetch": ("Prefetch", "Prefetch"), "cat_chrome": ("Chrome cache", "كاش Chrome"),
    "cat_edge": ("Edge cache", "كاش Edge"), "cat_brave": ("Brave cache", "كاش Brave"),
    "cat_firefox": ("Firefox cache", "كاش Firefox"), "cat_crash": ("Crash dumps", "ملفات الأعطال"),
    "cat_wu": ("Windows Update downloads", "تحميلات Windows Update"),
    "cat_shader": ("GPU shader cache (games may stutter once)", "كاش الشيدر (الألعاب ممكن تهنج مرة)"),
    "cat_recycle": ("Recycle Bin", "سلة المحذوفات"),
    "scan": ("🔍  Scan", "🔍  فحص"), "clean_sel": ("🧹  Clean selected", "🧹  تنظيف المحدد"),
    "boost": ("🚀  RAM Boost", "🚀  تحسين الرام"), "total_found": ("Total found: %s", "إجمالي الموجود: %s"),
    "freed_cat": ("%s: freed %s", "%s: تم تحرير %s"), "ram_trim": ("RAM trimmed: about %s reclaimed.", "تم تقليص الرام: حوالي %s اتحرروا."),
    "nothing_sel": ("Select at least one item.", "اختر عنصر واحد على الأقل."),
    "proc_name": ("Process", "العملية"), "proc_mem": ("Memory", "الذاكرة"), "proc_end": ("End", "إنهاء"),
    "refresh": ("🔄  Refresh", "🔄  تحديث"), "proc_confirm": ("End all '%s' processes (%d)?", "إنهاء كل عمليات '%s' (%d)؟"),
    "proc_protected": ("Protected system process", "عملية نظام محمية"), "proc_ended": ("Ended %s", "تم إنهاء %s"),
    "su_enabled": ("Enabled", "مفعّل"), "su_hint": ("Disabling is reversible: entries are kept in a SwiftHUD backup key.",
                                                   "الإيقاف قابل للتراجع: الإدخالات بتتخزن في مفتاح نسخة احتياطية."),
    "su_none": ("No startup entries found.", "مفيش برامج بدء تشغيل."), "su_failed": ("Could not change this entry (needs admin).", "تعذر تغيير الإدخال (محتاج صلاحيات)."),
    "mv_scan": ("🔍  Find movable folders", "🔍  فحص المجلدات القابلة للنقل"), "mv_move": ("📦  Move selected...", "📦  نقل المحدد..."),
    "mv_scanning": ("Measuring sizes...", "جاري قياس الأحجام..."), "mv_found": ("Found %d folders", "تم العثور على %d مجلد"),
    "mv_running": ("[running]", "[قيد التشغيل]"), "mv_pick": ("Select a destination folder on another drive", "اختر مجلد الوجهة في درايف آخر"),
    "mv_same": ("That is the same drive. Continue anyway?", "ده نفس الدرايف! هل تريد الاستمرار؟"),
    "mv_moving": ("Moving %s...", "جاري نقل %s..."), "mv_ok": ("Moved: %s\n-> %s", "تم النقل: %s\n-> %s"),
    "mv_fail": ("Failed: %s\n%s", "فشل: %s\n%s"), "mv_done": ("Finished", "انتهى"),
    "mv_exists": ("Destination already exists: %s", "الوجهة موجودة بالفعل: %s"),
    "mv_space": ("Not enough free space on the destination drive.", "مفيش مساحة كافية في درايف الوجهة."),
    "mv_copyfail": ("Copy failed: %s", "فشل النسخ: %s"), "mv_inuse": ("Could not rename original (in use?): %s", "تعذر إعادة تسمية الأصل (قيد الاستخدام؟): %s"),
    "mv_junction": ("Junction failed (rolled back): %s", "فشل إنشاء الـ Junction (تم التراجع): %s"),
    "mv_note": ("Uses Directory Junctions: Windows keeps seeing the old path. Close the game/app first.",
                "بيستخدم Directory Junctions: الويندوز هيفضل شايف المسار القديم. اقفل اللعبة/البرنامج قبل النقل."),
    "t_dns": ("Flush DNS", "تفريغ كاش DNS"), "t_dns_d": ("Fixes many 'site not loading' problems.", "بيحل مشاكل كتير في فتح المواقع."),
    "t_ping": ("Latency test", "اختبار زمن الاستجابة"), "t_ping_d": ("Measures connection delay to 1.1.1.1.", "بيقيس تأخر الاتصال بـ 1.1.1.1."),
    "t_tm": ("Task Manager", "مدير المهام"), "t_tm_d": ("Open Windows Task Manager.", "افتح مدير مهام ويندوز."),
    "t_cleanmgr": ("Disk Cleanup", "تنظيف القرص"), "t_cleanmgr_d": ("Open Windows Disk Cleanup.", "افتح أداة تنظيف القرص."),
    "t_explorer": ("Restart Explorer", "إعادة تشغيل Explorer"), "t_explorer_d": ("Fixes a frozen taskbar or desktop.", "بيحل مشكلة تهنيج شريط المهام/سطح المكتب."),
    "t_report": ("Export report", "تصدير تقرير"), "t_report_d": ("Save specs + live stats to your Desktop.", "احفظ المواصفات والإحصائيات على سطح المكتب."),
    "run": ("Run", "تشغيل"), "dns_ok": ("DNS cache flushed.", "تم تفريغ كاش DNS."),
    "ping_res": ("Latency: min %d ms / avg %d ms / max %d ms (lost %d of 5)", "زمن الاستجابة: أقل %d / متوسط %d / أعلى %d ملي ثانية (فُقد %d من 5)"),
    "ping_fail": ("No connection.", "مفيش اتصال."), "report_saved": ("Report saved: %s", "تم حفظ التقرير: %s"),
    "explorer_ok": ("Explorer restarted.", "تم إعادة تشغيل Explorer."),
    "set_lang": ("Language", "اللغة"), "set_theme": ("Theme", "المظهر"), "set_alpha": ("Mini-HUD opacity", "شفافية النافذة العائمة"),
    "set_hotkey": ("Mini-HUD hotkey", "اختصار النافذة العائمة"), "set_city": ("Weather city", "مدينة الطقس"),
    "apply": ("Apply", "تطبيق"), "search": ("Search", "بحث"), "city_ok": ("Weather location: %s", "موقع الطقس: %s"),
    "city_fail": ("City not found (or no internet).", "المدينة غير موجودة (أو مفيش إنترنت)."),
    "hotkey_note": ("Example: ctrl+alt+h  (works while the app is running)", "مثال: ctrl+alt+h (يعمل والبرنامج شغال)"),
    "check_update": ("Check for updates", "التحقق من التحديثات"), "up_latest": ("You have the latest version (v%s).", "أنت على آخر إصدار (v%s)."),
    "up_new": ("New version available: v%s. Open the download page?", "يوجد إصدار جديد: v%s. فتح صفحة التحميل؟"),
    "up_fail": ("Could not check for updates.", "تعذر التحقق من التحديثات."),
    "github": ("GitHub", "GitHub"), "youtube": ("YouTube channel", "قناة اليوتيوب"),
    "about": ("About", "عن البرنامج"), "about_txt": ("Live dashboard, cleaner, RAM booster, game mode, floating HUD and more.\nMade by %s - MIT License.",
                                                      "لوحة مباشرة، تنظيف، تحسين الرام، وضع الألعاب، نافذة عائمة وأكتر.\nصنع بواسطة %s - رخصة MIT."),
    "lang_restart": ("Language changed.", "تم تغيير اللغة."),
    "hud_stats": ("SYSTEM STATS", "إحصائيات النظام"), "hud_time": ("TIME & WEATHER", "الوقت والطقس"), "hud_media": ("MEDIA", "الميديا"),
    "hud_hint": ("double-click: clean+boost · right-click: close", "نقر مزدوج: تنظيف+تحسين · كليك يمين: إغلاق"),
    "hud_done": ("✔ Freed %s · RAM %s", "✔ تم تحرير %s · رام %s"),
    "nav_disk": ("Disk Analyzer", "محلل المساحة"), "sub_disk": ("Find what is eating your storage", "اعرف إيه اللي واكل مساحة الدرايف"),
    "health": ("System Health", "صحة الجهاز"), "h_great": ("Excellent", "ممتازة"), "h_good": ("Good", "كويسة"), "h_bad": ("Needs attention", "محتاجة اهتمام"),
    "tip_ok": ("Everything looks great. Enjoy!", "كل حاجة تمام. استمتع!"), "tip_ram": ("RAM is almost full: try Clean + Boost.", "الرام قربت تخلص: جرّب تنظيف + تحسين."),
    "tip_cpu": ("CPU is under heavy load: check the Processes page.", "المعالج تحت ضغط عالي: شوف صفحة العمليات."),
    "tip_disk": ("System drive is nearly full: clean or move games.", "درايف النظام قرب يمتلي: نظّف أو انقل الألعاب."),
    "tip_temp": ("High temperature: check fans and dust.", "الحرارة عالية: افحص المراوح والتراب."),
    "fix_now": ("⚡  Fix now", "⚡  حسّن الآن"),
    "alert_temp": ("⚠ Temperature is %d°C", "⚠ الحرارة %d°C"), "alert_ram": ("⚠ RAM usage is %d%%", "⚠ استهلاك الرام %d%%"),
    "dk_path": ("Folder to analyze", "المجلد المراد تحليله"), "dk_browse": ("Browse...", "استعراض..."), "dk_scan": ("🔍  Analyze", "🔍  تحليل"),
    "dk_scanning": ("Analyzing %s ...", "جاري تحليل %s ..."), "dk_total": ("Total: %s in %d items", "الإجمالي: %s في %d عنصر"),
    "dk_open": ("Open", "فتح"), "dk_files": ("(files in this folder)", "(ملفات هذا المجلد)"), "dk_hint": ("Biggest items first. Nothing is deleted.", "الأكبر أولًا. لا يتم حذف أي شيء."),
    "t_ip": ("Public IP", "عنوان الـ IP العام"), "t_ip_d": ("Show your public IP address.", "اعرض عنوان IP العام الخاص بك."),
    "t_battery": ("Battery report", "تقرير البطارية"), "t_battery_d": ("Create and open a Windows battery health report.", "أنشئ وافتح تقرير صحة البطارية."),
    "t_shutdown": ("Shutdown timer", "مؤقت الإغلاق"), "t_shutdown_d": ("Turn the PC off after N minutes (run again to cancel).", "اقفل الجهاز بعد N دقيقة (شغّله تاني للإلغاء)."),
    "ip_res": ("Public IP: %s", "الـ IP العام: %s"), "bat_none": ("Could not create the battery report.", "تعذر إنشاء تقرير البطارية."),
    "sd_ask": ("Minutes until shutdown (0 = cancel):", "عدد الدقائق حتى الإغلاق (0 = إلغاء):"),
    "sd_set": ("PC will shut down in %d min.", "الجهاز هيتقفل بعد %d دقيقة."), "sd_cancel": ("Shutdown cancelled.", "تم إلغاء الإغلاق."),
    "set_accent": ("Accent color", "لون الواجهة"), "set_alerts": ("Warn me about high temperature / RAM", "نبّهني عند ارتفاع الحرارة / الرام"),
    "set_autostart": ("Launch SwiftHUD with Windows", "شغّل SwiftHUD مع الويندوز"),
    "ask_admin": ("SwiftHUD needs administrator rights.", "SwiftHUD يحتاج صلاحيات المسؤول."),
}
LANG = "ar"

def tr(key):
    v = S.get(key)
    if not v:
        return key
    return v[1] if LANG == "ar" else v[0]

def set_lang(lang):
    global LANG
    LANG = "ar" if lang == "ar" else "en"

# ----------------------------------------------------------------- style
BLUE, GREEN, PURPLE, ORANGE, RED = "#58a6ff", "#3fb950", "#8957e5", "#d29922", "#f85149"
C = {"bg": ("#f6f8fa", "#0d1117"), "card": ("#ffffff", "#161b22"), "border": ("#d0d7de", "#30363d"),
     "muted": ("#57606a", "#8b949e"), "text": ("#1f2328", "#e6edf3"), "side": ("#eaeef2", "#010409")}

ACCENTS = {"Blue": "#2f81f7", "Violet": "#8b5cf6", "Green": "#2ea043", "Orange": "#e8871e", "Pink": "#ec4899", "Cyan": "#06b6d4"}
ACCENT = ACCENTS["Blue"]

def set_accent(name):
    global ACCENT
    ACCENT = ACCENTS.get(name, ACCENTS["Blue"])

def F(size=13, bold=False, mono=False):
    return ctk.CTkFont(family="Consolas" if mono else "Segoe UI", size=size, weight="bold" if bold else "normal")

def is_dark():
    return ctk.get_appearance_mode() == "Dark"

def health_score(d):
    """0-100 score + the most important tip key"""
    pen, tip, worst = 0.0, "tip_ok", 0.0
    t = d["temp"] if d["temp"] is not None else d["gpu_temp"]
    for key, val, start, k in (("tip_cpu", d["cpu"], 70, .6), ("tip_ram", d["ram"], 70, .9),
                               ("tip_disk", d["disk"], 85, 1.6), ("tip_temp", t, 70, 1.2)):
        if val is not None and val > start:
            p = (val - start) * k
            pen += p
            if p > worst:
                worst, tip = p, key
    return max(0, min(100, int(round(100 - pen)))), tip

def set_autostart(on):
    if winreg is None:
        return False
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", 0, winreg.KEY_SET_VALUE) as k:
            if on:
                exe = sys.executable if getattr(sys, "frozen", False) else f'"{sys.executable}" "{Path(__file__).resolve()}"'
                winreg.SetValueEx(k, APP_NAME, 0, winreg.REG_SZ, exe)
            else:
                try:
                    winreg.DeleteValue(k, APP_NAME)
                except FileNotFoundError:
                    pass
        return True
    except Exception:
        return False

def load_color(pct, accent):
    return accent if pct < 70 else (ORANGE if pct < 90 else RED)

# ----------------------------------------------------------------- helpers
def is_admin():
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False

def relaunch_as_admin():
    if getattr(sys, "frozen", False):
        exe, params = sys.executable, ""
    else:
        exe = sys.executable
        params = " ".join(f'"{a}"' for a in sys.argv)
    ctypes.windll.shell32.ShellExecuteW(None, "runas", exe, params, None, 1)

def ps(cmd, timeout=15):
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", cmd],
                           capture_output=True, text=True, errors="replace", timeout=timeout, creationflags=NOWIN)
        return r.stdout.strip()
    except Exception:
        return ""

def run_hidden(args, timeout=30):
    return subprocess.run(args, capture_output=True, text=True, errors="replace", timeout=timeout, creationflags=NOWIN)

def fmt_size(n):
    n = float(n)
    for u in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024:
            return f"{n:.1f} {u}"
        n /= 1024
    return f"{n:.1f} PB"

def fmt_speed(bps):
    return fmt_size(bps) + "/s"

def fmt_uptime(sec):
    sec = int(sec)
    d, r = divmod(sec, 86400)
    h, r = divmod(r, 3600)
    m = r // 60
    return (f"{d}d " if d else "") + f"{h}h {m}m"

def is_reparse(path):
    try:
        return bool(os.lstat(path).st_file_attributes & 0x400)
    except Exception:
        return False

def dir_size(path):
    total, stack = 0, [path]
    while stack:
        p = stack.pop()
        try:
            with os.scandir(p) as it:
                for e in it:
                    try:
                        if e.is_symlink() or is_reparse(e.path):
                            continue
                        if e.is_dir(follow_symlinks=False):
                            stack.append(e.path)
                        else:
                            total += e.stat(follow_symlinks=False).st_size
                    except Exception:
                        pass
        except Exception:
            pass
    return total

def http_json(url, timeout=6):
    req = urllib.request.Request(url, headers={"User-Agent": f"SwiftHUD/{VERSION}"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))

# ----------------------------------------------------------------- hardware / sensors
def os_name():
    try:
        build = int(platform.version().split(".")[2])
        return "Windows 11" if build >= 22000 else f"Windows {platform.release()}"
    except Exception:
        return f"{platform.system()} {platform.release()}"

def cpu_name():
    try:
        k = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0")
        return winreg.QueryValueEx(k, "ProcessorNameString")[0].strip()
    except Exception:
        return platform.processor() or "Unknown CPU"

def disks_info():
    out = ps("Get-PhysicalDisk | Select-Object FriendlyName,MediaType,Size | ConvertTo-Json")
    try:
        data = json.loads(out)
        if isinstance(data, dict):
            data = [data]
        return [(d.get("FriendlyName", "?"), str(d.get("MediaType", "Unknown")), int(d.get("Size") or 0)) for d in data]
    except Exception:
        return []

def gpu_name():
    out = ps("(Get-CimInstance Win32_VideoController | Select-Object -ExpandProperty Name) -join ' | '")
    return out or "Unknown GPU"

def nvidia_smi():
    """(load %, temp C) for NVIDIA cards, without flashing a console window."""
    try:
        r = run_hidden(["nvidia-smi", "--query-gpu=utilization.gpu,temperature.gpu",
                        "--format=csv,noheader,nounits"], timeout=4)
        if r.returncode == 0 and r.stdout.strip():
            u, t = [x.strip() for x in r.stdout.splitlines()[0].split(",")]
            return float(u), float(t)
    except Exception:
        pass
    return None

def gpu_load_counter():
    """Fallback for AMD / Intel GPUs via Windows performance counters."""
    out = ps("$s=(Get-Counter '\\GPU Engine(*engtype_3D)\\Utilization Percentage' -ErrorAction SilentlyContinue)"
             ".CounterSamples | Measure-Object CookedValue -Sum; [math]::Min(100,[math]::Round($s.Sum,0))", timeout=10)
    try:
        return float(out)
    except ValueError:
        return None

def get_temperature():
    out = ps("Get-CimInstance -Namespace root/wmi -ClassName MSAcpi_ThermalZoneTemperature "
             "| Select-Object -ExpandProperty CurrentTemperature", timeout=6)
    temps = []
    for line in out.splitlines():
        try:
            c = int(line) / 10.0 - 273.15
            if 0 < c < 130:
                temps.append(c)
        except ValueError:
            pass
    return max(temps) if temps else None

def weather_icon(code):
    if code == 0: return "☀️"
    if code in (1, 2): return "🌤"
    if code == 3: return "☁️"
    if code in (45, 48): return "🌫"
    if 51 <= code <= 67 or 80 <= code <= 82: return "🌧"
    if 71 <= code <= 77 or code in (85, 86): return "❄️"
    if code >= 95: return "⛈"
    return "🌡"

def get_weather(lat, lon):
    try:
        j = http_json(f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current_weather=true")
        cw = j["current_weather"]
        return {"temp": cw["temperature"], "wind": cw["windspeed"], "code": int(cw["weathercode"])}
    except Exception:
        return None

def geocode(name):
    try:
        q = urllib.parse.quote(name)
        j = http_json(f"https://geocoding-api.open-meteo.com/v1/search?name={q}&count=1")
        r = j["results"][0]
        return r["name"], r["latitude"], r["longitude"]
    except Exception:
        return None

def get_specs():
    vm = psutil.virtual_memory()
    ram = vm.total / 1024 ** 3
    cores = psutil.cpu_count(logical=False) or 1
    threads = psutil.cpu_count(logical=True) or 1
    ds = disks_info()
    has_ssd = any("SSD" in d[1].upper() for d in ds) if ds else None
    return {"os": f"{os_name()}  ({platform.version()})", "cpu": f"{cpu_name()}  ({cores} {tr('cores')} / {threads} {tr('threads')})",
            "gpu": gpu_name(), "ram": f"{ram:.1f} GB", "disks": ds, "advice": os_advice(ram, cores, has_ssd)}

def os_advice(ram_gb, cores, has_ssd):
    if ram_gb < 4: best = tr("adv_lt4")
    elif ram_gb < 8: best = tr("adv_lt8")
    elif ram_gb < 16: best = tr("adv_lt16")
    else: best = tr("adv_ge16")
    lines = [tr("adv_os") % best]
    if cores <= 2: lines.append(tr("adv_cores"))
    if has_ssd is False: lines.append(tr("adv_hdd"))
    elif has_ssd is True: lines.append(tr("adv_ssd"))
    lines.append(tr("adv_w11"))
    return "\n".join(lines)

# ----------------------------------------------------------------- power plan / media keys
def get_active_scheme():
    try:
        m = re.search(r"([0-9a-fA-F]{8}-(?:[0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12})", run_hidden(["powercfg", "/getactivescheme"]).stdout)
        return m.group(1).lower() if m else None
    except Exception:
        return None

def set_scheme(guid):
    try:
        return run_hidden(["powercfg", "/setactive", guid]).returncode == 0
    except Exception:
        return False

def media_key(vk):
    try:
        u = ctypes.windll.user32
        u.keybd_event(vk, 0, 0, 0)
        u.keybd_event(vk, 0, 2, 0)
    except Exception:
        pass

VK_PREV, VK_NEXT, VK_PLAY = 0xB1, 0xB0, 0xB3

# ----------------------------------------------------------------- cleaner
CLEAN_CATS = [("user_temp", "🗂", True), ("win_temp", "🪟", True), ("prefetch", "⚡", True),
              ("chrome", "🌐", True), ("edge", "🌐", True), ("brave", "🦁", True), ("firefox", "🦊", True),
              ("crash", "💥", True), ("wu", "⬇️", False), ("shader", "🎮", False), ("recycle", "🗑", True)]

def category_paths(key):
    local = os.environ.get("LOCALAPPDATA", "")
    win = os.environ.get("SystemRoot", r"C:\Windows")
    br = lambda root: [rf"{root}\*\Cache\Cache_Data", rf"{root}\*\Code Cache", rf"{root}\*\GPUCache"]
    m = {
        "user_temp": [os.environ.get("TEMP", "")],
        "win_temp": [os.path.join(win, "Temp")],
        "prefetch": [os.path.join(win, "Prefetch")],
        "chrome": br(rf"{local}\Google\Chrome\User Data"),
        "edge": br(rf"{local}\Microsoft\Edge\User Data"),
        "brave": br(rf"{local}\BraveSoftware\Brave-Browser\User Data"),
        "firefox": [rf"{local}\Mozilla\Firefox\Profiles\*\cache2"],
        "crash": [rf"{local}\CrashDumps", os.path.join(win, "Minidump")],
        "wu": [os.path.join(win, "SoftwareDistribution", "Download")],
        "shader": [rf"{local}\D3DSCache", rf"{local}\NVIDIA\DXCache", rf"{local}\NVIDIA\GLCache", rf"{local}\AMD\DxCache"],
    }
    out = []
    for pat in m.get(key, []):
        if pat:
            out += glob.glob(pat)
    return [x for x in out if os.path.isdir(x)]

class _RBInfo(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.c_ulong), ("i64Size", ctypes.c_longlong), ("i64NumItems", ctypes.c_longlong)]

def recycle_bin_size():
    try:
        info = _RBInfo()
        info.cbSize = ctypes.sizeof(info)
        ctypes.windll.shell32.SHQueryRecycleBinW(None, ctypes.byref(info))
        return max(0, info.i64Size)
    except Exception:
        return 0

def empty_recycle_bin():
    try:
        ctypes.windll.shell32.SHEmptyRecycleBinW(None, None, 0x1 | 0x2 | 0x4)
    except Exception:
        pass

def category_size(key):
    if key == "recycle":
        return recycle_bin_size()
    return sum(dir_size(p) for p in category_paths(key))

def wipe_folder(root):
    """Deletes the contents of root (not root itself). Never follows junctions/symlinks."""
    freed, dirs_to_rm = 0, []
    for dp, dirs, files in os.walk(root):
        for d in list(dirs):
            full = os.path.join(dp, d)
            if is_reparse(full):
                dirs.remove(d)
                try: os.rmdir(full)
                except Exception: pass
            else:
                dirs_to_rm.append(full)
        for f in files:
            fp = os.path.join(dp, f)
            try:
                sz = os.lstat(fp).st_size
                os.remove(fp)
                freed += sz
            except Exception:
                pass
    for d in reversed(dirs_to_rm):
        try: os.rmdir(d)
        except Exception: pass
    return freed

def clean_category(key):
    if key == "recycle":
        before = recycle_bin_size()
        empty_recycle_bin()
        return before
    return sum(wipe_folder(p) for p in category_paths(key))

# ----------------------------------------------------------------- RAM
def boost_ram():
    try:
        from ctypes import wintypes
        k32, psapi = ctypes.windll.kernel32, ctypes.windll.psapi
        k32.OpenProcess.restype = wintypes.HANDLE
        k32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        k32.CloseHandle.argtypes = [wintypes.HANDLE]
        psapi.EmptyWorkingSet.argtypes = [wintypes.HANDLE]
    except Exception:
        return 0
    before = psutil.virtual_memory().available
    me = os.getpid()
    for p in psutil.process_iter(["pid"]):
        pid = p.info["pid"]
        if pid in (0, 4, me):
            continue
        h = k32.OpenProcess(0x0100 | 0x0400, False, pid)
        if h:
            try: psapi.EmptyWorkingSet(h)
            except Exception: pass
            k32.CloseHandle(h)
    time.sleep(0.8)
    return max(0, psutil.virtual_memory().available - before)

# ----------------------------------------------------------------- processes
PROTECTED = {"system", "system idle process", "registry", "smss.exe", "csrss.exe", "wininit.exe", "services.exe",
             "lsass.exe", "winlogon.exe", "dwm.exe", "explorer.exe", "svchost.exe", "fontdrvhost.exe",
             "memory compression", "searchhost.exe", "sihost.exe", "ctfmon.exe"}

def list_procs(limit=30):
    agg = {}
    for p in psutil.process_iter(["pid", "name", "memory_info"]):
        mi = p.info.get("memory_info")
        if not mi:
            continue
        a = agg.setdefault(p.info.get("name") or "?", {"mem": 0, "pids": []})
        a["mem"] += mi.rss
        a["pids"].append(p.info["pid"])
    return sorted(agg.items(), key=lambda kv: kv[1]["mem"], reverse=True)[:limit]

def kill_pids(pids):
    procs = []
    for pid in pids:
        if pid == os.getpid():
            continue
        try:
            p = psutil.Process(pid)
            p.terminate()
            procs.append(p)
        except Exception:
            pass
    _, alive = psutil.wait_procs(procs, timeout=3)
    for p in alive:
        try: p.kill()
        except Exception: pass

# ----------------------------------------------------------------- startup apps
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
BAK_KEY = r"Software\SwiftHUD\DisabledStartup"

def startup_items():
    items = []
    if not winreg:
        return items
    for hive, hname in ((winreg.HKEY_CURRENT_USER, "HKCU"), (winreg.HKEY_LOCAL_MACHINE, "HKLM")):
        for path, enabled in ((RUN_KEY, True), (BAK_KEY, False)):
            try:
                with winreg.OpenKey(hive, path) as k:
                    i = 0
                    while True:
                        try:
                            n, v, t = winreg.EnumValue(k, i)
                        except OSError:
                            break
                        items.append({"hive": hive, "hname": hname, "name": n, "value": v, "type": t, "enabled": enabled})
                        i += 1
            except OSError:
                pass
    return items

def set_startup_enabled(item, enable):
    src, dst = (BAK_KEY, RUN_KEY) if enable else (RUN_KEY, BAK_KEY)
    try:
        with winreg.CreateKeyEx(item["hive"], dst, 0, winreg.KEY_SET_VALUE) as k:
            winreg.SetValueEx(k, item["name"], 0, item["type"], item["value"])
        with winreg.OpenKey(item["hive"], src, 0, winreg.KEY_SET_VALUE) as k:
            winreg.DeleteValue(k, item["name"])
        return True
    except OSError:
        return False

# ----------------------------------------------------------------- junction mover
def candidate_folders():
    home = Path.home()
    pf = [os.environ.get("ProgramFiles", r"C:\Program Files"), os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")]
    roots = []
    for p in pf:
        roots += [os.path.join(p, r"Steam\steamapps\common"), os.path.join(p, "Epic Games"), os.path.join(p, "EA Games"),
                  os.path.join(p, r"Ubisoft\Ubisoft Game Launcher\games"), os.path.join(p, r"GOG Galaxy\Games"),
                  os.path.join(p, "Riot Games")]
    roots.append(os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs"))
    singles = [home / n for n in ("Downloads", "Videos", "Pictures", "Music")]
    running = set()
    for p in psutil.process_iter(["exe"]):
        try:
            if p.info["exe"]:
                running.add(p.info["exe"].lower())
        except Exception:
            pass
    paths = [str(s) for s in singles]
    for r in roots:
        if os.path.isdir(r):
            for e in os.scandir(r):
                if e.is_dir():
                    paths.append(e.path)
    items = []
    for p in paths:
        if not os.path.isdir(p) or is_reparse(p):
            continue
        busy = any(x.startswith(p.lower() + os.sep) for x in running)
        items.append((p, busy))
    return items

def move_with_junction(src, dst_root):
    name = os.path.basename(src.rstrip("\\/"))
    dst = os.path.join(dst_root, name)
    if os.path.exists(dst):
        return False, tr("mv_exists") % dst
    try:
        if shutil.disk_usage(dst_root).free < dir_size(src) * 1.05 + 100 * 1024 ** 2:
            return False, tr("mv_space")
    except Exception:
        pass
    bak = src + ".swifthud_bak"
    try:
        shutil.copytree(src, dst, symlinks=True)
    except Exception as e:
        shutil.rmtree(dst, ignore_errors=True)
        return False, tr("mv_copyfail") % e
    try:
        os.rename(src, bak)
    except Exception as e:
        shutil.rmtree(dst, ignore_errors=True)
        return False, tr("mv_inuse") % e
    r = run_hidden(["cmd", "/c", "mklink", "/J", src, dst])
    if r.returncode != 0:
        os.rename(bak, src)
        shutil.rmtree(dst, ignore_errors=True)
        return False, tr("mv_junction") % (r.stderr or r.stdout)
    shutil.rmtree(bak, ignore_errors=True)
    return True, dst

# ----------------------------------------------------------------- live monitor (background sampler)
class Monitor:
    HIST = 60

    def __init__(self, cfg):
        self.cfg = cfg
        vm = psutil.virtual_memory()
        self.d = dict(cpu=0.0, ram=vm.percent, ram_used=vm.used, ram_total=vm.total, gpu=None, gpu_temp=None, temp=None,
                      disk=0.0, disk_free=0, down=0.0, up=0.0, weather=None, battery=None)
        self.hist = {k: collections.deque([0.0] * self.HIST, maxlen=self.HIST) for k in ("cpu", "gpu", "ram")}
        self.boot = psutil.boot_time()
        self.nvidia = None          # None = unknown, True/False after the first probe
        self.weather_at = 0.0
        self.weather_loc = None
        threading.Thread(target=self._fast, daemon=True).start()
        threading.Thread(target=self._slow, daemon=True).start()

    def _fast(self):
        psutil.cpu_percent(None)
        n0, t0 = psutil.net_io_counters(), time.time()
        drive = os.environ.get("SystemDrive", "C:") + "\\"
        while True:
            time.sleep(1)
            try:
                n1, t1 = psutil.net_io_counters(), time.time()
                dt = max(t1 - t0, 0.001)
                down, up = (n1.bytes_recv - n0.bytes_recv) / dt, (n1.bytes_sent - n0.bytes_sent) / dt
                n0, t0 = n1, t1
                vm, cpu = psutil.virtual_memory(), psutil.cpu_percent(None)
                try:
                    du = psutil.disk_usage(drive)
                    disk, free = du.percent, du.free
                except Exception:
                    disk, free = 0.0, 0
                bat = psutil.sensors_battery() if hasattr(psutil, "sensors_battery") else None
                if self.nvidia is not False:
                    r = nvidia_smi()
                    if r:
                        self.nvidia = True
                        self.d["gpu"], self.d["gpu_temp"] = r
                    elif self.nvidia is None:
                        self.nvidia = False
                self.d.update(cpu=cpu, ram=vm.percent, ram_used=vm.used, ram_total=vm.total, disk=disk, disk_free=free,
                              down=down, up=up, battery=(bat.percent, bat.power_plugged) if bat else None)
                self.hist["cpu"].append(cpu)
                self.hist["ram"].append(vm.percent)
                self.hist["gpu"].append(self.d["gpu"] or 0)
            except Exception:
                pass

    def _slow(self):
        while True:
            try:
                self.d["temp"] = get_temperature()
                if self.nvidia is False:
                    self.d["gpu"] = gpu_load_counter()
                loc = (self.cfg["lat"], self.cfg["lon"])
                if loc != self.weather_loc or time.time() - self.weather_at > 600:
                    w = get_weather(*loc)
                    if w:
                        self.d["weather"] = w
                        self.weather_loc, self.weather_at = loc, time.time()
            except Exception:
                pass
            time.sleep(5)

    def refresh_weather(self):
        self.weather_loc = None

# ----------------------------------------------------------------- widgets
class MetricCard(ctk.CTkFrame):
    def __init__(self, master, title, accent):
        super().__init__(master, fg_color=C["card"], corner_radius=14, border_width=1, border_color=C["border"])
        self.accent = accent
        ctk.CTkLabel(self, text=title, text_color=C["muted"], font=F(12)).pack(anchor="w", padx=14, pady=(10, 0))
        self.v = ctk.CTkLabel(self, text="--", font=F(28, True))
        self.v.pack(anchor="w", padx=14)
        self.bar = ctk.CTkProgressBar(self, height=8, progress_color=accent)
        self.bar.set(0)
        self.bar.pack(fill="x", padx=14, pady=(2, 4))
        self.s = ctk.CTkLabel(self, text="", text_color=C["muted"], font=F(11))
        self.s.pack(anchor="w", padx=14, pady=(0, 10))

    def set(self, pct, sub=""):
        if pct is None:
            self.v.configure(text=tr("na"), font=F(18, True))
            self.bar.set(0)
        else:
            self.v.configure(text=f"{pct:.0f}%", font=F(28, True))
            self.bar.set(max(0, min(1, pct / 100)))
            self.bar.configure(progress_color=load_color(pct, self.accent))
        self.s.configure(text=sub)

class InfoCard(ctk.CTkFrame):
    def __init__(self, master, title):
        super().__init__(master, fg_color=C["card"], corner_radius=14, border_width=1, border_color=C["border"])
        ctk.CTkLabel(self, text=title, text_color=C["muted"], font=F(12)).pack(anchor="w", padx=14, pady=(10, 0))
        self.v = ctk.CTkLabel(self, text="--", font=F(17, True))
        self.v.pack(anchor="w", padx=14)
        self.s = ctk.CTkLabel(self, text="", text_color=C["muted"], font=F(11))
        self.s.pack(anchor="w", padx=14, pady=(0, 10))

    def set(self, value, sub=""):
        self.v.configure(text=value)
        self.s.configure(text=sub)

class Graph(tk.Canvas):
    def __init__(self, master, height=130):
        super().__init__(master, height=height, highlightthickness=0, bd=0)

    def draw(self, series):
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        if w < 30:
            return
        dark = is_dark()
        self.configure(bg="#161b22" if dark else "#ffffff")
        grid = "#262c36" if dark else "#e4e8ec"
        for frac in (.25, .5, .75):
            y = h - 3 - frac * (h - 6)
            self.create_line(0, y, w, y, fill=grid, dash=(2, 4))
        for vals, color in series:
            vals = list(vals)
            step = w / max(1, len(vals) - 1)
            pts = []
            for i, v in enumerate(vals):
                pts += [i * step, h - 3 - max(0, min(100, v)) / 100 * (h - 6)]
            self.create_line(*pts, fill=color, width=2)

# ----------------------------------------------------------------- Mini HUD
class MiniHUD(ctk.CTkToplevel):
    W, H = 252, 196
    TRANS = "#010203"

    def __init__(self, app):
        super().__init__(app)
        self.app, self.mon, self.cfg = app, app.mon, app.cfg
        self.mode, self._job = 0, None
        self.overrideredirect(True)
        self.attributes("-topmost", True)
        self.attributes("-alpha", float(self.cfg["hud_alpha"]))
        try:
            self.attributes("-transparentcolor", self.TRANS)
        except tk.TclError:
            pass
        self.configure(fg_color=self.TRANS)
        self.geometry(f"{self.W}x{self.H}+{self.cfg['hud_x']}+{self.cfg['hud_y']}")
        self.card = ctk.CTkFrame(self, corner_radius=16, fg_color="#0d1117", border_width=1, border_color="#30363d")
        self.card.pack(fill="both", expand=True)

        head = ctk.CTkFrame(self.card, fg_color="transparent")
        head.pack(fill="x", padx=10, pady=(8, 0))
        self.title = ctk.CTkLabel(head, text="", font=F(12, True), text_color=BLUE)
        self.title.pack(side="left")
        ctk.CTkButton(head, text="✕", width=24, height=20, fg_color="transparent", hover_color=RED,
                      command=self.close, font=F(11)).pack(side="right")
        ctk.CTkButton(head, text="⇄", width=24, height=20, fg_color="transparent", hover_color="#30363d",
                      command=self.next_mode, font=F(12)).pack(side="right", padx=2)
        self.body = ctk.CTkFrame(self.card, fg_color="transparent")
        self.body.pack(fill="both", expand=True, padx=10, pady=(4, 2))
        self.status = ctk.CTkLabel(self.card, text=tr("hud_hint"), font=F(10), text_color="#8b949e")
        self.status.pack(pady=(0, 7))

        # --- stats
        self.f_stats = ctk.CTkFrame(self.body, fg_color="transparent")
        self.rows = {}
        for key, name, color in (("cpu", "CPU", BLUE), ("gpu", "GPU", PURPLE), ("ram", "RAM", GREEN)):
            r = ctk.CTkFrame(self.f_stats, fg_color="transparent")
            r.pack(fill="x", pady=2)
            ctk.CTkLabel(r, text=name, width=36, anchor="w", font=F(12, True, True), text_color="#c9d1d9").pack(side="left")
            val = ctk.CTkLabel(r, text="--", width=42, anchor="e", font=F(12, mono=True), text_color="#c9d1d9")
            val.pack(side="right")
            bar = ctk.CTkProgressBar(r, height=8, progress_color=color, fg_color="#30363d")
            bar.set(0)
            bar.pack(side="left", fill="x", expand=True, padx=6)
            self.rows[key] = (bar, val, color)
        self.info = ctk.CTkLabel(self.f_stats, text="", font=F(11, mono=True), text_color="#8b949e")
        self.info.pack(pady=(5, 0))
        # --- clock / weather
        self.f_clock = ctk.CTkFrame(self.body, fg_color="transparent")
        self.clock = ctk.CTkLabel(self.f_clock, text="", font=F(30, True), text_color="#e6edf3")
        self.clock.pack(pady=(2, 0))
        self.date = ctk.CTkLabel(self.f_clock, text="", font=F(12), text_color="#8b949e")
        self.date.pack()
        self.wx = ctk.CTkLabel(self.f_clock, text="", font=F(14, True), text_color="#c9d1d9")
        self.wx.pack(pady=(4, 0))
        # --- media
        self.f_media = ctk.CTkFrame(self.body, fg_color="transparent")
        ctk.CTkLabel(self.f_media, text="🎵", font=F(30), text_color="#1DB954").pack(pady=(4, 2))
        bf = ctk.CTkFrame(self.f_media, fg_color="transparent")
        bf.pack()
        for txt, vk in (("⏮", VK_PREV), ("⏯", VK_PLAY), ("⏭", VK_NEXT)):
            ctk.CTkButton(bf, text=txt, width=48, height=34, font=F(16), fg_color="#21262d", hover_color="#30363d",
                          command=lambda vk=vk: media_key(vk)).pack(side="left", padx=3)

        self._bind_all(self)
        self.show_mode()
        self._tick()

    # ---- interaction
    def _bind_all(self, w):
        if not isinstance(w, ctk.CTkButton):
            w.bind("<ButtonPress-1>", self._start, add=True)
            w.bind("<B1-Motion>", self._drag, add=True)
            w.bind("<ButtonRelease-1>", self._release, add=True)
            w.bind("<Double-Button-1>", self._dbl, add=True)
            w.bind("<Button-3>", lambda e: self.close(), add=True)
            w.bind("<MouseWheel>", lambda e: self.next_mode(), add=True)
        for c in w.winfo_children():
            self._bind_all(c)

    def _start(self, e):
        self._ox, self._oy = e.x_root - self.winfo_x(), e.y_root - self.winfo_y()

    def _drag(self, e):
        self.geometry(f"+{e.x_root - self._ox}+{e.y_root - self._oy}")

    def _release(self, e):
        self.cfg["hud_x"], self.cfg["hud_y"] = self.winfo_x(), self.winfo_y()
        save_config(self.cfg)

    def _dbl(self, e):
        self.status.configure(text=tr("working"))
        def work():
            f = sum(clean_category(k) for k, _, d in CLEAN_CATS if d)
            r = boost_ram()
            self.after(0, lambda: self.status.configure(text=tr("hud_done") % (fmt_size(f), fmt_size(r))))
            self.after(4000, lambda: self.winfo_exists() and self.status.configure(text=tr("hud_hint")))
        threading.Thread(target=work, daemon=True).start()

    def next_mode(self):
        self.mode = (self.mode + 1) % 3
        self.show_mode()

    def show_mode(self):
        for f in (self.f_stats, self.f_clock, self.f_media):
            f.pack_forget()
        f, t = ((self.f_stats, "hud_stats"), (self.f_clock, "hud_time"), (self.f_media, "hud_media"))[self.mode]
        self.title.configure(text=tr(t))
        f.pack(fill="both", expand=True)

    def set_alpha(self, a):
        self.attributes("-alpha", float(a))

    # ---- live update
    def _tick(self):
        try:
            if not self.winfo_exists():
                return
            d = self.mon.d
            if self.mode == 0:
                for key in ("cpu", "gpu", "ram"):
                    bar, val, color = self.rows[key]
                    v = d.get(key)
                    if v is None:
                        bar.set(0)
                        val.configure(text="N/A")
                    else:
                        bar.set(v / 100)
                        bar.configure(progress_color=load_color(v, color))
                        val.configure(text=f"{v:.0f}%")
                t = d["temp"] if d["temp"] is not None else d["gpu_temp"]
                ts = f"{t:.0f}°C" if t is not None else "--°C"
                self.info.configure(text=f"🌡{ts}  ↓{fmt_size(d['down']).replace(' ', '')}/s ↑{fmt_size(d['up']).replace(' ', '')}/s")
            elif self.mode == 1:
                now = datetime.datetime.now()
                self.clock.configure(text=now.strftime("%I:%M %p"))
                self.date.configure(text=now.strftime("%a, %d %b %Y"))
                w = d["weather"]
                self.wx.configure(text=f"{weather_icon(w['code'])} {self.cfg['city']}: {w['temp']}°C" if w else "--")
        except tk.TclError:
            return
        self._job = self.after(1000, self._tick)

    def close(self):
        try:
            if self._job:
                self.after_cancel(self._job)
        except Exception:
            pass
        self.app.hud = None
        self.destroy()
        self.app.deiconify()

# ----------------------------------------------------------------- main app
class App(ctk.CTk):
    NAV = [("dashboard", "📊"), ("specs", "🖥"), ("clean", "🧹"), ("procs", "⚙"), ("disk", "💽"),
           ("startup", "🚀"), ("move", "📦"), ("tools", "🧰"), ("settings", "🔧")]

    def __init__(self):
        super().__init__()
        self.cfg = load_config()
        set_lang(self.cfg["lang"])
        set_accent(self.cfg.get("accent", "Blue"))
        ctk.set_appearance_mode(self.cfg["theme"])
        ctk.set_default_color_theme("blue")
        self.title(f"{APP_NAME} v{VERSION}")
        self.geometry("1100x760")
        self.minsize(980, 680)
        self.after(250, self._set_icon)
        self.mon = Monitor(self.cfg)
        self.hud = None
        self.page = "dashboard"
        self.game_prev = None
        self.specs_data = None
        self._hk = None
        self.w = {}
        self.build_ui()
        self.register_hotkey()
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.after(400, self.scan_specs)
        self._tick()

    def _set_icon(self):
        try:
            self.iconbitmap(asset("icon.ico"))
        except Exception:
            pass

    # ---- small helpers
    def ui(self, fn):
        try:
            self.after(0, fn)
        except Exception:
            pass

    def bg(self, fn):
        threading.Thread(target=fn, daemon=True).start()

    def card(self, parent, **kw):
        return ctk.CTkFrame(parent, fg_color=C["card"], corner_radius=14, border_width=1, border_color=C["border"], **kw)

    def btn(self, parent, text, cmd, color=None, w=150):
        return ctk.CTkButton(parent, text=text, command=cmd, width=w, height=38, corner_radius=12, font=F(13, True), fg_color=color or ACCENT)

    def logbox(self, parent, height=120):
        t = ctk.CTkTextbox(parent, height=height, font=F(12, mono=True), fg_color=C["card"], border_width=1, border_color=C["border"])
        return t

    def say(self, box, s):
        def f():
            box.insert("end", s + "\n")
            box.see("end")
        self.ui(f)

    # ---- layout
    def build_ui(self):
        if self.hud:
            self.hud.close()
        for c in self.winfo_children():
            c.destroy()
        self.w = {}
        self.configure(fg_color=C["bg"])
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        side = ctk.CTkFrame(self, width=214, corner_radius=0, fg_color=C["side"])
        side.grid(row=0, column=0, sticky="nsw")
        side.grid_propagate(False)
        try:
            logo = ctk.CTkImage(Image.open(asset("logo.png")), size=(72, 72))
            ctk.CTkLabel(side, image=logo, text="").pack(pady=(22, 4))
        except Exception:
            pass
        ctk.CTkLabel(side, text="SwiftHUD", font=F(22, True)).pack()
        ctk.CTkLabel(side, text=f"v{VERSION}", font=F(11), text_color=C["muted"]).pack(pady=(0, 14))
        self.nav_btns = {}
        for key, icon in self.NAV:
            b = ctk.CTkButton(side, text=f"  {icon}   {tr('nav_' + key)}", anchor="w", height=38, corner_radius=12,
                              font=F(13, True), fg_color="transparent", text_color=C["text"],
                              hover_color=C["border"], command=lambda k=key: self.show(k))
            b.pack(fill="x", padx=12, pady=1)
            self.nav_btns[key] = b
        ctk.CTkButton(side, text=tr("open_hud"), height=40, corner_radius=10, font=F(13, True), fg_color=PURPLE,
                      hover_color="#7142c9", command=self.toggle_hud).pack(side="bottom", fill="x", padx=12, pady=(6, 16))
        ctk.CTkLabel(side, text=tr("admin_ok") if is_admin() else tr("admin_no"), font=F(11),
                     text_color=GREEN if is_admin() else ORANGE).pack(side="bottom")

        main = ctk.CTkFrame(self, fg_color="transparent")
        main.grid(row=0, column=1, sticky="nsew", padx=22, pady=(18, 14))
        main.grid_columnconfigure(0, weight=1)
        main.grid_rowconfigure(1, weight=1)
        head = ctk.CTkFrame(main, fg_color="transparent")
        head.grid(row=0, column=0, sticky="ew")
        self.h_title = ctk.CTkLabel(head, text="", font=F(24, True), anchor="w")
        self.h_title.pack(anchor="w")
        self.h_sub = ctk.CTkLabel(head, text="", font=F(12), text_color=C["muted"], anchor="w")
        self.h_sub.pack(anchor="w", pady=(0, 10))
        host = ctk.CTkFrame(main, fg_color="transparent")
        host.grid(row=1, column=0, sticky="nsew")
        host.grid_columnconfigure(0, weight=1)
        host.grid_rowconfigure(0, weight=1)
        self.pages = {}
        for key, _ in self.NAV:
            f = ctk.CTkFrame(host, fg_color="transparent")
            f.grid(row=0, column=0, sticky="nsew")
            getattr(self, "build_" + key)(f)
            f.grid_remove()
            self.pages[key] = f
        self.foot = ctk.CTkLabel(main, text="", font=F(11), text_color=C["muted"], anchor="w")
        self.foot.grid(row=2, column=0, sticky="w", pady=(8, 0))
        self.show(self.page)

    def show(self, key):
        self.page = key
        for k, f in self.pages.items():
            f.grid() if k == key else f.grid_remove()
        for k, b in self.nav_btns.items():
            b.configure(fg_color=ACCENT if k == key else "transparent", text_color="#ffffff" if k == key else C["text"],
                        hover_color=ACCENT if k == key else C["border"])
        self.h_title.configure(text=tr("nav_" + key))
        self.h_sub.configure(text=tr("sub_" + key))
        if key == "procs":
            self.refresh_procs()
        elif key == "startup":
            self.refresh_startup()
        elif key == "clean":
            self.scan_cats()

    # ---- live tick
    def _tick(self):
        try:
            self.refresh_live()
        except Exception:
            pass
        self.after(1000, self._tick)

    def refresh_live(self):
        d = self.mon.d
        t = d["temp"] if d["temp"] is not None else d["gpu_temp"]
        txt = f"{tr('temp')}: {t:.0f}°C" if t is not None else f"{tr('temp')}: {tr('na')}"
        warn = ""
        if self.cfg.get("alerts", True):
            if t is not None and t >= 85:
                warn = tr("alert_temp") % t
            elif d["ram"] >= 92:
                warn = tr("alert_ram") % d["ram"]
        self.foot.configure(text=(warn + "   " if warn else "") + txt, text_color=RED if warn else C["muted"])
        if self.page != "dashboard" or "cpu" not in self.w:
            return
        w = self.w
        score, tip = health_score(d)
        col = GREEN if score >= 85 else (ORANGE if score >= 65 else RED)
        w["h_score"].configure(text=str(score), text_color=col)
        w["h_label"].configure(text=tr("h_great") if score >= 85 else tr("h_good") if score >= 65 else tr("h_bad"), text_color=col)
        w["h_tip"].configure(text=tr(tip))
        cores = psutil.cpu_count(logical=False) or 1
        w["cpu"].set(d["cpu"], f"{cores} {tr('cores')} / {psutil.cpu_count(logical=True)} {tr('threads')}")
        w["gpu"].set(d["gpu"], f"{tr('gpu_temp')} {d['gpu_temp']:.0f}°C" if d["gpu_temp"] is not None else "")
        w["ram"].set(d["ram"], f"{d['ram_used'] / 1024 ** 3:.1f} / {d['ram_total'] / 1024 ** 3:.1f} GB")
        w["disk"].set(d["disk"], f"{fmt_size(d['disk_free'])} {tr('free')}")
        w["net"].set(f"↓ {fmt_speed(d['down'])}", f"↑ {fmt_speed(d['up'])}")
        w["temp"].set(f"{d['temp']:.0f}°C" if d["temp"] is not None else tr("na"),
                      f"{tr('gpu_temp')} {d['gpu_temp']:.0f}°C" if d["gpu_temp"] is not None else "")
        wx = d["weather"]
        w["wx"].set(f"{weather_icon(wx['code'])} {wx['temp']}°C" if wx else "--",
                    f"{self.cfg['city']} · {tr('wind')} {wx['wind']} km/h" if wx else self.cfg["city"])
        bat = d["battery"]
        w["up"].set(fmt_uptime(time.time() - self.mon.boot),
                    (f"🔋 {bat[0]:.0f}%" + (f" ({tr('charging')})" if bat[1] else "")) if bat else "")
        w["graph"].draw([(self.mon.hist["ram"], GREEN), (self.mon.hist["gpu"], PURPLE), (self.mon.hist["cpu"], BLUE)])

    # ---- dashboard
    def build_dashboard(self, p):
        for i in range(4):
            p.grid_columnconfigure(i, weight=1, uniform="c")
        # health banner
        hb = self.card(p)
        hb.grid(row=0, column=0, columnspan=4, sticky="ew", padx=5, pady=5)
        self.w["h_score"] = ctk.CTkLabel(hb, text="--", font=F(40, True), width=96)
        self.w["h_score"].pack(side="left", padx=(16, 6), pady=8)
        mid = ctk.CTkFrame(hb, fg_color="transparent")
        mid.pack(side="left", fill="x", expand=True, pady=8)
        ctk.CTkLabel(mid, text=tr("health"), font=F(12), text_color=C["muted"], anchor="w").pack(anchor="w")
        self.w["h_label"] = ctk.CTkLabel(mid, text="", font=F(16, True), anchor="w")
        self.w["h_label"].pack(anchor="w")
        self.w["h_tip"] = ctk.CTkLabel(mid, text="", font=F(12), text_color=C["muted"], anchor="w", justify="left", wraplength=520)
        self.w["h_tip"].pack(anchor="w")
        self.btn(hb, tr("fix_now"), self.quick_clean, GREEN, 140).pack(side="right", padx=16)
        cards = (("cpu", "cpu", BLUE), ("gpu", "gpu", PURPLE), ("ram", "ram", GREEN), ("disk", "disk", ORANGE))
        for i, (k, t, col) in enumerate(cards):
            c = MetricCard(p, tr(t), col)
            c.grid(row=1, column=i, sticky="nsew", padx=5, pady=5)
            self.w[k] = c
        g = self.card(p)
        g.grid(row=2, column=0, columnspan=4, sticky="nsew", padx=5, pady=5)
        hd = ctk.CTkFrame(g, fg_color="transparent")
        hd.pack(fill="x", padx=14, pady=(10, 0))
        ctk.CTkLabel(hd, text=tr("history"), font=F(12), text_color=C["muted"]).pack(side="left")
        for txt, col in (("RAM", GREEN), ("GPU", PURPLE), ("CPU", BLUE)):
            ctk.CTkLabel(hd, text=f"● {txt}", font=F(11, True), text_color=col).pack(side="right", padx=6)
        self.w["graph"] = Graph(g)
        self.w["graph"].pack(fill="both", expand=True, padx=12, pady=(4, 12))
        p.grid_rowconfigure(2, weight=1)
        for i, (k, t) in enumerate((("net", "network"), ("temp", "temp"), ("wx", "weather"), ("up", "uptime"))):
            c = InfoCard(p, tr(t))
            c.grid(row=3, column=i, sticky="nsew", padx=5, pady=5)
            self.w[k] = c
        bar = ctk.CTkFrame(p, fg_color="transparent")
        bar.grid(row=4, column=0, columnspan=4, sticky="ew", padx=5, pady=(8, 0))
        self.btn(bar, tr("clean_boost"), self.quick_clean, "#238636", 170).pack(side="left")
        self.game_var = tk.BooleanVar(value=self.game_prev is not None)
        ctk.CTkSwitch(bar, text=tr("game_mode"), variable=self.game_var, command=self.toggle_game_mode,
                      font=F(13, True), progress_color=ACCENT).pack(side="left", padx=18)
        self.dash_status = ctk.CTkLabel(bar, text="", font=F(12), text_color=C["muted"], anchor="w", justify="left")
        self.dash_status.pack(side="left", padx=6)

    def quick_clean(self):
        self.dash_status.configure(text=tr("working"))
        def work():
            f = sum(clean_category(k) for k, _, d in CLEAN_CATS if d)
            r = boost_ram()
            self.ui(lambda: self.dash_status.configure(text=tr("done_cb") % (fmt_size(f), fmt_size(r))))
        self.bg(work)

    def toggle_game_mode(self):
        on = self.game_var.get()
        self.dash_status.configure(text=tr("working"))
        def work():
            if on:
                prev = get_active_scheme()
                ok = set_scheme(HIGH_PERF)
                if ok and prev and prev != HIGH_PERF:
                    self.game_prev = prev
                elif ok:
                    self.game_prev = HIGH_PERF
                else:
                    self.game_prev = self.game_prev or "none"
                r = fmt_size(boost_ram())
                msg = (tr("game_on") if ok else tr("game_on_noplan")) % r
            else:
                if self.game_prev and self.game_prev not in ("none", HIGH_PERF):
                    set_scheme(self.game_prev)
                self.game_prev = None
                msg = tr("game_off")
            self.ui(lambda: self.dash_status.configure(text=msg))
        self.bg(work)

    # ---- specs
    def build_specs(self, p):
        top = ctk.CTkFrame(p, fg_color="transparent")
        top.pack(fill="x", pady=(0, 8))
        self.btn(top, tr("rescan"), self.scan_specs, w=140).pack(side="left")
        self.btn(top, tr("export"), self.export_report, "#8957e5", 160).pack(side="left", padx=8)
        self.specs_box = ctk.CTkScrollableFrame(p, fg_color="transparent")
        self.specs_box.pack(fill="both", expand=True)

    def scan_specs(self):
        for c in self.specs_box.winfo_children():
            c.destroy()
        ctk.CTkLabel(self.specs_box, text=tr("scanning"), text_color=C["muted"]).pack(pady=20)
        def work():
            data = get_specs()
            self.specs_data = data
            self.ui(lambda: self.fill_specs(data))
        self.bg(work)

    def fill_specs(self, d):
        for c in self.specs_box.winfo_children():
            c.destroy()
        def row(icon, label, value):
            c = self.card(self.specs_box)
            c.pack(fill="x", pady=4)
            ctk.CTkLabel(c, text=icon, font=F(24), width=48).pack(side="left", padx=(10, 4), pady=10)
            col = ctk.CTkFrame(c, fg_color="transparent")
            col.pack(side="left", fill="x", expand=True)
            ctk.CTkLabel(col, text=label, font=F(11), text_color=C["muted"], anchor="w").pack(anchor="w")
            ctk.CTkLabel(col, text=value, font=F(14, True), anchor="w", justify="left", wraplength=620).pack(anchor="w")
        row("🪟", tr("s_os"), d["os"])
        row("🧠", tr("s_cpu"), d["cpu"])
        row("🎮", tr("s_gpu"), d["gpu"])
        row("💾", tr("s_ram"), d["ram"])
        c = self.card(self.specs_box)
        c.pack(fill="x", pady=4)
        ctk.CTkLabel(c, text="🗄  " + tr("s_disks"), font=F(13, True)).pack(anchor="w", padx=14, pady=(10, 2))
        for n, m, s in d["disks"]:
            ctk.CTkLabel(c, text=f"{n}  ·  {m}  ·  {fmt_size(s)}", font=F(12, mono=True), text_color=C["muted"]).pack(anchor="w", padx=14)
        for part in psutil.disk_partitions():
            try:
                u = psutil.disk_usage(part.mountpoint)
            except Exception:
                continue
            r = ctk.CTkFrame(c, fg_color="transparent")
            r.pack(fill="x", padx=14, pady=3)
            ctk.CTkLabel(r, text=part.device, width=50, anchor="w", font=F(12, True, True)).pack(side="left")
            b = ctk.CTkProgressBar(r, height=8, progress_color=load_color(u.percent, BLUE))
            b.set(u.percent / 100)
            b.pack(side="left", fill="x", expand=True, padx=8)
            ctk.CTkLabel(r, text=f"{fmt_size(u.used)} / {fmt_size(u.total)}", font=F(11, mono=True), text_color=C["muted"]).pack(side="right")
        ctk.CTkLabel(c, text="").pack(pady=2)
        c = self.card(self.specs_box)
        c.pack(fill="x", pady=4)
        ctk.CTkLabel(c, text="💡  " + tr("s_advice"), font=F(13, True)).pack(anchor="w", padx=14, pady=(10, 2))
        ctk.CTkLabel(c, text=d["advice"], justify="left", anchor="w", wraplength=700, font=F(12)).pack(anchor="w", padx=14, pady=(0, 12))

    def export_report(self):
        d = self.specs_data or get_specs()
        m = self.mon.d
        lines = [f"{APP_NAME} v{VERSION} - {datetime.datetime.now():%Y-%m-%d %H:%M}", "=" * 50,
                 f"OS   : {d['os']}", f"CPU  : {d['cpu']}", f"GPU  : {d['gpu']}", f"RAM  : {d['ram']}"]
        lines += [f"Disk : {n} - {mt} - {fmt_size(s)}" for n, mt, s in d["disks"]]
        lines += ["", f"Live: CPU {m['cpu']:.0f}% | RAM {m['ram']:.0f}% | GPU {m['gpu'] if m['gpu'] is not None else 'N/A'}",
                  f"Uptime: {fmt_uptime(time.time() - self.mon.boot)}", "", "-" * 50, d["advice"]]
        folder = Path.home() / "Desktop"
        if not folder.exists():
            folder = Path.home()
        path = folder / f"SwiftHUD_report_{datetime.datetime.now():%Y%m%d_%H%M%S}.txt"
        try:
            path.write_text("\n".join(lines), encoding="utf-8")
            messagebox.showinfo(APP_NAME, tr("report_saved") % path)
        except Exception as e:
            messagebox.showerror(APP_NAME, str(e))

    # ---- cleaner
    def build_clean(self, p):
        box = ctk.CTkScrollableFrame(p, fg_color=C["card"], corner_radius=14, border_width=1, border_color=C["border"], height=270)
        box.pack(fill="x")
        self.cat_vars, self.cat_lbl = {}, {}
        for key, icon, default in CLEAN_CATS:
            r = ctk.CTkFrame(box, fg_color="transparent")
            r.pack(fill="x", pady=2)
            v = tk.BooleanVar(value=default)
            ctk.CTkCheckBox(r, text=f"{icon}  {tr('cat_' + key)}", variable=v, font=F(13)).pack(side="left", padx=6)
            l = ctk.CTkLabel(r, text="—", font=F(12, mono=True), text_color=C["muted"])
            l.pack(side="right", padx=10)
            self.cat_vars[key], self.cat_lbl[key] = v, l
        self.total_lbl = ctk.CTkLabel(p, text="", font=F(12, True), text_color=C["muted"], anchor="w")
        self.total_lbl.pack(fill="x", pady=(6, 0))
        row = ctk.CTkFrame(p, fg_color="transparent")
        row.pack(fill="x", pady=8)
        self.btn(row, tr("scan"), self.scan_cats, w=120).pack(side="left")
        self.btn(row, tr("clean_sel"), lambda: self.do_clean(False), "#238636", 170).pack(side="left", padx=8)
        self.btn(row, tr("boost"), self.do_boost, "#8957e5", 140).pack(side="left")
        self.btn(row, tr("clean_boost"), lambda: self.do_clean(True), "#d29922", 170).pack(side="left", padx=8)
        self.prog = ctk.CTkProgressBar(p, mode="indeterminate", height=6)
        self.prog.pack(fill="x", pady=(0, 8))
        self.prog.set(0)
        self.log = self.logbox(p, 110)
        self.log.pack(fill="both", expand=True)

    def scan_cats(self):
        def work():
            total = 0
            for key, _, _ in CLEAN_CATS:
                sz = category_size(key)
                total += sz
                self.ui(lambda k=key, s=sz: self.cat_lbl[k].configure(text=fmt_size(s)))
            self.ui(lambda: self.total_lbl.configure(text=tr("total_found") % fmt_size(total)))
        self.bg(work)

    def _busy(self, on):
        if on:
            self.prog.start()
        else:
            self.prog.stop()
            self.prog.set(0)

    def do_clean(self, boost):
        keys = [k for k, v in self.cat_vars.items() if v.get()]
        if not keys:
            return messagebox.showinfo(APP_NAME, tr("nothing_sel"))
        self._busy(True)
        def work():
            total = 0
            for k in keys:
                f = clean_category(k)
                total += f
                self.say(self.log, tr("freed_cat") % (tr("cat_" + k), fmt_size(f)))
            if boost:
                r = boost_ram()
                self.say(self.log, tr("ram_trim") % fmt_size(r))
            self.say(self.log, "✔ " + fmt_size(total))
            self.ui(lambda: self._busy(False))
            self.scan_cats()
        self.bg(work)

    def do_boost(self):
        self._busy(True)
        def work():
            self.say(self.log, tr("ram_trim") % fmt_size(boost_ram()))
            self.ui(lambda: self._busy(False))
        self.bg(work)

    # ---- processes
    def build_procs(self, p):
        top = ctk.CTkFrame(p, fg_color="transparent")
        top.pack(fill="x", pady=(0, 8))
        self.btn(top, tr("refresh"), self.refresh_procs, w=130).pack(side="left")
        self.btn(top, tr("boost"), self.do_boost_procs, "#8957e5", 140).pack(side="left", padx=8)
        self.proc_list = ctk.CTkScrollableFrame(p, fg_color=C["card"], corner_radius=14, border_width=1, border_color=C["border"])
        self.proc_list.pack(fill="both", expand=True)

    def do_boost_procs(self):
        self.bg(lambda: (boost_ram(), self.ui(self.refresh_procs)))

    def refresh_procs(self):
        def work():
            rows = list_procs()
            self.ui(lambda: self.fill_procs(rows))
        self.bg(work)

    def fill_procs(self, rows):
        for c in self.proc_list.winfo_children():
            c.destroy()
        top = max([r[1]["mem"] for r in rows] + [1])
        for name, a in rows:
            r = ctk.CTkFrame(self.proc_list, fg_color="transparent")
            r.pack(fill="x", pady=2)
            cnt = f" ×{len(a['pids'])}" if len(a["pids"]) > 1 else ""
            ctk.CTkLabel(r, text=name + cnt, width=230, anchor="w", font=F(12, True)).pack(side="left", padx=6)
            b = ctk.CTkProgressBar(r, height=8, progress_color=BLUE)
            b.set(a["mem"] / top)
            b.pack(side="left", fill="x", expand=True, padx=8)
            ctk.CTkLabel(r, text=fmt_size(a["mem"]), width=84, anchor="e", font=F(12, mono=True)).pack(side="left")
            ctk.CTkButton(r, text=tr("proc_end"), width=64, height=26, fg_color="#da3633", hover_color="#b62324",
                          command=lambda n=name, a=a: self.end_proc(n, a["pids"])).pack(side="left", padx=6)

    def end_proc(self, name, pids):
        if name.lower() in PROTECTED:
            return messagebox.showwarning(APP_NAME, tr("proc_protected"))
        if not messagebox.askyesno(APP_NAME, tr("proc_confirm") % (name, len(pids))):
            return
        def work():
            kill_pids(pids)
            self.ui(self.refresh_procs)
        self.bg(work)

    # ---- disk analyzer
    def build_disk(self, p):
        top = ctk.CTkFrame(p, fg_color="transparent")
        top.pack(fill="x", pady=(0, 6))
        self.dk_entry = ctk.CTkEntry(top, width=380, height=36)
        self.dk_entry.insert(0, os.environ.get("SystemDrive", "C:") + "\\")
        self.dk_entry.pack(side="left")
        self.btn(top, tr("dk_browse"), self.dk_browse, "#30363d", 110).pack(side="left", padx=8)
        self.btn(top, tr("dk_scan"), self.dk_scan, w=120).pack(side="left")
        self.dk_status = ctk.CTkLabel(p, text=tr("dk_hint"), font=F(12), text_color=C["muted"], anchor="w")
        self.dk_status.pack(fill="x", pady=(0, 6))
        self.dk_list = ctk.CTkScrollableFrame(p, fg_color=C["card"], corner_radius=14, border_width=1, border_color=C["border"])
        self.dk_list.pack(fill="both", expand=True)

    def dk_browse(self):
        d = filedialog.askdirectory()
        if d:
            self.dk_entry.delete(0, "end")
            self.dk_entry.insert(0, os.path.normpath(d))
            self.dk_scan()

    def dk_scan(self):
        root = self.dk_entry.get().strip()
        if not os.path.isdir(root):
            return
        self.dk_status.configure(text=tr("dk_scanning") % root)
        def work():
            rows, files = [], 0
            try:
                with os.scandir(root) as it:
                    for e in it:
                        try:
                            if e.is_symlink() or is_reparse(e.path):
                                continue
                            if e.is_dir(follow_symlinks=False):
                                rows.append((e.name, e.path, dir_size(e.path)))
                            else:
                                files += e.stat(follow_symlinks=False).st_size
                        except Exception:
                            pass
            except Exception:
                pass
            if files:
                rows.append((tr("dk_files"), root, files))
            rows.sort(key=lambda r: r[2], reverse=True)
            self.ui(lambda: self.dk_fill(rows[:40]))
        self.bg(work)

    def dk_fill(self, rows):
        for c in self.dk_list.winfo_children():
            c.destroy()
        top = max([r[2] for r in rows] + [1])
        self.dk_status.configure(text=tr("dk_total") % (fmt_size(sum(r[2] for r in rows)), len(rows)))
        for name, path, size in rows:
            r = ctk.CTkFrame(self.dk_list, fg_color="transparent")
            r.pack(fill="x", pady=2)
            ctk.CTkLabel(r, text=name, width=230, anchor="w", font=F(12, True)).pack(side="left", padx=6)
            b = ctk.CTkProgressBar(r, height=8, progress_color=ACCENT)
            b.set(size / top)
            b.pack(side="left", fill="x", expand=True, padx=8)
            ctk.CTkLabel(r, text=fmt_size(size), width=84, anchor="e", font=F(12, mono=True)).pack(side="left")
            ctk.CTkButton(r, text=tr("dk_open"), width=64, height=26, fg_color="#30363d",
                          command=lambda pth=path: os.startfile(pth) if hasattr(os, "startfile") else None).pack(side="left", padx=6)

    # ---- startup apps
    def build_startup(self, p):
        ctk.CTkLabel(p, text=tr("su_hint"), font=F(12), text_color=C["muted"], anchor="w").pack(fill="x", pady=(0, 6))
        self.su_list = ctk.CTkScrollableFrame(p, fg_color=C["card"], corner_radius=14, border_width=1, border_color=C["border"])
        self.su_list.pack(fill="both", expand=True)

    def refresh_startup(self):
        for c in self.su_list.winfo_children():
            c.destroy()
        items = startup_items()
        if not items:
            ctk.CTkLabel(self.su_list, text=tr("su_none"), text_color=C["muted"]).pack(pady=20)
        for it in items:
            r = ctk.CTkFrame(self.su_list, fg_color="transparent")
            r.pack(fill="x", pady=3)
            col = ctk.CTkFrame(r, fg_color="transparent")
            col.pack(side="left", fill="x", expand=True, padx=6)
            ctk.CTkLabel(col, text=f"{it['name']}   [{it['hname']}]", font=F(13, True), anchor="w").pack(anchor="w")
            ctk.CTkLabel(col, text=str(it["value"])[:90], font=F(11, mono=True), text_color=C["muted"], anchor="w").pack(anchor="w")
            v = tk.BooleanVar(value=it["enabled"])
            sw = ctk.CTkSwitch(r, text=tr("su_enabled"), variable=v, width=40, font=F(12))
            sw.configure(command=lambda it=it, v=v: self.toggle_startup(it, v))
            sw.pack(side="right", padx=8)

    def toggle_startup(self, it, v):
        if not set_startup_enabled(it, v.get()):
            v.set(not v.get())
            messagebox.showwarning(APP_NAME, tr("su_failed"))
        else:
            self.refresh_startup()

    # ---- mover
    def build_move(self, p):
        self.mover_vars = []
        top = ctk.CTkFrame(p, fg_color="transparent")
        top.pack(fill="x", pady=(0, 8))
        self.btn(top, tr("mv_scan"), self.scan_movable, w=220).pack(side="left")
        self.btn(top, tr("mv_move"), self.move_selected, "#238636", 170).pack(side="left", padx=8)
        self.mv_status = ctk.CTkLabel(top, text="", text_color=C["muted"])
        self.mv_status.pack(side="left", padx=8)
        self.mv_list = ctk.CTkScrollableFrame(p, fg_color=C["card"], corner_radius=14, border_width=1, border_color=C["border"])
        self.mv_list.pack(fill="both", expand=True)
        ctk.CTkLabel(p, text=tr("mv_note"), text_color=C["muted"], font=F(11), wraplength=700, justify="left").pack(pady=(8, 0), anchor="w")

    def scan_movable(self):
        for w in self.mv_list.winfo_children():
            w.destroy()
        self.mover_vars.clear()
        self.mv_status.configure(text=tr("mv_scanning"))
        def work():
            rows = []
            for p, busy in candidate_folders():
                sz = dir_size(p)
                if sz >= 50 * 1024 ** 2:
                    rows.append((sz, p, busy))
            rows.sort(reverse=True)
            self.ui(lambda: self.fill_movable(rows))
        self.bg(work)

    def fill_movable(self, rows):
        self.mv_status.configure(text=tr("mv_found") % len(rows))
        for sz, p, busy in rows:
            v = tk.BooleanVar()
            label = f"{fmt_size(sz):>10}   {p}" + (f"   {tr('mv_running')}" if busy else "")
            ctk.CTkCheckBox(self.mv_list, text=label, variable=v, font=F(12, mono=True),
                            state="disabled" if busy else "normal").pack(anchor="w", pady=3, padx=6)
            self.mover_vars.append((v, p))

    def move_selected(self):
        sel = [p for v, p in self.mover_vars if v.get()]
        if not sel:
            return messagebox.showinfo(APP_NAME, tr("nothing_sel"))
        dst = filedialog.askdirectory(title=tr("mv_pick"))
        if not dst:
            return
        if os.path.splitdrive(dst)[0].upper() == os.path.splitdrive(sel[0])[0].upper():
            if not messagebox.askyesno(APP_NAME, tr("mv_same")):
                return
        def work():
            for p in sel:
                self.ui(lambda p=p: self.mv_status.configure(text=tr("mv_moving") % os.path.basename(p)))
                ok, msg = move_with_junction(p, dst)
                text = tr("mv_ok") % (p, msg) if ok else tr("mv_fail") % (p, msg)
                self.ui(lambda t=text: messagebox.showinfo(APP_NAME, t))
            self.ui(lambda: (self.mv_status.configure(text=tr("mv_done")), self.scan_movable()))
        self.bg(work)

    # ---- tools
    def build_tools(self, p):
        grid = ctk.CTkFrame(p, fg_color="transparent")
        grid.pack(fill="x")
        for i in range(3):
            grid.grid_columnconfigure(i, weight=1, uniform="t")
        tools = (("t_dns", "t_dns_d", self.tool_dns, "🌐"), ("t_ping", "t_ping_d", self.tool_ping, "📶"), ("t_ip", "t_ip_d", self.tool_ip, "🛰"),
                 ("t_tm", "t_tm_d", lambda: subprocess.Popen(["taskmgr"]), "📈"),
                 ("t_cleanmgr", "t_cleanmgr_d", lambda: subprocess.Popen(["cleanmgr"]), "🧽"),
                 ("t_explorer", "t_explorer_d", self.tool_explorer, "🔁"), ("t_battery", "t_battery_d", self.tool_battery, "🔋"), ("t_report", "t_report_d", self.export_report, "📄"),
                 ("t_shutdown", "t_shutdown_d", self.tool_shutdown, "⏲"))
        for i, (t, dsc, cmd, icon) in enumerate(tools):
            c = self.card(grid)
            c.grid(row=i // 3, column=i % 3, sticky="nsew", padx=5, pady=5)
            ctk.CTkLabel(c, text=f"{icon}  {tr(t)}", font=F(14, True), anchor="w").pack(anchor="w", padx=14, pady=(12, 0))
            ctk.CTkLabel(c, text=tr(dsc), font=F(11), text_color=C["muted"], wraplength=240, justify="left", anchor="w").pack(anchor="w", padx=14, pady=(2, 8))
            self.btn(c, tr("run"), cmd, w=90).pack(anchor="w", padx=14, pady=(0, 12))
        self.tlog = self.logbox(p, 150)
        self.tlog.pack(fill="both", expand=True, pady=(10, 0))

    def tool_ip(self):
        def work():
            try:
                req = urllib.request.Request("https://api.ipify.org", headers={"User-Agent": f"SwiftHUD/{VERSION}"})
                ip = urllib.request.urlopen(req, timeout=6).read().decode().strip()
                self.say(self.tlog, tr("ip_res") % ip)
            except Exception:
                self.say(self.tlog, tr("ping_fail"))
        self.bg(work)

    def tool_battery(self):
        def work():
            out = str(Path.home() / "Desktop" / "SwiftHUD_battery_report.html")
            try:
                run_hidden(["powercfg", "/batteryreport", "/output", out], 30)
                if os.path.exists(out):
                    os.startfile(out)
                    self.say(self.tlog, tr("report_saved") % out)
                else:
                    self.say(self.tlog, tr("bat_none"))
            except Exception:
                self.say(self.tlog, tr("bat_none"))
        self.bg(work)

    def tool_shutdown(self):
        dlg = ctk.CTkInputDialog(text=tr("sd_ask"), title=tr("t_shutdown"))
        v = (dlg.get_input() or "").strip()
        if not v.isdigit():
            return
        m = int(v)
        def work():
            if m == 0:
                run_hidden(["shutdown", "/a"])
                self.say(self.tlog, tr("sd_cancel"))
            else:
                run_hidden(["shutdown", "/s", "/t", str(m * 60)])
                self.say(self.tlog, tr("sd_set") % m)
        self.bg(work)

    def tool_dns(self):
        def work():
            try:
                run_hidden(["ipconfig", "/flushdns"])
                self.say(self.tlog, "✔ " + tr("dns_ok"))
            except Exception as e:
                self.say(self.tlog, str(e))
        self.bg(work)

    def tool_ping(self):
        def work():
            times, lost = [], 0
            for _ in range(5):
                t0 = time.time()
                try:
                    socket.create_connection(("1.1.1.1", 443), timeout=2).close()
                    times.append((time.time() - t0) * 1000)
                except Exception:
                    lost += 1
                time.sleep(0.2)
            if times:
                self.say(self.tlog, tr("ping_res") % (min(times), sum(times) / len(times), max(times), lost))
            else:
                self.say(self.tlog, tr("ping_fail"))
        self.bg(work)

    def tool_explorer(self):
        def work():
            try:
                run_hidden(["taskkill", "/f", "/im", "explorer.exe"])
                subprocess.Popen(["explorer.exe"])
                self.say(self.tlog, "✔ " + tr("explorer_ok"))
            except Exception as e:
                self.say(self.tlog, str(e))
        self.bg(work)

    # ---- settings
    def build_settings(self, p):
        sc = ctk.CTkScrollableFrame(p, fg_color="transparent")
        sc.pack(fill="both", expand=True)

        def section(title):
            c = self.card(sc)
            c.pack(fill="x", pady=5)
            ctk.CTkLabel(c, text=title, font=F(13, True), anchor="w").pack(anchor="w", padx=14, pady=(10, 4))
            return c

        c = section(tr("set_lang"))
        langs = {"العربية": "ar", "English": "en"}
        cur = "العربية" if LANG == "ar" else "English"
        lm = ctk.CTkOptionMenu(c, values=list(langs), command=lambda v: self.change_lang(langs[v]), width=180)
        lm.set(cur)
        lm.pack(anchor="w", padx=14, pady=(0, 12))

        c = section(tr("set_theme"))
        om = ctk.CTkOptionMenu(c, values=["Dark", "Light", "System"], command=self.change_theme, width=180)
        om.set(self.cfg["theme"])
        om.pack(anchor="w", padx=14, pady=(0, 12))

        c = section(tr("set_accent"))
        am = ctk.CTkSegmentedButton(c, values=list(ACCENTS), command=self.change_accent, selected_color=ACCENT)
        am.set(self.cfg.get("accent", "Blue"))
        am.pack(anchor="w", padx=14, pady=(0, 12))

        c = section(tr("set_alerts"))
        self.alerts_var = tk.BooleanVar(value=bool(self.cfg.get("alerts", True)))
        ctk.CTkSwitch(c, text="", variable=self.alerts_var, progress_color=ACCENT, command=self.change_alerts).pack(anchor="w", padx=14, pady=(0, 12))

        c = section(tr("set_autostart"))
        self.auto_var = tk.BooleanVar(value=bool(self.cfg.get("autostart", False)))
        ctk.CTkSwitch(c, text="", variable=self.auto_var, progress_color=ACCENT, command=self.change_autostart).pack(anchor="w", padx=14, pady=(0, 12))

        c = section(tr("set_alpha"))
        sl = ctk.CTkSlider(c, from_=0.4, to=1.0, number_of_steps=12, command=self.change_alpha, width=260)
        sl.set(float(self.cfg["hud_alpha"]))
        sl.pack(anchor="w", padx=14, pady=(0, 12))

        c = section(tr("set_hotkey"))
        r = ctk.CTkFrame(c, fg_color="transparent")
        r.pack(fill="x", padx=14)
        self.hk_entry = ctk.CTkEntry(r, width=180)
        self.hk_entry.insert(0, self.cfg.get("hud_hotkey", ""))
        self.hk_entry.pack(side="left")
        self.btn(r, tr("apply"), self.apply_hotkey, w=90).pack(side="left", padx=8)
        ctk.CTkLabel(c, text=tr("hotkey_note") + ("" if keyboard else "  (keyboard module missing)"), font=F(11),
                     text_color=C["muted"]).pack(anchor="w", padx=14, pady=(2, 12))

        c = section(tr("set_city"))
        r = ctk.CTkFrame(c, fg_color="transparent")
        r.pack(fill="x", padx=14)
        self.city_entry = ctk.CTkEntry(r, width=220)
        self.city_entry.insert(0, self.cfg["city"])
        self.city_entry.pack(side="left")
        self.btn(r, tr("search"), self.search_city, w=90).pack(side="left", padx=8)
        self.city_lbl = ctk.CTkLabel(c, text=tr("city_ok") % self.cfg["city"], font=F(11), text_color=C["muted"])
        self.city_lbl.pack(anchor="w", padx=14, pady=(2, 12))

        c = section(tr("about"))
        ctk.CTkLabel(c, text=f"SwiftHUD v{VERSION}\n" + tr("about_txt") % AUTHOR, justify="left", anchor="w", font=F(12)).pack(anchor="w", padx=14)
        r = ctk.CTkFrame(c, fg_color="transparent")
        r.pack(fill="x", padx=14, pady=12)
        self.btn(r, tr("check_update"), self.check_update, w=170).pack(side="left")
        self.btn(r, tr("github"), lambda: webbrowser.open(f"https://github.com/{REPO}"), "#30363d", 110).pack(side="left", padx=8)
        self.btn(r, tr("youtube"), lambda: webbrowser.open(YOUTUBE), "#da3633", 140).pack(side="left")

    def change_lang(self, lang):
        if lang == self.cfg["lang"]:
            return
        self.cfg["lang"] = lang
        save_config(self.cfg)
        set_lang(lang)
        self.after(50, self.build_ui)
        self.after(300, self.scan_specs)

    def change_accent(self, name):
        self.cfg["accent"] = name
        set_accent(name)
        save_config(self.cfg)
        self.after(50, self.build_ui)

    def change_alerts(self):
        self.cfg["alerts"] = bool(self.alerts_var.get())
        save_config(self.cfg)

    def change_autostart(self):
        on = bool(self.auto_var.get())
        if set_autostart(on):
            self.cfg["autostart"] = on
            save_config(self.cfg)
        else:
            self.auto_var.set(not on)

    def change_theme(self, v):
        self.cfg["theme"] = v
        ctk.set_appearance_mode(v)
        save_config(self.cfg)

    def change_alpha(self, v):
        self.cfg["hud_alpha"] = round(float(v), 2)
        save_config(self.cfg)
        if self.hud:
            self.hud.set_alpha(v)

    def register_hotkey(self):
        if not keyboard:
            return
        try:
            if self._hk:
                keyboard.remove_hotkey(self._hk)
        except Exception:
            pass
        self._hk = None
        hk = (self.cfg.get("hud_hotkey") or "").strip()
        if hk:
            try:
                self._hk = keyboard.add_hotkey(hk, lambda: self.after(0, self.toggle_hud))
            except Exception:
                self._hk = None

    def apply_hotkey(self):
        self.cfg["hud_hotkey"] = self.hk_entry.get().strip()
        save_config(self.cfg)
        self.register_hotkey()

    def search_city(self):
        name = self.city_entry.get().strip()
        def work():
            r = geocode(name) if name else None
            if r:
                self.cfg["city"], self.cfg["lat"], self.cfg["lon"] = r
                save_config(self.cfg)
                self.mon.refresh_weather()
                self.ui(lambda: self.city_lbl.configure(text=tr("city_ok") % r[0]))
            else:
                self.ui(lambda: self.city_lbl.configure(text=tr("city_fail")))
        self.bg(work)

    def check_update(self):
        def work():
            try:
                tag = http_json(f"https://api.github.com/repos/{REPO}/releases/latest")["tag_name"].lstrip("vV")
                newer = tuple(int(x) for x in re.findall(r"\d+", tag)) > tuple(int(x) for x in VERSION.split("."))
                if newer:
                    def ask():
                        if messagebox.askyesno(APP_NAME, tr("up_new") % tag):
                            webbrowser.open(f"https://github.com/{REPO}/releases/latest")
                    self.ui(ask)
                else:
                    self.ui(lambda: messagebox.showinfo(APP_NAME, tr("up_latest") % VERSION))
            except Exception:
                self.ui(lambda: messagebox.showwarning(APP_NAME, tr("up_fail")))
        self.bg(work)

    # ---- HUD / lifecycle
    def toggle_hud(self):
        if self.hud is not None:
            self.hud.close()
        else:
            self.hud = MiniHUD(self)
            self.withdraw()

    def on_close(self):
        if self.game_prev and self.game_prev not in ("none", HIGH_PERF):
            set_scheme(self.game_prev)
        save_config(self.cfg)
        try:
            if keyboard:
                keyboard.unhook_all()
        except Exception:
            pass
        self.destroy()


if __name__ == "__main__":
    if platform.system() != "Windows":
        print("SwiftHUD is a Windows application.")
        sys.exit(1)
    if not is_admin():
        relaunch_as_admin()
        sys.exit(0)
    App().mainloop()
