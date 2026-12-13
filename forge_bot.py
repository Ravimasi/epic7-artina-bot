"""
Epic Seven - "Evoluindo Artina" forge minigame bot.

  python gui.py                  open the window (what the .exe runs)
  python forge_bot.py run        start the bot in the console   (F11 = pause/resume, F12 = stop)
  python forge_bot.py status     read the game once and print what the bot sees

How it works
  * Reads the game window directly (works even if other windows cover it).
  * Clicks are sent straight to the game window: your mouse is NOT moved.
  * It never presses Esc or the back arrow (those leave the minigame).
  * The game window must stay open (not minimized).
"""
import argparse, asyncio, ctypes, ctypes.wintypes as wt, json, os, re, sys, time, unicodedata

import cv2, numpy as np
from pynput import keyboard

# Folder for config.json / state.json: next to the .exe when packaged, else next to this script
HERE = os.path.dirname(sys.executable if getattr(sys, "frozen", False) else os.path.abspath(__file__))
CFG_PATH = os.path.join(HERE, "config.json")
STATE_PATH = os.path.join(HERE, "state.json")
LOG_DIR = os.path.join(HERE, "logs")

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    ctypes.windll.user32.SetProcessDPIAware()
user32, gdi32 = ctypes.windll.user32, ctypes.windll.gdi32

# --------------------------------------------------------------------------- settings
DEFAULT_CFG = {
    "window_title": "Epic Seven",
    "sell_at_percent": 75,        # sell when the stash is this full
    "sell_every_min": 1,          # also sell every N minutes; 0 = off. Each item sold fills ~3% of the
                                  # Fever bar and anything past 100% is wasted, so small frequent sales
                                  # give more Fevers than one big sale at 75%
    "daily_reset_hour": 7,        # Pedido (Entrega Diária) resets at 07:00, PC local time
    "pedido_every_s": 300,        # how often to look at Pedido while today's isn't finished
    "melhoria_every_s": 120,      # how often to look for affordable upgrades
    "challenge_timeout_s": 600,   # longest a Desafiar challenge is expected to take
    "loop_delay_s": 1.0,
    "language": "pt",             # "pt" = game in Português (Brasil), "en" = game in English
    "dark_mode": False,
    "features": {"fever": True, "sell": True, "mission": True, "desafiar": True, "pedido": True, "melhoria": True},
}

# Screen layout: fractions of the game's client area (measured on the live game, 1543x868).
L = {
    "stash_text":  [0.6527, 0.8548, 0.7604, 0.9013],   # "170/290"
    "quest_text":  [0.8420, 0.2045, 0.9138, 0.2509],   # "33/35"
    "quest_title": [0.8200, 0.1150, 0.9750, 0.1650],   # "Venda 10 Equipamento(s)"
    "silver_text": [0.8500, 0.0250, 0.9250, 0.0750],   # "55.78M"
    "dots":        [[0.4718, 0.2120], [0.4906, 0.2120], [0.5094, 0.2120], [0.5282, 0.2120]],
    # Fever
    "fever_btn":   [0.806, 0.918],
    "fever_label": [0.778, 0.94, 0.835, 0.97],   # "FEVER" text: bright orange only at 100% (faded below)
    "fever_ring":  [0.828, 0.86, 0.842, 0.925],  # lower-right of the progress ring: red only when full
    "fire_edge":   [0.0, 0.965, 0.35, 1.0],      # fire along the screen bottom = Fever running
    "fire_avatar": [0.24, 0.54, 0.31, 0.64],     # Artina's portrait on fire = Fever running
    # Buttons on the forge screen
    "stash_btn":   [0.693, 0.870],
    "quest_btn":   [0.872, 0.170],
    "pedido_btn":  [0.056, 0.790],
    "melhoria_btn": [0.053, 0.645],
    "desafiar_btn": [0.500, 0.182],
    # Popups
    "fechar":      [0.500, 0.963],               # "Fechar." under most popups
    "fechar_area": [0.40, 0.935, 0.60, 0.99],
    "outside":     [0.200, 0.250],               # empty spot above the Melhoria panel (closes it)
    "vender_btn":  [0.500, 0.864],               # "Vender em lote"
    "vender_area": [0.39, 0.83, 0.61, 0.90],
    "diaria_tab":  [0.398, 0.165],
    "pedido_cards_x": [0.1905, 0.3558, 0.5204, 0.6850, 0.8496],
    "pedido_btn_y": 0.498, "pedido_check_y": [0.650, 0.680],   # green tick on the reward = done
    "melhoria_cards_x": [0.116, 0.2916, 0.4679, 0.6436, 0.8192],
    "melhoria_btn_y": [0.840, 0.905],
    "melhoria_title": [0.40, 0.375, 0.60, 0.425],
    "melhoria_titles": [0.03, 0.51, 0.99, 0.555],   # row of upgrade names (to notice the end of the list)
    "melhoria_scroll_at": [0.50, 0.60],              # where the mouse wheel scrolls the upgrade list
    "desafio_btn": [0.500, 0.878],
    "desafio_area": [0.40, 0.850, 0.60, 0.905],
}

# Words the bot looks for on screen, per game language. Matching ignores case, accents and
# spaces, and is by substring, so OCR slips like "Seli Ali" for "Sell All" still match "sel".
GAME_WORDS = {
    "pt": {"close": ["Fechar"], "sell": ["Vender"], "upgrade": ["Melhoria"], "sell_mission": ["vend"],
           "locked": ["desbloq", "nv"], "confirm": ["Confirmar", "Entregar", "Concluir", "OK"],
           "forge_btn": ["artina", "evoluindo", "artena", "idle"]},
    # "Deliver" is NOT a confirm word in English: every Request card says "Delivery Reward"
    "en": {"close": ["close"], "sell": ["sel"], "upgrade": ["Upgrade", "Upgrad"], "sell_mission": ["sell", "seli"],
           "locked": ["unlock", "lv"], "confirm": ["Confirm", "OK", "Yes"],
           "forge_btn": ["artena", "idle", "forge", "artina"]},
}
LANG = "pt"

