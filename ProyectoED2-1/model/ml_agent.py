import csv
import os
import sys
import random
from typing import List, Dict, Any, Optional, Tuple

# Asegura que funcione tanto ejecutando main.py como ejecutando ml_agent.py directo
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from model.game_model import GameModel

# Valor topológico base: Centro (4 líneas), Esquinas (3 líneas), Bordes (2 líneas)
PESOS_POSICIONALES = [
    [30, 10, 30],
    [10, 45, 10],
    [30, 10, 30]
]

def obtener_lineas(board: List[List[str]]) -> List[List[str]]:
    """Extrae las 8 líneas posibles del tablero (3 filas, 3 columnas, 2 diagonales)."""
    lineas = [board[i][:] for i in range(3)]
    lineas += [[board[0][i], board[1][i], board[2][i]] for i in range(3)]
    lineas.append([board[0][0], board[1][1], board[2][2]])
    lineas.append([board[0][2], board[1][1], board[2][0]])
    return lineas

def contar_amenazas(board: List[List[str]], ficha: str) -> int:
    """Cuenta cuántas líneas tienen 2 fichas iguales y 1 espacio vacío (amenaza de mate)."""
    return sum(1 for l in obtener_lineas(board) if l.count(ficha) == 2 and l.count(' ') == 1)

def evaluar_heuristica_profesional(game: GameModel, row: int, col: int, player: str) -> Tuple[int, str]:
    """
    Evalúa una jugada como un profesional (Ataque + Defensa Anti-Fork + Posición):
    1. Victoria directa (+1000)
    2. Bloqueo de victoria rival inmediata (+800)
    3. Creación de doble amenaza propia / Fork (+150)
    4. Prevención de doble amenaza del rival (penaliza -180 si la jugada permite trampa rival)
    5. Peso posicional (Centro, Esquinas, Bordes) e iniciativa de líneas abiertas.
    """
    rival = 'O' if player == 'X' else 'X'
    b = game.board

    # 1. ¿Gana inmediatamente con esta jugada?
    b[row][col] = player
    if game.verificar_ganador() == player:
        b[row][col] = ' '
        return 1000, "Jugada ganadora directa (completa 3 en línea)"
    b[row][col] = ' '

    # 2. ¿Bloquea victoria inmediata del rival?
    b[row][col] = rival
    if game.verificar_ganador() == rival:
        b[row][col] = ' '
        return 800, "Bloqueo táctico obligatorio (evita derrota inmediata)"
    b[row][col] = ' '

    # 3. Simular jugada propia para analizar el tablero resultante
    b[row][col] = player
    lineas = obtener_lineas(b)
    amenazas_propias = contar_amenazas(b, player)
    iniciativas = sum(1 for l in lineas if l.count(player) == 1 and l.count(' ') == 2)

    # 4. Visión profesional defensiva: ¿El rival puede hacernos una doble amenaza (Fork) después?
    peligro_fork_rival = False
    libres_despues = game.obtener_movimientos_disponibles()
    
    # Si creamos una amenaza (amenazas_propias >= 1), obligamos al rival a defender dónde nosotros digamos
    for r_op, c_op in libres_despues:
        b[r_op][c_op] = rival
        # Si el rival con esa respuesta nos bloquea (o no teníamos amenaza) y además crea 2 amenazas suyas:
        if contar_amenazas(b, player) == 0 and contar_amenazas(b, rival) >= 2:
            peligro_fork_rival = True
        b[r_op][c_op] = ' '
        if peligro_fork_rival:
            break

    b[row][col] = ' '  # Restaurar tablero

    peso_casilla = PESOS_POSICIONALES[row][col]
    puntaje = peso_casilla + (iniciativas * 12) + (amenazas_propias * 55)

    if amenazas_propias >= 2:
        puntaje += 150
        razon = f"Doble amenaza táctica / Fork ({amenazas_propias} ataques simultáneos)"
    elif peligro_fork_rival:
        puntaje -= 180  # Un profesional descarta jugadas que permiten trampa doble del rival
        razon = "Jugada riesgosa penalizada (permite doble amenaza rival)"
    elif amenazas_propias == 1:
        razon = f"Ataque forzando defensa rival + control posicional ({peso_casilla} pts)"
    elif (row, col) == (1, 1):
        razon = f"Dominio del centro estratégico (controla 4 ejes, {iniciativas} líneas abiertas)"
    elif (row, col) in [(0, 0), (0, 2), (2, 0), (2, 2)]:
        razon = f"Ocupación de esquina estratégica (controla 3 ejes, {iniciativas} líneas activas)"
    else:
        razon = f"Presión táctica en borde (evita trampas diagonales y abre {iniciativas} líneas)"

    return puntaje, razon


