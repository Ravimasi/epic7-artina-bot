"""
Artina Forge Bot - window (this is what ArtinaForgeBot.exe opens).
The bot itself lives in forge_bot.py; this file only shows it and drives it.
"""
import os, queue, sys, threading, time, traceback
import tkinter as tk
from tkinter import ttk, messagebox

import forge_bot as fb

APP_TITLE = "Artina Forge Bot 1.0 (PT-BR)"
FEATURES = [
    ("fever", "Apertar Fever quando encher"),
    ("sell", "Vender em lote"),
    ("mission", "Coletar missões (vende p/ missão de venda)"),
    ("desafiar", "Desafiar ao completar os requisitos"),
    ("pedido", "Fazer o Pedido diário"),
    ("melhoria", "Comprar melhorias"),
]
STATE_TEXT = {"running": ("Rodando", "#1e7b34"), "paused": ("Pausado", "#9a6700"), "stopped": ("Parado", "#555555")}


def fmt_money(v):
    if v is None: return "—"
    if v >= 1e9: return f"{v / 1e9:.2f}B".replace(".", ",")
    if v >= 1e6: return f"{v / 1e6:.2f}M".replace(".", ",")
    if v >= 1e3: return f"{v / 1e3:.1f}K".replace(".", ",")
    return str(v)


def fmt_elapsed(s):
    s = int(s); h, m = s // 3600, s // 60 % 60
    return f"{h}h {m:02d}min" if h else f"{m}min"