def set_language(lang):
    global LANG, _engine
    if lang in GAME_WORDS and lang != LANG:
        LANG = lang; _engine = None                 # pick the OCR engine for the new language

def W(key): return GAME_WORDS[LANG][key]

def tr(pt, en):
    """Message in the bot's language."""
    return en if LANG == "en" else pt

LOG_SINKS = []          # the window registers a function(hh:mm:ss, message) here

def log(msg, ui=True):
    """ui=False: console + log file only (periodic status lines)."""
    t = time.strftime("%H:%M:%S")
    if sys.stdout:                                   # no console in the windowed .exe
        try: print(f"[{t}] {msg}", flush=True)
        except Exception: pass
    try:
        os.makedirs(LOG_DIR, exist_ok=True)
        with open(os.path.join(LOG_DIR, time.strftime("%Y-%m-%d") + ".txt"), "a", encoding="utf-8") as f:
            f.write(f"[{t}] {msg}\n")
    except OSError:
        pass
    if ui:
        for sink in LOG_SINKS:
            try: sink(t, msg)
            except Exception: pass

def load_cfg():
    cfg = json.loads(json.dumps(DEFAULT_CFG))
    if os.path.exists(CFG_PATH):
        try:
            with open(CFG_PATH, encoding="utf-8") as f: user = json.load(f)
        except (OSError, ValueError):
            user = {}
        for k, v in user.items():
            if k == "features" and isinstance(v, dict):
                cfg["features"].update({fk: bool(fv) for fk, fv in v.items() if fk in cfg["features"]})
            elif k in DEFAULT_CFG:
                cfg[k] = v
    save_cfg(cfg)
    set_language(cfg["language"])
    return cfg

def save_cfg(cfg):
    try:
        with open(CFG_PATH, "w", encoding="utf-8") as f: json.dump(cfg, f, indent=2)
    except OSError:
        pass

# What the bot currently sees, for the window (updated by the run loop)
STATUS = {"state": "stopped", "window": "", "stash": None, "capacity": None, "fever": "",
          "quest": None, "quest_title": "", "dots": None, "silver": None, "next_pedido": 0.0, "started": 0.0}

# Today's counters, kept in state.json so a restart on the same day keeps them
STATS = {"date": "", "vendas": 0, "fevers": 0, "missoes": 0, "melhorias": 0}

def _stats_today():
    today = time.strftime("%Y-%m-%d")
    if STATS["date"] != today:
        saved = load_state().get("stats", {})
        if saved.get("date") == today: STATS.update(saved)
        else: STATS.update({"date": today, "vendas": 0, "fevers": 0, "missoes": 0, "melhorias": 0})
    return STATS

def bump(key, n=1):
    _stats_today()[key] += n
    st = load_state(); st["stats"] = dict(STATS); save_state(st)

def load_state():
    try:
        with open(STATE_PATH, encoding="utf-8") as f: return json.load(f)
    except (OSError, ValueError):
        return {}

def save_state(state):
    with open(STATE_PATH, "w", encoding="utf-8") as f: json.dump(state, f, indent=2)

def next_reset(cfg, now=None):
    now = now or time.time(); lt = time.localtime(now)
    reset = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, cfg["daily_reset_hour"], 0, 0, 0, 0, -1))
    reset += 300                 # 5 min late on purpose: at 07:00:01 the game may not have reset yet
    return reset if reset > now else reset + 86400

# --------------------------------------------------------------------------- OCR (built into Windows)
from winsdk.windows.media.ocr import OcrEngine
from winsdk.windows.graphics.imaging import SoftwareBitmap, BitmapPixelFormat, BitmapAlphaMode
from winsdk.windows.storage.streams import DataWriter
from winsdk.windows.globalization import Language

_engine = None
def _ocr_engine():
    global _engine
    if _engine is None:
        order = ("en-US", "en-GB", "pt-BR") if LANG == "en" else ("pt-BR", "en-US", "en-GB")
        for tag in order:
            try: _engine = OcrEngine.try_create_from_language(Language(tag))
            except Exception: _engine = None
            if _engine: break
        _engine = _engine or OcrEngine.try_create_from_user_profile_languages()
    return _engine