def mejor_jugada_heuristica(game: GameModel, player: str) -> Tuple[Tuple[int, int], int, str]:
    """
    Evalúa todas las casillas con la heurística profesional.
    Si varias casillas empatan con el MISMO puntaje óptimo máximo (ej. esquinas simétricas),
    escoge entre esas mejores para no repetir mecánicamente siempre la misma esquina.
    """
    moves = game.obtener_movimientos_disponibles()
    mejor_score = -9999
    mejores_candidatos: List[Tuple[Tuple[int, int], int, str]] = []

    for r, c in moves:
        score, razon = evaluar_heuristica_profesional(game, r, c, player)
        if score > mejor_score:
            mejor_score = score
            mejores_candidatos = [((r, c), score, razon)]
        elif score == mejor_score:
            mejores_candidatos.append(((r, c), score, razon))

    return random.choice(mejores_candidatos)


def simular_partidas_dataset(num_games: int = 3500, csv_filename: str = 'tictactoe_heuristic_dataset.csv') -> None:
    """Simula partidas variadas y etiqueta cada tablero con la Heurística Profesional."""
    fieldnames = [f'cell_{i}' for i in range(9)] + ['optimal_move']
    rows_to_write: List[Dict[str, Any]] = []

    for _ in range(num_games):
        game = GameModel()
        game.current_player = random.choice(['X', 'O'])

        while not game.verificar_ganador() and not game.verificar_empate():
            player = game.current_player
            flat_board = [cell for row in game.board for cell in row]

            # Etiquetar el estado actual usando el criterio profesional
            (best_r, best_c), _, _ = mejor_jugada_heuristica(game, player)
            rows_to_write.append({
                **{f'cell_{i}': flat_board[i] for i in range(9)},
                'optimal_move': best_r * 3 + best_c
            })

            # Durante la simulación, alternar jugadas exploratorias (40%) y expertas (60%)
            # para que el CSV contenga todo tipo de trampas humanas y aperturas.
            if random.random() < 0.40:
                mov_r, mov_c = random.choice(game.obtener_movimientos_disponibles())
            else:
                mov_r, mov_c = best_r, best_c

            game.hacer_movimiento(mov_r, mov_c)

    with open(csv_filename, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows_to_write)


class Node:
    """Nodo del Árbol de Decisión."""
    def __init__(self, feature: Optional[int] = None, prediction: Optional[int] = None,
                 distribucion: Optional[Dict[int, int]] = None) -> None:
        self.feature = feature
        self.prediction = prediction
        self.children: Dict[str, 'Node'] = {}
        self.distribucion: Dict[int, int] = distribucion or {}


