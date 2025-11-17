# visualization2.py
from mesa.visualization.modules import CanvasGrid
from mesa.visualization.ModularVisualization import ModularServer
from mesa.visualization.modules import TextElement

from agentes import AgenteRecolector, AgenteComida, AgenteObstaculo
from modelo import ModeloRecoleccion

def portrayal_agente(agent):
    """Representación visual de los agentes para CanvasGrid."""
    portrayal = {}
    if isinstance(agent, AgenteRecolector):
        portrayal["Shape"] = "circle"
        portrayal["Color"] = "dodgerblue"
        portrayal["r"] = 0.6
        portrayal["Layer"] = 3
        portrayal["Filled"] = "true"
        portrayal["text"] = "🤖"
        portrayal["text_color"] = "white"
    elif isinstance(agent, AgenteComida):
        v = getattr(agent, "valor", 1)
        color = {1: "lightgreen", 2: "gold", 3: "orange"}.get(v, "lightgreen")
        portrayal["Shape"] = "rect"
        portrayal["w"] = 0.9
        portrayal["h"] = 0.9
        portrayal["Color"] = color
        portrayal["Layer"] = 2
        portrayal["Filled"] = "true"
        portrayal["text"] = str(v)
        portrayal["text_color"] = "black"
    elif isinstance(agent, AgenteObstaculo):
        portrayal["Shape"] = "rect"
        portrayal["w"] = 1
        portrayal["h"] = 1
        portrayal["Color"] = "dimgray"
        portrayal["Layer"] = 1
        portrayal["Filled"] = "true"
        portrayal["text"] = "🧱"
    else:
        portrayal["Shape"] = "circle"
        portrayal["Color"] = "black"
        portrayal["r"] = 0.2
        portrayal["Layer"] = 4
    return portrayal


class PanelRecolector(TextElement):
    """Panel lateral con estadísticas del recolector."""
    def render(self, model):
        energia = getattr(model.recolector, "energia", 0)
        comida_rec = getattr(model.recolector, "comida_recolectada", 0)
        comida_ini = getattr(model, "comida_inicial", 0)
        comida_rest = getattr(model, "comida_restante", 0)
        pasos = getattr(model.recolector, "plan", [])
        pasos_restantes = len(pasos)
        html = f"""
        <div style="padding:8px; font-family: Arial, sans-serif;">
          <h3 style="margin:0 0 8px 0;">Recolector</h3>
          <div style="background:#f9fafb; padding:8px; border-radius:6px;">
            <p style="margin:4px 0;"><strong>Energía:</strong> {energia}</p>
            <p style="margin:4px 0;"><strong>Comida recolectada:</strong> {comida_rec}</p>
            <p style="margin:4px 0;"><strong>Comida restante:</strong> {comida_rest} / {comida_ini}</p>
            <p style="margin:4px 0;"><strong>Pasos en plan:</strong> {pasos_restantes}</p>
          </div>
        </div>
        """
        return html


def create_server(grid_w=12, grid_h=12, window_px=600, num_comida=12, num_obstaculos=12):
    grid = CanvasGrid(portrayal_agente, grid_w, grid_h, window_px, window_px)
    panel = PanelRecolector()

    server = ModularServer(
        ModeloRecoleccion,
        [grid, panel],
        "Ejercicio 2 - Agente Recolector (Planificación BFS)",
        {"ancho": grid_w, "alto": grid_h, "num_comida": num_comida, "num_obstaculos": num_obstaculos}
    )
    return server