def _recognize(bgr, scale=3):
    big = cv2.resize(bgr, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    bgra = np.ascontiguousarray(cv2.cvtColor(big, cv2.COLOR_BGR2BGRA))
    h, w = bgra.shape[:2]
    dw = DataWriter(); dw.write_bytes(bgra.tobytes())
    bmp = SoftwareBitmap.create_copy_from_buffer(dw.detach_buffer(), BitmapPixelFormat.BGRA8, w, h, BitmapAlphaMode.PREMULTIPLIED)
    async def go(): return await _ocr_engine().recognize_async(bmp)
    return asyncio.run(go())

def ocr(bgr):
    if bgr is None or bgr.size == 0: return ""
    return _recognize(bgr).text.strip()

def norm(text):
    return re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKD", text.lower()))

def parse_ratio(text):
    m = re.search(r"(\d[\d.,]*)\s*/\s*(\d[\d.,]*)", text)
    if not m: return None
    a, b = (int(re.sub(r"\D", "", g) or 0) for g in m.groups())
    return (a, b) if b else None

def read_ratio(bgr):
    """Read an 'a/b' counter. The plain read sometimes turns 1 into 'I' and 0 into 'o',
    so if it fails, try a padded and a black/white version of the image."""
    raw = ocr(bgr)
    r = parse_ratio(raw)
    if r: return r, raw
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    variants = [cv2.copyMakeBorder(bgr, 20, 20, 40, 40, cv2.BORDER_REPLICATE)]
    for t in (130, 160):
        _, m = cv2.threshold(gray, t, 255, cv2.THRESH_BINARY)
        variants.append(cv2.cvtColor(m, cv2.COLOR_GRAY2BGR))
    for v in variants:
        r = parse_ratio(ocr(v))
        if r: return r, raw
    return None, raw

def parse_money(text):
    """'55.78M' -> 55780000, '434,000' -> 434000; None if unreadable."""
    t = text.upper().replace(" ", "")
    m = re.search(r"(\d+(?:[.,]\d+)*)([KMB]?)", t)
    if not m: return None
    num, suf = m.groups()
    try:
        if suf:
            parts = re.split(r"[.,]", num)              # '86.07' -> 86.07 ; '1,5' -> 1.5
            val = float(parts[0] + ("." + parts[1] if len(parts) > 1 else ""))
            return int(round(val * {"K": 1e3, "M": 1e6, "B": 1e9}[suf]))
        digits = re.sub(r"\D", "", num)
        return int(digits) if digits else None
    except (ValueError, IndexError):
        return None

_FIX = str.maketrans({"Z": "2", "O": "0", "S": "5", "I": "1", "L": "1", "|": "1", "D": "0", "Q": "0"})

def fix_digits(text):
    """OCR slips inside numbers: '44Z19M' -> '442.19M'. The game shows amounts with a K/M/B suffix
    as 'digits.2 digits', so a lost decimal point is put back."""
    t = text.upper().replace(" ", "")
    t = re.sub(r"(?<=[0-9])[^0-9A-Z.,]+(?=[0-9])", ".", t)     # '388·14M' -> '388.14M'
    t = re.sub(r"[.,]{2,}", ".", t)                            # '55..78M' -> '55.78M'
    m = re.search(r"([0-9ZOSILDQ|][0-9ZOSILDQ|.,]*)([KMB]?)", t)
    if not m: return t
    num, suf = m.group(1).translate(_FIX), m.group(2)
    if suf and not re.search(r"[.,]", num) and len(num) >= 3:
        num = num[:-2] + "." + num[-2:]
    return num + suf

def read_money(bgr):
    """Read a silver amount robustly. Reads the number at 4x, 3x and 2x size and in black/white;
    the value most readings agree on wins, the 4x reading breaks ties (it was right in every test,
    e.g. '366.74M' where 3x read '*66.74M' and '442,19M' where 3x read '44Z19M')."""
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    texts = [_recognize(bgr, 4).text, _recognize(bgr, 3).text, _recognize(bgr, 2).text]
    for t in (160, 130):
        _, m = cv2.threshold(gray, t, 255, cv2.THRESH_BINARY)
        texts.append(ocr(cv2.cvtColor(m, cv2.COLOR_GRAY2BGR)))
    raw = texts[1].strip()
    # a symbol or letter right before the number ('*66.74M', 'h87.69M') is a misread first digit:
    # leave those readings out unless every reading has it
    clean = [t for t in texts if t.strip() and re.match(r"\s*\d", t)]
    fixed = [fix_digits(t) for t in (clean or texts)]
    # readings that kept their K/M/B suffix come first: a lost suffix is the usual misread
    vals = [parse_money(t) for t in fixed if re.search(r"\d[KMB]$", t)]
    vals = [v for v in vals if v and v < 10 ** 12] or \
           [v for v in (parse_money(t) for t in fixed) if v and v < 10 ** 12]
    if not vals: return None, raw
    first = parse_money(fixed[0])
    return max(set(vals), key=lambda v: (vals.count(v), v == first)), raw

# --------------------------------------------------------------------------- game window
class Frame:
    def __init__(self, img): self.img = img; self.h, self.w = img.shape[:2]
    def crop(self, r):
        return self.img[int(r[1] * self.h):int(r[3] * self.h), int(r[0] * self.w):int(r[2] * self.w)]
    def fire(self, r):       # share of bright orange "fire" pixels in an area
        hsv = cv2.cvtColor(self.crop(r), cv2.COLOR_BGR2HSV)
        return float(((hsv[:, :, 0] < 30) & (hsv[:, :, 1] > 150) & (hsv[:, :, 2] > 200)).mean())
    def green_at(self, p, d=0.004):
        x, y = int(p[0] * self.w), int(p[1] * self.h); k = max(2, int(d * self.w))
        b, g, r = self.img[y - k:y + k, x - k:x + k].reshape(-1, 3).mean(axis=0)
        return g > 100 and g > r + 30 and g > b + 30
    def orange_share(self, r):  # bright orange/yellow pixels
        hsv = cv2.cvtColor(self.crop(r), cv2.COLOR_BGR2HSV)
        return float(((hsv[:, :, 0] < 35) & (hsv[:, :, 1] > 120) & (hsv[:, :, 2] > 200)).mean())
    def red_share(self, r):
        hsv = cv2.cvtColor(self.crop(r), cv2.COLOR_BGR2HSV)
        return float((((hsv[:, :, 0] < 12) | (hsv[:, :, 0] > 165)) & (hsv[:, :, 1] > 120) & (hsv[:, :, 2] > 120)).mean())
    def green_share(self, r):
        hsv = cv2.cvtColor(self.crop(r), cv2.COLOR_BGR2HSV)
        return float(((hsv[:, :, 0] > 35) & (hsv[:, :, 0] < 85) & (hsv[:, :, 1] > 120) & (hsv[:, :, 2] > 120)).mean())
    def saturation(self, r):
        return float(cv2.cvtColor(self.crop(r), cv2.COLOR_BGR2HSV)[:, :, 1].mean() / 255)

class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", wt.DWORD), ("biWidth", wt.LONG), ("biHeight", wt.LONG), ("biPlanes", wt.WORD),
                ("biBitCount", wt.WORD), ("biCompression", wt.DWORD), ("biSizeImage", wt.DWORD),
                ("biXPelsPerMeter", wt.LONG), ("biYPelsPerMeter", wt.LONG), ("biClrUsed", wt.DWORD), ("biClrImportant", wt.DWORD)]

