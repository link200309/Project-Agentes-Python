"""
visualization.py

Portrayal y panel HTML para la UI.
"""

from mesa.visualization.modules import CanvasGrid
from mesa.visualization.modules import TextElement

from agentes import AgenteMultiRecolector, AgenteComida, AgenteObstaculo


def portrayal_agente(agent):
    """Representación visual para CanvasGrid."""
    portrayal = {}
    if isinstance(agent, AgenteMultiRecolector):
        portrayal["Shape"] = "circle"
        portrayal["Color"] = "mediumslateblue"
        portrayal["r"] = 0.6
        portrayal["Layer"] = 3
        portrayal["Filled"] = "true"
        portrayal["text"] = f"{agent.unique_id}"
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


class PanelMultiAgente(TextElement):
    """Panel lateral que muestra métricas globales y por agente."""
    def render(self, model):
        lines = []
        lines.append("<div style='font-family:Arial, sans-serif; padding:8px;'>")
        lines.append(f"<h3 style='margin:0 0 8px 0;'>Multi-Agente ({model.modo})</h3>")
        lines.append("<div style='background:#fbfbfb; padding:8px; border-radius:6px;'>")
        lines.append(f"<p style='margin:4px 0;'><strong>Comida inicial:</strong> {model.comida_inicial}</p>")
        lines.append(f"<p style='margin:4px 0;'><strong>Comida restante:</strong> {model.comida_restante}</p>")
        lines.append("<hr style='border:none; border-top:1px solid #eee; margin:6px 0;'>")
        for a in model.agentes:
            lines.append(f"<p style='margin:4px 0;'><strong>Agente {a.unique_id}</strong> - Energía: {a.energia} | Recolectada: {a.comida_recolectada} | Paso: {a.pasos}</p>")
        lines.append("</div></div>")
        return "".join(lines)
