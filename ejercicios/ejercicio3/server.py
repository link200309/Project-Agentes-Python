from mesa.visualization.ModularVisualization import ModularServer
from mesa.visualization.modules import CanvasGrid
from mesa.visualization.UserParam import UserSettableParameter

from modelo import ModeloMultiAgente
from visualizacion import portrayal_agente, PanelMultiAgente

def main():
    GRID_W = 14
    GRID_H = 14
    WINDOW = 650

    DEFAULT_MODO = "competitivo"
    DEFAULT_N_AGENTES = 4
    DEFAULT_NUM_COMIDA = 12
    DEFAULT_NUM_OBSTACULOS = 18

    grid = CanvasGrid(portrayal_agente, GRID_W, GRID_H, WINDOW, WINDOW)
    panel = PanelMultiAgente()

    model_params = {
        "ancho": GRID_W,
        "alto": GRID_H,
        "n_agentes": UserSettableParameter("slider", "N agentes", DEFAULT_N_AGENTES, 1, 8, 1),
        "num_comida": DEFAULT_NUM_COMIDA,
        "num_obstaculos": DEFAULT_NUM_OBSTACULOS,
        "modo": UserSettableParameter("choice", "Modo", value=DEFAULT_MODO, choices=["cooperativo", "competitivo"]),
        # si quieres exponer el radio de percepción:
        # "perception_radius": UserSettableParameter("slider", "Radio percepción", 5, 1, 8, 1),
    }

    server = ModularServer(
        ModeloMultiAgente,
        [grid, panel],
        "Ejercicio 3 - Multi-Agente (refactorizado)",
        model_params
    )

    server.port = 8525
    print("Abrir en el navegador: http://127.0.0.1:8521")
    server.launch()


if __name__ == "__main__":
    main()