class Game:
    def __init__(self, cfg): self.cfg = cfg

    def window(self):
        hwnd = user32.FindWindowW(None, self.cfg["window_title"])
        if not hwnd: raise RuntimeError(tr("Janela do Epic Seven não encontrada. O jogo está aberto?", "Epic Seven window not found. Is the game open?"))
        if user32.IsIconic(hwnd): raise RuntimeError(tr("O Epic Seven está minimizado. Restaure a janela (ela pode ficar atrás de outras).", "Epic Seven is minimized. Restore the window (it can stay behind others)."))
        r = wt.RECT(); user32.GetClientRect(hwnd, ctypes.byref(r))
        return hwnd, r.right, r.bottom

    def frame(self):
        hwnd, w, h = self.window()
        hdc = user32.GetDC(hwnd); mdc = gdi32.CreateCompatibleDC(hdc)
        bmp = gdi32.CreateCompatibleBitmap(hdc, w, h); gdi32.SelectObject(mdc, bmp)
        user32.PrintWindow(hwnd, mdc, 3)                     # client area, full render
        bi = BITMAPINFOHEADER(); bi.biSize = ctypes.sizeof(bi); bi.biWidth = w; bi.biHeight = -h
        bi.biPlanes = 1; bi.biBitCount = 32
        buf = ctypes.create_string_buffer(w * h * 4)
        gdi32.GetDIBits(mdc, bmp, 0, h, buf, ctypes.byref(bi), 0)
        gdi32.DeleteObject(bmp); gdi32.DeleteDC(mdc); user32.ReleaseDC(hwnd, hdc)
        return Frame(np.frombuffer(buf, np.uint8).reshape(h, w, 4)[:, :, :3].copy())

    def wheel(self, p, notches):
        """Mouse wheel over a point (negative = scroll right/down). Sent to the game window only."""
        hwnd, w, h = self.window()
        x, y = int(p[0] * w), int(p[1] * h)
        pt = wt.POINT(x, y); user32.ClientToScreen(hwnd, ctypes.byref(pt))     # wheel wants screen coords
        user32.PostMessageW(hwnd, 0x0200, 0, (y << 16) | x)
        step = -120 if notches < 0 else 120
        for _ in range(abs(notches)):
            user32.PostMessageW(hwnd, 0x020A, (step & 0xFFFF) << 16, ((pt.y & 0xFFFF) << 16) | (pt.x & 0xFFFF))
            time.sleep(0.05)

    def click(self, p):
        hwnd, w, h = self.window()
        x, y = int(p[0] * w), int(p[1] * h); lp = (y << 16) | x
        user32.PostMessageW(hwnd, 0x0200, 0, lp)            # mouse move
        user32.PostMessageW(hwnd, 0x0201, 1, lp)            # left down
        time.sleep(0.08)
        user32.PostMessageW(hwnd, 0x0202, 0, lp)            # left up

# --------------------------------------------------------------------------- reading the forge screen
def read_state(f):
    st = {}
    st["silver"], st["silver_raw"] = read_money(f.crop(L["silver_text"]))
    st["stash"], st["stash_raw"] = read_ratio(f.crop(L["stash_text"]))
    st["quest"], st["quest_raw"] = read_ratio(f.crop(L["quest_text"]))
    st["dots"] = [f.green_at(p) for p in L["dots"]]
    st["edge"], st["avatar"] = f.fire(L["fire_edge"]), f.fire(L["fire_avatar"])
    st["label"], st["ring"] = f.orange_share(L["fever_label"]), f.red_share(L["fever_ring"])
    st["fever_running"] = st["edge"] > 0.06 or st["avatar"] > 0.10
    # measured: full = label ~0.62 / ring ~0.22 ; 58% = 0.09 / 0.00 ; 0% = 0.00 / 0.00
    st["fever_full"] = st["label"] > 0.35 and st["ring"] > 0.10 and not st["fever_running"]
    st["home"] = st["stash"] is not None                 # stash counter visible = forge screen, no popup
    return st

def print_state(st):
    print(f"  on forge screen : {st['home']}")
    print(f"  stash           : {st['stash']}   (read '{st['stash_raw']}')")
    print(f"  silver          : {st['silver']}   (read '{st['silver_raw']}')")
    print(f"  mission         : {st['quest']}   (read '{st['quest_raw']}')")
    print(f"  challenge dots  : {''.join('G' if d else '.' for d in st['dots'])}  (G = green)")
    fever = "RUNNING" if st["fever_running"] else ("FULL - ready to press" if st["fever_full"] else "filling")
    print(f"  fever           : {fever}   (label {st['label']:.2f}, ring {st['ring']:.2f}, edge {st['edge']:.2f}, portrait {st['avatar']:.2f})")