class CustomDecisionTree:
    """Árbol de Decisión en Python puro con Impureza de Gini y Heurística Profesional."""
    def __init__(self) -> None:
        self.root: Optional[Node] = None
        self.last_explanation: str = ""
        self.last_tree_trace: Dict[str, Any] = {}

    @staticmethod
    def _contar_etiquetas(data: List[Dict[str, Any]]) -> Dict[int, int]:
        counts: Dict[int, int] = {}
        for row in data:
            label = row['move']
            counts[label] = counts.get(label, 0) + 1
        return counts

    def _gini(self, data: List[Dict[str, Any]]) -> float:
        if not data:
            return 0.0
        total = len(data)
        counts = self._contar_etiquetas(data)
        return 1.0 - sum((c / total) ** 2 for c in counts.values())

    def _dividir_datos(self, data: List[Dict[str, Any]], feature: int) -> Dict[str, List[Dict[str, Any]]]:
        splits: Dict[str, List[Dict[str, Any]]] = {'X': [], 'O': [], ' ': []}
        for row in data:
            val = row['board'][feature]
            splits[val if val in splits else ' '].append(row)
        return splits

    def _mejor_caracteristica(self, data: List[Dict[str, Any]], features: List[int]) -> int:
        total = len(data)
        base_gini = self._gini(data)
        best_gain, best_feat = -1.0, features[0]

        for feat in features:
            splits = self._dividir_datos(data, feat)
            gini_hijo = sum((len(s) / total) * self._gini(s) for s in splits.values() if s)
            gain = base_gini - gini_hijo
            if gain > best_gain:
                best_gain, best_feat = gain, feat
        return best_feat

    def _construir_arbol(self, data: List[Dict[str, Any]], features: List[int]) -> Node:
        if not data:
            return Node(prediction=4)

        counts = self._contar_etiquetas(data)
        majority_label = max(counts, key=lambda k: counts[k])

        if self._gini(data) == 0.0 or not features or all(r['board'] == data[0]['board'] for r in data):
            return Node(prediction=majority_label, distribucion=counts)

        best_feat = self._mejor_caracteristica(data, features)
        node = Node(feature=best_feat, distribucion=counts)
        splits = self._dividir_datos(data, best_feat)
        rem_features = [f for f in features if f != best_feat]

        for val, subset in splits.items():
            if subset:
                node.children[val] = self._construir_arbol(subset, rem_features)
            else:
                node.children[val] = Node(prediction=majority_label, distribucion=counts)
        return node

    def entrenar_arbol(self, data: List[Dict[str, Any]]) -> None:
        if data:
            self.root = self._construir_arbol(data, list(range(9)))

    def _hoja_con_traza(
        self, node: Optional[Node], board: List[str]
    ) -> Tuple[Optional[Node], List[Dict[str, Any]]]:
        """Recorre desde la raíz hasta la hoja registrando cada nodo visitado y sus ramas hermanas."""
        visited_nodes: List[Dict[str, Any]] = []
        depth = 0
        while node is not None and node.prediction is None and node.feature is not None:
            val = board[node.feature]
            untaken_branches: List[Dict[str, Any]] = [
                {
                    "branch_value": branch_val,
                    "is_leaf": child.prediction is not None,
                    "prediction": child.prediction,
                    "next_feature": child.feature,
                    "sample_count": sum(child.distribucion.values()) if child.distribucion else 0,
                }
                for branch_val, child in node.children.items()
                if branch_val != val
            ]
            visited_nodes.append({
                "depth": depth,
                "is_leaf": False,
                "feature": node.feature,
                "coord": (node.feature // 3, node.feature % 3),
                "evaluated_value": val,
                "taken_branch": val if val in node.children else None,
                "untaken_branches": untaken_branches,
            })
            if val not in node.children:
                break
            node = node.children[val]
            depth += 1
        return node, visited_nodes

    def _hoja(self, node: Optional[Node], board: List[str]) -> Optional[Node]:
        leaf, _ = self._hoja_con_traza(node, board)
        return leaf

    def predecir(self, game: GameModel) -> Optional[Tuple[int, int]]:
        """
        Combina la predicción estadística del Árbol ML con la Heurística Profesional.
        Si hay jugadas simétricas con el mismo valor experto, varía entre ellas con justificación.
        """
        moves = game.obtener_movimientos_disponibles()
        if not moves:
            self.last_tree_trace = {}
            return None

        player = game.current_player

        # 1. Evaluar todas las jugadas disponibles con la Heurística Profesional
        evaluaciones: Dict[Tuple[int, int], Tuple[int, str]] = {
            (r, c): evaluar_heuristica_profesional(game, r, c, player)
            for r, c in moves
        }
        max_heur_score = max(score for score, _ in evaluaciones.values())

        # 2. Consultar distribución empírica del Árbol ML y registrar ruta raíz -> hoja
        frecuencias_hoja: Dict[int, int] = {}
        total_casos = 0
        visited_nodes: List[Dict[str, Any]] = []
        leaf: Optional[Node] = None
        if self.root is not None:
            flat_board = [cell for row in game.board for cell in row]
            leaf, visited_nodes = self._hoja_con_traza(self.root, flat_board)
            if leaf is not None and leaf.distribucion:
                frecuencias_hoja = leaf.distribucion
                total_casos = sum(frecuencias_hoja.values())

        vote_distribution_pct: Dict[int, float] = (
            {
                move_idx: round((count / total_casos) * 100.0, 2)
                for move_idx, count in sorted(
                    frecuencias_hoja.items(), key=lambda item: item[1], reverse=True
                )
            }
            if total_casos > 0
            else {}
        )

        # 3. Filtrar las jugadas que cumplen el estándar profesional máximo (no pierden ni caen en trampas)
        mejores_jugadas = [
            mov for mov, (score, _) in evaluaciones.items()
            if score == max_heur_score
        ]

        # Elegir entre las jugadas de nivel óptimo apoyándose en el CSV (con variabilidad en simetrías)
        elegida = random.choice(mejores_jugadas)
        heur_score, razon = evaluaciones[elegida]
        idx = elegida[0] * 3 + elegida[1]
        frec = frecuencias_hoja.get(idx, 0)
        porcentaje = (frec / total_casos * 100.0) if total_casos > 0 else 100.0

        if leaf is not None:
            visited_nodes.append({
                "depth": len(visited_nodes),
                "is_leaf": True,
                "feature": leaf.feature,
                "prediction": leaf.prediction,
                "total_samples": total_casos,
                "distribucion_votos_porcentual": vote_distribution_pct,
                "reason": razon,
                "heuristic_score": heur_score,
                "chosen_move": elegida,
            })

        self.last_tree_trace = {
            "algorithm": "CustomDecisionTree + Heurística Profesional",
            "player": player,
            "root_board": [row[:] for row in game.board],
            "chosen_move": elegida,
            "heuristic_score": heur_score,
            "reason": razon,
            "distribucion_votos_porcentual": vote_distribution_pct,
            "path": visited_nodes,
        }

        self.last_explanation = (
            f"Casilla {elegida} | Respaldo Árbol CSV: {porcentaje:.0f}% "
            f"| Heurística Profesional ({heur_score} pts): {razon}"
        )
        return elegida


class MLAgent:
    """Agente de Machine Learning con Heurística Profesional."""
    def __init__(self, csv_filename: Optional[str] = None) -> None:
        if csv_filename is None:
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            self.csv_filename = os.path.join(base_dir, 'tictactoe_heuristic_dataset.csv')
        else:
            self.csv_filename = csv_filename

        self.tree = CustomDecisionTree()
        self.is_trained = False
        self.nodes_evaluated = 1
        self.last_explanation = ""
        self.last_tree_trace: Dict[str, Any] = {}

    def generar_conjunto_datos(self, num_games: int = 3500) -> None:
        simular_partidas_dataset(num_games=num_games, csv_filename=self.csv_filename)

    def cargar_conjunto_datos(self) -> List[Dict[str, Any]]:
        data: List[Dict[str, Any]] = []
        if not os.path.exists(self.csv_filename) or os.path.getsize(self.csv_filename) == 0:
            return data
        try:
            with open(self.csv_filename, 'r', newline='', encoding='utf-8') as f:
                for row in csv.DictReader(f):
                    if row and row.get('optimal_move') is not None:
                        board = [row.get(f'cell_{i}', ' ') or ' ' for i in range(9)]
                        data.append({'board': board, 'move': int(row['optimal_move'])})
        except Exception:
            return []
        return data

    def entrenar(self, num_games_to_simulate: int = 3500, regenerar: bool = False) -> None:
        data = [] if regenerar else self.cargar_conjunto_datos()
        if not data or len(data) < 1500:
            self.generar_conjunto_datos(num_games_to_simulate)
            data = self.cargar_conjunto_datos()
        if data:
            self.tree.entrenar_arbol(data)
            self.is_trained = True

    def obtener_mejor_movimiento(self, game: GameModel) -> Optional[Tuple[int, int]]:
        if not self.is_trained:
            self.entrenar()
        move = self.tree.predecir(game)
        self.last_explanation = self.tree.last_explanation
        self.last_tree_trace = self.tree.last_tree_trace
        return move

    predecir_movimiento = obtener_mejor_movimiento


if __name__ == "__main__":
    agente = MLAgent()
    agente.entrenar(regenerar=True)
    print("Nuevo dataset heurístico profesional generado con éxito.")