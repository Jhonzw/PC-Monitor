"""
PC Monitor - widget flutuante leve (CPU / GPU / RAM / consumo em W).

Rode pelo atalho "PC Monitor.vbs" (sobe como administrador, sem console).
Para depurar: rode "debug.bat".
"""
import os
import json
import tkinter as tk
import tkinter.font as tkfont

import sensors

HERE = os.path.dirname(os.path.abspath(__file__))
CFG = os.path.join(HERE, "config.json")
REFRESH_MS = 1500

# --- cores ---
BG = "#10131a"
FG = "#e8eaed"
MUTED = "#79808f"
ACCENT = "#ffd24a"
WARN = "#e3b341"
BAD = "#f85149"
SEP = "#2a2f3a"


def temp_color(t):
    if t is None:
        return MUTED
    if t >= 85:
        return BAD
    if t >= 75:
        return WARN
    return FG


def usage_color(p):
    if p is None:
        return MUTED
    if p >= 90:
        return BAD
    if p >= 75:
        return WARN
    return FG


def load_pos():
    try:
        with open(CFG, encoding="utf-8") as f:
            d = json.load(f)
        return int(d["x"]), int(d["y"])
    except Exception:
        return None


def save_pos(x, y):
    try:
        with open(CFG, "w", encoding="utf-8") as f:
            json.dump({"x": x, "y": y}, f)
    except Exception:
        pass