# --------------------------------------------------------------------------- hotkeys / sleeping
class Control:
    stop = False; paused = False; running = False; _listener = None
    @classmethod
    def start(cls):
        """Global hotkeys F11 / F12 (started once)."""
        if cls._listener: return
        def on_press(k):
            if not cls.running: return
            if k == keyboard.Key.f12: cls.request_stop()
            elif k == keyboard.Key.f11: cls.set_paused(not cls.paused)
        cls._listener = keyboard.Listener(on_press=on_press, daemon=True); cls._listener.start()
    @classmethod
    def set_paused(cls, value):
        if cls.paused == value: return
        cls.paused = value
        log(tr("Pausado (F11 ou Continuar para voltar)", "Paused (F11 or Resume to continue)") if value else tr("Continuando", "Resumed"))
    @classmethod
    def request_stop(cls):
        if cls.running and not cls.stop:
            cls.stop = True; log(tr("Parando...", "Stopping..."))

class Stopped(Exception): pass

def sleep(s):
    end = time.time() + s
    while time.time() < end or Control.paused:
        if Control.stop: raise Stopped()
        time.sleep(0.1)

def has_text(f, region, *words):
    seen = norm(ocr(f.crop(region)))
    return any(norm(w) in seen for w in words)

# --------------------------------------------------------------------------- getting back to the forge screen
def go_home(game, tries=6):
    """Close popups WITHOUT Esc/back arrow: click 'Fechar.' or an empty spot outside the panel."""
    for _ in range(tries):
        f = game.frame()
        if read_state(f)["home"]: return True
        if has_text(f, L["fechar_area"], *W("close")):
            game.click(L["fechar"])
        elif has_text(f, L["melhoria_title"], *W("upgrade")):
            game.click(L["outside"])
        else:
            game.click(L["outside"])        # reward/notice popups usually close on any tap
        sleep(1.5)
    return read_state(game.frame())["home"]

def _forge_button(f):
    """Where the tavern's 'Artena's Idle Forge' / 'Evoluindo Artina' button is, or None."""
    x0, y0, x1, y1 = 0.40, 0.84, 0.85, 0.995
    for ln in _recognize(f.crop([x0, y0, x1, y1])).lines:
        if not any(w in norm(ln.text) for w in W("forge_btn")): continue
        r = [w.bounding_rect for w in ln.words]
        cx = x0 + (min(a.x for a in r) + max(a.x + a.width for a in r)) / 2 / 3 / f.w
        return [cx, 0.893]                          # the icon above the label
    return None

# after the daily reset the game shows login rewards / notices on top of the tavern
POPUP_WORDS = [   # in order of preference: opt out first, then collect, then close
    ["naomostrar", "naoexibir", "dontshow", "donotshow", "hideforto", "naoverhoje"],
    ["receber", "coletar", "resgatar", "claim", "receive", "collect", "obtain"],
    ["toqueparafechar", "toqueatela", "taptoclose", "tapthescreen", "taptocontinue",
     "fechar", "close", "confirmar", "confirm", "ok"],
]
NEVER_CLICK = ["compr", "buy", "purchase", "pagar", "pay", "$", "irpara", "goto",
               "atalho", "shortcut", "invoc", "summon", "loja", "shop", "pacote", "package", "pack"]

def _screen_lines(f):
    """Every line of text on screen with its centre (fractions of the window)."""
    out = []
    for ln in _recognize(f.img, 2).lines:
        r = [w.bounding_rect for w in ln.words]
        if not r: continue
        cx = (min(a.x for a in r) + max(a.x + a.width for a in r)) / 2 / 2 / f.w
        cy = (min(a.y for a in r) + max(a.y + a.height for a in r)) / 2 / 2 / f.h
        out.append((norm(ln.text), ln.text, cx, cy))
    return out

def _save_screen(f, tag):
    """Keep a picture of what the bot saw (logs/screens), so unexpected screens can be fixed later."""
    try:
        d = os.path.join(LOG_DIR, "screens"); os.makedirs(d, exist_ok=True)
        cv2.imwrite(os.path.join(d, time.strftime("%Y-%m-%d_%H%M%S_") + tag + ".png"), f.img)
    except Exception:
        pass

def clear_popup(game):
    """Close one reward/notice popup by its words. Returns True if something was clicked."""
    f = game.frame()
    lines = [l for l in _screen_lines(f) if not any(b in l[0] or b in l[1].lower() for b in NEVER_CLICK)]
    for group in POPUP_WORDS:
        for n, text, cx, cy in lines:
            if any(w == n or (len(w) > 2 and w in n) for w in group):
                if group is POPUP_WORDS[0]:
                    cx = max(0.0, cx - 0.04 * max(1, len(text)) / 10)   # the tick box sits left of the text
                _save_screen(f, "popup")
                log(tr(f"Fechando aviso: \"{text}\"", f"Closing popup: \"{text}\""))
                game.click([cx, cy]); sleep(2)
                return True
    return False

def to_forge(game):
    """From the tavern (where the daily reset throws you) back to the forge. The tavern hides its
    menus after a while, so if the button isn't visible, one tap wakes them first."""
    pos = None
    for _ in range(10):                              # login rewards, notices... one at a time
        pos = _forge_button(game.frame())
        if pos or not clear_popup(game): break
    if not pos:
        game.click([0.5, 0.5]); sleep(1.5)          # wake the hidden tavern menus
        pos = _forge_button(game.frame())
    if not pos:
        _save_screen(game.frame(), "lost"); return False
    log(tr("Na taverna: abrindo o Evoluindo Artina", "In the tavern: opening Artena's Idle Forge"))
    game.click(pos); sleep(6)
    return read_state(game.frame())["home"]

