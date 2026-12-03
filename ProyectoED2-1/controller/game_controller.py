import time
from typing import Optional, Tuple

from model.game_model import GameModel
from model.minimax_agent import MinimaxAgent
from model.ml_agent import MLAgent
from view.gui_view import GuiView

AI_VS_AI_MODE = "Minimax vs Árbol ML"


class GameController:
    """
    Controlador que coordina el Modelo (GameModel, Agentes) y la Vista (GuiView).
    Asegura una separación estricta siguiendo el patrón MVC.
    """
    def __init__(self, model: GameModel, view: GuiView) -> None:
        self.model = model
        self.view = view
        
        # Inicialización de agentes de IA
        # Minimax evalúa el árbol completo, ML Agent usa el árbol ID3 entrenado
        self.minimax = MinimaxAgent(ai_player='O', human_player='X')
        # En el modo IA vs IA, Minimax juega con 'X' (debe maximizar para 'X')
        self.minimax_x = MinimaxAgent(ai_player='X', human_player='O')
        self.ml_agent = MLAgent()
        self.ml_agent.entrenar()
        
        # Suscribir los manejadores de eventos (callbacks) a las acciones de la vista
        self.view.on_cell_click = self.handle_cell_click
        self.view.on_mode_change = self.handle_mode_change
        self.view.on_reset_game = self.reset_game
        self.view.on_starter_change = lambda _s: self.reset_game()
        self.view.on_toggle_pause = self.toggle_pause
        self.view.on_step_turn = self.step_ai_vs_ai_turn
        
        # Estado inicial del juego
        self.game_mode: str = "Human vs Human"
        self.game_over: bool = False
        self.is_paused: bool = False
        # Identificador de la partida actual. Cada reinicio lo incrementa para que
        # los turnos IA vs IA programados de una partida anterior se descarten.
        self._session_id: int = 0

        # Iniciar el texto de turno
        self.view.update_status("Turno: X", "blue")

    def run(self) -> None:
        """Inicia el ciclo principal de la interfaz gráfica."""
        self.view.start()

    def handle_mode_change(self, new_mode: str) -> None:
        """Manejador para cuando el usuario cambia el modo en el Combobox."""
        self.game_mode = new_mode
        self.reset_game()  # Reiniciar si cambian de modo

    def reset_game(self) -> None:
        """Manejador para resetear completamente la partida en Modelo y Vista."""
        # 1. Reiniciar el modelo interno
        self.model.reset()
        self.game_over = False
        self.is_paused = False
        self._session_id += 1  # Invalida cualquier turno IA vs IA pendiente
        
        # 2. Reiniciar el estado visual
        self.view.reset_board_ui()
        self.view.update_metrics(nodes=0, time_secs=0.0)
        self.view.set_simulation_controls(visible=(self.game_mode == AI_VS_AI_MODE), paused=False)

        # Modo simulación: arrancar el ciclo de turnos automáticos
        if self.game_mode == AI_VS_AI_MODE:
            self.view.update_status("Simulación: Minimax (X) vs Árbol ML (O)", "orange")
            session = self._session_id
            self.view.schedule_action(500, lambda: self.execute_ai_vs_ai_turn(session))
            return

        # 3. Leer quién empieza desde la Vista
        starter = self.view.get_starter()

        # 4. Si la IA empieza y no es modo Humano vs Humano
        if starter == "IA" and self.game_mode not in ("Human vs Human", "Humano vs Humano"):
            self.model.current_player = 'O'
            self.view.update_status("Turno: O (IA)", "orange")
            # Disparar automáticamente la jugada de la IA sin bloquear la GUI
            self.view.schedule_action(100, self.execute_ai_turn)
        else:
            self.model.current_player = 'X'
            self.view.update_status("Turno: X", "blue")

    def handle_reset_game(self) -> None:
        """Alias para reset_game para compatibilidad con llamadas existentes."""
        self.reset_game()

    def handle_cell_click(self, row: int, col: int) -> None:
        """Manejador cuando el usuario da clic a un botón del tablero."""
        if self.game_over:
            return
        # En la simulación IA vs IA el humano no puede intervenir en el tablero
        if self.game_mode == AI_VS_AI_MODE:
            return

        # Si no es Humano vs Humano y es el turno de la IA ('O'), ignorar clics humanos
        if self.game_mode not in ("Human vs Human", "Humano vs Humano") and self.model.current_player == 'O':
            return

        # Intentar ejecutar el movimiento en el modelo para el turno actual
        if self.model.es_movimiento_valido(row, col):
            self._execute_move(row, col)
            
            # Verificar si alguien ganó o hay empate
            if self._check_game_over():
                return
                
            # Si jugamos contra la IA y ahora es el turno de 'O', ejecutar la IA
            if self.game_mode != "Human vs Human" and self.model.current_player == 'O':
                self.view.update_status("IA Calculando jugada...", "orange")
                self.view.update()  # Forzar refresco de GUI antes del procesamiento
                
                # Usar after (50ms) permite que Tkinter termine de pintar la 'X' antes de 
                # que la IA congele brevemente el hilo principal (Minimax)
                self.view.after(50, self.execute_ai_turn)

    def _ai_turn(self) -> None:
        """Alias para execute_ai_turn para compatibilidad interna."""
        self.execute_ai_turn()

    def execute_ai_turn(self) -> None:
        """Lógica para consultar a los agentes IA y medir su rendimiento según dificultad."""
        # 1. Leer dificultad seleccionada desde la Vista
        difficulty = self.view.get_difficulty()

        # 2. Mapear dificultad a límite de profundidad
        if difficulty == "Normal":
            limite = 2
        elif difficulty == "Fácil":
            limite = 0  # Identificador para jugar al azar
        elif difficulty == "Difícil":
            limite = 9  # Búsqueda completa del árbol
        else:
            limite = 9

        nodes_evaluated = 0
        best_move: Optional[Tuple[int, int]] = None

        # 3. Cronómetro de tiempo de respuesta envolviendo la llamada al agente
        start_time = time.perf_counter()

        # Delegar la decisión de la jugada dependiendo del modo
        if self.game_mode == "Human vs Minimax":
            best_move = self.minimax.get_best_move(self.model, max_depth=limite)
            nodes_evaluated = self.minimax.nodes_evaluated
            self.view.render_decision_tree(self.minimax.last_tree_trace, "Minimax")
        elif self.game_mode == "Human vs ML Tree":
            best_move = self.ml_agent.obtener_mejor_movimiento(self.model)
            # ML Tree hace inferencia O(profundidad), contaremos "1" inferencia visualmente
            nodes_evaluated = 1
            self.view.render_decision_tree(self.ml_agent.last_tree_trace, "Árbol ML")
            
        elapsed_time = time.perf_counter() - start_time
        
        # Actualizar las métricas en la Vista
        self.view.update_metrics(nodes_evaluated, elapsed_time)
        
        # Ejecutar la jugada óptima devuelta (o fallback de seguridad)
        if best_move and self.model.es_movimiento_valido(best_move[0], best_move[1]):
            self._execute_move(best_move[0], best_move[1])
            self._check_game_over()
        else:
            available = self.model.obtener_movimientos_disponibles()
            if available:
                fallback_move = available[0]
                self._execute_move(fallback_move[0], fallback_move[1])
                self._check_game_over()

    def toggle_pause(self) -> None:
        """Pausa o reanuda la simulación en el modo Minimax vs Árbol ML."""
        if self.game_mode != AI_VS_AI_MODE or self.game_over:
            return
        self.is_paused = not self.is_paused
        self.view.set_pause_state(self.is_paused)
        if self.is_paused:
            next_agent = "Minimax" if self.model.current_player == 'X' else "Árbol ML"
            self.view.update_status(f"Pausado · Siguiente: {self.model.current_player} ({next_agent})", "orange")
        else:
            session = self._session_id
            self.view.schedule_action(250, lambda: self.execute_ai_vs_ai_turn(session))

    def step_ai_vs_ai_turn(self) -> None:
        """Avanza exactamente un turno en modo Minimax vs Árbol ML para inspeccionar el árbol."""
        if self.game_mode != AI_VS_AI_MODE or self.game_over:
            return
        self.is_paused = True
        self.view.set_pause_state(True)
        self.execute_ai_vs_ai_turn(self._session_id, force_step=True)

    def execute_ai_vs_ai_turn(self, session_id: Optional[int] = None, force_step: bool = False) -> None:
        """
        Ejecuta UN turno de la simulación Minimax ('X') vs Árbol ML ('O') y,
        si la partida sigue y no está pausada, programa el siguiente turno mediante la Vista.
        No usa time.sleep(): las pausas visuales las gestiona schedule_action.
        """
        # 1. Guardas: partida terminada, modo cambiado, pausa activa o turno obsoleto
        if self.game_over or self.game_mode != AI_VS_AI_MODE:
            return
        if session_id is not None and session_id != self._session_id:
            return
        if self.is_paused and not force_step:
            return

        # 2. Elegir agente según el turno y medir su rendimiento
        player = self.model.current_player
        start_time = time.perf_counter()
        if player == 'X':
            # Leer dificultad para Minimax en modo simulación también
            difficulty = self.view.get_difficulty()
            if difficulty == "Normal":
                limite = 2
            elif difficulty == "Fácil":
                limite = 0
            else:
                limite = 9
            best_move = self.minimax_x.get_best_move(self.model, max_depth=limite)
            nodes_evaluated = self.minimax_x.nodes_evaluated
            self.view.render_decision_tree(self.minimax_x.last_tree_trace, "Minimax (X)")
        else:
            best_move = self.ml_agent.obtener_mejor_movimiento(self.model)
            nodes_evaluated = 1  # Una inferencia del árbol
            self.view.render_decision_tree(self.ml_agent.last_tree_trace, "Árbol ML (O)")
        elapsed_time = time.perf_counter() - start_time

        self.view.update_metrics(nodes_evaluated, elapsed_time)

        # 3. Validar la jugada (con fallback de seguridad)
        if not best_move or not self.model.es_movimiento_valido(best_move[0], best_move[1]):
            available = self.model.obtener_movimientos_disponibles()
            if not available:
                self._check_game_over()
                return
            best_move = available[0]

        # 4. Aplicar en el Modelo y reflejar en la Vista (update_board).
        #    GameModel.hacer_movimiento() ya cambia el turno internamente.
        self._execute_move(best_move[0], best_move[1])

        # 5. Si no terminó, programar el siguiente turno (o quedar en pausa tras el paso)
        if not self._check_game_over():
            next_agent = "Minimax" if self.model.current_player == 'X' else "Árbol ML"
            if self.is_paused:
                self.view.update_status(f"Pausado · Siguiente: {self.model.current_player} ({next_agent})", "orange")
            else:
                self.view.update_status(f"Turno: {self.model.current_player} ({next_agent})", "orange")
                session = self._session_id
                self.view.schedule_action(600, lambda: self.execute_ai_vs_ai_turn(session))

    def _execute_move(self, row: int, col: int) -> None:
        """Sincroniza una jugada exitosa entre el Modelo y la Vista."""
        current_player = self.model.current_player
        if self.model.hacer_movimiento(row, col):
            # Pintar 'X' o 'O' en la interfaz
            self.view.update_board(row, col, current_player)
            # Actualizar el texto del próximo turno
            self.view.update_status(f"Turno: {self.model.current_player}", "blue")

    def _check_game_over(self) -> bool:
        """Comprueba el estado del juego y bloquea la interfaz si terminó."""
        winner = self.model.verificar_ganador()
        if winner:
            self.game_over = True
            color = "green" if winner == 'X' else "red"
            self.view.update_status(f"¡El Jugador {winner} ha ganado!", color)
            self.view.disable_board()
            return True
            
        if self.model.verificar_empate():
            self.game_over = True
            self.view.update_status("¡La partida terminó en empate!", "gray")
            self.view.disable_board()
            return True
            
        return False
