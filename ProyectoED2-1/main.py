import sys
import os

# Asegurar que el directorio actual esté en la ruta para importaciones
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from model.game_model import GameModel
from view.gui_view import GuiView
from controller.game_controller import GameController

def main() -> None:
    """Punto de entrada principal: inicializa el Modelo, la Vista y el Controlador (MVC)."""
    # Instanciar el modelo
    model = GameModel()
    
    # Instanciar la vista (Tkinter GUI)
    view = GuiView()
    
    # Instanciar el controlador y conectarlos
    controller = GameController(model, view)
    
    # Ejecutar la aplicación
    controller.run()


if __name__ == "__main__":
    main()