# --------------------------------------------------------------------------- actions
def press_fever(game):
    for attempt in range(2):
        log(tr("Fever cheio, apertando FEVER", "Fever full, pressing FEVER") + (tr(" (de novo)", " (again)") if attempt else ""))
        game.click(L["fever_btn"])
        for _ in range(6):                           # the fire effects take a moment to appear
            sleep(0.5)
            if read_state(game.frame())["fever_running"]:
                log(tr("Fever ativado", "Fever started")); bump("fevers"); return True
    log(tr("Fever não ativou, tento de novo depois", "Fever didn't start, will try again later"))
    return False

LAST_SELL = [0.0]

def sell(game, st):
    LAST_SELL[0] = time.time()
    log(tr("Armazenamento", "Storage") + f" {st['stash'][0]}/{st['stash'][1]}, " + tr("vendendo", "selling"))
    game.click(L["stash_btn"])
    for _ in range(10):                             # wait for the 'Armazenamento' window
        sleep(0.5)
        if has_text(game.frame(), L["vender_area"], *W("sell")): break
    else:
        log(tr("A janela do armazenamento não abriu", "The storage window didn't open")); go_home(game); return
    game.click(L["vender_btn"]); sleep(2)
    go_home(game)
    after = read_state(game.frame())["stash"]
    bump("vendas")
    log(tr("Vendido, armazenamento agora", "Sold, storage now") + f" {after[0]}/{after[1]}" if after else tr("Vendido", "Sold"))

def claim_mission(game, st):
    log(tr("Missão concluída", "Mission complete") + f" ({st['quest'][0]}/{st['quest'][1]}), " + tr("coletando", "claiming"))
    game.click(L["quest_btn"]); sleep(2); bump("missoes")
    go_home(game)

def pedido(game, cfg, state):
    """Entrega Diária: click every card that isn't done yet. Done = green tick on its reward."""
    log(tr("Verificando o Pedido diário", "Checking the Daily Delivery"))
    game.click(L["pedido_btn"]); sleep(2)
    f = game.frame()
    if not has_text(f, L["fechar_area"], *W("close")):
        log(tr("O Pedido não abriu", "Request didn't open")); go_home(game); return
    game.click(L["diaria_tab"]); sleep(1)
    y0, y1 = L["pedido_check_y"]
    pending = []
    for x in L["pedido_cards_x"]:
        f = game.frame()
        done = f.green_share([x - 0.015, y0, x + 0.015, y1]) > 0.05
        if not done:
            pending.append(x)
            log(tr(f"Entregando o pedido {L['pedido_cards_x'].index(x) + 1}", f"Delivering order {L['pedido_cards_x'].index(x) + 1}"))
            game.click([x, L["pedido_btn_y"]]); sleep(1.5)
            f = game.frame()                         # a confirm popup may show up
            for word in W("confirm"):
                if has_text(f, [0.35, 0.55, 0.65, 0.80], word):
                    game.click([0.5, 0.675]); sleep(1.5); break
    # re-check: everything ticked -> finished until the daily reset
    f = game.frame()
    left = [x for x in L["pedido_cards_x"] if f.green_share([x - 0.015, y0, x + 0.015, y1]) <= 0.05]
    go_home(game)
    if not left:
        nr = next_reset(cfg); state["pedido_done_until"] = nr; save_state(state)
        log(tr("Todas as entregas do dia feitas, próxima verificação ", "All daily deliveries done, next check ") + time.strftime("%d/%m %H:%M", time.localtime(nr)))
        return nr
    log(f"{len(left)} " + tr("entrega(s) ainda pendente(s) (faltam itens), verifico de novo depois", "delivery(ies) still pending (missing items), will check again later"))
    return time.time() + cfg["pedido_every_s"]

def _upgrade_target(f, silver):
    """First affordable, unlocked upgrade on screen: (x, cost, label) or None.
    Prices are found where the OCR sees them on the button row (the list scrolls, so cards
    aren't always at the same spots); the fixed card positions are a fallback."""
    y0, y1 = L["melhoria_btn_y"]
    def check(label, x):
        if any(w in norm(label) for w in W("locked")): return None          # "Unlocks at Lv. 43"
        if "/" in label: return None                                       # a counter, not a price
        cost = parse_money(fix_digits(label))
        return (x, cost, label) if cost and 1000 <= cost <= silver else None
    x0 = 0.02; strip = f.crop([x0, y0, 0.99, y1])
    for ln in _recognize(strip).lines:
        rects = [w.bounding_rect for w in ln.words]
        if not rects: continue
        cx = (min(r.x for r in rects) + max(r.x + r.width for r in rects)) / 2 / 3   # OCR image is 3x
        x = x0 + cx / f.w
        if 0.04 < x < 0.93:                          # skip the half-hidden card at the right edge
            t = check(ln.text, x)
            if t: return t
    for x in L["melhoria_cards_x"]:
        t = check(ocr(f.crop([x - 0.075, y0, x + 0.075, y1])), x)
        if t: return t
    return None

def _settle_titles(game, tries=6):
    """Wait until the upgrade list stops gliding (two readings of the names agree)."""
    prev = None
    for _ in range(tries):
        sleep(0.7)
        t = norm(ocr(game.frame().crop(L["melhoria_titles"])))
        if t and t == prev: return t
        prev = t
    return prev

