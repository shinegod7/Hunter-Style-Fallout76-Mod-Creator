import os
import sys
import re
import json
import shutil
import tempfile
import subprocess
import threading
import queue
import struct
import zlib
import hashlib
import webbrowser
import winreg
from tkinter import simpledialog, font as tkfont
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

APP_NAME = "Hunter Style Mod Creator"
NEXUS_URL = "https://www.nexusmods.com/fallout76/mods/4634"

LOWERED_MAP = {
    "wpnidlegundown.hkx": [
        "wpnidleready.hkx", "wpnidlereadya.hkx", "wpnidlereadyb.hkx",
        "wpnidlereadyc.hkx", "wpnidlereadyd.hkx",
    ],
    "wpnrungundown.hkx": ["wpnrunforwardready.hkx"],
}
QUICK_MAP = {"wpnequipfast.hkx": ["wpnequip.hkx"]}

TEXT = {'title_sub': 'Create an animation BA2 for Fallout 76',
 'source': '1. Source',
 'game': 'Fallout 76',
 'mod': 'Better Weapon Viewmodels',
 'nexus_link': 'GET HUNTER STYLE ON NEXUS MODS  ↗',
 'cache_ready': 'Game animation cache is ready.',
 'cache_reused': 'Reused the existing game animation cache.',
 'cache_preparing': 'Preparing game animation cache...',
 'cache_building': 'Building a fresh game animation cache...',
 'cache_empty': 'No compatible animation folders were found in the game archive.',
 'browse_ba2': 'Choose BA2...',
 'tweaks_hint': 'Optional tweaks are integrated in full. Their files overwrite matching paths.',
 'apply': 'Apply and create BA2',
 'working': 'Working...',
 'scan_hint': 'Folders are detected automatically. Changes also apply to Power Armor.',
 'no_folders': 'No compatible weapon folders found.',
 'scanning': 'Scanning animation folders...',
 'extracting': 'Extracting source BA2...',
 'building': 'Building Fallout 76 General BA2...',
 'archive_missing': 'Archive2.exe was not found. Please locate Archive2.exe.',
 'select_work': 'Select at least one folder in a tab, or add a tweaks archive.',
 'error': 'Error',
 'done': 'Your mod has been created:\n{path}',
 'output': 'Output',
 'busy': 'Please wait for the current operation to finish.',
 'game_not_found': 'Fallout76.exe and its Data\\SeventySix - Animations.ba2 archive were not found on the mounted drives. You can choose a source manually.',
 'game_archive_missing': 'SeventySix - Animations.ba2 was not found in the selected Data folder. '
                         'Select the BA2 manually.',
 'invalid_ba2': 'The selected file is not a BA2 archive.',
 'archive2_title': 'Locate Archive2.exe',
 'folder_count': '{name}',
 'no_archive': 'No BA2 selected.',
 'done_status': 'Created: {name}',
 'game_search': 'Searching for Fallout 76...',
 'archive2_error': 'Archive2 failed (code {code}).\n{detail}',
 'empty': 'No files remained after processing.',
 'auto_game': 'Fallout 76 archive found.',
 'manual_source': 'Choose source BA2',
 'animation_selection': '3. Animation Selection',
 'output_settings': '4. Output Settings',
 'presets': 'Saved Presets',
 'integrate_tweaks': "Author's Tweaks",
 'select_all': 'Select all',
 'preset_save': 'Save Preset',
 'preset_load': 'Load Preset',
 'preset_delete': 'Delete Preset',
 'preset_name': 'Preset name:',
 'preset_saved': 'Preset saved: {name}',
 'options': '2. Mod Options',
 'replace_gunbehavior': 'Replace gunbehavior.hkx',
 'gb_lower': 'Lowered Weapons only',
 'gb_quick': 'Quick Draw only',
 'gb_complete': 'Complete (both)',
 'missing_tweaks': 'The required tweaks archive was not found:\n{path}',
 'missing_gunbehavior': 'The selected GunBehavior file was not found:\n{path}',
 'merging_game': 'Adding compatible game animation folders...',
 'archive_version': 'Finalizing Fallout 76 BA2...',
 'gb_note_lower': 'Lowered Weapons is locked; Quick Draw remains available.',
 'gb_note_quick': 'Quick Draw is locked; Lowered Weapons remains available.',
 'gb_note_complete': 'Both animation tabs are locked.',
 'deselect_all': 'Deselect all',
 'start_title': 'HUNTER STYLE',
 'start_subtitle': 'MOD CREATOR',
 'start_tagline': 'Customize. Enhance. Play.',
 'start_prompt': 'CHOOSE A STARTING CONFIGURATION',
 'preset_lowered_title': 'LOWERED WEAPONS',
 'preset_lowered_desc': 'A focused setup for lowered weapon behavior.',
 'preset_quick_title': 'QUICK DRAW',
 'preset_quick_desc': 'A focused setup for faster weapon handling.',
 'preset_complete_title': 'COMPLETE',
 'preset_complete_desc': 'The complete Hunter Style configuration.',
 'preset_custom_title': 'CUSTOM SETUP',
 'preset_custom_desc': 'Choose every option yourself.',
 'start_footer': 'You can customize your selection before creating the BA2.',
 'scan_complete': 'Scan complete — ready to build.',
 'preparing_files': 'Preparing output files...',
 'processing_animations': 'Processing selected animations...',
 'applying_setup': 'Applying selected configuration...',
 'extracting_tweak': 'Extracting tweak archive...',
 'integrating_tweak': 'Integrating tweak files...',
 'archive2_timeout': 'Archive2 did not finish within 30 minutes.',
 'select_all_tweaks': 'Select All Tweaks',
 'deselect_all_tweaks': 'Deselect All Tweaks'}


def temp_root_dir():
    base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    return base / "HunterStyleModCreator" / "Temp"