class Monitor(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("PC Monitor")
        self.overrideredirect(True)        # sem barra de titulo
        self.attributes("-topmost", True)  # sempre no topo
        self.attributes("-alpha", 0.97)
        self.configure(bg=BG)

        self.mono = tkfont.Font(family="Consolas", size=11)
        self.small = tkfont.Font(family="Segoe UI", size=8)
        self.smallb = tkfont.Font(family="Segoe UI", size=8, weight="bold")

        outer = tk.Frame(self, bg=SEP)          # borda fina
        outer.pack(fill="both", expand=True)
        self.pad = tk.Frame(outer, bg=BG, padx=12, pady=8)
        self.pad.pack(fill="both", expand=True, padx=1, pady=1)

        self._build()
        self._wire_drag()
        self._wire_menu()

        # posicao: salva ou canto superior direito
        self.update_idletasks()
        pos = load_pos()
        if pos:
            self.geometry("+%d+%d" % pos)
        else:
            x = self.winfo_screenwidth() - self.winfo_reqwidth() - 16
            self.geometry("+%d+40" % x)

        self.lift()
        self.attributes("-topmost", True)

        # aquece os sensores (1a leitura de potencia pode vir 0)
        sensors.read_all()
        self.after(300, self.refresh)

    # ----- construcao da UI -----
    def _row(self, r, name):
        lbl = tk.Label(self.pad, text=name, font=self.smallb, fg=MUTED, bg=BG,
                       width=4, anchor="w")
        lbl.grid(row=r, column=0, sticky="w", pady=1)
        v1 = tk.Label(self.pad, font=self.mono, fg=FG, bg=BG, width=5, anchor="e")
        v1.grid(row=r, column=1, sticky="e", padx=(6, 0))
        v2 = tk.Label(self.pad, font=self.mono, fg=FG, bg=BG, width=6, anchor="e")
        v2.grid(row=r, column=2, sticky="e", padx=(6, 0))
        v3 = tk.Label(self.pad, font=self.mono, fg=FG, bg=BG, width=7, anchor="e")
        v3.grid(row=r, column=3, sticky="e", padx=(6, 0))
        return v1, v2, v3

    def _build(self):
        # cabecalho
        head = tk.Frame(self.pad, bg=BG)
        head.grid(row=0, column=0, columnspan=4, sticky="ew", pady=(0, 4))
        head.columnconfigure(0, weight=1)
        self.title_lbl = tk.Label(head, text="PC Monitor", font=self.small,
                                  fg=MUTED, bg=BG, anchor="w")
        self.title_lbl.grid(row=0, column=0, sticky="w")
        close = tk.Label(head, text="✕", font=self.smallb, fg=MUTED, bg=BG,
                         cursor="hand2")
        close.grid(row=0, column=1, sticky="e")
        close.bind("<Button-1>", lambda e: self._quit())
        close.bind("<Enter>", lambda e: close.config(fg=BAD))
        close.bind("<Leave>", lambda e: close.config(fg=MUTED))

        self.cpu_u, self.cpu_t, self.cpu_p = self._row(1, "CPU")
        self.gpu_u, self.gpu_t, self.gpu_p = self._row(2, "GPU")
        # RAM: uso + "x/y GB" (ocupa as 2 ultimas colunas)
        tk.Label(self.pad, text="RAM", font=self.smallb, fg=MUTED, bg=BG,
                 width=4, anchor="w").grid(row=3, column=0, sticky="w", pady=1)
        self.ram_u = tk.Label(self.pad, font=self.mono, fg=FG, bg=BG, width=5, anchor="e")
        self.ram_u.grid(row=3, column=1, sticky="e", padx=(6, 0))
        self.ram_gb = tk.Label(self.pad, font=self.mono, fg=MUTED, bg=BG, anchor="e")
        self.ram_gb.grid(row=3, column=2, columnspan=2, sticky="e", padx=(6, 0))

        sep = tk.Frame(self.pad, bg=SEP, height=1)
        sep.grid(row=4, column=0, columnspan=4, sticky="ew", pady=6)

        tk.Label(self.pad, text="Total estimado", font=self.small, fg=MUTED,
                 bg=BG, anchor="w").grid(row=5, column=0, columnspan=2, sticky="w")
        self.total_lbl = tk.Label(self.pad, font=tkfont.Font(family="Consolas", size=12, weight="bold"),
                                  fg=ACCENT, bg=BG, anchor="e")
        self.total_lbl.grid(row=5, column=2, columnspan=2, sticky="e", padx=(6, 0))

    # ----- arrastar a janela -----
    def _wire_drag(self):
        for w in (self.pad, self.title_lbl):
            w.bind("<Button-1>", self._drag_start)
            w.bind("<B1-Motion>", self._drag_move)
            w.bind("<ButtonRelease-1>", self._drag_end)

    def _drag_start(self, e):
        self._dx, self._dy = e.x_root - self.winfo_x(), e.y_root - self.winfo_y()

    def _drag_move(self, e):
        self.geometry("+%d+%d" % (e.x_root - self._dx, e.y_root - self._dy))

    def _drag_end(self, e):
        save_pos(self.winfo_x(), self.winfo_y())

    # ----- menu de contexto -----
    def _wire_menu(self):
        self.menu = tk.Menu(self, tearoff=0)
        self._top = tk.BooleanVar(value=True)
        self.menu.add_checkbutton(label="Sempre no topo", variable=self._top,
                                  command=self._toggle_top)
        self.menu.add_command(label="Reposicionar (canto sup. direito)",
                              command=self._reset_pos)
        self.menu.add_separator()
        self.menu.add_command(label="Fechar", command=self._quit)
        self.bind("<Button-3>", lambda e: self.menu.tk_popup(e.x_root, e.y_root))
        self.bind("<Escape>", lambda e: self._quit())

    def _toggle_top(self):
        self.attributes("-topmost", self._top.get())

    def _reset_pos(self):
        x = self.winfo_screenwidth() - self.winfo_reqwidth() - 16
        self.geometry("+%d+40" % x)
        save_pos(x, 40)

    def _quit(self):
        try:
            save_pos(self.winfo_x(), self.winfo_y())
        except Exception:
            pass
        self.destroy()

    # ----- loop de atualizacao -----
    @staticmethod
    def _fmt(v, suffix, fmt="%.0f"):
        return (fmt % v) + suffix if v is not None else "—"

    def refresh(self):
        s = sensors.read_all()

        self.cpu_u.config(text=self._fmt(s["cpu_usage"], "%"),
                          fg=usage_color(s["cpu_usage"]))
        self.cpu_t.config(text=self._fmt(s["cpu_temp"], "°C"),
                          fg=temp_color(s["cpu_temp"]))
        self.cpu_p.config(text=self._fmt(s["cpu_power"], " W"))

        self.gpu_u.config(text=self._fmt(s["gpu_usage"], "%"),
                          fg=usage_color(s["gpu_usage"]))
        self.gpu_t.config(text=self._fmt(s["gpu_temp"], "°C"),
                          fg=temp_color(s["gpu_temp"]))
        self.gpu_p.config(text=self._fmt(s["gpu_power"], " W"))

        self.ram_u.config(text=self._fmt(s["ram_pct"], "%"),
                          fg=usage_color(s["ram_pct"]))
        if s["ram_used"] is not None:
            self.ram_gb.config(text="%.1f/%.0f GB" % (s["ram_used"], s["ram_total"]))

        self.total_lbl.config(text=self._fmt(s["total_power"], " W", "≈ %.0f"))

        if not s["is_admin"]:
            self.title_lbl.config(text="PC Monitor  (sem admin: CPU —)", fg=WARN)

        # reafirma "sempre no topo" (no Windows o flag as vezes nao pega na 1a vez)
        if self._top.get():
            self.attributes("-topmost", True)

        self.after(REFRESH_MS, self.refresh)


if __name__ == "__main__":
    sensors.init_lhm()
    sensors.init_gpu()
    Monitor().mainloop()
