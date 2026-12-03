import tkinter as tk
from tkinter import ttk
from typing import Any, Callable, Dict, List, Optional, Tuple


# ============================================================
# Paleta de colores (modo oscuro) y tipografías
# ============================================================
COLORS: Dict[str, str] = {
    "bg":          "#0f172a",   # Fondo general (slate-900)
    "surface":     "#1e293b",   # Tarjetas / paneles (slate-800)
    "surface_alt": "#273449",   # Hover de tarjetas
    "border":      "#334155",   # Bordes (slate-700)
    "cell":        "#16213a",   # Casillas del tablero
    "cell_hover":  "#22314f",   # Casilla con cursor encima
    "cell_win":    "#1f3d2f",   # Casillas de la línea ganadora
    "text":        "#e2e8f0",   # Texto principal
    "muted":       "#94a3b8",   # Texto secundario
    "accent":      "#6366f1",   # Indigo (botones / foco)
    "accent_hover": "#818cf8",
    "x":           "#22d3ee",   # Color de la X (cian)
    "o":           "#f472b6",   # Color de la O (rosa)
    "success":     "#34d399",
    "warning":     "#fbbf24",
    "danger":      "#f87171",
}

# El controlador envía nombres de color genéricos; se traducen a la paleta.
STATUS_COLORS: Dict[str, str] = {
    "blue":   COLORS["accent_hover"],
    "orange": COLORS["warning"],
    "green":  COLORS["x"],        # Gana X
    "red":    COLORS["o"],        # Gana O
    "gray":   COLORS["muted"],
}

FONT_FAMILY = "Segoe UI"
FONT_TITLE = (FONT_FAMILY, 18, "bold")
FONT_SUBTITLE = (FONT_FAMILY, 9)
FONT_SECTION = (FONT_FAMILY, 10, "bold")
FONT_BODY = (FONT_FAMILY, 9)
FONT_METRIC = (FONT_FAMILY, 16, "bold")
FONT_CELL = (FONT_FAMILY, 24, "bold")
FONT_STATUS = (FONT_FAMILY, 11, "bold")

WIN_LINES: List[List[Tuple[int, int]]] = (
    [[(r, c) for c in range(3)] for r in range(3)] +
    [[(r, c) for r in range(3)] for c in range(3)] +
    [[(i, i) for i in range(3)], [(i, 2 - i) for i in range(3)]]
)


