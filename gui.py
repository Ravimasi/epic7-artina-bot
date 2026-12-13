"""
Artina Forge Bot - window (this is what ArtinaForgeBot.exe opens).
The bot itself lives in forge_bot.py; this file only shows it and drives it.
"""
import ctypes, os, queue, sys, threading, time, traceback
import tkinter as tk
from tkinter import ttk, messagebox

import forge_bot as fb

VERSION = "1.2.2"
REPO = "github.com/Ravimasi/epic7-artina-bot"

# ---------------------------------------------------------------- texts (pt = Português BR, en = English)
TXT = {
    "title":      {"pt": f"Artina Forge Bot {VERSION} (PT-BR)", "en": f"Artina Forge Bot {VERSION} (EN-US)"},
    "start":      {"pt": "Iniciar", "en": "Start"},
    "resume":     {"pt": "Continuar", "en": "Resume"},
    "pause":      {"pt": "Pausar (F11)", "en": "Pause (F11)"},
    "stop":       {"pt": "Parar (F12)", "en": "Stop (F12)"},
    "state":      {"pt": "Estado:", "en": "State:"},
    "running":    {"pt": "Rodando", "en": "Running"},
    "paused":     {"pt": "Pausado", "en": "Paused"},
    "stopped":    {"pt": "Parado", "en": "Stopped"},
    "dark":       {"pt": "Modo escuro", "en": "Dark mode"},
    "lang_tip":   {"pt": "Idioma do jogo:", "en": "Game language:"},
    "auto":       {"pt": "Automações", "en": "Automations"},
    "f_fever":    {"pt": "Apertar Fever quando encher", "en": "Press Fever when full"},
    "f_sell":     {"pt": "Vender em lote", "en": "Sell All"},
    "f_mission":  {"pt": "Coletar missões (vende p/ missão de venda)", "en": "Claim missions (sells for sell missions)"},
    "f_desafiar": {"pt": "Desafiar ao completar os requisitos", "en": "Challenge when conditions are met"},
    "f_pedido":   {"pt": "Fazer o Pedido diário", "en": "Do the Daily Delivery"},
    "f_melhoria": {"pt": "Comprar melhorias", "en": "Buy upgrades"},
    "sell_at":    {"pt": "Vender com armazenamento em", "en": "Sell when storage reaches"},
    "sell_every": {"pt": "Também vender a cada", "en": "Also sell every"},
    "sell_every_hint": {"pt": "min (0 = desligado)", "en": "min (0 = off)"},
    "reset_at":   {"pt": "Reset do Pedido às", "en": "Daily Delivery resets at"},
    "game":       {"pt": "Jogo", "en": "Game"},
    "r_window":   {"pt": "Janela", "en": "Window"},
    "r_stash":    {"pt": "Armazenamento", "en": "Storage"},
    "r_fever":    {"pt": "Fever", "en": "Fever"},
    "r_quest":    {"pt": "Missão", "en": "Mission"},
    "r_dots":     {"pt": "Desafiar", "en": "Challenge"},
    "r_silver":   {"pt": "Prata", "en": "Silver"},
    "r_pedido":   {"pt": "Pedido diário", "en": "Daily Delivery"},
    "log":        {"pt": "Registro", "en": "Log"},
    "time":       {"pt": "Hora", "en": "Time"},
    "action":     {"pt": "Ação", "en": "Action"},
    "open_logs":  {"pt": "Abrir pasta de logs", "en": "Open logs folder"},
    "no_mouse":   {"pt": "O mouse não é usado", "en": "Your mouse is not used"},
    "m_file":     {"pt": "Arquivo", "en": "File"},
    "m_capture":  {"pt": "Salvar captura do jogo", "en": "Save game capture"},
    "m_exit":     {"pt": "Sair", "en": "Exit"},
    "m_settings": {"pt": "Configurações", "en": "Settings"},
    "m_lang_pt":  {"pt": "Jogo em Português (Brasil)", "en": "Game in Português (Brasil)"},
    "m_lang_en":  {"pt": "Jogo em Inglês (EN-US)", "en": "Game in English (EN-US)"},
    "m_cfg":      {"pt": "Abrir config.json", "en": "Open config.json"},
    "m_folder":   {"pt": "Abrir pasta do programa", "en": "Open program folder"},
    "m_help":     {"pt": "Ajuda", "en": "Help"},
    "m_howto":    {"pt": "Como usar", "en": "How to use"},
    "m_about":    {"pt": "Sobre", "en": "About"},
    "about":      {"pt": "Bot para o minigame Evoluindo Artina do Epic Seven.",
                   "en": "Bot for Epic Seven's Artena's Idle Forge minigame."},
    "howto":      {"pt": "1. Abra o Epic Seven e entre no Evoluindo Artina (tela da forja).\n"
                         "2. Escolha a bandeira do idioma do jogo.\n3. Clique em Iniciar.\n\n"
                         "• Pode usar o PC normalmente: o bot não usa seu mouse e funciona com o jogo atrás de outras janelas.\n"
                         "• Não minimize o jogo.\n• F11 pausa/continua e F12 para, mesmo com o jogo em foco.\n"
                         "• Fora da forja o bot não clica em nada. Se não conseguir voltar para a forja, ele pausa sozinho.",
                   "en": "1. Open Epic Seven and enter Artena's Idle Forge (the forge screen).\n"
                         "2. Pick the flag of your game's language.\n3. Click Start.\n\n"
                         "• You can keep using your PC: the bot doesn't use your mouse and works with the game behind other windows.\n"
                         "• Don't minimize the game.\n• F11 pauses/resumes and F12 stops, even with the game in focus.\n"
                         "• Outside the forge the bot clicks nothing. If it can't get back to the forge, it pauses itself."},
    "saved":      {"pt": "Captura salva", "en": "Capture saved"},
    "saved_at":   {"pt": "Salvo em:", "en": "Saved to:"},
    "error":      {"pt": "Erro", "en": "Error"},
    "sells_at":   {"pt": "vende em", "en": "sells at"},
    "dots_of":    {"pt": "de 4 requisitos", "en": "of 4 conditions"},
    "fever_running": {"pt": "ativo", "en": "running"},
    "fever_full":    {"pt": "cheio", "en": "full"},
    "fever_filling": {"pt": "enchendo", "en": "filling"},
    "searching":  {"pt": "procurando...", "en": "searching..."},
    "p_done":     {"pt": "concluído (volta {})", "en": "done (back {})"},
    "p_retry":    {"pt": "pendente, tenta de novo às {}", "en": "pending, retries at {}"},
    "p_pending":  {"pt": "pendente", "en": "pending"},
    "sb_next":    {"pt": "Próximo Pedido: {}", "en": "Next Daily Delivery: {}"},
    "sb_pending": {"pt": "Pedido: pendente", "en": "Daily Delivery: pending"},
    "sb_running": {"pt": "Rodando há {}", "en": "Running for {}"},
    "sb_paused":  {"pt": "Pausado — F11 continua", "en": "Paused — F11 resumes"},
    "sb_stopped": {"pt": "Parado — clique em Iniciar", "en": "Stopped — click Start"},
    "today":      {"pt": "Hoje: {} vendas, {} Fevers, {} missões, {} melhorias",
                   "en": "Today: {} sales, {} Fevers, {} missions, {} upgrades"},
}
FEATURES = ["fever", "sell", "mission", "desafiar", "pedido", "melhoria"]