def melhoria(game):
    """Buy every affordable, unlocked upgrade. Sweeps the list left to right (it scrolls), and
    sweeps again from the start while purchases keep happening: buying re-sorts the list and
    level-ups unlock new upgrades, so one pass can miss some."""
    game.click(L["melhoria_btn"]); sleep(2)
    if not has_text(game.frame(), L["melhoria_title"], *W("upgrade")):
        log(tr("A Melhoria não abriu", "Upgrade didn't open")); go_home(game); return
    y0, y1 = L["melhoria_btn_y"]
    bought = 0; sweep_bought = 0; sweeps = 1; empty = 0; pages = 0
    last_titles = _settle_titles(game)
    for _ in range(300):
        f = game.frame()
        if not has_text(f, L["melhoria_title"], *W("upgrade")):
            break                                    # panel closed (e.g. a level-up popup)
        silver = read_money(f.crop(L["silver_text"]))[0] or 0
        target = _upgrade_target(f, silver)
        if target:
            empty = 0
            x, cost, label = target
            game.click([x, (y0 + y1) / 2]); bought += 1; sweep_bought += 1; bump("melhorias")
            log(tr(f"Melhoria comprada por {label} (prata {silver:,})".replace(",", "."), f"Upgrade bought for {label} (silver {silver:,})"))
            sleep(1.2); continue
        empty += 1
        if empty < 2:                                # cards may still be sliding after a purchase
            sleep(1.5); continue
        empty = 0
        # nothing to buy on this page: scroll right one page
        game.wheel(L["melhoria_scroll_at"], -12)     # 3 notches = 1 card, so 4 cards a page
        titles = _settle_titles(game); pages += 1
        if titles == last_titles or pages > 15:      # end of the list
            if sweep_bought == 0 or sweeps >= 5: break
            game.wheel(L["melhoria_scroll_at"], 90)  # back to the start for another sweep
            last_titles = _settle_titles(game); sweeps += 1; sweep_bought = 0; pages = 0
            continue
        last_titles = titles
    if bought == 0: log(tr("Melhoria: nada disponível", "Upgrade: nothing available"))
    game.click(L["outside"]); sleep(1.5)
    go_home(game)

def desafiar(game, cfg):
    log(tr("Os 4 requisitos estão completos, Desafiar", "All 4 conditions met, Challenge"))
    game.click(L["desafiar_btn"]); sleep(2)
    f = game.frame()
    if f.saturation(L["desafio_area"]) < 0.25:       # button still grey = not ready
        log(tr("O botão do desafio ainda está cinza, fechando", "The Challenge button is still grey, closing")); go_home(game); return
    game.click(L["desafio_btn"])
    log(tr("Desafio iniciado, aguardando terminar", "Challenge started, waiting for it to finish"))
    end = time.time() + cfg["challenge_timeout_s"]
    sleep(20)
    while time.time() < end:
        f = game.frame()
        if read_state(f)["home"]:
            log(tr("Desafio terminado", "Challenge finished")); return
        if has_text(f, L["fechar_area"], *W("close")):  # result window
            game.click(L["fechar"])
        sleep(5)
    go_home(game)

# --------------------------------------------------------------------------- commands
def cmd_status(cfg):
    game = Game(cfg); f = game.frame()
    print_state(read_state(f))
    cv2.imwrite(os.path.join(HERE, "status_capture.png"), f.img)
    print("  (game capture saved as status_capture.png)")

def _fever_word(st):
    return "running" if st["fever_running"] else ("full" if st["fever_full"] else "filling")