def app_dir():
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def _steam_install_roots():
    roots = set()
    for value in (
        os.environ.get("STEAM_DIR"),
        os.environ.get("PROGRAMFILES(X86)"),
        os.environ.get("PROGRAMFILES"),
    ):
        if value:
            path = Path(value)
            roots.add(path if path.name.casefold() == "steam" else path / "Steam")
    local = os.environ.get("LOCALAPPDATA")
    if local:
        roots.add(Path(local) / "Programs" / "Steam")
    for hive, key_path, field in (
        (winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam", "SteamPath"),
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Valve\Steam", "InstallPath"),
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Valve\Steam", "InstallPath"),
    ):
        try:
            with winreg.OpenKey(hive, key_path) as key:
                value = winreg.QueryValueEx(key, field)[0]
                if value:
                    roots.add(Path(str(value)))
        except OSError:
            pass
    roots.update(Path(x) for x in (r"C:\Steam", r"D:\Steam", r"E:\Steam", r"F:\Steam"))
    return roots


def read_steam_libraries():
    roots = set()
    for steam in _steam_install_roots():
        try:
            if not steam.is_dir():
                continue
            roots.add(steam)
            vdf = steam / "steamapps" / "libraryfolders.vdf"
            if not vdf.is_file():
                continue
            data = vdf.read_text(encoding="utf-8-sig", errors="ignore")
            for raw in re.findall(r'"path"\s+"((?:\\\\.|[^"])*)"', data, re.IGNORECASE):
                value = raw.replace("\\\\", "\\")
                path = Path(value)
                if path.is_dir():
                    roots.add(path)
        except (OSError, ValueError):
            pass
    return roots


def registry_game_paths():
    paths = []
    keys = [
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"),
        (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
    ]
    for hive, key_path in keys:
        try:
            with winreg.OpenKey(hive, key_path) as root:
                for i in range(winreg.QueryInfoKey(root)[0]):
                    try:
                        sub = winreg.EnumKey(root, i)
                        with winreg.OpenKey(root, sub) as item:
                            try:
                                name = winreg.QueryValueEx(item, "DisplayName")[0]
                            except OSError:
                                continue
                            if "fallout 76" not in str(name).casefold():
                                continue
                            for field in ("InstallLocation", "InstallSource", "DisplayIcon"):
                                try:
                                    value = str(winreg.QueryValueEx(item, field)[0]).strip().strip('"')
                                    if value:
                                        candidate = Path(value.split(",", 1)[0].strip().strip('"'))
                                        if candidate.suffix.casefold() == ".exe":
                                            candidate = candidate.parent
                                        paths.append(candidate)
                                except (OSError, ValueError):
                                    pass
                    except OSError:
                        continue
        except OSError:
            continue
    return paths


def _find_animation_ba2(data_dir):
    try:
        data_dir = Path(data_dir)
        if not data_dir.is_dir():
            return None
        expected = data_dir / "SeventySix - Animations.ba2"
        if expected.is_file():
            return expected
        for item in data_dir.iterdir():
            if item.is_file() and item.suffix.casefold() == ".ba2" and item.name.casefold() == "seventysix - animations.ba2":
                return item
    except OSError:
        pass
    return None


def _logical_drive_roots():
    if os.name != "nt":
        return []
    try:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        mask = kernel32.GetLogicalDrives()
        roots = []
        for i in range(26):
            if not mask & (1 << i):
                continue
            root = f"{chr(65 + i)}:\\"
            if kernel32.GetDriveTypeW(root) != 5:  # Skip optical drives; scan fixed, removable and mounted network drives.
                roots.append(Path(root))
        return roots
    except (AttributeError, OSError):
        return []


def _data_folder_for_game_root(game_root):
    game_root = Path(game_root)
    if game_root.name.casefold() == "data" and game_root.is_dir():
        return game_root
    try:
        for child in game_root.iterdir():
            if child.is_dir() and child.name.casefold() == "data":
                return child
    except OSError:
        pass
    return game_root / "Data"


def find_game_archive(search_roots=None):
    """Find the game archive by locating Fallout76.exe, regardless of launcher or install drive."""
    archive_name = "SeventySix - Animations.ba2"

    def verify_root(value, require_exe=False):
        if not value:
            return None
        try:
            candidate = Path(str(value).strip().strip('"')).expanduser()
            if candidate.suffix.casefold() == ".ba2":
                return candidate if candidate.is_file() and candidate.name.casefold() == archive_name.casefold() else None
            if candidate.suffix.casefold() == ".exe":
                if candidate.name.casefold() != "fallout76.exe" or not candidate.is_file():
                    return None
                game_root = candidate.parent
            else:
                game_root = candidate
            if require_exe:
                try:
                    if not any(x.is_file() and x.name.casefold() == "fallout76.exe" for x in game_root.iterdir()):
                        return None
                except OSError:
                    return None
            data_dir = _data_folder_for_game_root(game_root)
            return _find_animation_ba2(data_dir)
        except (OSError, ValueError, TypeError):
            return None

    configured = os.environ.get("FALLOUT76_PATH")
    if configured:
        found = verify_root(configured)
        if found:
            return found

    # Fast paths first. These cover Steam, Bethesda, Xbox and registry installs.
    roots = []
    for library in read_steam_libraries():
        steamapps = library / "steamapps"
        manifest = steamapps / "appmanifest_115134.acf"
        install_dir = "Fallout 76"
        try:
            if manifest.is_file():
                data = manifest.read_text(encoding="utf-8-sig", errors="ignore")
                match = re.search(r'"installdir"\s+"([^"]+)"', data, re.IGNORECASE)
                if match:
                    install_dir = match.group(1)
        except OSError:
            pass
        roots.append(steamapps / "common" / install_dir)
    roots.extend(registry_game_paths())
    roots.extend((
        Path(r"C:\Program Files\Bethesda.net Launcher\games\Fallout76"),
        Path(r"C:\Program Files (x86)\Bethesda.net Launcher\games\Fallout76"),
        Path(r"C:\XboxGames\Fallout 76\Content"),
        Path(r"D:\XboxGames\Fallout 76\Content"),
        Path(r"E:\XboxGames\Fallout 76\Content"),
    ))
    for root in roots:
        found = verify_root(root, require_exe=True)
        if found:
            return found

    # Full-machine fallback: search every mounted drive for Fallout76.exe.
    # The archive is accepted only from the Data folder beside that executable.
    scan_roots = list(search_roots) if search_roots is not None else _logical_drive_roots()
    ignored_at_drive_root = {
        "$recycle.bin", "system volume information", "recovery", "perflogs",
        "$winreagent", "config.msi", "windows"
    }
    for drive in scan_roots:
        drive = Path(drive)
        try:
            if not drive.is_dir():
                continue
        except OSError:
            continue
        for current, dirs, files in os.walk(drive, topdown=True, followlinks=False, onerror=lambda _e: None):
            current_path = Path(current)
            if current_path == drive:
                dirs[:] = [d for d in dirs if d.casefold() not in ignored_at_drive_root]
            dirs[:] = [
                d for d in dirs
                if not (current_path / d).is_symlink()
                and not (getattr(os.path, "isjunction", lambda _p: False)(current_path / d))
            ]
            executable = next((name for name in files if name.casefold() == "fallout76.exe"), None)
            if executable:
                found = verify_root(current_path / executable, require_exe=True)
                if found:
                    return found
    return None


class RoundedPanel(ttk.Frame):
    def __init__(self, parent, title="", **kwargs):
        super().__init__(parent, **kwargs)
        self.canvas = tk.Canvas(self, height=70, highlightthickness=0, bd=0, bg="#090909")
        self.canvas.pack(fill="x", expand=True)
        self.body = ttk.Frame(self.canvas, style="Panel.TFrame", padding=(8, 17, 8, 5))
        self.window = self.canvas.create_window(1, 1, anchor="nw", window=self.body)
        self.title_label = ttk.Label(self, text=title, background="#121111", foreground="#8F3039", font=("Segoe UI Semibold", 9))
        self.title_label.place(x=13, y=3)
        self.canvas.bind("<Configure>", self._resize)
        self.body.bind("<Configure>", self._body_changed)
    def _resize(self, event=None):
        self.canvas.itemconfigure(self.window, width=max(20, self.winfo_width()-2))
        self._draw()
    def _body_changed(self, event=None):
        self.canvas.configure(height=max(44, self.body.winfo_reqheight()+16))
        self.canvas.itemconfigure(self.window, width=max(20, self.winfo_width()-2))
        self._draw()
    def _draw(self):
        self.canvas.delete("panel")
        self.canvas.delete("panel_accent")
        w=max(20,self.winfo_width()); h=max(44,self.canvas.winfo_height())
        self.canvas.create_rectangle(0, 0, w-1, h-1, fill="#121111", outline="#3A1B1D", width=1, tags="panel")
        self.canvas.create_line(1, 1, w-2, 1, fill="#76242D", width=2, tags="panel_accent")
        self.canvas.tag_lower("panel")
        self.canvas.tag_raise("panel_accent")
    def set_title(self, text):
        self.title_label.configure(text=text)

class Hunt76App:
    def __init__(self, root):
        self.root = root
        self.root.title(APP_NAME)
        available_fonts = set(tkfont.families(self.root))
        western_candidates = ("Rockwell Extra Bold", "Rockwell", "Bookman Old Style", "Georgia")
        self.western_font = next((name for name in western_candidates if name in available_fonts), "Georgia")
        self.western_title_font = (self.western_font, 16, "bold")
        self.western_hero_font = (self.western_font, 26, "bold")
        icon_path = app_dir() / "Resources" / "HunterStyle.ico"
        if icon_path.is_file():
            try:
                self.root.iconbitmap(str(icon_path))
            except tk.TclError:
                pass
        self.root.geometry("850x650")
        self.root.minsize(720, 500)
        self.root.configure(bg="#090909")
        self.source_mode = tk.StringVar(value="game")
        self.source_archive = tk.StringVar()
        self.game_archive_path = None
        self.game_cache_ready = False
        self.game_cache_state = "not_started"
        self._start_selected = False
        self.tweak_vars = {
            "Holstered Sprint Hands": tk.BooleanVar(value=False),
            "Quick Use": tk.BooleanVar(value=False),
            "Quick Pipboy": tk.BooleanVar(value=False),
            "Quick Power Armor": tk.BooleanVar(value=False),
        }
        self.gunbehavior_enabled = tk.BooleanVar(value=False)
        self.gunbehavior_choice = tk.StringVar(value="complete")
        self.status = tk.StringVar(value="")
        self.progress = tk.DoubleVar(value=0)
        self.scan_result = {"lowered": {}, "quick": {}}
        self.lower_vars, self.quick_vars = {}, {}
        self.scan_root = None
        self.busy = False
        self.log_queue = queue.Queue()
        self.scan_token = 0
        self.preset_dir = app_dir() / "Presets"
        self.temp_base = temp_root_dir()
        self.temp_base.mkdir(parents=True, exist_ok=True)
        self._cleanup_stale_temp()
        self.session_temp = Path(tempfile.mkdtemp(prefix=f"session_{os.getpid()}_", dir=self.temp_base))
        self.game_cache_root = self.session_temp / "game_cache_build"
        self.persistent_cache_root = self.temp_base / "GameCache"
        self.persistent_cache_root.mkdir(parents=True, exist_ok=True)
        self._scan_temp = None
        self._pending_preset = None
        self._pending_start_preset = None
        self._progress_indeterminate = False
        self._build_ui()
        self._show_start_screen()
        self.root.after(180, self._initial_source)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.after(120, self._poll_queue)

    def _new_temp_dir(self, prefix):
        return Path(tempfile.mkdtemp(prefix=prefix, dir=self.session_temp))

    def _cleanup_stale_temp(self):
        now = __import__("time").time()
        for item in self.temp_base.iterdir():
            if not item.is_dir() or not item.name.startswith("session_"):
                continue
            try:
                parts = item.name.split("_")
                pid = int(parts[1]) if len(parts) > 1 else -1
                alive = False
                if pid > 0:
                    try:
                        os.kill(pid, 0)
                        alive = True
                    except PermissionError:
                        alive = True
                    except OSError:
                        alive = False
                if not alive and now - item.stat().st_mtime > 60:
                    shutil.rmtree(item, ignore_errors=True)
            except (OSError, ValueError):
                pass
        cache_root = self.temp_base / "GameCache"
        if cache_root.is_dir():
            entries = sorted(
                (p for p in cache_root.iterdir() if p.is_dir()),
                key=lambda p: p.stat().st_mtime,
                reverse=True
            )
            total = 0
            for index, entry in enumerate(entries):
                try:
                    size = sum(f.stat().st_size for f in entry.rglob("*") if f.is_file())
                    total += size
                    if index >= 2 or total > 1024 * 1024 * 1024:
                        shutil.rmtree(entry, ignore_errors=True)
                except OSError:
                    shutil.rmtree(entry, ignore_errors=True)

    def _on_close(self):
        if self.busy:
            messagebox.showwarning(APP_NAME, self.t("busy"))
            return
        try:
            shutil.rmtree(self.session_temp, ignore_errors=True)
        finally:
            self.root.destroy()

    def t(self, key, **kwargs):
        value = TEXT.get(key, key)
        return value.format(**kwargs) if kwargs else value

    def archive2_path(self):
        candidates = [
            app_dir() / "Tools" / "Archive2" / "Archive2.exe",
            app_dir() / "Tools" / "Archive2.exe",
        ]
        for p in candidates:
            if p.is_file():
                return p
        return None

    def _build_ui(self):
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except Exception:
            pass
        self.root.configure(bg="#090909")
        style.configure(".", background="#090909", foreground="#F0E9E6", fieldbackground="#1C1919", font=("Segoe UI", 9))
        style.configure("TFrame", background="#090909")
        style.configure("Panel.TFrame", background="#121111")
        style.configure("Panel.TLabel", background="#121111", foreground="#DED5D2")
        style.configure("TLabelframe", background="#121111", foreground="#DED5D2", bordercolor="#302020", borderwidth=0, relief="flat", padding=8)
        style.configure("TLabelframe.Label", background="#090909", foreground="#8F3039", font=("Segoe UI Semibold", 9))
        style.configure("TLabel", background="#090909", foreground="#F0E9E6")
        style.configure("TCheckbutton", background="#121111", foreground="#F0E9E6", padding=(3, 1))
        style.map("TCheckbutton", background=[("active", "#3A1B1D")], foreground=[("disabled", "#8F8585")])
        style.configure("TRadiobutton", background="#121111", foreground="#F0E9E6", padding=(3, 1))
        style.map("TRadiobutton", background=[("active", "#3A1B1D")])
        style.configure("TButton", background="#74151C", foreground="#F5EEEE", bordercolor="#74151C", padding=(9, 4), relief="flat", font=("Segoe UI Semibold", 9))
        style.map("TButton", background=[("active", "#76242D"), ("disabled", "#302020")], foreground=[("disabled", "#968889")])
        style.configure("TNotebook", background="#090909", borderwidth=0, tabmargins=(1, 3, 1, 0))
        style.configure("TNotebook.Tab", background="#191820", foreground="#DED5D2", padding=(10, 5), font=("Segoe UI Semibold", 9))
        style.map("TNotebook.Tab", background=[("selected", "#74151C"), ("active", "#4A1D20")], foreground=[("selected", "#F5EEEE")])
        style.configure("TEntry", fieldbackground="#1C1919", foreground="#F0E9E6", bordercolor="#4A1D20", insertcolor="#F0E9E6", padding=4)
        style.configure("TCombobox", fieldbackground="#1C1919", background="#74151C", foreground="#F5EEEE", arrowcolor="#F5EEEE", padding=4)
        style.map("TCombobox", fieldbackground=[("readonly", "#1C1919")], foreground=[("readonly", "#F5EEEE")], selectbackground=[("readonly", "#74151C")], selectforeground=[("readonly", "#F5EEEE")])
        self.root.option_add("*TCombobox*Listbox.background", "#1C1919")
        self.root.option_add("*TCombobox*Listbox.foreground", "#F5EEEE")
        self.root.option_add("*TCombobox*Listbox.selectBackground", "#74151C")
        self.root.option_add("*TCombobox*Listbox.selectForeground", "#ffffff")
        style.configure("Horizontal.TProgressbar", troughcolor="#302020", background="#842832", bordercolor="#302020", lightcolor="#842832", darkcolor="#842832")
        shell = ttk.Frame(self.root)
        shell.pack(fill="both", expand=True)
        self.main_canvas = tk.Canvas(shell, highlightthickness=0, bd=0, background="#090909")
        main_scroll = ttk.Scrollbar(shell, orient="vertical", command=self.main_canvas.yview)
        self.main_canvas.configure(yscrollcommand=main_scroll.set)
        main_scroll.pack(side="right", fill="y")
        self.main_canvas.pack(side="left", fill="both", expand=True)
        self.outer = ttk.Frame(self.main_canvas, padding=8)
        self.outer_window = self.main_canvas.create_window((0, 0), window=self.outer, anchor="nw")
        self.outer.bind("<Configure>", lambda _e: self.main_canvas.configure(scrollregion=self.main_canvas.bbox("all")))
        self.main_canvas.bind("<Configure>", lambda e: self.main_canvas.itemconfigure(self.outer_window, width=e.width))
        self.main_canvas.bind("<Enter>", lambda _e: setattr(self, "_active_canvas", self.main_canvas))
        self.outer.bind("<Enter>", lambda _e: setattr(self, "_active_canvas", self.main_canvas))
        header = ttk.Frame(self.outer)
        header.pack(fill="x")
        ttk.Label(header, text=APP_NAME, font=self.western_title_font, foreground="#F0E7E2").pack(side="left")
        self.header_nexus = tk.Label(
            header, text=self.t("nexus_link"), bg="#090909", fg="#E0444B",
            font=("Segoe UI Semibold", 10, "underline"), cursor="hand2"
        )
        self.header_nexus.pack(side="right", padx=(8, 0))
        self.header_nexus.bind("<Button-1>", lambda _event: webbrowser.open(NEXUS_URL))
        self.subtitle = ttk.Label(self.outer, text="", foreground="#A69A98")
        self.subtitle.pack(anchor="w", pady=(0, 2))
        self.presets_frame = RoundedPanel(self.outer, title="")
        self.presets_frame.pack(fill="x", pady=(1, 4))
        self.preset_combo = ttk.Combobox(self.presets_frame.body, state="readonly", width=30)
        self.preset_combo.pack(side="left", padx=6, pady=3)
        self.preset_save_btn = ttk.Button(self.presets_frame.body, text="", command=self.save_preset)
        self.preset_save_btn.pack(side="left", padx=3)
        self.preset_load_btn = ttk.Button(self.presets_frame.body, text="", command=self.load_preset)
        self.preset_load_btn.pack(side="left", padx=3)
        self.preset_delete_btn = ttk.Button(self.presets_frame.body, text="", command=self.delete_preset)
        self.preset_delete_btn.pack(side="left", padx=3)
        self._refresh_presets()

        self.src_frame = RoundedPanel(self.outer, title="")
        self.src_frame.pack(fill="x", pady=(0, 4))
        self.game_radio = ttk.Radiobutton(self.src_frame.body, text="", variable=self.source_mode, value="game", command=self._source_mode_changed)
        self.game_radio.grid(row=0, column=0, sticky="w")
        self.mod_radio = ttk.Radiobutton(self.src_frame.body, text="", variable=self.source_mode, value="mod", command=self._source_mode_changed)
        self.mod_radio.grid(row=0, column=1, sticky="w", padx=(14, 3))
        self.source_entry = ttk.Entry(self.src_frame.body, textvariable=self.source_archive, state="readonly")
        self.source_entry.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(4, 0))
        self.source_button = ttk.Button(self.src_frame.body, text="", command=self._browse_source)
        self.source_button.grid(row=1, column=2, padx=(6, 0), pady=(4, 0))
        self.src_hint = ttk.Label(self.src_frame.body, text="", foreground="#A69A98")
        self.src_hint.grid_remove()
        self.src_frame.body.columnconfigure(0, weight=1)

        self.options_frame = RoundedPanel(self.outer, title="")
        self.options_frame.pack(fill="x", pady=(0, 4))
        self.gunbehavior_check = ttk.Checkbutton(
            self.options_frame.body, text="", variable=self.gunbehavior_enabled,
            command=self._toggle_gunbehavior
        )
        self.gunbehavior_check.grid(row=0, column=0, sticky="w", padx=8, pady=(1, 0))
        self.gunbehavior_choices = ttk.Frame(self.options_frame.body, style="Panel.TFrame", borderwidth=0, relief="flat")
        self.gunbehavior_choices.grid(row=1, column=0, sticky="w", padx=26, pady=0)
        self.gb_lower = ttk.Radiobutton(self.gunbehavior_choices, text="", variable=self.gunbehavior_choice, value="lowered", command=self._toggle_gunbehavior)
        self.gb_lower.pack(side="left", padx=(0, 14))
        self.gb_quick = ttk.Radiobutton(self.gunbehavior_choices, text="", variable=self.gunbehavior_choice, value="quick", command=self._toggle_gunbehavior)
        self.gb_quick.pack(side="left", padx=(0, 14))
        self.gb_complete = ttk.Radiobutton(self.gunbehavior_choices, text="", variable=self.gunbehavior_choice, value="complete", command=self._toggle_gunbehavior)
        self.gb_complete.pack(side="left")
        self.gunbehavior_note = ttk.Label(self.options_frame.body, text="", style="Panel.TLabel")
        self.gunbehavior_note.grid(row=2, column=0, sticky="w", padx=26, pady=0)
        self.tweaks_label = tk.Label(
            self.options_frame.body, text="Author's Tweaks",
            bg="#121111", fg="#96323B", font=("Segoe UI Semibold", 9),
            anchor="w"
        )
        self.tweaks_label.grid(row=3, column=0, sticky="w", padx=8, pady=(1, 0))
        self.tweak_checks = {}
        self.select_all_tweaks_btn = ttk.Button(self.options_frame.body, text="", command=self._select_all_tweaks)
        self.select_all_tweaks_btn.grid(row=8, column=0, sticky="w", padx=8, pady=(2, 0))
        tweak_names = ["Holstered Sprint Hands", "Quick Use", "Quick Pipboy", "Quick Power Armor"]
        for i, name in enumerate(tweak_names):
            cb = ttk.Checkbutton(
                self.options_frame.body, text=name, variable=self.tweak_vars[name],
                command=self._update_select_all_tweaks_button
            )
            cb.grid(row=4 + i, column=0, sticky="w", padx=8, pady=0)
            self.tweak_checks[name] = cb
        self.tweaks_hint = ttk.Label(self.options_frame.body, text="", style="Panel.TLabel")
        self.tweaks_hint.grid(row=9, column=0, sticky="w", padx=26, pady=(1, 1))

        self.animation_frame = RoundedPanel(self.outer, title="")
        self.animation_frame.pack(fill="x", pady=(0, 0))
        animation_toolbar = ttk.Frame(self.animation_frame.body, style="Panel.TFrame")
        animation_toolbar.pack(fill="x", padx=2, pady=(0, 2))
        self.select_all_animations_btn = ttk.Button(
            animation_toolbar, text=self.t("select_all"), command=self._select_all_animations
        )
        self.select_all_animations_btn.pack(side="right")
        self.tabs = ttk.Notebook(self.animation_frame.body)
        self.tabs.configure(height=135)
        self.tabs.pack(fill="x", expand=False)
        self.tabs.bind("<<NotebookTabChanged>>", self._update_select_all_button)
        self.lower_tab = ttk.Frame(self.tabs, padding=4)
        self.quick_tab = ttk.Frame(self.tabs, padding=4)
        self.tabs.add(self.lower_tab, text="Lowered Weapons")
        self.tabs.add(self.quick_tab, text="Quick Draw")
        self.lower_note = ttk.Label(self.lower_tab, text="", foreground="#A69A98")
        self.lower_note.pack(anchor="w")
        self.quick_note = ttk.Label(self.quick_tab, text="", foreground="#A69A98")
        self.quick_note.pack(anchor="w")
        self.lower_container = self._scroll_area(self.lower_tab)
        self.quick_container = self._scroll_area(self.quick_tab)

        self.output_frame = RoundedPanel(self.outer, title="")
        self.output_frame.pack(fill="x", pady=(4, 0))
        self.apply_btn = ttk.Button(self.output_frame.body, text="", command=self.apply, state="disabled")
        self.apply_btn.grid(row=0, column=1, sticky="e", padx=8)
        self.output_frame.body.columnconfigure(0, weight=1)
        self.progressbar = ttk.Progressbar(self.output_frame.body, variable=self.progress, maximum=100)
        self.progressbar.grid(row=1, column=0, sticky="ew", padx=(8, 4), pady=(2, 1))
        self.progress_percent = tk.StringVar(value="0%")
        self.progress_percent_label = ttk.Label(self.output_frame.body, textvariable=self.progress_percent, width=5, anchor="e")
        self.progress_percent_label.grid(row=1, column=1, sticky="e", padx=(0, 8), pady=(2, 1))
        self.status_label = ttk.Label(self.output_frame.body, textvariable=self.status)
        self.status_label.grid(row=2, column=0, columnspan=2, sticky="w", padx=8, pady=(0, 2))

        self._translate()


    def _show_start_screen(self):
        self.start_screen = tk.Frame(self.root, bg="#090909")
        self.start_screen.place(relx=0, rely=0, relwidth=1, relheight=1)
        self.start_screen.lift()
        header = tk.Frame(self.start_screen, bg="#090909")
        header.pack(fill="x", pady=(18, 2))
        tk.Label(header, text=self.t("start_title"), bg="#090909", fg="#F0E7E2",
                 font=(self.western_font, 24, "bold")).pack()
        tk.Label(header, text=self.t("start_subtitle"), bg="#090909", fg="#D12D36",
                 font=(self.western_font, 18, "bold")).pack(pady=(0, 1))
        tk.Label(self.start_screen, text=self.t("start_tagline"), bg="#090909", fg="#B7AAA5",
                 font=("Georgia", 10, "italic")).pack(pady=(0, 6))
        nexus = tk.Label(
            self.start_screen, text=self.t("nexus_link"), bg="#090909", fg="#E0444B",
            font=("Segoe UI Semibold", 11, "underline"), cursor="hand2"
        )
        nexus.pack(pady=(0, 12))
        nexus.bind("<Button-1>", lambda _e: webbrowser.open(NEXUS_URL))
        tk.Label(self.start_screen, text=self.t("start_prompt"), bg="#090909", fg="#96323B",
                 font=("Segoe UI Semibold", 9)).pack(pady=(0, 5))
        cards = tk.Frame(self.start_screen, bg="#090909")
        cards.pack(fill="both", expand=True, padx=30, pady=(0, 8))
        cards.grid_columnconfigure(0, weight=1)
        cards.grid_columnconfigure(1, weight=1)
        cards.grid_rowconfigure(0, weight=1)
        cards.grid_rowconfigure(1, weight=1)
        presets = [
            ("lowered", "preset_lowered_title", "preset_lowered_desc"),
            ("quick", "preset_quick_title", "preset_quick_desc"),
            ("complete", "preset_complete_title", "preset_complete_desc"),
            ("custom", "preset_custom_title", "preset_custom_desc"),
        ]
        for index, (key, title_key, desc_key) in enumerate(presets):
            card = tk.Frame(cards, bg="#151313", highlightthickness=1,
                            highlightbackground="#542024", highlightcolor="#8F3039")
            card.grid(row=index // 2, column=index % 2, sticky="nsew",
                      padx=5, pady=5, ipadx=5, ipady=5)
            tk.Frame(card, bg="#842832", height=3).pack(fill="x")
            title = tk.Label(card, text=self.t(title_key), bg="#151313", fg="#F0E7E2",
                             font=(self.western_font, 13, "bold"))
            title.pack(pady=(9, 4))
            desc = tk.Label(card, text=self.t(desc_key), bg="#151313", fg="#B7AAA5",
                            font=("Segoe UI", 9), wraplength=280, justify="center")
            desc.pack(pady=(0, 6))
            action = tk.Label(card, text="SELECT  →", bg="#151313", fg="#96323B",
                              font=("Segoe UI Semibold", 8))
            action.pack(pady=(0, 3))
            callback = lambda p=key: self._start_with_preset(p)
            for widget in (card, title, desc, action):
                widget.bind("<Button-1>", lambda _e, cb=callback: cb())
                widget.bind("<Enter>", lambda _e, c=card, t=title, d=desc, a=action:
                            [c.configure(bg="#241515"), t.configure(bg="#241515"),
                             d.configure(bg="#241515"), a.configure(bg="#241515")])
                widget.bind("<Leave>", lambda _e, c=card, t=title, d=desc, a=action:
                            [c.configure(bg="#151313"), t.configure(bg="#151313"),
                             d.configure(bg="#151313"), a.configure(bg="#151313")])
        tk.Label(self.start_screen, text=self.t("start_footer"), bg="#090909",
                 fg="#817574", font=("Segoe UI", 8)).pack(pady=(0, 8))

    def _start_with_preset(self, preset):
        if getattr(self, "start_screen", None) and self.start_screen.winfo_exists():
            self.start_screen.destroy()
        self._pending_start_preset = preset
        enable_tweaks = preset in {"lowered", "quick", "complete"}
        for tweak_var in self.tweak_vars.values():
            tweak_var.set(enable_tweaks)
        if preset == "lowered":
            self.gunbehavior_enabled.set(True)
            self.gunbehavior_choice.set("lowered")
        elif preset == "quick":
            self.gunbehavior_enabled.set(True)
            self.gunbehavior_choice.set("quick")
        elif preset == "complete":
            self.gunbehavior_enabled.set(True)
            self.gunbehavior_choice.set("complete")
        else:
            self.gunbehavior_enabled.set(False)
            self.gunbehavior_choice.set("complete")
        self._toggle_gunbehavior()
        self._update_select_all_tweaks_button()
        self._start_selected = True
        if self.game_cache_ready:
            self.source_mode.set("game")
            self.source_archive.set(str(self.game_archive_path))
            self._schedule_scan()
        elif self.game_cache_state == "loading":
            self.status.set(self.t("cache_preparing"))
        else:
            self.source_mode.set("game")
            self.source_archive.set("")
            self.status.set(self.t("game_not_found"))

    def _apply_start_preset_after_scan(self):
        preset = self._pending_start_preset
        if not preset:
            return
        if preset in {"lowered", "quick", "complete", "custom"}:
            for var in self.lower_vars.values():
                var.set(False)
            for var in self.quick_vars.values():
                var.set(False)
        self._pending_start_preset = None
        self._toggle_gunbehavior()
        self._update_select_all_button()

    def _select_all_animations(self):
        selected = self.tabs.select()
        if selected == str(self.lower_tab):
            variables = self.lower_vars
        elif selected == str(self.quick_tab):
            variables = self.quick_vars
        else:
            return
        if not variables:
            return
        value = not all(var.get() for var in variables.values())
        for var in variables.values():
            var.set(value)
        self._update_select_all_button()

    def _update_select_all_button(self, _event=None):
        if not hasattr(self, "select_all_animations_btn"):
            return
        selected = self.tabs.select()
        if not selected or self.tabs.tab(selected, "state") == "disabled":
            self.select_all_animations_btn.configure(state="disabled", text=self.t("select_all"))
            return
        variables = self.lower_vars if selected == str(self.lower_tab) else self.quick_vars
        if not variables:
            self.select_all_animations_btn.configure(state="disabled", text=self.t("select_all"))
            return
        all_selected = all(var.get() for var in variables.values())
        self.select_all_animations_btn.configure(
            state="normal", text=self.t("deselect_all") if all_selected else self.t("select_all")
        )

    def _scroll_area(self, parent):
        frame = ttk.Frame(parent)
        frame.pack(fill="both", expand=True, pady=(4, 0))
        canvas = tk.Canvas(frame, highlightthickness=0, background="#101010", bd=0)
        scroll = ttk.Scrollbar(frame, orient="vertical", command=canvas.yview)
        inner = ttk.Frame(canvas)
        inner.bind("<Configure>", lambda e, c=canvas: c.configure(scrollregion=c.bbox("all")))
        canvas.create_window((0, 0), window=inner, anchor="nw")
        canvas.configure(yscrollcommand=scroll.set)
        canvas.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        def wheel(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        canvas.bind("<Enter>", lambda _e, c=canvas: setattr(self, "_active_canvas", c))
        canvas.bind("<Leave>", lambda _e: setattr(self, "_active_canvas", self.main_canvas))
        if not getattr(self, "_wheel_bound", False):
            self.root.bind_all("<MouseWheel>", lambda event: self._active_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units") if getattr(self, "_active_canvas", None) else None)
            self._wheel_bound = True
        return inner

    def _translate(self):
        self.subtitle.configure(text=self.t("title_sub"))
        self.src_frame.set_title(self.t("source"))
        self.game_radio.configure(text=self.t("game"))
        self.mod_radio.configure(text=self.t("mod"))
        self.source_button.configure(text=self.t("browse_ba2"))
        self.src_hint.configure(text="")
        self.options_frame.set_title(self.t("options"))
        self.gunbehavior_check.configure(text=self.t("replace_gunbehavior"))
        self.gunbehavior_note.configure(text=self._gunbehavior_note_text())
        self.tweaks_label.configure(text=self.t("integrate_tweaks"))
        self.select_all_tweaks_btn.configure(text=self.t("select_all_tweaks"))
        self._update_select_all_tweaks_button()
        self.preset_save_btn.configure(text=self.t("preset_save"))
        self.preset_load_btn.configure(text=self.t("preset_load"))
        self.preset_delete_btn.configure(text=self.t("preset_delete"))
        self.tweaks_hint.configure(text=self.t("tweaks_hint"))
        self.output_frame.set_title(self.t("output_settings"))
        self.presets_frame.set_title(self.t("presets"))
        self.gb_lower.configure(text=self.t("gb_lower"))
        self.gb_quick.configure(text=self.t("gb_quick"))
        self.gb_complete.configure(text=self.t("gb_complete"))
        self.lower_note.configure(text=self.t("scan_hint"))
        self.quick_note.configure(text=self.t("scan_hint"))
        self.animation_frame.set_title(self.t("animation_selection"))
        self.select_all_animations_btn.configure(text=self.t("select_all"))
        self.apply_btn.configure(text=self.t("apply"))
        self.root.title(APP_NAME)

    def _gunbehavior_note_text(self):
        if not self.gunbehavior_enabled.get():
            return ""
        key = {
            "lowered": "gb_note_lower",
            "quick": "gb_note_quick",
            "complete": "gb_note_complete",
        }.get(self.gunbehavior_choice.get(), "gb_note_complete")
        return self.t(key)

    def _initial_source(self):
        if self.game_cache_state != "not_started":
            return
        self.game_cache_state = "loading"
        self.status.set(self.t("game_search"))
        self._set_busy(True, indeterminate=True)
        threading.Thread(target=self._game_search_worker, daemon=True).start()

    def _archive_signature(self, archive):
        archive = Path(archive)
        size = archive.stat().st_size
        with archive.open("rb") as stream:
            first = stream.read(65536)
            if size > 65536:
                stream.seek(max(0, size - 65536))
                last = stream.read(65536)
            else:
                last = b""
        return hashlib.blake2b(first + last, digest_size=12).hexdigest()

    def _cache_key(self, archive):
        archive = Path(archive).resolve()
        stat = archive.stat()
        signature = self._archive_signature(archive)
        identity = f"{str(archive).casefold()}|{stat.st_size}|{stat.st_mtime_ns}|{signature}|2"
        return hashlib.sha256(identity.encode("utf-8")).hexdigest()[:24]

    def _cache_path_for(self, archive):
        return self.persistent_cache_root / self._cache_key(archive)

    def _cache_is_valid(self, cache, archive):
        try:
            info = json.loads((cache / ".cache_info.json").read_text(encoding="utf-8"))
            stat = Path(archive).stat()
            if (info.get("version") != 2 or info.get("archive") != str(Path(archive).resolve()).casefold()
                    or info.get("size") != stat.st_size or info.get("mtime_ns") != stat.st_mtime_ns
                    or info.get("signature") != self._archive_signature(archive)):
                return False
            return any(any(self._capabilities(folder)) for folder in self._discover_weapon_dirs(cache))
        except (OSError, ValueError, TypeError):
            return False

    def _write_cache_info(self, cache, archive):
        stat = Path(archive).stat()
        info = {
            "version": 2,
            "archive": str(Path(archive).resolve()).casefold(),
            "size": stat.st_size,
            "mtime_ns": stat.st_mtime_ns,
            "signature": self._archive_signature(archive),
        }
        (cache / ".cache_info.json").write_text(json.dumps(info, separators=(",", ":")), encoding="utf-8")

    def _prune_game_cache(self, active):
        entries = sorted(
            (p for p in self.persistent_cache_root.iterdir() if p.is_dir()),
            key=lambda p: p.stat().st_mtime,
            reverse=True
        )
        total = 0
        for index, entry in enumerate(entries):
            try:
                size = sum(f.stat().st_size for f in entry.rglob("*") if f.is_file())
                total += size
                if entry != active and (index >= 2 or total > 1024 * 1024 * 1024):
                    shutil.rmtree(entry, ignore_errors=True)
            except OSError:
                if entry != active:
                    shutil.rmtree(entry, ignore_errors=True)

    def _game_search_worker(self):
        try:
            found = find_game_archive()
        except Exception as exc:
            self.root.after(0, lambda err=str(exc): self._game_cache_done(None, err))
            return
        if not found:
            self.root.after(0, lambda: self._game_cache_done(None, None))
            return
        try:
            cache_path = self._cache_path_for(found)
            if self._cache_is_valid(cache_path, found):
                self.game_cache_root = cache_path
                os.utime(cache_path, None)
                self._set_status(self.t("cache_reused"))
            else:
                self._set_status(self.t("cache_building"))
                shutil.rmtree(self.game_cache_root, ignore_errors=True)
                self.game_cache_root.mkdir(parents=True, exist_ok=True)
                try:
                    self._extract_game_cache(found)
                except Exception:
                    self._set_status(self.t("cache_preparing") + " (fallback extraction)")
                    extracted = self.session_temp / "game_extract"
                    shutil.rmtree(extracted, ignore_errors=True)
                    extracted.mkdir(parents=True, exist_ok=True)
                    self._extract(found, extracted)
                    self._build_game_cache(extracted)
                    shutil.rmtree(extracted, ignore_errors=True)
                self._write_cache_info(self.game_cache_root, found)
                shutil.rmtree(cache_path, ignore_errors=True)
                shutil.move(str(self.game_cache_root), str(cache_path))
                self.game_cache_root = cache_path
                os.utime(cache_path, None)
                self._prune_game_cache(cache_path)
            self.root.after(0, lambda: self._game_cache_done(Path(found), None))
        except Exception as exc:
            shutil.rmtree(self.session_temp / "game_extract", ignore_errors=True)
            if self.game_cache_root == self.session_temp or self.session_temp in self.game_cache_root.parents:
                shutil.rmtree(self.game_cache_root, ignore_errors=True)
            self.root.after(0, lambda err=str(exc): self._game_cache_done(Path(found), err))

    def _extract_game_cache(self, archive):
        cache = self.game_cache_root
        shutil.rmtree(cache, ignore_errors=True)
        cache.mkdir(parents=True, exist_ok=True)
        donor_names = set(LOWERED_MAP) | set(QUICK_MAP)
        with Path(archive).open("rb") as stream:
            header = stream.read(24)
            if len(header) != 24 or header[:4] != b"BTDX":
                raise RuntimeError("Unsupported game BA2 header.")
            version = struct.unpack_from("<I", header, 4)[0]
            archive_type = header[8:12]
            file_count = struct.unpack_from("<I", header, 12)[0]
            name_offset = struct.unpack_from("<Q", header, 16)[0]
            if version not in (1, 7, 8) or archive_type != b"GNRL":
                raise RuntimeError("Game animation BA2 is not a supported General archive.")
            file_size = stream.seek(0, os.SEEK_END)
            records_end = 24 + file_count * 36
            if file_count > 2_000_000 or name_offset < records_end or name_offset > file_size:
                raise RuntimeError("Invalid game BA2 directory table.")
            stream.seek(24)
            records = []
            for _ in range(file_count):
                raw = stream.read(36)
                if len(raw) != 36:
                    raise RuntimeError("Truncated game BA2 file table.")
                records.append(struct.unpack("<I4sIIQIII", raw))
            stream.seek(name_offset)
            names = []
            for _ in range(file_count):
                raw_len = stream.read(2)
                if len(raw_len) != 2:
                    raise RuntimeError("Truncated game BA2 name table.")
                name_len = struct.unpack("<H", raw_len)[0]
                if name_len == 0 or name_len > 4096:
                    raise RuntimeError("Invalid game BA2 file path.")
                raw_name = stream.read(name_len)
                if len(raw_name) != name_len:
                    raise RuntimeError("Truncated game BA2 file path.")
                names.append(raw_name.decode("utf-8", errors="replace"))

            folder_prefixes = set()
            normalized_names = []
            for name in names:
                normalized = name.replace("\\", "/").strip("/")
                parts = normalized.split("/")
                if not parts or any(part in ("", ".", "..") or ":" in part or "\x00" in part for part in parts):
                    normalized_names.append(None)
                    continue
                normalized_names.append(parts)
                if len(parts) >= 4 and parts[-1].casefold() in donor_names:
                    for index in range(len(parts) - 3):
                        if parts[index].casefold() == "_1stperson" and parts[index + 1].casefold() == "animations" and index + 4 == len(parts):
                            folder_prefixes.add(tuple(part.casefold() for part in parts[:index + 3]))
                            break
            if not folder_prefixes:
                raise RuntimeError(self.t("cache_empty"))

            prefix_lengths = {len(prefix) for prefix in folder_prefixes}
            extracted_count = 0
            for record, parts in zip(records, normalized_names):
                if not parts:
                    continue
                folder_match = any(
                    tuple(part.casefold() for part in parts[:length]) in folder_prefixes
                    for length in prefix_lengths if length < len(parts)
                )
                if not folder_match:
                    continue
                _name_hash, _extension, _dir_hash, _flags, offset, packed_size, unpacked_size, _unknown = record
                stored_size = packed_size if packed_size else unpacked_size
                if stored_size:
                    if offset < records_end or offset + stored_size > name_offset:
                        raise RuntimeError("Invalid game BA2 file data offset.")
                    stream.seek(offset)
                    payload = stream.read(stored_size)
                    if len(payload) != stored_size:
                        raise RuntimeError("Truncated game BA2 file data.")
                    data = zlib.decompress(payload) if packed_size else payload
                else:
                    data = b""
                if len(data) != unpacked_size:
                    raise RuntimeError("Game BA2 file size does not match its directory record.")
                target = cache.joinpath(*parts)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
                extracted_count += 1
            if extracted_count == 0:
                raise RuntimeError(self.t("cache_empty"))
        return extracted_count

    def _build_game_cache(self, extracted):
        cache = self.game_cache_root
        shutil.rmtree(cache, ignore_errors=True)
        compatible = [
            folder for folder in self._discover_weapon_dirs(extracted)
            if any(self._capabilities(folder))
        ]
        if not compatible:
            raise RuntimeError(self.t("cache_empty"))
        for folder in compatible:
            rel = folder.relative_to(extracted)
            target = cache / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(folder), str(target))
        return len(compatible)

    def _game_cache_done(self, found, error):
        self._set_busy(False)
        self.game_archive_path = found
        if error is None and found and self.game_cache_root.is_dir():
            self.game_cache_ready = True
            self.game_cache_state = "ready"
            self.source_archive.set(str(found))
            self.source_mode.set("game")
            self.status.set(self.t("cache_ready"))
            if self._start_selected:
                self._schedule_scan()
            return
        self.game_cache_ready = False
        self.game_cache_state = "failed"
        if error:
            messagebox.showwarning(APP_NAME, error)
        elif self._start_selected:
            messagebox.showinfo(APP_NAME, self.t("game_not_found"))
        # Keep the game source selected. A mod archive must only be chosen
        # after the user explicitly switches to the mod source and browses for it.
        self.source_mode.set("game")
        self.source_archive.set("")
        self.status.set(self.t("game_not_found"))

    def _source_mode_changed(self):
        self.scan_token += 1
        self.scan_root = None
        self.apply_btn.configure(state="disabled")
        self._clear_results()
        old_temp = getattr(self, "_scan_temp", None)
        if old_temp:
            shutil.rmtree(old_temp, ignore_errors=True)
            self._scan_temp = None
        if self.source_mode.get() == "game":
            if self.game_cache_ready:
                self.source_archive.set(str(self.game_archive_path))
                self._schedule_scan()
            elif self.game_cache_state == "loading":
                self.status.set(self.t("cache_preparing"))
            else:
                self.status.set(self.t("game_not_found"))
        else:
            self.source_archive.set("")
            self.status.set(self.t("no_archive"))

    def _browse_source(self):
        p = filedialog.askopenfilename(title=self.t("manual_source"), filetypes=[("BA2 archives", "*.ba2")])
        if p:
            if Path(p).suffix.casefold() != ".ba2":
                messagebox.showerror(APP_NAME, self.t("invalid_ba2"))
                return
            self.source_archive.set(p)
            self._schedule_scan()


    def _clear_results(self):
        self.scan_result = {"lowered": {}, "quick": {}}
        self.lower_vars.clear()
        self.quick_vars.clear()
        for container in (self.lower_container, self.quick_container):
            for child in container.winfo_children():
                child.destroy()

    def _schedule_scan(self):
        if self.busy:
            return
        source = self.source_archive.get().strip()
        if not source:
            return
        if Path(source).suffix.casefold() != ".ba2":
            messagebox.showerror(APP_NAME, self.t("invalid_ba2"))
            return
        if self.source_mode.get() == "game":
            if not self.game_cache_ready:
                self.status.set(self.t("cache_preparing"))
                return
        else:
            archive2 = self._find_archive2()
            if not archive2:
                messagebox.showwarning(APP_NAME, self.t("archive_missing"))
                return
            self._archive2_cached = archive2
        self.scan_token += 1
        token = self.scan_token
        old_temp = getattr(self, "_scan_temp", None)
        if old_temp:
            shutil.rmtree(old_temp, ignore_errors=True)
            self._scan_temp = None
        self.scan_root = None
        self.status.set(self.t("scanning"))
        self.apply_btn.configure(state="disabled")
        self._clear_results()
        self._set_busy(True, indeterminate=True)
        source_mode = self.source_mode.get()
        threading.Thread(target=self._scan_worker, args=(source, token, source_mode), daemon=True).start()

    def _find_archive2(self):
        found = self.archive2_path()
        if found:
            return found
        selected = filedialog.askopenfilename(
            title=self.t("archive2_title"),
            filetypes=[("Archive2", "Archive2.exe"), ("Executable", "*.exe")],
        )
        if selected:
            return Path(selected)
        return None

    def _archive2_run(self, args):
        exe = getattr(self, "_archive2_cached", None) or self.archive2_path()
        if not exe or not Path(exe).is_file():
            raise RuntimeError(self.t("archive_missing"))
        exe = Path(exe)
        startupinfo = None
        creationflags = 0
        if os.name == "nt":
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            startupinfo.wShowWindow = 0
            creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
        try:
            proc = subprocess.run(
                [str(exe), *map(str, args)], cwd=str(exe.parent),
                capture_output=True, text=True, errors="replace",
                startupinfo=startupinfo, creationflags=creationflags, timeout=1800
            )
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError(self.t("archive2_timeout")) from exc
        if proc.returncode != 0:
            detail = (proc.stdout + "\n" + proc.stderr).strip()
            raise RuntimeError(self.t("archive2_error", code=proc.returncode, detail=detail[-3000:]))
        return proc.stdout + "\n" + proc.stderr

    def _extract(self, archive, destination):
        archive = Path(archive)
        if not archive.is_file() or archive.suffix.casefold() != ".ba2":
            raise RuntimeError(self.t("invalid_ba2") + f"\n{archive}")
        destination.mkdir(parents=True, exist_ok=True)
        self._archive2_run([str(archive), f"-e={destination}", "-quiet"])

    def _merge_missing_game_weapon_folders(self, mod_root, game_root):
        added = 0
        donor_names = set(LOWERED_MAP) | set(QUICK_MAP)
        for folder in self._discover_weapon_dirs(game_root):
            if not any(self._capabilities(folder)):
                continue
            rel = folder.relative_to(game_root)
            target = mod_root / rel
            if not target.is_dir():
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copytree(folder, target, copy_function=shutil.copyfile)
                added += 1
                continue
            target_files = {p.name.casefold() for p in target.iterdir() if p.is_file()}
            copied = False
            for donor_name in donor_names:
                source_file = folder / donor_name
                if source_file.is_file() and donor_name not in target_files:
                    shutil.copyfile(source_file, target / source_file.name)
                    copied = True
            if copied:
                added += 1
        return added

    def _discover_weapon_dirs(self, root):
        found = []
        for p in root.rglob("animations"):
            if not p.is_dir():
                continue
            rel = [part.casefold() for part in p.relative_to(root).parts]
            if len(rel) < 2 or rel[-2] != "_1stperson" or rel[-1] != "animations":
                continue
            for child in p.iterdir():
                if child.is_dir():
                    found.append(child)
        return sorted(set(found), key=lambda x: str(x).casefold())

    def _capabilities(self, folder):
        files = {p.name.casefold() for p in folder.iterdir() if p.is_file()}
        return any(s in files for s in LOWERED_MAP), any(s in files for s in QUICK_MAP)

    def _populate_list(self, kind):
        container = self.lower_container if kind == "lowered" else self.quick_container
        variables = self.lower_vars if kind == "lowered" else self.quick_vars
        previous = {name: var.get() for name, var in variables.items()}
        for child in container.winfo_children():
            child.destroy()
        variables.clear()
        groups = self.scan_result[kind]
        if not groups:
            ttk.Label(container, text=self.t("no_folders"), foreground="#777").pack(anchor="w", pady=4)
            self._update_select_all_button()
            return
        for name in sorted(groups, key=str.casefold):
            var = tk.BooleanVar(value=previous.get(name, True))
            variables[name] = var
            ttk.Checkbutton(
                container, text=self.t("folder_count", name=name), variable=var,
                command=self._update_select_all_button
            ).pack(anchor="w", pady=0)
    def _select_all_tweaks(self):
        value = not all(v.get() for v in self.tweak_vars.values())
        for var in self.tweak_vars.values():
            var.set(value)
        self._update_select_all_tweaks_button()

    def _update_select_all_tweaks_button(self):
        all_selected = bool(self.tweak_vars) and all(v.get() for v in self.tweak_vars.values())
        self.select_all_tweaks_btn.configure(
            text=self.t("deselect_all_tweaks") if all_selected else self.t("select_all_tweaks")
        )


    def _scan_worker(self, source, token, source_mode):
        temp = None
        try:
            if source_mode == "game":
                if not self.game_cache_ready or not self.game_cache_root.is_dir():
                    raise RuntimeError(self.t("cache_preparing"))
                extracted = self.game_cache_root
            else:
                temp = self._new_temp_dir("scan_")
                self._set_status(self.t("extracting"))
                extracted = temp / "source"
                self._extract(source, extracted)
                if self.game_cache_ready and self.game_cache_root.is_dir():
                    self._set_status(self.t("merging_game"))
                    self._merge_missing_game_weapon_folders(extracted, self.game_cache_root)
            weapon_dirs = self._discover_weapon_dirs(extracted)
            lowered, quick = {}, {}
            for folder in weapon_dirs:
                has_lower, has_quick = self._capabilities(folder)
                if has_lower:
                    lowered.setdefault(folder.name, []).append(folder)
                if has_quick:
                    quick.setdefault(folder.name, []).append(folder)
            if token != self.scan_token:
                if temp:
                    shutil.rmtree(temp, ignore_errors=True)
                return
            self.scan_result = {"lowered": lowered, "quick": quick}
            self.scan_root = extracted
            self._scan_temp = temp
            self.root.after(0, lambda: self._scan_done(token))
        except Exception as exc:
            if temp:
                shutil.rmtree(temp, ignore_errors=True)
            self.root.after(0, lambda err=str(exc): self._failed(err, token))

    def _scan_done(self, token):
        if token != self.scan_token:
            return
        self._clear_log_queue()
        self._populate_list("lowered")
        self._populate_list("quick")
        if self._pending_preset:
            data = self._pending_preset
            for kind, variables in (("lowered", self.lower_vars), ("quick", self.quick_vars)):
                for key, var in variables.items():
                    var.set(bool(data.get(kind, {}).get(key, True)))
            self._pending_preset = None
        self._apply_start_preset_after_scan()
        self._update_select_all_button()
        self.status.set(self.t("scan_complete"))
        self.apply_btn.configure(state="normal")
        self._set_busy(False)

    def _failed(self, error, token=None):
        if token is not None and token != self.scan_token:
            return
        self._clear_log_queue()
        self._set_busy(False)
        self.status.set(self.t("error"))
        messagebox.showerror(self.t("error"), error)

    def _set_busy(self, busy, indeterminate=False):
        self.busy = busy
        if busy:
            self.apply_btn.configure(state="disabled")
            self.source_button.configure(state="disabled")
            self.progress.set(0)
            self.progress_percent.set("0%")
            self._set_progress_mode_ui(indeterminate)
            if not getattr(self, "progress_window", None) or not self.progress_window.winfo_exists():
                win = tk.Toplevel(self.root)
                self.progress_window = win
                win.title(APP_NAME)
                win.configure(bg="#121111")
                win.resizable(False, False)
                win.transient(self.root)
                win.protocol("WM_DELETE_WINDOW", lambda: None)
                body = ttk.Frame(win, padding=18)
                body.pack(fill="both", expand=True)
                self.progress_title = ttk.Label(body, text=self.t("working"), font=("Segoe UI Semibold", 11))
                self.progress_title.pack(anchor="w", pady=(0, 10))
                self.progress_detail = ttk.Label(body, text=self.status.get(), wraplength=330)
                self.progress_detail.pack(anchor="w", pady=(0, 10))
                progress_row = ttk.Frame(body)
                progress_row.pack(fill="x")
                self.modal_progress = ttk.Progressbar(progress_row, variable=self.progress, maximum=100, length=300)
                self.modal_progress.pack(side="left", fill="x", expand=True)
                self.modal_percent_label = ttk.Label(progress_row, text="..." if indeterminate else "0%", width=5, anchor="e")
                self.modal_percent_label.pack(side="right", padx=(8, 0))
                if indeterminate:
                    self.modal_progress.configure(mode="indeterminate")
                    self.modal_progress.start(12)
                win.update_idletasks()
                x = self.root.winfo_rootx() + max(0, (self.root.winfo_width() - win.winfo_width()) // 2)
                y = self.root.winfo_rooty() + max(0, (self.root.winfo_height() - win.winfo_height()) // 2)
                win.geometry(f"+{x}+{y}")
                win.grab_set()
        else:
            self._set_progress_mode_ui(False)
            self.source_button.configure(state="normal")
            self.apply_btn.configure(state="normal" if self.scan_root else "disabled")
            win = getattr(self, "progress_window", None)
            if win and win.winfo_exists():
                try:
                    win.grab_release()
                except tk.TclError:
                    pass
                win.destroy()
            self.progress_window = None
            self.modal_progress = None
            self.modal_percent_label = None

    def _clear_log_queue(self):
        while True:
            try:
                self.log_queue.get_nowait()
            except queue.Empty:
                break

    def _set_status(self, value):
        self.log_queue.put(("status", value))

    def _set_progress(self, value):
        try:
            normalized = max(0.0, min(100.0, float(value)))
        except (TypeError, ValueError):
            normalized = 0.0
        self.log_queue.put(("progress", normalized))

    def _set_progress_mode(self, indeterminate):
        self.log_queue.put(("progress_mode", bool(indeterminate)))

    def _set_progress_mode_ui(self, indeterminate):
        self._progress_indeterminate = bool(indeterminate)
        label = "..." if indeterminate else f"{int(round(max(0.0, min(100.0, self.progress.get()))))}%"
        if hasattr(self, "progress_percent"):
            self.progress_percent.set(label)
        if hasattr(self, "modal_percent_label") and self.modal_percent_label:
            try:
                self.modal_percent_label.configure(text=label)
            except tk.TclError:
                pass
        bars = [getattr(self, "progressbar", None), getattr(self, "modal_progress", None)]
        for bar in bars:
            if not bar:
                continue
            try:
                if indeterminate:
                    bar.configure(mode="indeterminate")
                    bar.start(12)
                else:
                    bar.stop()
                    bar.configure(mode="determinate")
            except tk.TclError:
                pass

    def _poll_queue(self):
        try:
            while True:
                kind, value = self.log_queue.get_nowait()
                if kind == "status":
                    self.status.set(value)
                    win = getattr(self, "progress_window", None)
                    if win and win.winfo_exists():
                        self.progress_detail.configure(text=value)
                elif kind == "progress":
                    value = max(0.0, min(100.0, float(value)))
                    self.progress.set(value)
                    label = "..." if self._progress_indeterminate else f"{int(round(value))}%"
                    self.progress_percent.set(label)
                    modal_label = getattr(self, "modal_percent_label", None)
                    if modal_label and modal_label.winfo_exists():
                        modal_label.configure(text=label)
                elif kind == "progress_mode":
                    self._set_progress_mode_ui(value)
        except queue.Empty:
            pass
        self.root.after(150, self._poll_queue)

    def _copy_tree(self, source, destination):
        shutil.copytree(
            source, destination, dirs_exist_ok=True,
            copy_function=shutil.copyfile
        )

    def _toggle_gunbehavior(self):
        enabled = self.gunbehavior_enabled.get()
        choice = self.gunbehavior_choice.get()
        lower_blocked = enabled and choice in ("lowered", "complete")
        quick_blocked = enabled and choice in ("quick", "complete")
        self.tabs.tab(self.lower_tab, state="disabled" if lower_blocked else "normal")
        self.tabs.tab(self.quick_tab, state="disabled" if quick_blocked else "normal")
        self.gunbehavior_note.configure(text=self._gunbehavior_note_text())
        selected = self.tabs.select()
        if selected and self.tabs.tab(selected, "state") == "disabled":
            for tab in (self.lower_tab, self.quick_tab):
                if self.tabs.tab(tab, "state") == "normal":
                    self.tabs.select(tab)
                    break
        self._update_select_all_button()

    def _resource_path(self, *parts):
        return app_dir().joinpath("Resources", *parts)

    def apply(self):
        if self.busy or not self.scan_root:
            return
        if self.gunbehavior_enabled.get():
            gb_name = {
                "lowered": "HunterStyle_GunBehavior_Lowered.hkx",
                "quick": "HunterStyle_GunBehavior_QuickDraw.hkx",
                "complete": "HunterStyle_GunBehavior_Complete.hkx",
            }[self.gunbehavior_choice.get()]
            gb_file = self._resource_path("GunBehavior", gb_name)
            if not gb_file.is_file():
                messagebox.showerror(self.t("error"), self.t("missing_gunbehavior", path=gb_file))
                return
            lower = set() if self.gunbehavior_choice.get() in ("lowered", "complete") else {n for n, v in self.lower_vars.items() if v.get()}
            quick = set() if self.gunbehavior_choice.get() in ("quick", "complete") else {n for n, v in self.quick_vars.items() if v.get()}
        else:
            lower = {n for n, v in self.lower_vars.items() if v.get()}
            quick = {n for n, v in self.quick_vars.items() if v.get()}
        tweak_archives = []
        for name, var in self.tweak_vars.items():
            if var.get():
                path = self._resource_path("Tweaks", name + ".ba2")
                if not path.is_file():
                    messagebox.showerror(self.t("error"), self.t("missing_tweaks", path=path))
                    return
                tweak_archives.append(str(path))
        if not lower and not quick and not tweak_archives and not self.gunbehavior_enabled.get():
            messagebox.showwarning(APP_NAME, self.t("select_work"))
            return
        keep_original_mod = self.source_mode.get() == "mod"
        self._set_busy(True)
        threading.Thread(
            target=self._apply_worker,
            args=(lower, quick, keep_original_mod, tweak_archives, self.gunbehavior_enabled.get(), self.gunbehavior_choice.get()),
            daemon=True
        ).start()

    def _apply_worker(self, lower_selected, quick_selected, keep_original_mod, tweak_archives, replace_gunbehavior, gunbehavior_choice):
        work = self._new_temp_dir("build_")
        try:
            self._set_progress(2)
            self._set_status(self.t("preparing_files"))
            if keep_original_mod:
                self._set_status(self.t("preparing_files"))
                stage = self.scan_root
            else:
                stage = work / "stage"
                stage.mkdir()
            chosen = {}
            for name in lower_selected:
                for folder in self.scan_result["lowered"].get(name, []):
                    chosen.setdefault(str(folder), {"folder": folder, "scripts": set()})["scripts"].add("lowered")
            for name in quick_selected:
                for folder in self.scan_result["quick"].get(name, []):
                    chosen.setdefault(str(folder), {"folder": folder, "scripts": set()})["scripts"].add("quick")

            self._set_status(self.t("processing_animations"))
            self._set_progress(5)
            total = max(1, len(chosen))
            for i, item_data in enumerate(chosen.values(), 1):
                folder = item_data["folder"]
                scripts = item_data["scripts"]
                rel = folder.relative_to(self.scan_root)
                out_folder = stage / rel
                if not keep_original_mod:
                    self._copy_tree(folder, out_folder)
                else:
                    out_folder.mkdir(parents=True, exist_ok=True)
                generated = set()
                files = {p.name.casefold(): p for p in folder.iterdir() if p.is_file()}
                if "lowered" in scripts:
                    for donor_name, targets in LOWERED_MAP.items():
                        donor = files.get(donor_name)
                        if donor:
                            for target in targets:
                                shutil.copyfile(donor, out_folder / target)
                                generated.add(target.casefold())
                if "quick" in scripts:
                    for donor_name, targets in QUICK_MAP.items():
                        donor = files.get(donor_name)
                        if donor:
                            for target in targets:
                                shutil.copyfile(donor, out_folder / target)
                                generated.add(target.casefold())
                if not keep_original_mod:
                    for item in out_folder.iterdir():
                        if item.is_file() and item.suffix.casefold() == ".hkx" and item.name.casefold() not in generated:
                            item.unlink()
                self._set_progress(min(60.0, 5.0 + 55.0 * i / total))

            if not chosen:
                self._set_progress(60)

            if replace_gunbehavior:
                self._set_status(self.t("applying_setup"))
                self._set_progress(62)
                gb_name = {
                    "lowered": "HunterStyle_GunBehavior_Lowered.hkx",
                    "quick": "HunterStyle_GunBehavior_QuickDraw.hkx",
                    "complete": "HunterStyle_GunBehavior_Complete.hkx",
                }[gunbehavior_choice]
                gb_source = self._resource_path("GunBehavior", gb_name)
                gb_target = stage / "meshes" / "actors" / "character" / "_1stperson" / "behaviors" / "gunbehavior.hkx"
                gb_target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(gb_source, gb_target)

            for index, tweak_archive in enumerate(tweak_archives):
                self._set_status(self.t("extracting_tweak") + f" ({Path(tweak_archive).stem})")
                tweaks_dir = work / f"tweaks_{index}"
                self._set_progress_mode(True)
                try:
                    self._extract(tweak_archive, tweaks_dir)
                finally:
                    self._set_progress_mode(False)
                self._set_status(self.t("integrating_tweak"))
                self._copy_tree(tweaks_dir, stage)
                self._set_progress(min(77.0, 65.0 + 12.0 * (index + 1) / max(1, len(tweak_archives))))

            if not any(p.is_file() for p in stage.rglob("*")):
                raise RuntimeError(self.t("empty"))

            labels = []
            if replace_gunbehavior:
                labels.append({
                    "lowered": "GunBehavior_Lowered",
                    "quick": "GunBehavior_QuickDraw",
                    "complete": "GunBehavior_Complete",
                }[gunbehavior_choice])
            if lower_selected:
                labels.append("LoweredWeapons")
            if quick_selected:
                labels.append("QuickDraw")
            if tweak_archives:
                labels.append("Tweaks")
            if not labels:
                labels.append("Tweaks")
            out_dir = app_dir() / "Output"
            out_dir.mkdir(exist_ok=True)
            base = "HunterStyle"
            output = out_dir / (base + ".ba2")
            suffix = 2
            while output.exists():
                output = out_dir / f"{base}_{suffix}.ba2"
                suffix += 1
            self._set_status(self.t("building"))
            self._set_progress(80)
            self._set_progress_mode(True)
            try:
                self._archive2_run([
                    str(stage), "-format=General", "-compression=Default",
                    f"-create={output}", f"-root={stage}", "-quiet"
                ])
            finally:
                self._set_progress_mode(False)
            self._set_progress(95)
            if not output.is_file() or output.stat().st_size < 24:
                raise RuntimeError("Archive2 did not create a valid output archive.")
            self._set_status(self.t("archive_version"))
            self._set_progress(97)
            with output.open("r+b") as archive_file:
                header = archive_file.read(24)
                version = int.from_bytes(header[4:8], "little")
                file_count = int.from_bytes(header[12:16], "little")
                name_table_offset = int.from_bytes(header[16:24], "little")
                if header[:4] != b"BTDX" or header[8:12] != b"GNRL" or file_count < 1:
                    raise RuntimeError(
                        f"Archive2 output is not a valid General BA2. "
                        f"Signature: {header[:12]!r}; files: {file_count}."
                    )
                if name_table_offset < 24 or name_table_offset >= output.stat().st_size:
                    raise RuntimeError("Archive2 produced an invalid BA2 name-table offset.")
                if version in (7, 8):
                    archive_file.seek(4)
                    archive_file.write((1).to_bytes(4, "little"))
                elif version != 1:
                    raise RuntimeError(
                        f"Unsupported BA2 version {version}. Fallout 76 requires version 1."
                    )
            with output.open("rb") as archive_file:
                verified = archive_file.read(24)
            if (
                verified[:4] != b"BTDX"
                or verified[8:12] != b"GNRL"
                or int.from_bytes(verified[4:8], "little") != 1
            ):
                raise RuntimeError("Could not convert the BA2 header to Fallout 76 version 1.")
            self._set_progress(100)
            self.root.after(0, lambda: self._build_done(output))
        except Exception as exc:
            self.root.after(0, lambda err=str(exc): self._failed(err))
        finally:
            shutil.rmtree(work, ignore_errors=True)

    def _refresh_presets(self):
        self.preset_dir.mkdir(parents=True, exist_ok=True)
        names = sorted(p.stem for p in self.preset_dir.glob("*.json"))
        self.preset_combo["values"] = names
        if names and self.preset_combo.get() not in names:
            self.preset_combo.set(names[0])

    def _preset_data(self):
        return {
            "version": 1,
            "source_mode": self.source_mode.get(),
            "source_archive": self.source_archive.get(),
            "lowered": {k: v.get() for k, v in self.lower_vars.items()},
            "quick": {k: v.get() for k, v in self.quick_vars.items()},
            "tweaks": {k: v.get() for k, v in self.tweak_vars.items()},
            "gunbehavior_enabled": self.gunbehavior_enabled.get(),
            "gunbehavior_choice": self.gunbehavior_choice.get(),
        }

    def save_preset(self):
        name = simpledialog.askstring(self.t("preset_save"), self.t("preset_name"), parent=self.root)
        if not name:
            return
        name = re.sub(r"[^A-Za-z0-9 _.-]", "", name).strip(" .")
        if not name:
            return
        path = self.preset_dir / (name + ".json")
        try:
            self.preset_dir.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(self._preset_data(), ensure_ascii=False, indent=2), encoding="utf-8")
            self._refresh_presets()
            self.preset_combo.set(name)
            self.status.set(self.t("preset_saved", name=name))
        except Exception as exc:
            messagebox.showerror(self.t("error"), str(exc))

    def load_preset(self):
        name = self.preset_combo.get()
        if not name:
            return
        try:
            data = json.loads((self.preset_dir / (name + ".json")).read_text(encoding="utf-8"))
            self.source_mode.set(data.get("source_mode", "game"))
            source = data.get("source_archive", "")
            if self.source_mode.get() == "mod":
                if source and Path(source).is_file():
                    self.source_archive.set(source)
                    self._pending_preset = data
                    self._schedule_scan()
                else:
                    self.source_archive.set("")
            elif self.source_mode.get() == "game":
                self._pending_preset = data
                if self.game_cache_ready:
                    self.source_archive.set(str(self.game_archive_path))
                    self._schedule_scan()
                elif self.game_cache_state == "loading":
                    self.status.set(self.t("cache_preparing"))
                else:
                    messagebox.showwarning(APP_NAME, self.t("game_not_found"))
            for key, var in self.tweak_vars.items():
                var.set(bool(data.get("tweaks", {}).get(key, False)))
            self.gunbehavior_enabled.set(bool(data.get("gunbehavior_enabled", False)))
            self.gunbehavior_choice.set(data.get("gunbehavior_choice", "complete"))
            for kind, variables in (("lowered", self.lower_vars), ("quick", self.quick_vars)):
                for key, var in variables.items():
                    var.set(bool(data.get(kind, {}).get(key, True)))
            self._toggle_gunbehavior()
        except Exception as exc:
            messagebox.showerror(self.t("error"), str(exc))

    def delete_preset(self):
        name = self.preset_combo.get()
        if not name:
            return
        path = self.preset_dir / (name + ".json")
        if messagebox.askyesno(self.t("preset_delete"), f"{self.t('preset_delete')} '{name}'?"):
            try:
                path.unlink(missing_ok=True)
                self._refresh_presets()
            except Exception as exc:
                messagebox.showerror(self.t("error"), str(exc))

    def _build_done(self, output):
        self._clear_log_queue()
        self.progress.set(100)
        self._set_busy(False)
        self.status.set(self.t("done_status", name=output.name))
        messagebox.showinfo(self.t("output"), self.t("done", path=output))

def main():
    root = tk.Tk()
    try:
        ttk.Style().theme_use("clam")
    except Exception:
        pass
    Hunt76App(root)
    root.mainloop()

if __name__ == "__main__":
    main()