# ---------------------------------------------------------------- colours
THEMES = {
    "light": {"bg": "#f0f0f0", "fg": "#1a1a1a", "muted": "#555555", "field": "#ffffff", "border": "#c8c8c8",
              "btn": "#e1e1e1", "sel": "#cce4f7", "link": "#0055a5",
              "running": "#1e7b34", "paused": "#9a6700", "stopped": "#555555"},
    "dark":  {"bg": "#202020", "fg": "#e8e8e8", "muted": "#a8a8a8", "field": "#2b2b2b", "border": "#454545",
              "btn": "#333333", "sel": "#3a5a78", "link": "#6cb4ff",
              "running": "#5cc46e", "paused": "#e0b34a", "stopped": "#a8a8a8"},
}


def fmt_money(v):
    if v is None: return "—"
    for div, suf in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
        if v >= div:
            s = f"{v / div:.2f}{suf}"
            return s.replace(".", ",") if fb.LANG == "pt" else s
    return str(v)


def fmt_elapsed(s):
    s = int(s); h, m = s // 3600, s // 60 % 60
    return f"{h}h {m:02d}min" if h else f"{m}min"


def draw_flag(cv, kind):
    """Small flags drawn with shapes (Windows doesn't show flag emoji)."""
    w, h = 30, 20
    if kind == "pt":                                   # Brazil
        cv.create_rectangle(0, 0, w, h, fill="#009c3b", outline="")
        cv.create_polygon(w / 2, 2, w - 3, h / 2, w / 2, h - 2, 3, h / 2, fill="#ffdf00", outline="")
        cv.create_oval(w / 2 - 5, h / 2 - 5, w / 2 + 5, h / 2 + 5, fill="#002776", outline="")
        cv.create_line(w / 2 - 5, h / 2 - 1, w / 2 + 5, h / 2 + 1, fill="#ffffff")
    else:                                              # United States
        for i in range(7):
            y0 = i * h / 7; y1 = (i + 1) * h / 7 + 0.5
            cv.create_rectangle(0, y0, w, y1, fill="#b22234" if i % 2 == 0 else "#ffffff", outline="")
        cv.create_rectangle(0, 0, 13, h * 4 / 7, fill="#3c3b6e", outline="")
        for yy in (2, 5, 8):
            for xx in (2, 6, 10):
                cv.create_rectangle(xx, yy, xx + 1, yy + 1, fill="#ffffff", outline="")


