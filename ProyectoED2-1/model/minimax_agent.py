import random
from typing import Any, Dict, List, Optional, Tuple

from model.game_model import GameModel


class MinimaxAgent:
    """
    Agente de Inteligencia Artificial basado en el algoritmo Minimax con Poda Alfa-Beta.
    Soporta profundidad máxima (max_depth) para simular miopía por dificultad, y
    selección aleatoria entre jugadas con puntuación óptima idéntica (no-determinista).
    """
    def __init__(self, ai_player: str = 'O', human_player: str = 'X') -> None:
        self.ai_player: str = ai_player
        self.human_player: str = human_player
        self.nodes_evaluated: int = 0
        self.last_tree_trace: Dict[str, Any] = {}

    @staticmethod
    def _build_move_reason(score: int, max_depth: Optional[int]) -> str:
        """Genera una explicación breve según la puntuación Minimax obtenida."""
        if score == 10:
            return "Victoria asegurada (+10)"
        if score == -10:
            return "Derrota inevitable (-10)"
        if score == 0:
            return "Empate óptimo (0)" if max_depth is None else "Posición equilibrada (0)"
        return f"Evaluación a profundidad {max_depth} ({score})"

    def evaluar(self, game: GameModel) -> int:
        """
        Evalúa el estado del juego y devuelve una puntuación.
        10 si gana la IA, -10 si gana el humano, 0 en otro caso.
        """
        winner: Optional[str] = game.verificar_ganador()
        if winner == self.ai_player:
            return 10
        elif winner == self.human_player:
            return -10
        return 0

    @staticmethod
    def _record_pruned_moves(
        trace_children: Optional[List[Dict[str, Any]]],
        remaining_moves: List[Tuple[int, int]],
        alpha: float,
        beta: float,
    ) -> None:
        """Registra en el trace los nodos hermanos cortados por Poda Alfa-Beta."""
        if trace_children is None:
            return
        for pr_row, pr_col in remaining_moves:
            trace_children.append({
                "coord": (pr_row, pr_col),
                "board": None,
                "score": None,
                "alpha": alpha,
                "beta": beta,
                "status": "pruned",
                "reason": "Podado por corte Alfa-Beta (beta <= alpha)",
            })

    def minimax(
        self,
        game: GameModel,
        depth: int,
        is_maximizing: bool,
        alpha: float = -float('inf'),
        beta: float = float('inf'),
        max_depth: Optional[int] = None,
        trace_children: Optional[List[Dict[str, Any]]] = None,
    ) -> int:
        """
        Algoritmo Minimax recursivo con Poda Alfa-Beta.
        alpha: mejor valor garantizado para el Maximizador en el camino actual.
        beta:  mejor valor garantizado para el Minimizador en el camino actual.
        Permite limitar la profundidad con max_depth para simular miopía.
        """
        self.nodes_evaluated += 1
        
        score: int = self.evaluar(game)
        
        # Si alguien gana o pierde
        if score == 10 or score == -10:
            return score
        
        # Si hay un empate
        if game.verificar_empate():
            return 0

        # Caso base por límite de profundidad (simulación de miopía)
        if max_depth is not None and depth == max_depth:
            return score

        moves: List[Tuple[int, int]] = game.obtener_movimientos_disponibles()

        if is_maximizing:
            best_score: int = -1000  # -infinito simulado
            for idx, (row, col) in enumerate(moves):
                game.hacer_movimiento(row, col)
                board_snapshot: Optional[List[List[str]]] = (
                    [r[:] for r in game.board] if trace_children is not None else None
                )
                child_trace: Optional[List[Dict[str, Any]]] = (
                    [] if (trace_children is not None and depth == 0) else None
                )
                eval_score = self.minimax(
                    game,
                    depth + 1,
                    False,
                    alpha,
                    beta,
                    max_depth=max_depth,
                    trace_children=child_trace,
                )
                game.deshacer_movimiento(row, col)  # Backtracking (siempre antes del corte)
                best_score = max(best_score, eval_score)
                alpha = max(alpha, best_score)
                if trace_children is not None:
                    node_entry: Dict[str, Any] = {
                        "coord": (row, col),
                        "board": board_snapshot,
                        "score": eval_score,
                        "alpha": alpha,
                        "beta": beta,
                        "status": "evaluated",
                        "reason": self._build_move_reason(eval_score, max_depth),
                    }
                    if child_trace is not None:
                        node_entry["children"] = child_trace
                    trace_children.append(node_entry)
                if beta <= alpha:
                    self._record_pruned_moves(trace_children, moves[idx + 1:], alpha, beta)
                    break  # Poda Beta: el Minimizador nunca permitirá llegar aquí
            return best_score
        else:
            best_score = 1000   # +infinito simulado
            for idx, (row, col) in enumerate(moves):
                game.hacer_movimiento(row, col)
                board_snapshot = (
                    [r[:] for r in game.board] if trace_children is not None else None
                )
                child_trace = (
                    [] if (trace_children is not None and depth == 0) else None
                )
                eval_score = self.minimax(
                    game,
                    depth + 1,
                    True,
                    alpha,
                    beta,
                    max_depth=max_depth,
                    trace_children=child_trace,
                )
                game.deshacer_movimiento(row, col)  # Backtracking (siempre antes del corte)
                best_score = min(best_score, eval_score)
                beta = min(beta, best_score)
                if trace_children is not None:
                    node_entry = {
                        "coord": (row, col),
                        "board": board_snapshot,
                        "score": eval_score,
                        "alpha": alpha,
                        "beta": beta,
                        "status": "evaluated",
                        "reason": self._build_move_reason(eval_score, max_depth),
                    }
                    if child_trace is not None:
                        node_entry["children"] = child_trace
                    trace_children.append(node_entry)
                if beta <= alpha:
                    self._record_pruned_moves(trace_children, moves[idx + 1:], alpha, beta)
                    break  # Poda Alfa: el Maximizador ya tiene una opción mejor
            return best_score

    def get_best_move(
        self,
        game: GameModel,
        max_depth: Optional[int] = None,
        dificultad: Optional[str] = None,
        difficulty: Optional[str] = None
    ) -> Optional[Tuple[int, int]]:
        """
        Obtiene el mejor movimiento posible evaluando los movimientos disponibles.
        Si la dificultad es 'Fácil' (o max_depth es 0), retorna una casilla al azar con random.
        De lo contrario, evalúa con Minimax hasta max_depth (o completo si es None).
        Si existen varios movimientos óptimos con el mismo score, elige uno aleatoriamente.
        """
        root_board: List[List[str]] = [r[:] for r in game.board]
        root_player: str = game.current_player

        # Si se pasa la dificultad posicionalmente en max_depth como str
        if isinstance(max_depth, str):
            nivel = max_depth.strip().lower()
            max_depth = None
        else:
            nivel = (dificultad or difficulty or "").strip().lower()

        # Condición dificultad Fácil o max_depth == 0
        if nivel in ("fácil", "facil", "easy") or max_depth == 0:
            movimientos_disponibles = game.obtener_movimientos_disponibles()
            chosen_random: Optional[Tuple[int, int]] = (
                random.choice(movimientos_disponibles) if movimientos_disponibles else None
            )
            self.last_tree_trace = {
                "algorithm": "Minimax (Aleatorio)",
                "player": root_player,
                "root_board": root_board,
                "chosen_move": chosen_random,
                "best_score": None,
                "max_depth": max_depth,
                "nodes_evaluated": 0,
                "candidates": [],
            }
            return chosen_random

        self.nodes_evaluated = 0
        best_score: int = -1000
        best_moves_list: List[Tuple[int, int]] = []
        candidates: List[Dict[str, Any]] = []
        trace_alpha: float = -float('inf')
        trace_beta: float = float('inf')
        
        for row, col in game.obtener_movimientos_disponibles():
            game.hacer_movimiento(row, col)
            board_after: List[List[str]] = [r[:] for r in game.board]
            level2_children: List[Dict[str, Any]] = []
            # Ventana completa (-inf, +inf) para cada jugada raíz: así el score es
            # EXACTO y los empates de best_moves_list no se contaminan con cotas podadas.
            move_score = self.minimax(
                game,
                0,
                False,
                max_depth=max_depth,
                trace_children=level2_children,
            )
            game.deshacer_movimiento(row, col)  # Backtracking
            
            if move_score > best_score:
                best_score = move_score
                best_moves_list = [(row, col)]
            elif move_score == best_score:
                best_moves_list.append((row, col))

            trace_alpha = max(trace_alpha, best_score)
            candidates.append({
                "coord": (row, col),
                "board": board_after,
                "score": move_score,
                "alpha": trace_alpha,
                "beta": trace_beta,
                "is_chosen": False,
                "reason": self._build_move_reason(move_score, max_depth),
                "children": level2_children,
            })
                
        chosen_move: Optional[Tuple[int, int]] = (
            random.choice(best_moves_list) if best_moves_list else None
        )
        for cand in candidates:
            if cand["coord"] == chosen_move:
                cand["is_chosen"] = True

        self.last_tree_trace = {
            "algorithm": "Minimax + Alfa-Beta",
            "player": root_player,
            "root_board": root_board,
            "chosen_move": chosen_move,
            "best_score": best_score if candidates else None,
            "max_depth": max_depth,
            "nodes_evaluated": self.nodes_evaluated,
            "candidates": candidates,
        }
        return chosen_move

    def obtener_mejor_movimiento(
        self,
        game: GameModel,
        max_depth: Optional[int] = None,
        dificultad: Optional[str] = None,
        difficulty: Optional[str] = None
    ) -> Optional[Tuple[int, int]]:
        """
        Alias de get_best_move para mantener total compatibilidad con el resto del proyecto.
        """
        return self.get_best_move(
            game,
            max_depth=max_depth,
            dificultad=dificultad,
            difficulty=difficulty
        )
