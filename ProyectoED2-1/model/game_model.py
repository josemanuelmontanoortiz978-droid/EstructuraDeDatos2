from typing import List, Optional, Tuple


class GameModel:
    """
    Modelo (MVC) que encapsula el estado del tablero (3x3), el turno actual
    y las reglas del Tres en Raya (validación de movimientos, victoria y empate).
    """
    def __init__(self) -> None:
        self.board: List[List[str]] = [[' ' for _ in range(3)] for _ in range(3)]
        self.current_player: str = 'X'
        self.reset()

    def reset(self) -> None:
        """Reinicia el tablero y el turno al estado inicial."""
        self.board = [[' ' for _ in range(3)] for _ in range(3)]
        self.current_player = 'X'

    def es_movimiento_valido(self, row: int, col: int) -> bool:
        """
        Verifica si un movimiento en la fila y columna dadas es válido (la casilla está vacía).
        """
        if 0 <= row < 3 and 0 <= col < 3:
            return self.board[row][col] == ' '
        return False

    def hacer_movimiento(self, row: int, col: int) -> bool:
        """
        Realiza un movimiento en el tablero si es válido, y cambia el turno al siguiente jugador.
        """
        if self.es_movimiento_valido(row, col):
            self.board[row][col] = self.current_player
            self.current_player = 'O' if self.current_player == 'X' else 'X'
            return True
        return False

    def deshacer_movimiento(self, row: int, col: int) -> None:
        """
        Deshace un movimiento en el tablero (usado para backtracking) y devuelve el turno.
        """
        if self.board[row][col] != ' ':
            self.board[row][col] = ' '
            self.current_player = 'O' if self.current_player == 'X' else 'X'

    def verificar_ganador(self) -> Optional[str]:
        """
        Comprueba si hay un ganador en el tablero (filas, columnas o diagonales).
        Retorna 'X', 'O' o None si no hay ganador.
        """
        # Comprobar filas
        for row in range(3):
            if self.board[row][0] == self.board[row][1] == self.board[row][2] != ' ':
                return self.board[row][0]
        # Comprobar columnas
        for col in range(3):
            if self.board[0][col] == self.board[1][col] == self.board[2][col] != ' ':
                return self.board[0][col]
        # Comprobar diagonales
        if self.board[0][0] == self.board[1][1] == self.board[2][2] != ' ':
            return self.board[0][0]
        if self.board[0][2] == self.board[1][1] == self.board[2][0] != ' ':
            return self.board[0][2]
        return None

    def verificar_empate(self) -> bool:
        """
        Verifica si el juego ha terminado en empate (el tablero está lleno y no hay ganador).
        """
        if self.verificar_ganador() is not None:
            return False
        for row in range(3):
            for col in range(3):
                if self.board[row][col] == ' ':
                    return False
        return True

    def obtener_movimientos_disponibles(self) -> List[Tuple[int, int]]:
        """
        Retorna una lista de tuplas con las coordenadas (fila, columna) de las casillas vacías.
        """
        moves: List[Tuple[int, int]] = []
        for row in range(3):
            for col in range(3):
                if self.board[row][col] == ' ':
                    moves.append((row, col))
        return moves
