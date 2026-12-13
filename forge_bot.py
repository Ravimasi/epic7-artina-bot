"""
Epic Seven - "Evoluindo Artina" forge minigame bot.

  python forge_bot.py run        start the bot   (F11 = pause/resume, F12 = stop)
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

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    ctypes.windll.user32.SetProcessDPIAware()
user32, gdi32 = ctypes.windll.user32, ctypes.windll.gdi32

# --------------------------------------------------------------------------- settings
DEFAULT_CFG = {
    "window_title": "Epic Seven",
    "sell_at_percent": 75,        # sell when the stash is this full
    "daily_reset_hour": 7,        # Pedido (Entrega Diária) resets at 07:00, PC local time
    "pedido_every_s": 300,        # how often to look at Pedido while today's isn't finished
    "melhoria_every_s": 120,      # how often to look for affordable upgrades
    "challenge_timeout_s": 600,   # longest a Desafiar challenge is expected to take
    "loop_delay_s": 1.0,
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
    "desafio_btn": [0.500, 0.878],
    "desafio_area": [0.40, 0.850, 0.60, 0.905],
}

def log(msg): print(time.strftime("[%H:%M:%S] ") + msg, flush=True)

def load_cfg():
    cfg = dict(DEFAULT_CFG)
    if os.path.exists(CFG_PATH):
        with open(CFG_PATH, encoding="utf-8") as f:
            cfg.update({k: v for k, v in json.load(f).items() if k in DEFAULT_CFG})
    with open(CFG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)
    return cfg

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
        for tag in ("pt-BR", "en-US"):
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
            return int(val * {"K": 1e3, "M": 1e6, "B": 1e9}[suf])
        digits = re.sub(r"\D", "", num)
        return int(digits) if digits else None
    except (ValueError, IndexError):
        return None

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
        if not hwnd: raise RuntimeError("Epic Seven window not found - is the game open?")
        if user32.IsIconic(hwnd): raise RuntimeError("Epic Seven is minimized - restore the window (it can be behind others)")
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

    def click(self, p):
        hwnd, w, h = self.window()
        x, y = int(p[0] * w), int(p[1] * h); lp = (y << 16) | x
        user32.PostMessageW(hwnd, 0x0200, 0, lp)            # mouse move
        user32.PostMessageW(hwnd, 0x0201, 1, lp)            # left down
        time.sleep(0.08)
        user32.PostMessageW(hwnd, 0x0202, 0, lp)            # left up

# --------------------------------------------------------------------------- reading the forge screen
def read_state(f):
    st = {"silver_raw": ocr(f.crop(L["silver_text"]))}
    st["stash"], st["stash_raw"] = read_ratio(f.crop(L["stash_text"]))
    st["quest"], st["quest_raw"] = read_ratio(f.crop(L["quest_text"]))
    st["silver"] = parse_money(st["silver_raw"])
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
    stop = False; paused = False
    @classmethod
    def start(cls):
        def on_press(k):
            if k == keyboard.Key.f12: cls.stop = True; log("F12 - stopping...")
            elif k == keyboard.Key.f11:
                cls.paused = not cls.paused; log("Paused (F11 to resume)" if cls.paused else "Resumed")
        keyboard.Listener(on_press=on_press, daemon=True).start()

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
        if has_text(f, L["fechar_area"], "Fechar"):
            game.click(L["fechar"])
        elif has_text(f, L["melhoria_title"], "Melhoria"):
            game.click(L["outside"])
        else:
            game.click(L["outside"])        # reward/notice popups usually close on any tap
        sleep(1.5)
    ok = read_state(game.frame())["home"]
    if not ok:
        log("Can't get back to the forge screen - pausing. Fix the screen, then press F11 to resume.")
        Control.paused = True; sleep(0.2)
    return ok

# --------------------------------------------------------------------------- actions
def press_fever(game):
    for attempt in range(2):
        log("Fever full -> pressing FEVER" + (" (again)" if attempt else ""))
        game.click(L["fever_btn"])
        for _ in range(6):                           # the fire effects take a moment to appear
            sleep(0.5)
            if read_state(game.frame())["fever_running"]:
                log("  Fever started"); return True
    log("  Fever didn't start - will try later")
    return False

def sell(game, st):
    log(f"Stash {st['stash'][0]}/{st['stash'][1]} -> selling")
    game.click(L["stash_btn"])
    for _ in range(10):                             # wait for the 'Armazenamento' window
        sleep(0.5)
        if has_text(game.frame(), L["vender_area"], "Vender"): break
    else:
        log("  stash window didn't open"); go_home(game); return
    game.click(L["vender_btn"]); sleep(2)
    go_home(game)
    after = read_state(game.frame())["stash"]
    log(f"  sold, stash now {after[0]}/{after[1]}" if after else "  sold")

def claim_mission(game, st):
    log(f"Mission done ({st['quest'][0]}/{st['quest'][1]}) -> claiming")
    game.click(L["quest_btn"]); sleep(2)
    go_home(game)

def pedido(game, cfg, state):
    """Entrega Diária: click every card that isn't done yet. Done = green tick on its reward."""
    log("Checking Pedido")
    game.click(L["pedido_btn"]); sleep(2)
    f = game.frame()
    if not has_text(f, L["fechar_area"], "Fechar"):
        log("  Pedido didn't open"); go_home(game); return
    game.click(L["diaria_tab"]); sleep(1)
    y0, y1 = L["pedido_check_y"]
    pending = []
    for x in L["pedido_cards_x"]:
        f = game.frame()
        done = f.green_share([x - 0.015, y0, x + 0.015, y1]) > 0.05
        if not done:
            pending.append(x)
            game.click([x, L["pedido_btn_y"]]); sleep(1.5)
            f = game.frame()                         # a confirm popup may show up
            for word in ("Confirmar", "Entregar", "Concluir", "OK"):
                if has_text(f, [0.35, 0.55, 0.65, 0.80], word):
                    game.click([0.5, 0.675]); sleep(1.5); break
    # re-check: everything ticked -> finished until the daily reset
    f = game.frame()
    left = [x for x in L["pedido_cards_x"] if f.green_share([x - 0.015, y0, x + 0.015, y1]) <= 0.05]
    go_home(game)
    if not left:
        nr = next_reset(cfg); state["pedido_done_until"] = nr; save_state(state)
        log("  all daily deliveries done -> next check " + time.strftime("%d/%m %H:%M", time.localtime(nr)))
        return nr
    log(f"  {len(left)} delivery(ies) not done yet (need items) - will check again later")
    return time.time() + cfg["pedido_every_s"]