class GuiView(tk.Tk):
    """
    Vista (MVC) del Tres en Raya con tema oscuro moderno.
    Sólo usa la librería estándar: tkinter + tkinter.ttk.
    """
    def __init__(self) -> None:
        super().__init__()
        self.title("Tres en Raya AI - MVC")
        self.geometry("1280x720")
        self.minsize(1150, 660)
        self.configure(bg=COLORS["bg"])

        # Callbacks (deben ser inyectados por el Controlador)
        self.on_cell_click: Optional[Callable[[int, int], None]] = None
        self.on_mode_change: Optional[Callable[[str], None]] = None
        self.on_reset_game: Optional[Callable[[], None]] = None
        self.on_difficulty_change: Optional[Callable[[str], None]] = None
        self.on_starter_change: Optional[Callable[[str], None]] = None
        self.on_toggle_pause: Optional[Callable[[], None]] = None
        self.on_step_turn: Optional[Callable[[], None]] = None

        # Estado visual interno
        self._board_enabled: bool = True
        self._symbols: List[List[str]] = [[" "] * 3 for _ in range(3)]
        self._tree_panel_visible: bool = False
        self._tree_zoom: float = 1.0
        self._last_trace_data: Optional[Dict[str, Any]] = None
        self._last_agent_name: str = ""

        self._configure_style()
        self._create_widgets()

    # ==========================================
    # Tema ttk
    # ==========================================
    def _configure_style(self) -> None:
        style = ttk.Style(self)
        style.theme_use("clam")  # 'clam' permite personalizar colores y bordes

        style.configure(".", background=COLORS["bg"], foreground=COLORS["text"],
                        font=FONT_BODY, bordercolor=COLORS["border"],
                        focuscolor=COLORS["accent"])

        # Frames
        style.configure("App.TFrame", background=COLORS["bg"])
        style.configure("Card.TFrame", background=COLORS["surface"],
                        relief="solid", borderwidth=1, bordercolor=COLORS["border"])
        style.configure("Metric.TFrame", background=COLORS["bg"],
                        relief="ridge", borderwidth=2, bordercolor=COLORS["border"],
                        lightcolor=COLORS["border"], darkcolor=COLORS["border"])

        # Labels
        style.configure("Title.TLabel", background=COLORS["bg"],
                        foreground=COLORS["text"], font=FONT_TITLE)
        style.configure("Subtitle.TLabel", background=COLORS["bg"],
                        foreground=COLORS["muted"], font=FONT_SUBTITLE)
        style.configure("Section.TLabel", background=COLORS["surface"],
                        foreground=COLORS["text"], font=FONT_SECTION)
        style.configure("Card.TLabel", background=COLORS["surface"],
                        foreground=COLORS["muted"], font=FONT_BODY)
        style.configure("MetricTitle.TLabel", background=COLORS["bg"],
                        foreground=COLORS["muted"], font=(FONT_FAMILY, 9, "bold"))
        style.configure("MetricNodes.TLabel", background=COLORS["bg"],
                        foreground=COLORS["x"], font=FONT_METRIC)
        style.configure("MetricTime.TLabel", background=COLORS["bg"],
                        foreground=COLORS["o"], font=FONT_METRIC)
        style.configure("Status.TLabel", background=COLORS["surface"],
                        foreground=COLORS["accent_hover"], font=FONT_STATUS)

        # Botón principal (con hover vía style.map)
        style.configure("Accent.TButton", background=COLORS["accent"],
                        foreground="#ffffff", font=(FONT_FAMILY, 10, "bold"),
                        borderwidth=0, padding=(10, 6), relief="flat",
                        lightcolor=COLORS["accent"], darkcolor=COLORS["accent"])
        style.map("Accent.TButton",
                  background=[("pressed", COLORS["accent"]), ("active", COLORS["accent_hover"])],
                  lightcolor=[("active", COLORS["accent_hover"])],
                  darkcolor=[("active", COLORS["accent_hover"])])

        # Combobox oscuro
        style.configure("Dark.TCombobox", fieldbackground=COLORS["bg"],
                        background=COLORS["border"], foreground=COLORS["text"],
                        arrowcolor=COLORS["text"], bordercolor=COLORS["border"],
                        lightcolor=COLORS["border"], darkcolor=COLORS["border"],
                        padding=6)
        style.map("Dark.TCombobox",
                  fieldbackground=[("readonly", COLORS["bg"])],
                  foreground=[("readonly", COLORS["text"])],
                  selectbackground=[("readonly", COLORS["bg"])],
                  selectforeground=[("readonly", COLORS["text"])],
                  bordercolor=[("focus", COLORS["accent"]), ("hover", COLORS["accent"])],
                  background=[("active", COLORS["accent"])])
        # Lista desplegable del Combobox (es un tk.Listbox interno)
        self.option_add("*TCombobox*Listbox.background", COLORS["surface"])
        self.option_add("*TCombobox*Listbox.foreground", COLORS["text"])
        self.option_add("*TCombobox*Listbox.selectBackground", COLORS["accent"])
        self.option_add("*TCombobox*Listbox.selectForeground", "#ffffff")
        self.option_add("*TCombobox*Listbox.font", FONT_BODY)

        style.configure("Dark.TSeparator", background=COLORS["border"])

    # ==========================================
    # Construcción de la interfaz
    # ==========================================
    def _create_widgets(self) -> None:
        # Contenedor principal
        self.main_frame = ttk.Frame(self, style="App.TFrame", padding=14)
        self.main_frame.pack(fill=tk.BOTH, expand=True)

        # ---------------- Encabezado ----------------
        header = ttk.Frame(self.main_frame, style="App.TFrame")
        header.pack(fill=tk.X, pady=(0, 10))
        ttk.Label(header, text="Tres en Raya  ·  Inteligencia Artificial",
                  style="Title.TLabel").pack(anchor=tk.W)
        ttk.Label(header, text="Minimax vs Árbol de Decisión (ID3) — Arquitectura MVC",
                  style="Subtitle.TLabel").pack(anchor=tk.W)

        body = ttk.Frame(self.main_frame, style="App.TFrame")
        body.pack(fill=tk.BOTH, expand=True)

        # ---------------------------------------------------------
        # Columna Izquierda (Ancho fijo 340px, sin expandir)
        # ---------------------------------------------------------
        self.left_col = ttk.Frame(body, style="App.TFrame", width=340)
        self.left_col.pack(side=tk.LEFT, fill=tk.Y)
        self.left_col.pack_propagate(False)

        # Arriba: Tarjeta con tablero 3x3 compacto
        board_card = ttk.Frame(self.left_col, style="Card.TFrame", padding=8)
        board_card.pack(fill=tk.X, pady=(0, 8))

        self.board_frame = tk.Frame(board_card, bg=COLORS["surface"])
        self.board_frame.pack(pady=6)

        # Las casillas son tk.Label para controlar totalmente colores y hover
        self.buttons: List[List[tk.Label]] = []
        for r in range(3):
            row_btns: List[tk.Label] = []
            for c in range(3):
                cell = tk.Label(
                    self.board_frame, text=" ", font=FONT_CELL,
                    width=3, height=1, bg=COLORS["cell"], fg=COLORS["text"],
                    highlightthickness=2, highlightbackground=COLORS["border"],
                    highlightcolor=COLORS["border"], cursor="hand2", pady=4,
                )
                cell.grid(row=r, column=c, padx=4, pady=4)
                cell.bind("<Button-1>", lambda _e, row=r, col=c: self._handle_cell_click(row, col))
                cell.bind("<Enter>", lambda _e, row=r, col=c: self._on_cell_enter(row, col))
                cell.bind("<Leave>", lambda _e, row=r, col=c: self._on_cell_leave(row, col))
                row_btns.append(cell)
            self.buttons.append(row_btns)

        # Medio: Tarjeta de Configuración
        config_card = ttk.Frame(self.left_col, style="Card.TFrame", padding=10)
        config_card.pack(fill=tk.X, pady=(0, 8))

        ttk.Label(config_card, text="⚙  Configuración", style="Section.TLabel").pack(anchor=tk.W)

        # Selector de Modo de juego
        ttk.Label(config_card, text="Modo de juego", style="Card.TLabel").pack(anchor=tk.W, pady=(6, 2))
        self.mode_var = tk.StringVar(value="Human vs Human")
        modes = ["Human vs Human", "Human vs Minimax", "Human vs ML Tree", "Minimax vs Árbol ML"]
        self.mode_dropdown = ttk.Combobox(
            config_card, textvariable=self.mode_var, values=modes,
            state="readonly", style="Dark.TCombobox", font=FONT_BODY,
        )
        self.mode_dropdown.pack(fill=tk.X, pady=(0, 6))
        self.mode_dropdown.bind("<<ComboboxSelected>>", self._handle_mode_change)

        # Fila de selectores secundarios lado a lado: Dificultad y Empieza
        options_row = ttk.Frame(config_card, style="Card.TFrame")
        options_row.pack(fill=tk.X, pady=(0, 8))
        options_row.columnconfigure(0, weight=1, uniform="sub")
        options_row.columnconfigure(1, weight=1, uniform="sub")

        # Selector de Dificultad
        diff_box = ttk.Frame(options_row, style="Card.TFrame")
        diff_box.grid(row=0, column=0, sticky="nsew", padx=(0, 5))
        ttk.Label(diff_box, text="Dificultad:", style="Card.TLabel").pack(anchor=tk.W, pady=(0, 2))

        self.difficulty_var = tk.StringVar(value="Difícil")
        difficulties = ["Fácil", "Normal", "Difícil"]
        self.difficulty_dropdown = ttk.Combobox(
            diff_box, textvariable=self.difficulty_var, values=difficulties,
            state="readonly", style="Dark.TCombobox", font=FONT_BODY,
        )
        self.difficulty_dropdown.pack(fill=tk.X)
        self.difficulty_dropdown.bind("<<ComboboxSelected>>", self._handle_difficulty_change)

        # Selector de Empieza
        starter_box = ttk.Frame(options_row, style="Card.TFrame")
        starter_box.grid(row=0, column=1, sticky="nsew", padx=(5, 0))
        ttk.Label(starter_box, text="Empieza:", style="Card.TLabel").pack(anchor=tk.W, pady=(0, 2))

        self.starter_var = tk.StringVar(value="Humano")
        starters = ["Humano", "IA"]
        self.starter_dropdown = ttk.Combobox(
            starter_box, textvariable=self.starter_var, values=starters,
            state="readonly", style="Dark.TCombobox", font=FONT_BODY,
        )
        self.starter_dropdown.pack(fill=tk.X)
        self.starter_dropdown.bind("<<ComboboxSelected>>", self._handle_starter_change)

        # Botón para reiniciar partida
        self.reset_btn = ttk.Button(
            config_card, text="↻  Reiniciar Partida",
            style="Accent.TButton", cursor="hand2",
            command=self._handle_reset_game,
        )
        self.reset_btn.pack(fill=tk.X)

        # Controles de simulación (visibles en modo IA vs IA)
        self.sim_controls_frame = ttk.Frame(config_card, style="Card.TFrame")
        self.sim_controls_frame.columnconfigure(0, weight=1, uniform="sim")
        self.sim_controls_frame.columnconfigure(1, weight=1, uniform="sim")

        self.pause_btn = ttk.Button(
            self.sim_controls_frame, text="⏸  Pausar",
            style="Accent.TButton", cursor="hand2",
            command=self._handle_toggle_pause,
        )
        self.pause_btn.grid(row=0, column=0, sticky="nsew", padx=(0, 4))

        self.step_btn = ttk.Button(
            self.sim_controls_frame, text="⏭  Siguiente",
            style="Accent.TButton", cursor="hand2",
            command=self._handle_step_turn,
        )
        self.step_btn.grid(row=0, column=1, sticky="nsew", padx=(4, 0))

        # Abajo: Tarjeta compacta de Métricas + barra de Estado
        dash_card = ttk.Frame(self.left_col, style="Card.TFrame", padding=10)
        dash_card.pack(fill=tk.X, pady=(0, 8))

        ttk.Label(dash_card, text="📊  Métricas de IA", style="Section.TLabel").pack(anchor=tk.W, pady=(0, 6))

        metrics_row = ttk.Frame(dash_card, style="Card.TFrame", borderwidth=0)
        metrics_row.pack(fill=tk.X)
        metrics_row.columnconfigure(0, weight=1, uniform="m")
        metrics_row.columnconfigure(1, weight=1, uniform="m")

        nodes_box = ttk.Frame(metrics_row, style="Metric.TFrame", padding=(10, 6))
        nodes_box.grid(row=0, column=0, sticky="nsew", padx=(0, 5))
        ttk.Label(nodes_box, text="NODOS EXPLORADOS", style="MetricTitle.TLabel").pack(anchor=tk.W)
        self.nodes_label = ttk.Label(nodes_box, text="0", style="MetricNodes.TLabel")
        self.nodes_label.pack(anchor=tk.W, pady=(2, 0))

        time_box = ttk.Frame(metrics_row, style="Metric.TFrame", padding=(10, 6))
        time_box.grid(row=0, column=1, sticky="nsew", padx=(5, 0))
        ttk.Label(time_box, text="TIEMPO IA", style="MetricTitle.TLabel").pack(anchor=tk.W)
        self.time_label = ttk.Label(time_box, text="0.0000s", style="MetricTime.TLabel")
        self.time_label.pack(anchor=tk.W, pady=(2, 0))

        status_card = ttk.Frame(self.left_col, style="Card.TFrame", padding=10)
        status_card.pack(fill=tk.X)

        ttk.Label(status_card, text="Estado de la partida", style="Card.TLabel").pack(anchor=tk.W)
        status_row = tk.Frame(status_card, bg=COLORS["surface"])
        status_row.pack(fill=tk.X, pady=(4, 0))
        self._status_dot = tk.Canvas(status_row, width=14, height=14, bg=COLORS["surface"],
                                     highlightthickness=0)
        self._status_dot.pack(side=tk.LEFT, padx=(0, 8))
        self._dot = self._status_dot.create_oval(2, 2, 12, 12, fill=COLORS["accent_hover"], outline="")

        self.status_label = ttk.Label(status_row, text="Turno: X", style="Status.TLabel")
        self.status_label.pack(side=tk.LEFT)

        # ---------------------------------------------------------
        # Columna Derecha: Visor de Decisión en Tiempo Real
        # ---------------------------------------------------------
        self._create_tree_viewer_panel(body)

    def _create_tree_viewer_panel(self, parent: ttk.Frame) -> None:
        """Crea la tarjeta derecha con banner explicativo, Canvas oscuro, Scrollbars y Zoom."""
        self.tree_panel = ttk.Frame(parent, style="Card.TFrame", padding=12)
        self.tree_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(16, 0))
        self._tree_panel_visible = True

        # Encabezado de la tarjeta + botones de Zoom
        panel_header = tk.Frame(self.tree_panel, bg=COLORS["surface"])
        panel_header.pack(fill=tk.X, pady=(0, 8))

        ttk.Label(
            panel_header,
            text="🌳  Visor de Decisión en Tiempo Real",
            style="Section.TLabel",
        ).pack(side=tk.LEFT, anchor=tk.W)

        zoom_controls = tk.Frame(panel_header, bg=COLORS["surface"])
        zoom_controls.pack(side=tk.RIGHT)
        for label, factor in [("+", 1.15), ("−", 0.85), ("Reset Vista", 0.0)]:
            btn = tk.Button(
                zoom_controls,
                text=label,
                bg=COLORS["surface_alt"],
                fg=COLORS["text"],
                activebackground=COLORS["accent"],
                activeforeground="#ffffff",
                relief="flat",
                font=(FONT_FAMILY, 9, "bold"),
                padx=8,
                pady=2,
                cursor="hand2",
                command=lambda f=factor: self._zoom_tree_button(f),
            )
            btn.pack(side=tk.LEFT, padx=2)

        # Banner destacado arriba del canvas con la razón de la jugada
        summary_box = tk.Frame(
            self.tree_panel,
            bg=COLORS["cell"],
            highlightthickness=1,
            highlightbackground=COLORS["border"],
            padx=12,
            pady=8,
        )
        summary_box.pack(fill=tk.X, pady=(0, 8))

        self.tree_summary_label = tk.Label(
            summary_box,
            text="Ejecuta una jugada de la IA para visualizar el árbol de decisiones.",
            bg=COLORS["cell"],
            fg=COLORS["text"],
            font=(FONT_FAMILY, 10, "bold"),
            justify=tk.LEFT,
            anchor=tk.W,
            wraplength=820,
        )
        self.tree_summary_label.pack(fill=tk.X, pady=(0, 4))

        # Leyenda de colores
        legend_row = tk.Frame(summary_box, bg=COLORS["cell"])
        legend_row.pack(fill=tk.X)
        legend_items = [
            ("● Camino elegido", COLORS["success"]),
            ("● Evaluado", COLORS["accent_hover"]),
            ("┄ Podado α/β", COLORS["danger"]),
            ("● Alternativa / Descartado", COLORS["muted"]),
        ]
        for text, color in legend_items:
            tk.Label(
                legend_row,
                text=text,
                bg=COLORS["cell"],
                fg=color,
                font=(FONT_FAMILY, 9, "bold"),
            ).pack(side=tk.LEFT, padx=(0, 12))

        # Contenedor del Canvas + Scrollbars
        canvas_container = ttk.Frame(self.tree_panel, style="Card.TFrame")
        canvas_container.pack(fill=tk.BOTH, expand=True)
        canvas_container.rowconfigure(0, weight=1)
        canvas_container.columnconfigure(0, weight=1)

        self.tree_canvas = tk.Canvas(
            canvas_container,
            bg=COLORS["bg"],
            highlightthickness=1,
            highlightbackground=COLORS["border"],
            cursor="fleur",
        )
        self.tree_canvas.grid(row=0, column=0, sticky="nsew")

        v_scroll = ttk.Scrollbar(canvas_container, orient=tk.VERTICAL, command=self.tree_canvas.yview)
        v_scroll.grid(row=0, column=1, sticky="ns")
        h_scroll = ttk.Scrollbar(canvas_container, orient=tk.HORIZONTAL, command=self.tree_canvas.xview)
        h_scroll.grid(row=1, column=0, sticky="ew")

        self.tree_canvas.configure(xscrollcommand=h_scroll.set, yscrollcommand=v_scroll.set)

        # Arrastrar lienzo (pan) y Zoom con ratón
        self.tree_canvas.bind("<ButtonPress-1>", self._on_tree_pan_start)
        self.tree_canvas.bind("<B1-Motion>", self._on_tree_pan_move)
        self.tree_canvas.bind("<ButtonPress-2>", self._on_tree_pan_start)
        self.tree_canvas.bind("<B2-Motion>", self._on_tree_pan_move)
        self.tree_canvas.bind("<MouseWheel>", self._on_tree_mousewheel)
        self.tree_canvas.bind("<Button-4>", lambda e: self._apply_zoom(1.1, e.x, e.y))
        self.tree_canvas.bind("<Button-5>", lambda e: self._apply_zoom(0.9, e.x, e.y))

    # ==========================================
    # Efectos visuales (Hover / colores)
    # ==========================================
    def _symbol_color(self, symbol: str) -> str:
        return COLORS["x"] if symbol == "X" else COLORS["o"] if symbol == "O" else COLORS["text"]

    def _on_cell_enter(self, row: int, col: int) -> None:
        """Efecto visual al pasar el cursor sobre una casilla vacía."""
        if not self._board_enabled or self._symbols[row][col] != " ":
            return
        cell = self.buttons[row][col]
        cell.config(bg=COLORS["cell_hover"], highlightbackground=COLORS["accent"])

    def _on_cell_leave(self, row: int, col: int) -> None:
        """Restaura el color original de la casilla al retirar el cursor."""
        if not self._board_enabled:
            return
        cell = self.buttons[row][col]
        cell.config(bg=COLORS["cell"], highlightbackground=COLORS["border"])

    def _highlight_winner(self) -> None:
        """Resalta la línea ganadora (si existe) al finalizar la partida."""
        for line in WIN_LINES:
            vals = [self._symbols[r][c] for r, c in line]
            if vals[0] != " " and vals.count(vals[0]) == 3:
                color = self._symbol_color(vals[0])
                for r, c in line:
                    self.buttons[r][c].config(bg=COLORS["cell_win"], highlightbackground=color)
                return

    # ==========================================
    # Manejadores de Eventos (Event Emitters)
    # ==========================================
    def _handle_cell_click(self, row: int, col: int) -> None:
        """Emite el evento de clic en una casilla hacia el controlador."""
        if not self._board_enabled:
            return
        if self.on_cell_click:
            self.on_cell_click(row, col)

    def _handle_mode_change(self, event: Optional[Any] = None) -> None:
        """Emite el evento de cambio de modo de juego."""
        self.mode_dropdown.selection_clear()
        if self.on_mode_change:
            self.on_mode_change(self.mode_var.get())

    def _handle_difficulty_change(self, event: Optional[Any] = None) -> None:
        """Emite el evento de cambio de nivel de dificultad."""
        self.difficulty_dropdown.selection_clear()
        if self.on_difficulty_change:
            self.on_difficulty_change(self.get_difficulty())

    def _handle_starter_change(self, event: Optional[Any] = None) -> None:
        """Emite el evento de cambio de quién inicia la partida."""
        self.starter_dropdown.selection_clear()
        if self.on_starter_change:
            self.on_starter_change(self.get_starter())

    def _handle_reset_game(self) -> None:
        """Emite el evento de reinicio de la partida."""
        if self.on_reset_game:
            self.on_reset_game()

    def _handle_toggle_pause(self) -> None:
        """Emite el evento de pausar/reanudar simulación."""
        if self.on_toggle_pause:
            self.on_toggle_pause()

    def _handle_step_turn(self) -> None:
        """Emite el evento de avanzar un turno manualmente."""
        if self.on_step_turn:
            self.on_step_turn()

    def set_simulation_controls(self, visible: bool, paused: bool = False) -> None:
        """Muestra u oculta los botones de pausa y paso a paso."""
        if visible:
            self.sim_controls_frame.pack(fill=tk.X, pady=(10, 0))
            self.set_pause_state(paused)
        else:
            self.sim_controls_frame.pack_forget()

    def set_pause_state(self, paused: bool) -> None:
        """Actualiza el texto del botón de pausa según el estado."""
        self.pause_btn.config(text="▶  Reanudar" if paused else "⏸  Pausar")

    # ==========================================
    # Métodos expuestos para el Controlador
    # ==========================================
    def update_board(self, row: int, col: int, symbol: str) -> None:
        """Actualiza un botón específico del tablero."""
        self._symbols[row][col] = symbol
        self.buttons[row][col].config(
            text=symbol, fg=self._symbol_color(symbol), cursor="arrow",
            bg=COLORS["cell"], highlightbackground=COLORS["border"],
        )

    def reset_board_ui(self) -> None:
        """Limpia todo el tablero gráficamente."""
        self._board_enabled = True
        for r in range(3):
            for c in range(3):
                self._symbols[r][c] = " "
                self.buttons[r][c].config(
                    text=" ", fg=COLORS["text"], bg=COLORS["cell"],
                    highlightbackground=COLORS["border"], cursor="hand2",
                )

    def disable_board(self) -> None:
        """Deshabilita los botones al terminar la partida."""
        self._board_enabled = False
        for r in range(3):
            for c in range(3):
                self.buttons[r][c].config(cursor="arrow", bg=COLORS["cell"],
                                          highlightbackground=COLORS["border"])
        self._highlight_winner()

    def update_status(self, message: str, color: str = "gray") -> None:
        """Actualiza la barra de estado (turnos o victoria)."""
        fg = STATUS_COLORS.get(color, color)
        self.status_label.config(text=message, foreground=fg)
        self._status_dot.itemconfig(self._dot, fill=fg)

    def update_metrics(self, nodes: int, time_secs: float) -> None:
        """Actualiza el panel lateral con las métricas de la IA."""
        self.nodes_label.config(text=f"{nodes:,}".replace(",", "."))
        self.time_label.config(text=f"{time_secs:.4f}s")

    def get_difficulty(self) -> str:
        """Retorna el nivel de dificultad seleccionado ('Fácil', 'Normal' o 'Difícil')."""
        return self.difficulty_var.get()

    def get_starter(self) -> str:
        """Retorna quién inicia la partida ('Humano' o 'IA')."""
        return self.starter_var.get()

    def schedule_action(self, delay_ms: int, action_callback: Callable[[], None]) -> str:
        """
        Programa la ejecución de un callback tras 'delay_ms' milisegundos
        usando el bucle de eventos de Tkinter (no bloquea la ventana).
        Retorna el identificador del evento (útil para cancelarlo con after_cancel).
        """
        # GuiView hereda de tk.Tk, por lo que 'self' ES la ventana raíz (root).
        return self.after(delay_ms, action_callback)

    # ==========================================
    # Visor Gráfico del Árbol de Decisiones
    # ==========================================
    def toggle_tree_panel(self, force_show: Optional[bool] = None) -> None:
        """Muestra u oculta el panel derecho del visor de árbol."""
        target = (not self._tree_panel_visible) if force_show is None else force_show
        if target == self._tree_panel_visible:
            return
        self._tree_panel_visible = target
        if target:
            self.tree_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(16, 0))
        else:
            self.tree_panel.pack_forget()

    def _on_tree_pan_start(self, event: tk.Event) -> None:
        self.tree_canvas.scan_mark(event.x, event.y)

    def _on_tree_pan_move(self, event: tk.Event) -> None:
        self.tree_canvas.scan_dragto(event.x, event.y, gain=1)

    def _on_tree_mousewheel(self, event: tk.Event) -> None:
        factor = 1.1 if event.delta > 0 else 0.9
        self._apply_zoom(factor, event.x, event.y)

    def _zoom_tree_button(self, factor: float) -> None:
        if factor == 0.0:
            if self._last_trace_data is not None:
                self.render_decision_tree(self._last_trace_data, self._last_agent_name)
            return
        cx = max(self.tree_canvas.winfo_width() // 2, 1)
        cy = max(self.tree_canvas.winfo_height() // 2, 1)
        self._apply_zoom(factor, cx, cy)

    def _apply_zoom(self, factor: float, x: int, y: int) -> None:
        new_zoom = self._tree_zoom * factor
        if new_zoom < 0.35 or new_zoom > 2.2:
            return
        self._tree_zoom = new_zoom
        cx = self.tree_canvas.canvasx(x)
        cy = self.tree_canvas.canvasy(y)
        self.tree_canvas.scale("all", cx, cy, factor, factor)
        bbox = self.tree_canvas.bbox("all")
        if bbox:
            self.tree_canvas.configure(scrollregion=(bbox[0] - 40, bbox[1] - 40, bbox[2] + 40, bbox[3] + 40))

    @staticmethod
    def _fmt_bound(val: Any) -> str:
        if val is None:
            return "—"
        if val == float("inf"):
            return "+∞"
        if val == -float("inf"):
            return "-∞"
        if isinstance(val, float):
            return f"{val:.1f}"
        return str(val)

    def _build_visual_tree(self, trace_data: Dict[str, Any], agent_name: str) -> Tuple[Optional[Dict[str, Any]], str]:
        """Convierte el diccionario trace_data en una jerarquía visual uniforme sin lógica de IA."""
        if not trace_data:
            return None, f"{agent_name}: No hay traza disponible para esta jugada."

        root_board: List[List[str]] = trace_data.get("root_board") or [[" "] * 3 for _ in range(3)]
        chosen_move = trace_data.get("chosen_move")

        # Caso 1: Minimax / Alfa-Beta
        if "candidates" in trace_data:
            candidates: List[Dict[str, Any]] = trace_data.get("candidates") or []
            best_score = trace_data.get("best_score")
            nodes_eval = trace_data.get("nodes_evaluated", 0)
            chosen_reason = ""
            for cand in candidates:
                if cand.get("is_chosen"):
                    chosen_reason = cand.get("reason", "")
                    break

            if not candidates and chosen_move is not None:
                summary = f"{agent_name} eligió {chosen_move} (modo aleatorio, sin expansión)."
            else:
                summary = (
                    f"{agent_name} eligió {chosen_move} | Score: {best_score} | "
                    f"Nodos: {nodes_eval} — {chosen_reason}"
                )

            def convert_minimax_node(node: Dict[str, Any], depth: int) -> Dict[str, Any]:
                status = node.get("status", "evaluated")
                is_chosen = bool(node.get("is_chosen", False))
                coord = node.get("coord")
                score = node.get("score")
                alpha = self._fmt_bound(node.get("alpha"))
                beta = self._fmt_bound(node.get("beta"))
                badge = "ELEGIDA" if is_chosen else ("PODADA α/β" if status == "pruned" else "EVALUADA")
                score_text = "Podado" if score is None else f"Score: {score}"
                bounds_text = f"α: {alpha} | β: {beta}"
                children = [convert_minimax_node(ch, depth + 1) for ch in node.get("children", [])]
                return {
                    "title": f"{coord} · {badge}" if coord is not None else badge,
                    "board": node.get("board"),
                    "metric_line": score_text,
                    "param_line": bounds_text,
                    "reason": node.get("reason", ""),
                    "is_chosen": is_chosen,
                    "status": "pruned" if status == "pruned" else ("chosen" if is_chosen else "evaluated"),
                    "children": children,
                }

            root_node: Dict[str, Any] = {
                "title": f"Raíz ({trace_data.get('player', '?')})",
                "board": root_board,
                "metric_line": f"Mejor: {best_score}" if best_score is not None else "Aleatorio",
                "param_line": f"Nodos: {nodes_eval}",
                "reason": f"Jugada elegida: {chosen_move}",
                "is_chosen": True,
                "status": "chosen",
                "children": [convert_minimax_node(c, 1) for c in candidates],
            }
            return root_node, summary

        # Caso 2: Árbol de Decisión ML (CustomDecisionTree)
        if "path" in trace_data:
            path_nodes: List[Dict[str, Any]] = trace_data.get("path") or []
            reason = trace_data.get("reason", "")
            heur_score = trace_data.get("heuristic_score", "")
            dist: Dict[Any, float] = trace_data.get("distribucion_votos_porcentual") or {}
            top_pct = max(dist.values()) if dist else 100.0
            summary = (
                f"{agent_name} eligió {chosen_move} | Heurística: {heur_score} pts | "
                f"Respaldo votos: {top_pct:.1f}% — {reason}"
            )

            if not path_nodes:
                root_fallback: Dict[str, Any] = {
                    "title": f"Decisión {chosen_move}",
                    "board": root_board,
                    "metric_line": f"Heur: {heur_score}",
                    "param_line": "Sin nodos ML",
                    "reason": reason,
                    "is_chosen": True,
                    "status": "chosen",
                    "children": [],
                }
                return root_fallback, summary

            def build_ml_step(idx: int) -> Dict[str, Any]:
                step = path_nodes[idx]
                if step.get("is_leaf"):
                    votes_str = ", ".join(f"#{k}:{v:.0f}%" for k, v in list(dist.items())[:2]) or "100%"
                    leaf_board = [r[:] for r in root_board]
                    if isinstance(chosen_move, (tuple, list)) and len(chosen_move) == 2:
                        r, c = chosen_move
                        if leaf_board[r][c] == " ":
                            leaf_board[r][c] = trace_data.get("player", "O")
                    return {
                        "title": f"Hoja · {chosen_move}",
                        "board": leaf_board,
                        "metric_line": f"Votos: {votes_str}",
                        "param_line": f"Muestras: {step.get('total_samples', 0)} | Heur: {heur_score}",
                        "reason": step.get("reason", reason),
                        "is_chosen": True,
                        "status": "chosen",
                        "children": [],
                    }

                feat = step.get("feature")
                coord = step.get("coord")
                eval_val = step.get("evaluated_value", " ")
                eval_label = "Vacía" if eval_val == " " else eval_val
                children: List[Dict[str, Any]] = []
                if idx + 1 < len(path_nodes):
                    children.append(build_ml_step(idx + 1))

                for sib in step.get("untaken_branches", []):
                    b_val = sib.get("branch_value", " ")
                    b_label = "Vacía" if b_val == " " else b_val
                    children.append({
                        "title": f"Rama '{b_label}' (Descartada)",
                        "board": None,
                        "metric_line": f"Muestras: {sib.get('sample_count', 0)}",
                        "param_line": "Gini / Rama no tomada",
                        "reason": f"Casilla {coord} != '{b_label}'",
                        "is_chosen": False,
                        "status": "discarded",
                        "children": [],
                    })

                return {
                    "title": f"Nodo Feature #{feat} {coord}",
                    "board": root_board,
                    "metric_line": f"Valor tablero: '{eval_label}'",
                    "param_line": f"Rama tomada: '{eval_label}'",
                    "reason": f"Evalúa casilla {coord}",
                    "is_chosen": True,
                    "status": "chosen",
                    "children": children,
                }

            return build_ml_step(0), summary

        return None, f"{agent_name}: Formato de traza no reconocido."

    def _measure_subtree(self, node: Dict[str, Any], card_w: int, h_gap: int) -> float:
        """Calcula recursivamente el ancho total requerido por un subárbol."""
        children = node.get("children") or []
        if not children:
            node["_width"] = float(card_w)
            return float(card_w)
        total = sum(self._measure_subtree(ch, card_w, h_gap) for ch in children)
        total += h_gap * (len(children) - 1)
        node["_width"] = max(float(card_w), total)
        return node["_width"]

    def _draw_mini_board(self, x: float, y: float, size: float, board: Optional[List[List[str]]]) -> None:
        """Dibuja un mini-tablero 3x3 con líneas y letras X/O dentro de una tarjeta."""
        cell = size / 3.0
        self.tree_canvas.create_rectangle(
            x, y, x + size, y + size,
            fill=COLORS["cell"], outline=COLORS["border"], width=1,
        )
        for i in (1, 2):
            self.tree_canvas.create_line(x + i * cell, y, x + i * cell, y + size, fill=COLORS["border"], width=1)
            self.tree_canvas.create_line(x, y + i * cell, x + size, y + i * cell, fill=COLORS["border"], width=1)

        if board is None:
            self.tree_canvas.create_text(
                x + size / 2, y + size / 2,
                text="—", fill=COLORS["muted"], font=(FONT_FAMILY, 11, "bold"),
            )
            return

        for r in range(3):
            for c in range(3):
                sym = board[r][c]
                if sym in ("X", "O"):
                    self.tree_canvas.create_text(
                        x + (c + 0.5) * cell,
                        y + (r + 0.5) * cell,
                        text=sym,
                        fill=self._symbol_color(sym),
                        font=(FONT_FAMILY, 9, "bold"),
                    )

    def _draw_tree_node_card(
        self, node: Dict[str, Any], cx: float, top_y: float, card_w: int, card_h: int
    ) -> None:
        """Dibuja una tarjeta estilizada para un nodo del árbol."""
        status = node.get("status", "evaluated")
        if status == "chosen" or node.get("is_chosen"):
            border_color = COLORS["success"]
            bg_color = "#132e26"
            dash_opt: Any = ()
            border_w = 2.5
        elif status == "pruned":
            border_color = COLORS["danger"]
            bg_color = "#2c161b"
            dash_opt = (4, 2)
            border_w = 2.0
        elif status == "discarded":
            border_color = COLORS["border"]
            bg_color = "#161e2e"
            dash_opt = ()
            border_w = 1.5
        else:
            border_color = COLORS["accent_hover"]
            bg_color = COLORS["surface"]
            dash_opt = ()
            border_w = 2.0

        x0 = cx - card_w / 2.0
        y0 = top_y
        x1 = cx + card_w / 2.0
        y1 = top_y + card_h

        self.tree_canvas.create_rectangle(
            x0, y0, x1, y1,
            fill=bg_color, outline=border_color, width=border_w, dash=dash_opt,
        )

        # Mini-tablero 3x3 a la izquierda
        self._draw_mini_board(x0 + 10, y0 + 14, 54, node.get("board"))

        # Textos a la derecha del mini-tablero
        tx = x0 + 74
        tw = card_w - 84
        title_color = border_color if status != "discarded" else COLORS["muted"]
        self.tree_canvas.create_text(
            tx, y0 + 14, text=node.get("title", ""), anchor="nw",
            fill=title_color, font=(FONT_FAMILY, 9, "bold"), width=tw,
        )
        self.tree_canvas.create_text(
            tx, y0 + 36, text=node.get("metric_line", ""), anchor="nw",
            fill=COLORS["text"] if status != "discarded" else COLORS["muted"],
            font=(FONT_FAMILY, 9, "bold"), width=tw,
        )
        self.tree_canvas.create_text(
            tx, y0 + 56, text=node.get("param_line", ""), anchor="nw",
            fill=COLORS["muted"], font=(FONT_FAMILY, 8), width=tw,
        )
        self.tree_canvas.create_text(
            x0 + 10, y0 + 78, text=node.get("reason", ""), anchor="nw",
            fill=COLORS["text"] if status != "discarded" else COLORS["muted"],
            font=(FONT_FAMILY, 8), width=card_w - 20,
        )

    def _draw_subtree_recursive(
        self,
        node: Dict[str, Any],
        left_x: float,
        top_y: float,
        card_w: int,
        card_h: int,
        h_gap: int,
        v_gap: int,
    ) -> float:
        """Posiciona y dibuja recursivamente el subárbol y sus conectores."""
        subtree_w = float(node.get("_width", card_w))
        cx = left_x + subtree_w / 2.0
        self._draw_tree_node_card(node, cx, top_y, card_w, card_h)

        children = node.get("children") or []
        if children:
            child_y = top_y + card_h + v_gap
            total_children_w = sum(float(ch.get("_width", card_w)) for ch in children) + h_gap * (len(children) - 1)
            cur_x = cx - total_children_w / 2.0
            for ch in children:
                ch_w = float(ch.get("_width", card_w))
                ch_cx = self._draw_subtree_recursive(ch, cur_x, child_y, card_w, card_h, h_gap, v_gap)

                ch_status = ch.get("status", "evaluated")
                if ch_status == "chosen" or ch.get("is_chosen"):
                    line_color = COLORS["success"]
                    line_dash: Any = ()
                    line_w = 2.5
                elif ch_status == "pruned":
                    line_color = COLORS["danger"]
                    line_dash = (4, 2)
                    line_w = 2.0
                elif ch_status == "discarded":
                    line_color = COLORS["border"]
                    line_dash = ()
                    line_w = 1.5
                else:
                    line_color = COLORS["accent_hover"]
                    line_dash = ()
                    line_w = 1.8

                self.tree_canvas.create_line(
                    cx, top_y + card_h, ch_cx, child_y,
                    fill=line_color, width=line_w, dash=line_dash, smooth=True,
                )
                cur_x += ch_w + h_gap
        return cx

    def render_decision_tree(self, trace_data: Dict[str, Any], agent_name: str) -> None:
        """Renderiza gráficamente el árbol de decisiones a partir de trace_data."""
        self._last_trace_data = trace_data
        self._last_agent_name = agent_name
        self._tree_zoom = 1.0
        self.tree_canvas.delete("all")

        if not self._tree_panel_visible:
            self.toggle_tree_panel(force_show=True)

        root_node, summary = self._build_visual_tree(trace_data, agent_name)
        self.tree_summary_label.config(text=summary)

        if root_node is None:
            self.tree_canvas.create_text(
                240, 120,
                text="Sin datos de árbol para mostrar.",
                fill=COLORS["muted"],
                font=(FONT_FAMILY, 11, "bold"),
            )
            self.tree_canvas.configure(scrollregion=(0, 0, 480, 240))
            return

        card_w, card_h, h_gap, v_gap = 220, 124, 22, 54
        self._measure_subtree(root_node, card_w, h_gap)
        self._draw_subtree_recursive(root_node, 30.0, 30.0, card_w, card_h, h_gap, v_gap)

        bbox = self.tree_canvas.bbox("all")
        if bbox:
            self.tree_canvas.configure(scrollregion=(bbox[0] - 40, bbox[1] - 40, bbox[2] + 40, bbox[3] + 40))

    def start(self) -> None:
        """Inicia el mainloop de Tkinter."""
        self.mainloop()