class App:
    def __init__(self, root):
        self.root = root
        self.cfg = fb.load_cfg()
        self.logq = queue.Queue()
        self.thread = None
        fb.LOG_SINKS.append(lambda t, m: self.logq.put((t, m)))

        root.title(APP_TITLE)
        root.geometry("980x620")
        root.minsize(780, 520)
        try: ttk.Style().theme_use("vista")
        except tk.TclError: pass
        root.protocol("WM_DELETE_WINDOW", self.on_close)

        self._menu()
        self._toolbar()
        body = ttk.Frame(root, padding=(10, 8, 10, 6)); body.pack(fill="both", expand=True)
        left = ttk.Frame(body, width=370); left.pack(side="left", fill="y"); left.pack_propagate(False)
        self._features(left)
        self._game_box(left)
        self._log_box(body)
        self._statusbar()

        fb.Control.start()                      # F11 / F12 hotkeys
        self.root.after(200, self.tick)

    # ------------------------------------------------------------------ layout
    def _menu(self):
        m = tk.Menu(self.root)
        arq = tk.Menu(m, tearoff=0)
        arq.add_command(label="Abrir pasta de logs", command=self.open_logs)
        arq.add_command(label="Salvar captura do jogo", command=self.save_capture)
        arq.add_separator()
        arq.add_command(label="Sair", command=self.on_close)
        m.add_cascade(label="Arquivo", menu=arq)
        cfgm = tk.Menu(m, tearoff=0)
        cfgm.add_command(label="Abrir config.json", command=lambda: os.startfile(fb.CFG_PATH))
        cfgm.add_command(label="Abrir pasta do programa", command=lambda: os.startfile(fb.HERE))
        m.add_cascade(label="Configurações", menu=cfgm)
        aj = tk.Menu(m, tearoff=0)
        aj.add_command(label="Como usar", command=self.show_help)
        aj.add_command(label="Sobre", command=lambda: messagebox.showinfo(
            "Sobre", f"{APP_TITLE}\nBot para o minigame Evoluindo Artina do Epic Seven.\n\n"
                     "github.com/Ravimasi/epic7-artina-bot"))
        m.add_cascade(label="Ajuda", menu=aj)
        self.root.config(menu=m)

    def _toolbar(self):
        bar = ttk.Frame(self.root, padding=(10, 8)); bar.pack(fill="x")
        self.btn_start = ttk.Button(bar, text="Iniciar", width=12, command=self.start)
        self.btn_pause = ttk.Button(bar, text="Pausar (F11)", width=12, command=self.pause)
        self.btn_stop = ttk.Button(bar, text="Parar (F12)", width=12, command=self.stop)
        for b in (self.btn_start, self.btn_pause, self.btn_stop): b.pack(side="left", padx=(0, 6))
        ttk.Label(bar, text="Estado:").pack(side="left", padx=(12, 4))
        self.lbl_state = tk.Label(bar, text="Parado", font=("Segoe UI", 9, "bold"), fg="#555555")
        self.lbl_state.pack(side="left")
        ttk.Separator(self.root).pack(fill="x")

    def _features(self, parent):
        box = ttk.LabelFrame(parent, text="Automações", padding=(10, 4, 10, 8))
        box.pack(fill="x")
        self.fvars = {}
        for key, label in FEATURES:
            v = tk.BooleanVar(value=self.cfg["features"].get(key, True))
            ttk.Checkbutton(box, text=label, variable=v, command=self.save_settings).pack(anchor="w", pady=1)
            self.fvars[key] = v
        ttk.Separator(box).pack(fill="x", pady=(6, 6))

        row = ttk.Frame(box); row.pack(fill="x", pady=1)
        ttk.Label(row, text="Vender com armazenamento em").pack(side="left")
        self.sell_var = tk.StringVar(value=str(self.cfg["sell_at_percent"]))
        sp = ttk.Spinbox(row, from_=40, to=100, increment=5, width=4, textvariable=self.sell_var,
                         command=self.save_settings)
        sp.pack(side="left", padx=4); sp.bind("<FocusOut>", lambda e: self.save_settings())
        sp.bind("<Return>", lambda e: self.save_settings())
        ttk.Label(row, text="%").pack(side="left")

        row = ttk.Frame(box); row.pack(fill="x", pady=1)
        ttk.Label(row, text="Reset do Pedido às").pack(side="left")
        self.reset_var = tk.StringVar(value=str(self.cfg["daily_reset_hour"]))
        sp = ttk.Spinbox(row, from_=0, to=23, increment=1, width=3, textvariable=self.reset_var,
                         command=self.save_settings)
        sp.pack(side="left", padx=4); sp.bind("<FocusOut>", lambda e: self.save_settings())
        sp.bind("<Return>", lambda e: self.save_settings())
        ttk.Label(row, text=":00").pack(side="left")

    def _game_box(self, parent):
        box = ttk.LabelFrame(parent, text="Jogo", padding=(10, 4, 10, 8))
        box.pack(fill="x", pady=(10, 0))
        box.columnconfigure(1, weight=1)
        self.info = {}
        rows = [("window", "Janela"), ("stash", "Armazenamento"), ("fever", "Fever"), ("quest", "Missão"),
                ("dots", "Desafiar"), ("silver", "Prata"), ("pedido", "Pedido diário")]
        for i, (key, label) in enumerate(rows):
            ttk.Label(box, text=label, foreground="#555555").grid(row=i, column=0, sticky="nw", pady=1, padx=(0, 10))
            v = ttk.Label(box, text="—", wraplength=215, justify="left")
            v.grid(row=i, column=1, sticky="w", pady=1)
            self.info[key] = v

    def _log_box(self, parent):
        box = ttk.LabelFrame(parent, text="Registro", padding=(10, 4, 10, 8))
        box.pack(side="left", fill="both", expand=True, padx=(10, 0))
        frame = ttk.Frame(box); frame.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(frame, columns=("t", "m"), show="headings", selectmode="browse")
        self.tree.heading("t", text="Hora", anchor="w"); self.tree.heading("m", text="Ação", anchor="w")
        self.tree.column("t", width=70, stretch=False); self.tree.column("m", width=400)
        sb = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="both", expand=True); sb.pack(side="right", fill="y")
        foot = ttk.Frame(box); foot.pack(fill="x", pady=(6, 0))
        self.lbl_today = ttk.Label(foot, text="", foreground="#555555"); self.lbl_today.pack(side="left")
        link = tk.Label(foot, text="Abrir pasta de logs", fg="#0055a5", cursor="hand2", font=("Segoe UI", 9, "underline"))
        link.pack(side="right"); link.bind("<Button-1>", lambda e: self.open_logs())

    def _statusbar(self):
        bar = tk.Frame(self.root, bd=1, relief="sunken"); bar.pack(fill="x", side="bottom")
        self.sb_main = ttk.Label(bar, text="Parado", padding=(8, 1)); self.sb_main.pack(side="left")
        ttk.Separator(bar, orient="vertical").pack(side="left", fill="y")
        self.sb_pedido = ttk.Label(bar, text="", padding=(8, 1)); self.sb_pedido.pack(side="left")
        ttk.Separator(bar, orient="vertical").pack(side="left", fill="y")
        ttk.Label(bar, text="O mouse não é usado", padding=(8, 1)).pack(side="left")

    # ------------------------------------------------------------------ actions
    def save_settings(self):
        for k, v in self.fvars.items(): self.cfg["features"][k] = bool(v.get())
        try: self.cfg["sell_at_percent"] = max(10, min(100, int(self.sell_var.get())))
        except ValueError: pass
        try: self.cfg["daily_reset_hour"] = max(0, min(23, int(self.reset_var.get())))
        except ValueError: pass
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
                fb.log(f"Erro inesperado: {e!r}")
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
            messagebox.showinfo("Captura salva", f"Salvo em:\n{path}")
        except Exception as e:
            messagebox.showerror("Erro", str(e))

    def show_help(self):
        messagebox.showinfo("Como usar",
            "1. Abra o Epic Seven e entre no Evoluindo Artina (tela da forja).\n"
            "2. Clique em Iniciar.\n\n"
            "• Pode usar o PC normalmente: o bot não usa seu mouse e funciona com o jogo atrás de outras janelas.\n"
            "• Não minimize o jogo.\n"
            "• F11 pausa/continua e F12 para, mesmo com o jogo em foco.\n"
            "• Se o bot não conseguir voltar para a tela da forja, ele pausa sozinho.")

    def on_close(self):
        if fb.Control.running:
            fb.Control.request_stop()
            if self.thread: self.thread.join(timeout=3)
        self.root.destroy()

    # ------------------------------------------------------------------ refresh
    def tick(self):
        try:
            n = 0
            while n < 200:
                t, m = self.logq.get_nowait(); n += 1
                self.tree.insert("", 0, values=(t, m))
            # (queue empty raises)
        except queue.Empty:
            pass
        kids = self.tree.get_children()
        if len(kids) > 500: self.tree.delete(*kids[500:])
        self.refresh()
        self.root.after(250, self.tick)

    def refresh(self):
        S = fb.STATUS
        state = "stopped" if not fb.Control.running else ("paused" if fb.Control.paused else "running")
        text, color = STATE_TEXT[state]
        self.lbl_state.config(text=text, fg=color)
        self.btn_start.config(text="Continuar" if state == "paused" else "Iniciar",
                              state="disabled" if state == "running" else "normal")
        self.btn_pause.config(state="normal" if state == "running" else "disabled")
        self.btn_stop.config(state="disabled" if state == "stopped" else "normal")
        if state == "running": self.sb_main.config(text=f"Rodando há {fmt_elapsed(time.time() - S['started'])}")
        elif state == "paused": self.sb_main.config(text="Pausado — F11 continua")
        else: self.sb_main.config(text="Parado — clique em Iniciar")

        I = self.info
        I["window"].config(text=S["window"] or ("—" if state == "stopped" else "procurando..."))
        if S["stash"]:
            a, b = S["stash"]
            I["stash"].config(text=f"{a} / {b} (vende em {round(b * self.cfg['sell_at_percent'] / 100)})")
        else:
            I["stash"].config(text="—")
        I["fever"].config(text=S["fever"] or "—")
        q = S["quest"]
        title = " ".join(S["quest_title"].split())
        I["quest"].config(text=(f"{title} — {q[0]}/{q[1]}" if title else f"{q[0]}/{q[1]}") if q else (title or "—"))
        I["dots"].config(text=f"{sum(S['dots'])} de 4 requisitos" if S["dots"] else "—")
        I["silver"].config(text=fmt_money(S["silver"]))
        now = time.time()
        done_until = fb.load_state().get("pedido_done_until", 0)
        if done_until > now:
            when = time.strftime("%d/%m %H:%M", time.localtime(done_until))
            I["pedido"].config(text=f"concluído (volta {when})")
            self.sb_pedido.config(text=f"Próximo Pedido: {when}")
        elif state != "stopped" and S["next_pedido"] > now:
            when = time.strftime("%H:%M", time.localtime(S["next_pedido"]))
            I["pedido"].config(text=f"pendente, tenta de novo às {when}")
            self.sb_pedido.config(text="Pedido: pendente")
        else:
            I["pedido"].config(text="pendente")
            self.sb_pedido.config(text="Pedido: pendente")
        st = fb._stats_today()
        self.lbl_today.config(text=f"Hoje: {st['vendas']} vendas, {st['fevers']} Fevers, "
                                   f"{st['missoes']} missões, {st['melhorias']} melhorias")


def main():
    root = tk.Tk()
    try:
        app = App(root)
        if "--iniciar" in sys.argv:            # shortcut option: start the bot right away
            root.after(1000, app.start)
    except Exception as e:
        messagebox.showerror(APP_TITLE, f"Erro ao abrir: {e!r}")
        raise
    root.mainloop()


if __name__ == "__main__":
    main()