def melhoria(game):
    """Buy every upgrade whose price is shown and affordable."""
    game.click(L["melhoria_btn"]); sleep(2)
    if not has_text(game.frame(), L["melhoria_title"], "Melhoria"):
        log("  Melhoria didn't open"); go_home(game); return
    bought = 0
    for _ in range(60):                               # repeat passes until nothing is bought
        f = game.frame()
        silver = parse_money(ocr(f.crop(L["silver_text"]))) or 0
        y0, y1 = L["melhoria_btn_y"]
        target = None
        for x in L["melhoria_cards_x"]:
            label = ocr(f.crop([x - 0.075, y0, x + 0.075, y1]))
            if "desbloq" in norm(label) or "nv" in norm(label): continue     # locked until a level
            cost = parse_money(label)
            if cost and cost >= 1000 and cost <= silver:
                target = (x, cost, label); break
        if not target: break
        x, cost, label = target
        game.click([x, (y0 + y1) / 2]); bought += 1
        log(f"  bought upgrade for {label} (silver {silver:,})")
        sleep(1.2)
    if bought == 0: log("  nothing affordable / unlocked in Melhoria")
    game.click(L["outside"]); sleep(1.5)
    go_home(game)

def desafiar(game, cfg):
    log("All 4 challenge conditions met -> Desafiar")
    game.click(L["desafiar_btn"]); sleep(2)
    f = game.frame()
    if f.saturation(L["desafio_area"]) < 0.25:       # button still grey = not ready
        log("  challenge button is still grey, closing"); go_home(game); return
    game.click(L["desafio_btn"])
    log("  challenge started, waiting for it to finish")
    end = time.time() + cfg["challenge_timeout_s"]
    sleep(20)
    while time.time() < end:
        f = game.frame()
        if read_state(f)["home"]:
            log("  challenge finished"); return
        if has_text(f, L["fechar_area"], "Fechar"):  # result window
            game.click(L["fechar"])
        sleep(5)
    go_home(game)

