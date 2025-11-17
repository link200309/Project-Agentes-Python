# visualization.py
from mesa.visualization.modules import CanvasGrid
from mesa.visualization.ModularVisualization import ModularServer
from mesa.visualization.modules import TextElement

from agentes import AgenteLimpiador, AgenteSuciedad, AgenteObstaculo, AgenteMarcaVisitado
from modelo import ModeloLimpieza

def portrayal_agente(agent):
    """Representación visual para CanvasGrid."""
    portrayal = {}
    if isinstance(agent, AgenteLimpiador):
        portrayal["Shape"] = "circle"
        portrayal["Color"] = "blue"
        portrayal["r"] = 0.6
        portrayal["Layer"] = 3
        portrayal["Filled"] = "true"
        portrayal["text"] = "🤖"
        portrayal["text_color"] = "white"
    elif isinstance(agent, AgenteSuciedad):
        # colorear según valor
        v = getattr(agent, "valor", 1)
        color = {1: "sandybrown", 2: "peru", 3: "saddlebrown"}.get(v, "saddlebrown")
        portrayal["Shape"] = "rect"
        portrayal["w"] = 0.9
        portrayal["h"] = 0.9
        portrayal["Color"] = color
        portrayal["Layer"] = 2
        portrayal["Filled"] = "true"
        portrayal["text"] = str(v)
        portrayal["text_color"] = "white"
    elif isinstance(agent, AgenteObstaculo):
        portrayal["Shape"] = "rect"
        portrayal["w"] = 1
        portrayal["h"] = 1
        portrayal["Color"] = "dimgray"
        portrayal["Layer"] = 1
        portrayal["Filled"] = "true"
        portrayal["text"] = "🧱"
        portrayal["text_color"] = "white"
    elif isinstance(agent, AgenteMarcaVisitado):
        portrayal["Shape"] = "rect"
        portrayal["w"] = 1
        portrayal["h"] = 1
        portrayal["Color"] = "lightgrey"
        portrayal["Layer"] = 0
        portrayal["Filled"] = "true"
    else:
        portrayal["Shape"] = "circle"
        portrayal["Color"] = "black"
        portrayal["r"] = 0.2
        portrayal["Layer"] = 4
    return portrayal


class PanelEstadisticasHTML(TextElement):
    def render(self, model):
        # calcular valores actuales
        suc_ini = getattr(model, "suciedad_inicial", 0)
        suc_rest = getattr(model, "suciedad_restante", 0)
        suc_limp = suc_ini - suc_rest
        porc = (suc_limp / suc_ini * 100) if suc_ini > 0 else 0
        puntos = getattr(model.limpiador, "puntos_limpieza", 0)
        pasos = getattr(model.limpiador, "pasos", 0)
        celdas = len(getattr(model, "visitados_global", set()))

        # HTML simple y limpio para que se muestre bien en la barra lateral de Mesa
        html = f"""
        <div style="padding:8px; font-family: Arial, sans-serif;">
          <h3 style="margin:0 0 8px 0;">Estadísticas:</h3>
          <div style="background:#f3f4f6; padding:8px; border-radius:6px;">
            <p style="margin:4px 0;"><strong>Suciedad inicial:</strong> {suc_ini}</p>
            <p style="margin:4px 0;"><strong>Restante:</strong> {suc_rest}</p>
            <p style="margin:4px 0;"><strong>Limpiada:</strong> {suc_limp} ({porc:.1f}%)</p>
            <hr style="border:none; border-top:1px solid #e1e1e1; margin:6px 0;">
            <p style="margin:4px 0;"><strong>Puntos acumulados:</strong> {puntos}</p>
            <p style="margin:4px 0;"><strong>Pasos del agente:</strong> {pasos}</p>
            <p style="margin:4px 0;"><strong>Celdas visitadas:</strong> {celdas}</p>
          </div>
        </div>
        """
        return html


def create_server(grid_w=12, grid_h=12, window_px=600, num_suciedad=16, num_obstaculos=18):
    grid = CanvasGrid(portrayal_agente, grid_w, grid_h, window_px, window_px)
    panel = PanelEstadisticasHTML()

    server = ModularServer(
        ModeloLimpieza,
        [grid, panel],
        "Agente Limpiador con memoria",
        {"ancho": grid_w, "alto": grid_h, "num_suciedad": num_suciedad, "num_obstaculos": num_obstaculos}
    )
    return server