def box_images(C):
    """Checkbox images for dark mode (clam's own box shows an X)."""
    imgs = []
    for checked in (False, True):
        im = tk.PhotoImage(width=19, height=14)          # 14px box + 5px gap before the label
        fill = C["sel"] if checked else C["field"]
        im.put(C["muted"], to=(0, 0, 14, 14)); im.put(fill, to=(1, 1, 13, 13))
        if checked:                                    # tick
            pts = [(3, 7), (4, 8), (5, 9), (6, 10), (7, 9), (8, 8), (9, 7), (10, 6), (11, 5), (12, 4)]
            for x, y in pts:
                im.put("#ffffff", to=(x, y - 1, x + 1, y + 1))
        imgs.append(im)
    return imgs


class App:
    def __init__(self, root):
        self.root = root
        self.cfg = fb.load_cfg()
        self.logq = queue.Queue()
        self.history = []                       # log lines, kept when the window is rebuilt
        self.thread = None
        fb.LOG_SINKS.append(lambda t, m: self.logq.put((t, m)))
        root.geometry("1000x630")
        # window/taskbar icon: bundled inside the exe, or the assets folder when run from source
        ico = os.path.join(getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__))), "assets", "icon.ico")
        try: root.iconbitmap(default=ico)
        except Exception: pass
        root.minsize(820, 540)
        root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.style = ttk.Style()
        fb.Control.start()                      # F11 / F12 hotkeys
        self.build()
        self.root.after(200, self.tick)

    def t(self, key, *args):
        s = TXT[key][fb.LANG]
        return s.format(*args) if args else s

    @property
    def cb_style(self):
        return "Dark.TCheckbutton" if self.cfg["dark_mode"] else "TCheckbutton"

    @property
    def C(self):
        return THEMES["dark" if self.cfg["dark_mode"] else "light"]

    # ------------------------------------------------------------------ build / rebuild
    def build(self):
        for w in self.root.winfo_children(): w.destroy()
        self.apply_theme()
        self.root.title(self.t("title"))
        self._menu()
        self._toolbar()
        body = ttk.Frame(self.root, padding=(10, 8, 10, 6)); body.pack(fill="both", expand=True)
        left = ttk.Frame(body, width=380); left.pack(side="left", fill="y"); left.pack_propagate(False)
        self._features(left)
        self._game_box(left)
        self._log_box(body)
        self._statusbar()
        for t, m in self.history[-500:]: self.tree.insert("", 0, values=(t, m))
        self.refresh()

    def apply_theme(self):
        C = self.C; dark = self.cfg["dark_mode"]; st = self.style
        if dark:
            st.theme_use("clam")
            st.configure(".", background=C["bg"], foreground=C["fg"], fieldbackground=C["field"],
                         bordercolor=C["border"], lightcolor=C["bg"], darkcolor=C["bg"], troughcolor=C["field"],
                         selectbackground=C["sel"], selectforeground=C["fg"], insertcolor=C["fg"])
            st.configure("TButton", background=C["btn"], padding=(10, 3))
            st.map("TButton", background=[("disabled", C["bg"]), ("active", "#3d3d3d")],
                   foreground=[("disabled", "#6a6a6a")])
            # make the tick-box pictures once and keep them: the style keeps using the first ones,
            # and pictures Python lets go of turn blank (invisible checkboxes after a rebuild)
            if not getattr(self, "_box", None): self._box = box_images(C)
            if "Dark.Checkbutton.indicator" not in st.element_names():
                st.element_create("Dark.Checkbutton.indicator", "image", self._box[0],
                                  ("selected", self._box[1]), border=0, sticky="w")
                st.layout("Dark.TCheckbutton", [("Checkbutton.padding", {"sticky": "nswe", "children": [
                    ("Dark.Checkbutton.indicator", {"side": "left", "sticky": ""}),
                    ("Checkbutton.focus", {"side": "left", "sticky": "w", "children": [
                        ("Checkbutton.label", {"sticky": "nswe"})]})]})])
            st.configure("Dark.TCheckbutton", background=C["bg"], foreground=C["fg"], padding=(0, 1))
            st.map("Dark.TCheckbutton", background=[("active", C["bg"])])
            st.configure("TSpinbox", arrowcolor=C["fg"], background=C["btn"])
            st.configure("Treeview", background=C["field"], fieldbackground=C["field"], foreground=C["fg"],
                         bordercolor=C["border"])
            st.configure("Treeview.Heading", background=C["btn"], foreground=C["fg"], relief="flat")
            st.map("Treeview", background=[("selected", C["sel"])])
            st.configure("TLabelframe", bordercolor=C["border"])
            st.configure("Vertical.TScrollbar", background=C["btn"], troughcolor=C["bg"], arrowcolor=C["fg"],
                         bordercolor=C["bg"], lightcolor=C["btn"], darkcolor=C["btn"], arrowsize=12)
            st.map("Vertical.TScrollbar", background=[("active", "#444444")])
        else:
            try: st.theme_use("vista")
            except tk.TclError: st.theme_use("clam")
            st.configure(".", foreground=C["fg"])
        st.configure("Muted.TLabel", foreground=C["muted"])
        self.root.configure(bg=C["bg"])
        self._title_bar(dark)

    def _title_bar(self, dark):
        """Dark Windows title bar (Windows 10 2004+/11)."""
        try:
            self.root.update_idletasks()
            hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())
            v = ctypes.c_int(1 if dark else 0)
            for attr in (20, 19):
                if ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(v), ctypes.sizeof(v)) == 0: break
            # nudge Windows into repainting the frame
            self.root.withdraw(); self.root.deiconify()
        except Exception:
            pass

    def _menu(self):
        C = self.C
        kw = dict(tearoff=0, bg=C["field"], fg=C["fg"], activebackground=C["sel"], activeforeground=C["fg"])
        m = tk.Menu(self.root, **kw)
        arq = tk.Menu(m, **kw)
        arq.add_command(label=self.t("open_logs"), command=self.open_logs)
        arq.add_command(label=self.t("m_capture"), command=self.save_capture)
        arq.add_separator()
        arq.add_command(label=self.t("m_exit"), command=self.on_close)
        m.add_cascade(label=self.t("m_file"), menu=arq)
        cfgm = tk.Menu(m, **kw)
        self.lang_var = tk.StringVar(value=fb.LANG)
        cfgm.add_radiobutton(label=self.t("m_lang_pt"), variable=self.lang_var, value="pt", command=lambda: self.set_lang("pt"))
        cfgm.add_radiobutton(label=self.t("m_lang_en"), variable=self.lang_var, value="en", command=lambda: self.set_lang("en"))
        self.dark_var_menu = tk.BooleanVar(value=self.cfg["dark_mode"])
        cfgm.add_checkbutton(label=self.t("dark"), variable=self.dark_var_menu, command=lambda: self.set_dark(self.dark_var_menu.get()))
        cfgm.add_separator()
        cfgm.add_command(label=self.t("m_cfg"), command=lambda: os.startfile(fb.CFG_PATH))
        cfgm.add_command(label=self.t("m_folder"), command=lambda: os.startfile(fb.HERE))
        m.add_cascade(label=self.t("m_settings"), menu=cfgm)
        aj = tk.Menu(m, **kw)
        aj.add_command(label=self.t("m_howto"), command=lambda: messagebox.showinfo(self.t("m_howto"), self.t("howto")))
        aj.add_command(label=self.t("m_about"), command=lambda: messagebox.showinfo(
            self.t("m_about"), f"{self.t('title')}\n{self.t('about')}\n\n{REPO}"))
        m.add_cascade(label=self.t("m_help"), menu=aj)
        self.root.config(menu=m)

    def _toolbar(self):
        C = self.C
        bar = ttk.Frame(self.root, padding=(10, 8)); bar.pack(fill="x")
        self.btn_start = ttk.Button(bar, text=self.t("start"), width=12, command=self.start)
        self.btn_pause = ttk.Button(bar, text=self.t("pause"), width=13, command=self.pause)
        self.btn_stop = ttk.Button(bar, text=self.t("stop"), width=12, command=self.stop)
        for b in (self.btn_start, self.btn_pause, self.btn_stop): b.pack(side="left", padx=(0, 6))
        ttk.Label(bar, text=self.t("state")).pack(side="left", padx=(12, 4))
        self.lbl_state = tk.Label(bar, text="", font=("Segoe UI", 9, "bold"), bg=C["bg"])
        self.lbl_state.pack(side="left")

        # right side: flags + dark mode
        right = ttk.Frame(bar); right.pack(side="right")
        ttk.Label(right, text=self.t("lang_tip"), style="Muted.TLabel").pack(side="left", padx=(0, 6))
        for kind in ("pt", "en"):
            sel = fb.LANG == kind
            cv = tk.Canvas(right, width=30, height=20, highlightthickness=2, cursor="hand2", takefocus=1,
                           highlightbackground=C["link"] if sel else C["bg"], highlightcolor=C["link"], bg=C["bg"])
            draw_flag(cv, kind)
            if not sel:                                  # dim the flag that isn't selected
                cv.create_rectangle(0, 0, 30, 20, fill=C["bg"], stipple="gray50", outline="")
            cv.pack(side="left", padx=2)
            cv.bind("<Button-1>", lambda e, k=kind: self.set_lang(k))
            cv.bind("<space>", lambda e, k=kind: self.set_lang(k))
            cv.bind("<Return>", lambda e, k=kind: self.set_lang(k))
        ttk.Separator(right, orient="vertical").pack(side="left", fill="y", padx=10)
        self.dark_var = tk.BooleanVar(value=self.cfg["dark_mode"])
        ttk.Checkbutton(right, text=self.t("dark"), variable=self.dark_var, style=self.cb_style,
                        command=lambda: self.set_dark(self.dark_var.get())).pack(side="left")
        ttk.Separator(self.root).pack(fill="x")

    def _features(self, parent):
        box = ttk.LabelFrame(parent, text=self.t("auto"), padding=(10, 4, 10, 8))
        box.pack(fill="x")
        self.fvars = {}
        for key in FEATURES:
            v = tk.BooleanVar(value=self.cfg["features"].get(key, True))
            ttk.Checkbutton(box, text=self.t("f_" + key), variable=v, command=self.save_settings,
                            style=self.cb_style).pack(anchor="w", pady=1)
            self.fvars[key] = v
        ttk.Separator(box).pack(fill="x", pady=(6, 6))

        def spin_row(label, var, lo, hi, step, unit, width):
            row = ttk.Frame(box); row.pack(fill="x", pady=1)
            ttk.Label(row, text=label).pack(side="left")
            sp = ttk.Spinbox(row, from_=lo, to=hi, increment=step, width=width, textvariable=var, command=self.save_settings)
            sp.pack(side="left", padx=4)
            sp.bind("<FocusOut>", lambda e: self.save_settings()); sp.bind("<Return>", lambda e: self.save_settings())
            ttk.Label(row, text=unit).pack(side="left")
        self.sell_var = tk.StringVar(value=str(self.cfg["sell_at_percent"]))
        spin_row(self.t("sell_at"), self.sell_var, 40, 100, 5, "%", 4)
        self.every_var = tk.StringVar(value=str(self.cfg["sell_every_min"]))
        spin_row(self.t("sell_every"), self.every_var, 0, 60, 1, self.t("sell_every_hint"), 3)
        self.reset_var = tk.StringVar(value=str(self.cfg["daily_reset_hour"]))
        spin_row(self.t("reset_at"), self.reset_var, 0, 23, 1, ":00", 3)

    def _game_box(self, parent):
        box = ttk.LabelFrame(parent, text=self.t("game"), padding=(10, 4, 10, 8))
        box.pack(fill="x", pady=(10, 0))
        box.columnconfigure(1, weight=1)
        self.info = {}
        for i, key in enumerate(["window", "stash", "fever", "quest", "dots", "silver", "pedido"]):
            ttk.Label(box, text=self.t("r_" + key), style="Muted.TLabel").grid(row=i, column=0, sticky="nw", pady=1, padx=(0, 10))
            v = ttk.Label(box, text="—", wraplength=215, justify="left")
            v.grid(row=i, column=1, sticky="w", pady=1)
            self.info[key] = v

    def _log_box(self, parent):
        C = self.C
        box = ttk.LabelFrame(parent, text=self.t("log"), padding=(10, 4, 10, 8))
        box.pack(side="left", fill="both", expand=True, padx=(10, 0))
        frame = ttk.Frame(box); frame.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(frame, columns=("t", "m"), show="headings", selectmode="browse")
        self.tree.heading("t", text=self.t("time"), anchor="w"); self.tree.heading("m", text=self.t("action"), anchor="w")
        self.tree.column("t", width=70, stretch=False); self.tree.column("m", width=400)
        sb = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="both", expand=True); sb.pack(side="right", fill="y")
        foot = ttk.Frame(box); foot.pack(fill="x", pady=(6, 0))
        self.lbl_today = ttk.Label(foot, text="", style="Muted.TLabel"); self.lbl_today.pack(side="left")
        link = tk.Label(foot, text=self.t("open_logs"), fg=C["link"], bg=C["bg"], cursor="hand2",
                        font=("Segoe UI", 9, "underline"))
        link.pack(side="right"); link.bind("<Button-1>", lambda e: self.open_logs())

    def _statusbar(self):
        C = self.C
        bar = tk.Frame(self.root, bd=1, relief="sunken", bg=C["bg"]); bar.pack(fill="x", side="bottom")
        self.sb_main = ttk.Label(bar, text="", padding=(8, 1)); self.sb_main.pack(side="left")
        ttk.Separator(bar, orient="vertical").pack(side="left", fill="y")
        self.sb_pedido = ttk.Label(bar, text="", padding=(8, 1)); self.sb_pedido.pack(side="left")
        ttk.Separator(bar, orient="vertical").pack(side="left", fill="y")
        ttk.Label(bar, text=self.t("no_mouse"), padding=(8, 1)).pack(side="left")

    # ------------------------------------------------------------------ actions
    def set_lang(self, lang):
        if lang == fb.LANG: return
        self.cfg["language"] = lang; fb.set_language(lang); fb.save_cfg(self.cfg)
        self.build()

    def set_dark(self, on):
        if bool(on) == bool(self.cfg["dark_mode"]): return
        self.cfg["dark_mode"] = bool(on); fb.save_cfg(self.cfg)
        self.build()

    def save_settings(self):
        for k, v in self.fvars.items(): self.cfg["features"][k] = bool(v.get())
        try: self.cfg["sell_at_percent"] = max(10, min(100, int(self.sell_var.get())))
        except ValueError: pass
        try: self.cfg["daily_reset_hour"] = max(0, min(23, int(self.reset_var.get())))
        except ValueError: pass
        try: self.cfg["sell_every_min"] = max(0, min(60, int(self.every_var.get())))
        except ValueError: pass
        self.every_var.set(str(self.cfg["sell_every_min"]))
        self.sell_var.set(str(self.cfg["sell_at_percent"])); self.reset_var.set(str(self.cfg["daily_reset_hour"]))
        fb.save_cfg(self.cfg)

    def start(self):
        if fb.Control.running:
            if fb.Control.paused: fb.Control.set_paused(False)
            return
        self.save_settings()
        def run():
            try:
                fb.cmd_run(self.cfg)
            except Exception as e:
                fb.log(f"{self.t('error')}: {e!r}")
                fb.log(traceback.format_exc(), ui=False)
        fb.Control.running = True; fb.STATUS["state"] = "running"
        self.thread = threading.Thread(target=run, daemon=True); self.thread.start()

    def pause(self):
        if fb.Control.running: fb.Control.set_paused(True)

    def stop(self):
        fb.Control.request_stop()

    def open_logs(self):
        os.makedirs(fb.LOG_DIR, exist_ok=True); os.startfile(fb.LOG_DIR)

    def save_capture(self):
        try:
            import cv2
            f = fb.Game(self.cfg).frame()
            path = os.path.join(fb.HERE, "status_capture.png"); cv2.imwrite(path, f.img)
            messagebox.showinfo(self.t("saved"), f"{self.t('saved_at')}\n{path}")
        except Exception as e:
            messagebox.showerror(self.t("error"), str(e))

    def on_close(self):
        if fb.Control.running:
            fb.Control.request_stop()
            if self.thread: self.thread.join(timeout=3)
        self.root.destroy()

    # ------------------------------------------------------------------ refresh
    def tick(self):
        try:
            for _ in range(200):
                t, m = self.logq.get_nowait()
                self.history.append((t, m)); self.tree.insert("", 0, values=(t, m))
        except queue.Empty:
            pass
        if len(self.history) > 1000: del self.history[:-500]
        kids = self.tree.get_children()
        if len(kids) > 500: self.tree.delete(*kids[500:])
        self.refresh()
        self.root.after(250, self.tick)

    def refresh(self):
        S, C = fb.STATUS, self.C
        state = "stopped" if not fb.Control.running else ("paused" if fb.Control.paused else "running")
        self.lbl_state.config(text=self.t(state), fg=C[state])
        self.btn_start.config(text=self.t("resume") if state == "paused" else self.t("start"),
                              state="disabled" if state == "running" else "normal")
        self.btn_pause.config(state="normal" if state == "running" else "disabled")
        self.btn_stop.config(state="disabled" if state == "stopped" else "normal")
        if state == "running": self.sb_main.config(text=self.t("sb_running", fmt_elapsed(time.time() - S["started"])))
        else: self.sb_main.config(text=self.t("sb_" + state))

        I = self.info
        I["window"].config(text=S["window"] or ("—" if state == "stopped" else self.t("searching")))
        if S["stash"]:
            a, b = S["stash"]
            I["stash"].config(text=f"{a} / {b} ({self.t('sells_at')} {round(b * self.cfg['sell_at_percent'] / 100)})")
        else:
            I["stash"].config(text="—")
        I["fever"].config(text=self.t("fever_" + S["fever"]) if S["fever"] else "—")
        q = S["quest"]; title = " ".join(S["quest_title"].split())
        I["quest"].config(text=(f"{title} — {q[0]}/{q[1]}" if title else f"{q[0]}/{q[1]}") if q else (title or "—"))
        I["dots"].config(text=f"{sum(S['dots'])} {self.t('dots_of')}" if S["dots"] else "—")
        I["silver"].config(text=fmt_money(S["silver"]))
        now = time.time()
        done_until = fb.load_state().get("pedido_done_until", 0)
        if done_until > now:
            when = time.strftime("%d/%m %H:%M", time.localtime(done_until))
            I["pedido"].config(text=self.t("p_done", when)); self.sb_pedido.config(text=self.t("sb_next", when))
        elif state != "stopped" and S["next_pedido"] > now:
            I["pedido"].config(text=self.t("p_retry", time.strftime("%H:%M", time.localtime(S["next_pedido"]))))
            self.sb_pedido.config(text=self.t("sb_pending"))
        else:
            I["pedido"].config(text=self.t("p_pending")); self.sb_pedido.config(text=self.t("sb_pending"))
        st = fb._stats_today()
        self.lbl_today.config(text=self.t("today", st["vendas"], st["fevers"], st["missoes"], st["melhorias"]))


def main():
    root = tk.Tk()
    try:
        app = App(root)
        if "--iniciar" in sys.argv or "--start" in sys.argv:   # shortcut option: start the bot right away
            root.after(1000, app.start)
    except Exception as e:
        messagebox.showerror("Artina Forge Bot", f"{e!r}")
        raise
    root.mainloop()


if __name__ == "__main__":
    main()
