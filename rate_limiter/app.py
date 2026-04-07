import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
import threading
import time
import random

from .rate_limiter import RateLimiter


class RateLimiterApp:
    """Tkinter GUI for the Rate Limiter simulation (Spanish interface)."""

    BG      = "#f8fafc"
    PANEL   = "#ffffff"
    ACCENT  = "#2563eb"
    ACCENT2 = "#0ea5e9"
    DANGER  = "#dc2626"
    SUCCESS = "#16a34a"
    WARN    = "#d97706"
    TEXT    = "#1e293b"
    MUTED   = "#64748b"
    MONO    = ("Courier New", 10)
    SANS    = ("Segoe UI", 10)
    SANS_B  = ("Segoe UI", 10, "bold")

    # Log tag colours (dark terminal background)
    TAG_OK   = "#4ade80"   # green
    TAG_DENY = "#f87171"   # red
    TAG_INFO = "#93c5fd"   # blue
    TAG_SIM  = "#fbbf24"   # amber
    TAG_TS   = "#94a3b8"   # slate

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Simulador de Rate Limiter — Lista Doblemente Enlazada")
        self.root.resizable(True, True)
        self.root.configure(bg=self.BG)
        self.root.minsize(980, 620)

        self.limiter = RateLimiter(max_requests=5, window_seconds=10)
        self._simulation_running = False
        self._sim_thread: threading.Thread | None = None

        self._build_ui()
        self._refresh_display()
        self._schedule_auto_refresh()

    # ─────────────────────────────────────────────
    # UI BUILD
    # ─────────────────────────────────────────────

    def _build_ui(self):
        self.root.columnconfigure(0, weight=0)
        self.root.columnconfigure(1, weight=1)
        self.root.rowconfigure(0, weight=1)

        self._build_left_panel()
        self._build_right_panel()

    def _build_left_panel(self):
        # Outer container — holds canvas + scrollbar, fixed width
        outer = tk.Frame(self.root, bg=self.PANEL, width=300)
        outer.grid(row=0, column=0, sticky="ns")
        outer.grid_propagate(False)
        outer.rowconfigure(0, weight=1)
        outer.columnconfigure(0, weight=1)

        canvas = tk.Canvas(outer, bg=self.PANEL, highlightthickness=0, width=282)
        canvas.grid(row=0, column=0, sticky="nsew")

        scrollbar = ttk.Scrollbar(outer, orient="vertical", command=canvas.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        canvas.configure(yscrollcommand=scrollbar.set)

        # Inner scrollable frame
        left = tk.Frame(canvas, bg=self.PANEL, padx=16, pady=16)
        window_id = canvas.create_window((0, 0), window=left, anchor="nw")

        def _on_resize(event):
            canvas.itemconfig(window_id, width=event.width)
        canvas.bind("<Configure>", _on_resize)

        def _on_content_change(_):
            canvas.configure(scrollregion=canvas.bbox("all"))
        left.bind("<Configure>", _on_content_change)

        # Mouse-wheel scrolling
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        canvas.bind_all("<MouseWheel>", _on_mousewheel)

        # ── Title ──
        tk.Label(left, text="Rate Limiter", bg=self.PANEL, fg=self.TEXT,
                 font=("Segoe UI", 15, "bold")).pack(anchor="w")
        tk.Label(left, text="Lista Doblemente Enlazada", bg=self.PANEL, fg=self.MUTED,
                 font=("Segoe UI", 9)).pack(anchor="w", pady=(0, 14))

        self._section(left, "Configuración del límite")
        self._build_config_section(left)

        ttk.Separator(left, orient="horizontal").pack(fill="x", pady=14)

        self._section(left, "Simulación de tráfico")
        self._build_simulation_section(left)

        ttk.Separator(left, orient="horizontal").pack(fill="x", pady=14)

        self._section(left, "Petición manual")
        self._build_manual_section(left)

    def _section(self, parent, title: str):
        tk.Label(parent, text=title, bg=self.PANEL, fg=self.MUTED,
                 font=("Segoe UI", 8, "bold")).pack(anchor="w", pady=(0, 6))

    def _build_manual_section(self, parent):
        tk.Label(parent, text="ID del cliente", bg=self.PANEL, fg=self.TEXT,
                 font=self.SANS).pack(anchor="w")
        self.client_var = tk.StringVar(value="cliente_A")
        tk.Entry(parent, textvariable=self.client_var, font=self.SANS,
                 relief="solid", bd=1).pack(fill="x", pady=(2, 8))

        tk.Label(parent, text="Índice (para insertar / eliminar)", bg=self.PANEL,
                 fg=self.TEXT, font=self.SANS).pack(anchor="w")
        self.index_var = tk.StringVar(value="0")
        tk.Entry(parent, textvariable=self.index_var, font=self.SANS,
                 relief="solid", bd=1).pack(fill="x", pady=(2, 10))

        actions = [
            ("Agregar petición (al final)",  self._add_request,  self.ACCENT),
            ("Agregar al inicio",            self._add_to_start, self.ACCENT),
            ("Insertar en posición",         self._insert_at,    self.ACCENT2),
            ("Eliminar en posición",         self._remove_at,    self.DANGER),
        ]
        for label, cmd, color in actions:
            self._btn(parent, label, cmd, color)

    def _build_simulation_section(self, parent):
        # Client IDs list
        tk.Label(parent, text="IDs de clientes (separados por coma)", bg=self.PANEL,
                 fg=self.TEXT, font=self.SANS).pack(anchor="w")
        self.sim_clients_var = tk.StringVar(value="A, B, C")
        tk.Entry(parent, textvariable=self.sim_clients_var, font=self.SANS,
                 relief="solid", bd=1).pack(fill="x", pady=(2, 8))

        # Count + delay row
        row = tk.Frame(parent, bg=self.PANEL)
        row.pack(fill="x", pady=(0, 8))

        tk.Label(row, text="Peticiones", bg=self.PANEL, fg=self.TEXT,
                 font=self.SANS).grid(row=0, column=0, sticky="w")
        tk.Label(row, text="Retardo (ms)", bg=self.PANEL, fg=self.TEXT,
                 font=self.SANS).grid(row=0, column=1, sticky="w", padx=(12, 0))

        self.sim_count_var = tk.StringVar(value="20")
        tk.Entry(row, textvariable=self.sim_count_var, font=self.SANS,
                 relief="solid", bd=1, width=6).grid(row=1, column=0, sticky="w")

        self.sim_delay_var = tk.StringVar(value="200")
        tk.Entry(row, textvariable=self.sim_delay_var, font=self.SANS,
                 relief="solid", bd=1, width=8).grid(row=1, column=1, sticky="w", padx=(12, 0))

        # Mode
        tk.Label(parent, text="Modo de envío", bg=self.PANEL, fg=self.TEXT,
                 font=self.SANS).pack(anchor="w")
        self.sim_mode_var = tk.StringVar(value="aleatorio")
        mode_frame = tk.Frame(parent, bg=self.PANEL)
        mode_frame.pack(anchor="w", pady=(2, 10))
        for text, val in [("Aleatorio", "aleatorio"), ("Secuencial", "secuencial"),
                           ("Un cliente", "single")]:
            tk.Radiobutton(mode_frame, text=text, variable=self.sim_mode_var, value=val,
                           bg=self.PANEL, fg=self.TEXT, font=self.SANS,
                           activebackground=self.PANEL).pack(side="left")

        # Progress bar
        self.sim_progress = ttk.Progressbar(parent, mode="determinate")
        self.sim_progress.pack(fill="x", pady=(0, 6))

        self.sim_label_var = tk.StringVar(value="Inactivo")
        tk.Label(parent, textvariable=self.sim_label_var, bg=self.PANEL, fg=self.MUTED,
                 font=("Segoe UI", 8)).pack(anchor="w", pady=(0, 6))

        # Start / Stop
        btn_row = tk.Frame(parent, bg=self.PANEL)
        btn_row.pack(fill="x")
        self.start_btn = self._btn(btn_row, "Iniciar simulación", self._start_simulation,
                                   self.SUCCESS, pack=False)
        self.start_btn.pack(side="left", fill="x", expand=True, padx=(0, 4))
        self.stop_btn = self._btn(btn_row, "Detener", self._stop_simulation,
                                  self.DANGER, pack=False)
        self.stop_btn.pack(side="left")
        self.stop_btn.configure(state="disabled")

    def _build_config_section(self, parent):
        row = tk.Frame(parent, bg=self.PANEL)
        row.pack(fill="x", pady=(0, 8))

        tk.Label(row, text="Límite", bg=self.PANEL, fg=self.TEXT,
                 font=self.SANS).grid(row=0, column=0, sticky="w")
        tk.Label(row, text="Ventana (seg)", bg=self.PANEL, fg=self.TEXT,
                 font=self.SANS).grid(row=0, column=1, sticky="w", padx=(12, 0))

        self.limit_var = tk.StringVar(value="5")
        tk.Entry(row, textvariable=self.limit_var, font=self.SANS,
                 relief="solid", bd=1, width=6).grid(row=1, column=0, sticky="w")

        self.window_var = tk.StringVar(value="10")
        tk.Entry(row, textvariable=self.window_var, font=self.SANS,
                 relief="solid", bd=1, width=8).grid(row=1, column=1, sticky="w", padx=(12, 0))

        self._btn(parent, "Aplicar configuración", self._apply_config, "#7c3aed")
        self._btn(parent, "Limpiar registro", self._clear_log, "#475569")

    def _btn(self, parent, label, cmd, color, pack=True):
        b = tk.Button(
            parent, text=label, command=cmd,
            bg=color, fg="#ffffff",
            font=self.SANS, relief="flat", bd=0,
            padx=8, pady=7, cursor="hand2",
            activebackground=color, activeforeground="#ffffff"
        )
        if pack:
            b.pack(fill="x", pady=2)
        return b

    def _build_right_panel(self):
        right = tk.Frame(self.root, bg=self.BG, padx=12, pady=16)
        right.grid(row=0, column=1, sticky="nsew")
        right.rowconfigure(1, weight=3)
        right.rowconfigure(3, weight=1)
        right.columnconfigure(0, weight=1)

        # ── Stats bar ──
        self.stats_frame = tk.Frame(right, bg=self.BG)
        self.stats_frame.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        self._build_stats_bar()

        # ── Live log ──
        log_lf = tk.LabelFrame(right, text="Registro en vivo", bg=self.PANEL, fg=self.TEXT,
                                font=self.SANS_B, bd=1, relief="solid")
        log_lf.grid(row=1, column=0, sticky="nsew", pady=(0, 10))
        log_lf.rowconfigure(0, weight=1)
        log_lf.columnconfigure(0, weight=1)

        self.log_text = tk.Text(
            log_lf, font=self.MONO, bg="#0f172a", fg="#e2e8f0",
            relief="flat", bd=0, state="disabled", wrap="none"
        )
        self.log_text.grid(row=0, column=0, sticky="nsew")
        log_scroll_y = ttk.Scrollbar(log_lf, orient="vertical", command=self.log_text.yview)
        log_scroll_y.grid(row=0, column=1, sticky="ns")
        self.log_text.configure(yscrollcommand=log_scroll_y.set)

        # Configure colour tags on the Text widget
        self.log_text.tag_configure("ok",   foreground=self.TAG_OK)
        self.log_text.tag_configure("deny", foreground=self.TAG_DENY)
        self.log_text.tag_configure("info", foreground=self.TAG_INFO)
        self.log_text.tag_configure("sim",  foreground=self.TAG_SIM)
        self.log_text.tag_configure("ts",   foreground=self.TAG_TS)

        # ── Queue state ──
        queue_lf = tk.LabelFrame(right, text="Estado de la cola (lista enlazada)",
                                 bg=self.PANEL, fg=self.TEXT,
                                 font=self.SANS_B, bd=1, relief="solid")
        queue_lf.grid(row=3, column=0, sticky="nsew")
        queue_lf.rowconfigure(0, weight=1)
        queue_lf.columnconfigure(0, weight=1)

        self.display = tk.Text(
            queue_lf, font=self.MONO, bg=self.PANEL, fg=self.TEXT,
            relief="flat", bd=0, state="disabled", wrap="none", height=8
        )
        self.display.grid(row=0, column=0, sticky="nsew")
        disp_scroll = ttk.Scrollbar(queue_lf, orient="vertical", command=self.display.yview)
        disp_scroll.grid(row=0, column=1, sticky="ns")
        self.display.configure(yscrollcommand=disp_scroll.set)

    def _build_stats_bar(self):
        self._stat_total  = self._stat_card("Total enviadas", "0")
        self._stat_ok     = self._stat_card("Aceptadas",      "0")
        self._stat_denied = self._stat_card("Rechazadas",     "0")
        self._stat_queue  = self._stat_card("En cola ahora",  "0")

    def _stat_card(self, label: str, initial: str) -> tk.StringVar:
        card = tk.Frame(self.stats_frame, bg=self.PANEL, padx=14, pady=8,
                        relief="solid", bd=1)
        card.pack(side="left", padx=(0, 8))
        var = tk.StringVar(value=initial)
        tk.Label(card, textvariable=var, bg=self.PANEL, fg=self.TEXT,
                 font=("Segoe UI", 18, "bold")).pack()
        tk.Label(card, text=label, bg=self.PANEL, fg=self.MUTED,
                 font=("Segoe UI", 8)).pack()
        return var

    # ─────────────────────────────────────────────
    # STATS STATE
    # ─────────────────────────────────────────────

    _total  = 0
    _ok     = 0
    _denied = 0

    def _record(self, allowed: bool):
        self._total  += 1
        if allowed:
            self._ok += 1
        else:
            self._denied += 1
        self._update_stats()

    def _update_stats(self):
        self._stat_total.set(str(self._total))
        self._stat_ok.set(str(self._ok))
        self._stat_denied.set(str(self._denied))
        self._stat_queue.set(str(len(self.limiter.log)))

    # ─────────────────────────────────────────────
    # INPUT HELPERS
    # ─────────────────────────────────────────────

    def _get_client_id(self) -> str | None:
        cid = self.client_var.get().strip()
        if not cid:
            messagebox.showwarning("Entrada inválida", "Por favor ingresa un ID de cliente.")
            return None
        return cid

    def _get_index(self) -> int | None:
        try:
            return int(self.index_var.get().strip())
        except ValueError:
            messagebox.showwarning("Entrada inválida", "El índice debe ser un número entero.")
            return None

    # ─────────────────────────────────────────────
    # MANUAL ACTIONS
    # ─────────────────────────────────────────────

    def _add_request(self):
        cid = self._get_client_id()
        if cid is None:
            return
        allowed, msg = self.limiter.allow_request(cid)
        self._record(allowed)
        self._log(msg, "ok" if allowed else "deny")
        self._refresh_display()

    def _add_to_start(self):
        cid = self._get_client_id()
        if cid is None:
            return
        msg = self.limiter.force_add_to_start(cid)
        self._log(msg, "info")
        self._update_stats()
        self._refresh_display()

    def _insert_at(self):
        cid = self._get_client_id()
        if cid is None:
            return
        idx = self._get_index()
        if idx is None:
            return
        try:
            msg = self.limiter.force_insert_at(idx, cid)
            self._log(msg, "info")
        except IndexError as e:
            self._log(f"Error: {e}", "deny")
        self._update_stats()
        self._refresh_display()

    def _remove_at(self):
        idx = self._get_index()
        if idx is None:
            return
        try:
            msg = self.limiter.remove_at(idx)
            self._log(msg, "info")
        except IndexError as e:
            self._log(f"Error: {e}", "deny")
        self._update_stats()
        self._refresh_display()

    def _apply_config(self):
        try:
            limit  = int(self.limit_var.get().strip())
            window = int(self.window_var.get().strip())
            if limit < 1 or window < 1:
                raise ValueError
        except ValueError:
            messagebox.showwarning(
                "Configuración inválida",
                "El límite y la ventana deben ser enteros positivos."
            )
            return
        self.limiter.update_config(max_requests=limit, window_seconds=window)
        self._log(f"Configuración actualizada — límite={limit}, ventana={window}s", "sim")
        self._update_stats()
        self._refresh_display()

    def _clear_log(self):
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.configure(state="disabled")
        self._log("Registro limpiado.", "info")

    # ─────────────────────────────────────────────
    # SIMULATION
    # ─────────────────────────────────────────────

    def _parse_sim_clients(self) -> list[str] | None:
        raw = self.sim_clients_var.get()
        clients = [c.strip() for c in raw.split(",") if c.strip()]
        if not clients:
            messagebox.showwarning("Simulación", "Ingresa al menos un ID de cliente.")
            return None
        return clients

    def _start_simulation(self):
        clients = self._parse_sim_clients()
        if clients is None:
            return
        try:
            total = int(self.sim_count_var.get().strip())
            delay = int(self.sim_delay_var.get().strip())
            if total < 1 or delay < 0:
                raise ValueError
        except ValueError:
            messagebox.showwarning("Simulación",
                                   "Peticiones y retardo deben ser enteros positivos.")
            return

        mode = self.sim_mode_var.get()
        self._simulation_running = True
        self.start_btn.configure(state="disabled")
        self.stop_btn.configure(state="normal")
        self.sim_progress["maximum"] = total
        self.sim_progress["value"] = 0

        self._log(
            f"── Simulación iniciada: {total} peticiones, modo={mode}, "
            f"retardo={delay}ms, clientes={clients} ──",
            "sim"
        )

        self._sim_thread = threading.Thread(
            target=self._run_simulation,
            args=(clients, total, delay, mode),
            daemon=True
        )
        self._sim_thread.start()

    def _run_simulation(self, clients: list[str], total: int, delay_ms: int, mode: str):
        delay_s = delay_ms / 1000.0
        for i in range(total):
            if not self._simulation_running:
                break

            if mode == "aleatorio":
                cid = random.choice(clients)
            elif mode == "secuencial":
                cid = clients[i % len(clients)]
            else:  # single — use first client only
                cid = clients[0]

            allowed, msg = self.limiter.allow_request(cid)

            # All GUI updates must go through the main thread
            self.root.after(0, self._sim_tick, allowed, msg, i + 1, total)

            if delay_s > 0:
                time.sleep(delay_s)

        self.root.after(0, self._simulation_done)

    def _sim_tick(self, allowed: bool, msg: str, done: int, total: int):
        self._record(allowed)
        self._log(msg, "ok" if allowed else "deny")
        self.sim_progress["value"] = done
        self.sim_label_var.set(f"{done}/{total} peticiones enviadas")
        self._refresh_display()

    def _simulation_done(self):
        self._simulation_running = False
        self.start_btn.configure(state="normal")
        self.stop_btn.configure(state="disabled")
        self.sim_label_var.set(
            f"Finalizado — {self._ok} aceptadas, {self._denied} rechazadas"
        )
        self._log("── Simulación finalizada ──", "sim")

    def _stop_simulation(self):
        self._simulation_running = False
        self.stop_btn.configure(state="disabled")
        self.start_btn.configure(state="normal")
        self._log("── Simulación detenida por el usuario ──", "sim")

    # ─────────────────────────────────────────────
    # DISPLAY HELPERS
    # ─────────────────────────────────────────────

    def _refresh_display(self):
        self.display.configure(state="normal")
        self.display.delete("1.0", "end")
        self.display.insert("end", self.limiter.get_status())
        self.display.configure(state="disabled")

    def _log(self, message: str, tag: str = "info"):
        ts = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        self.log_text.configure(state="normal")
        self.log_text.insert("end", f"[{ts}] ", "ts")
        self.log_text.insert("end", f"{message}\n", tag)
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def _schedule_auto_refresh(self):
        """Refresh the queue display every second to show expiry in real time."""
        self._refresh_display()
        self._update_stats()
        self.root.after(1000, self._schedule_auto_refresh)