def cmd_run(cfg):
    """The bot loop. Reads cfg live, so the window can change features / sell % while it runs."""
    game = Game(cfg); Control.start(); state = load_state(); _stats_today()
    Control.stop = False; Control.paused = False; Control.running = True
    STATUS.update(state="running", started=time.time())
    next_pedido = state.get("pedido_done_until", 0.0)
    STATUS["next_pedido"] = next_pedido
    log(tr("Bot iniciado (F11 pausa, F12 para)", "Bot started (F11 pause, F12 stop)"))
    if next_pedido > time.time():
        log(tr("Pedido diário já feito, próxima verificação ", "Daily Delivery already done, next check ") + time.strftime("%d/%m %H:%M", time.localtime(next_pedido)))
    next_melhoria = 0.0; last_quest = last_fever = last_status = last_title = 0.0
    capacity = None          # stash capacity (e.g. 290), learned from consistent readings
    sell_votes = 0           # consecutive readings saying "sell" (protects against misreads)
    quest_votes = 0          # same for "mission complete"
    last_mission_sell = 0.0  # last time we sold for a "sell equipment" mission
    window_error = ""
    last_home = 0.0; away_logged = False; last_b = None; last_fever_warn = 0.0; last_tavern = 0.0; started = time.time(); gone_since = 0.0
    try:
        while True:
            try:
                sleep(cfg["loop_delay_s"])
                STATUS["state"] = "paused" if Control.paused else "running"
                F = cfg["features"]
                try:
                    f = game.frame()
                except RuntimeError as e:          # game closed / minimized: say it once, keep waiting
                    if str(e) != window_error:
                        window_error = str(e); log(window_error); gone_since = time.time()
                    STATUS["window"] = window_error; sleep(5); continue
                if window_error:
                    window_error = ""; log(tr("Janela do Epic Seven encontrada", "Epic Seven window found"))
                    last_home += time.time() - gone_since     # the minutes it was minimized don't count
                STATUS["window"] = tr("encontrada", "found") + f" ({f.w}×{f.h})"
                st = read_state(f)
                now = time.time()
                if not st["home"] and has_text(f, L["fechar_area"], *W("close")):
                    if has_text(f, [0.30, 0.15, 0.70, 0.27], "level", "nivel", "nível"):
                        log(tr("Forja subiu de nível, fechando o aviso", "Forge levelled up, closing the popup"))
                    game.click(L["fechar"]); sleep(1.5); continue
                if not st["home"]:
                    # Only try to close popups if we were on the forge screen a moment ago.
                    # Otherwise the player is somewhere else in the game: never click there.
                    if now - last_home < 120:
                        go_home(game)
                    # thrown out of the forge (daily reset -> tavern): find the way back, but only
                    # shortly after being on the forge or around the reset, never while you play elsewhere
                    lt = time.localtime(now)
                    rh = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, cfg["daily_reset_hour"], 0, 0, 0, 0, -1))
                    since_reset = (now - rh) % 86400           # seconds since the last daily reset
                    if (now - last_home < 1800 or since_reset < 1800 or now - started < 1800) and now - last_tavern > 60:
                        last_tavern = now
                        if to_forge(game): continue
                    if now - last_home < 120:
                        pass
                    else:
                        if not away_logged:
                            away_logged = True
                            log(tr("Fora da forja: abra o Evoluindo Artina (o bot espera sem clicar)", "Not on the forge: open Artena's Idle Forge (the bot waits without clicking)"))
                        STATUS["window"] = f"{f.w}×{f.h}, " + tr("fora da forja", "not on the forge")
                        sleep(2)
                    continue
                if away_logged:
                    away_logged = False; log(tr("Tela da forja encontrada", "Forge screen found"))
                last_home = now
                a, b = st["stash"]
                # capacity (e.g. 560) is trusted only when two readings in a row agree, so one
                # misread ("566", "1560") can't stick; it may also go down again after a misread
                valid = 100 <= b <= 5000 and a <= b
                if valid and b == last_b: capacity = b
                last_b = b if valid else None
                q = st["quest"]
                if now - last_title > 10:
                    last_title = now; STATUS["quest_title"] = ocr(f.crop(L["quest_title"]))
                STATUS.update(stash=(a, b) if a <= b else STATUS["stash"], capacity=capacity,
                              fever=_fever_word(st), quest=q, dots=st["dots"],
                              silver=st["silver"] or STATUS["silver"], next_pedido=next_pedido)
                if now - last_status > 30:
                    last_status = now
                    log(f"armazenamento {a}/{b} | missão {q} | requisitos "
                        f"{''.join('G' if d else '.' for d in st['dots'])} | fever {_fever_word(st)}", ui=False)

                if F["fever"] and st["fever_full"] and now - last_fever > 15:
                    last_fever = now; press_fever(game); continue
                if st["fever_full"] and not F["fever"] and now - last_fever_warn > 300:
                    last_fever_warn = now      # say why nothing happens, every 5 min
                    log(tr("Fever cheio, mas \"Apertar Fever quando encher\" está desligado",
                           "Fever is full, but \"Press Fever when full\" is switched off"))

                # sell at the set %, only on readings that match the confirmed capacity,
                # and only after two such readings in a row (misread guard)
                if F["sell"] and valid and capacity == b:
                    if a * 100 >= cfg["sell_at_percent"] * b:
                        sell_votes += 1
                        if sell_votes >= 2:
                            sell_votes = 0; sell(game, st); continue
                    else:
                        sell_votes = 0

                # timed sale: selling fills the Fever bar (~3% per item, overflow past 100% is lost),
                # so sell small batches often. Not while Fever is running or already full.
                every = cfg.get("sell_every_min", 0) or 0
                if (F["sell"] and every > 0 and valid and capacity == b and a >= 5
                        and not st["fever_running"] and not (st["fever_full"] and F["fever"])
                        and now - LAST_SELL[0] >= every * 60):
                    log(tr("Venda programada (enche o Fever)", "Timed sale (fills Fever)"))
                    sell(game, st); continue

                if F["mission"]:
                    # "sell equipment" mission (e.g. 'Venda 10 Equipamento(s)'): sell now if the stash
                    # holds enough to finish it, instead of waiting for the stash to fill up
                    if q and q[0] < q[1] and now - last_mission_sell > 60:
                        title = norm(ocr(f.crop(L["quest_title"])))
                        if any(norm(w) in title for w in W("sell_mission")):
                            need = q[1] - q[0]
                            if capacity and a <= capacity and a >= max(need, 1):
                                last_mission_sell = now
                                log(tr("Missão pede venda de equipamentos", "Mission asks to sell equipment") + f" ({q[0]}/{q[1]}), " + tr("vendendo agora", "selling now"))
                                sell(game, st); continue

                    # complete = progress reached the target; needs 2 readings in a row (misread guard)
                    quest_votes = quest_votes + 1 if (q and q[1] >= 1 and q[1] <= q[0] <= q[1] * 2) else 0
                    if quest_votes >= 2 and now - last_quest > 30:
                        quest_votes = 0; last_quest = now; claim_mission(game, st); continue

                if F["desafiar"] and all(st["dots"]):
                    desafiar(game, cfg); continue

                if F["pedido"] and now >= next_pedido:
                    next_pedido = pedido(game, cfg, state) or now + cfg["pedido_every_s"]
                    STATUS["next_pedido"] = next_pedido; continue

                if F["melhoria"] and now >= next_melhoria:
                    next_melhoria = now + cfg["melhoria_every_s"]
                    log(tr("Verificando a Melhoria", "Checking Upgrade")); melhoria(game); continue
            except (Stopped, KeyboardInterrupt):
                raise
            except Exception as e:             # never crash on a bad read: log it and carry on
                log(tr("Erro", "Error") + f": {e!r}, " + tr("continuando", "continuing")); sleep(3)
    except Stopped:
        log(tr("Parado.", "Stopped."))
    finally:
        Control.running = False; Control.paused = False
        STATUS["state"] = "stopped"; STATUS["window"] = ""

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", nargs="?", default="run", choices=["run", "status"])
    a = ap.parse_args(); cfg = load_cfg()
    print("Epic Seven - Evoluindo Artina bot | F11 = pausar/continuar, F12 = parar\n")
    try:
        (cmd_run if a.cmd == "run" else cmd_status)(cfg)
    except RuntimeError as e:
        print("ERRO:", e)
    except Exception as e:
        print("Erro inesperado:", repr(e))

if __name__ == "__main__":
    main()