# --------------------------------------------------------------------------- commands
def cmd_status(cfg):
    game = Game(cfg); f = game.frame()
    print_state(read_state(f))
    cv2.imwrite(os.path.join(HERE, "status_capture.png"), f.img)
    print("  (game capture saved as status_capture.png)")

def cmd_run(cfg):
    game = Game(cfg); Control.start(); state = load_state()
    next_pedido = state.get("pedido_done_until", 0.0)
    if next_pedido > time.time():
        log("Pedido already done today, next check " + time.strftime("%d/%m %H:%M", time.localtime(next_pedido)))
    next_melhoria = 0.0; last_quest = last_fever = last_status = 0.0
    capacity = None          # stash capacity (e.g. 290), learned from consistent readings
    sell_votes = 0           # consecutive readings saying "sell" (protects against misreads)
    quest_votes = 0          # same for "mission complete"
    last_mission_sell = 0.0  # last time we sold for a "sell equipment" mission
    log("Bot running - F11 pause/resume, F12 stop. Your mouse is not used.")
    try:
        while True:
            try:
                sleep(cfg["loop_delay_s"])
                f = game.frame(); st = read_state(f)
                if not st["home"]:
                    go_home(game); continue
                now = time.time()
                if now - last_status > 30:
                    last_status = now
                    log(f"stash {st['stash'][0]}/{st['stash'][1]} | mission {st['quest']} | dots "
                        f"{''.join('G' if d else '.' for d in st['dots'])} | fever "
                        f"{'running' if st['fever_running'] else 'FULL' if st['fever_full'] else 'filling'}")

                if st["fever_full"] and now - last_fever > 15:
                    last_fever = now; press_fever(game); continue

                # stash: only trust readings that make sense (capacity >= 100, count <= capacity,
                # capacity equal to the one seen before or bigger after an upgrade)
                a, b = st["stash"]
                if 100 <= b <= 5000 and a <= b and (capacity is None or b >= capacity):
                    capacity = b
                    if a * 100 >= cfg["sell_at_percent"] * b:
                        sell_votes += 1
                        if sell_votes >= 2:
                            sell_votes = 0; sell(game, st); continue
                    else:
                        sell_votes = 0

                q = st["quest"]
                # "sell equipment" mission (e.g. 'Venda 10 Equipamento(s)'): sell now if the stash
                # holds enough to finish it, instead of waiting for the stash to fill up
                if q and q[0] < q[1] and now - last_mission_sell > 60:
                    title = norm(ocr(f.crop(L["quest_title"])))
                    if "venda" in title or "vend" in title:
                        need = q[1] - q[0]
                        if capacity and a <= capacity and a >= max(need, 1):
                            last_mission_sell = now
                            log(f"Mission asks to sell equipment ({q[0]}/{q[1]}) -> selling now")
                            sell(game, st); continue

                # complete = progress reached the target; needs 2 readings in a row (misread guard)
                quest_votes = quest_votes + 1 if (q and q[1] >= 1 and q[1] <= q[0] <= q[1] * 2) else 0
                if quest_votes >= 2 and now - last_quest > 30:
                    quest_votes = 0; last_quest = now; claim_mission(game, st); continue

                if all(st["dots"]):
                    desafiar(game, cfg); continue

                if now >= next_pedido:
                    next_pedido = pedido(game, cfg, state) or now + cfg["pedido_every_s"]; continue

                if now >= next_melhoria:
                    next_melhoria = now + cfg["melhoria_every_s"]
                    log("Checking Melhoria"); melhoria(game); continue
            except (Stopped, KeyboardInterrupt):
                raise
            except Exception as e:             # never crash on a bad read: log it and carry on
                log(f"error: {e!r} - continuing"); sleep(3)
    except Stopped:
        log("Stopped.")

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", nargs="?", default="run", choices=["run", "status"])   # double-click = run
    a = ap.parse_args(); cfg = load_cfg()
    print("Epic Seven - Evoluindo Artina bot | F11 = pause/resume, F12 = stop\n")
    try:
        (cmd_run if a.cmd == "run" else cmd_status)(cfg)
    except RuntimeError as e:
        print("ERROR:", e)
    except Exception as e:
        print("Unexpected error:", repr(e))
    if getattr(sys, "frozen", False):          # keep the window open when started by double-click
        try: input("\nPress Enter to close...")
        except EOFError: pass

if __name__ == "__main__":
    main()
