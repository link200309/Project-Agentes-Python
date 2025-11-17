import random
from mesa import Agent, Model
from mesa.space import MultiGrid
from mesa.time import RandomActivation

from mesa.visualization.modules import CanvasGrid
from mesa.visualization.ModularVisualization import ModularServer
from mesa.visualization.modules import TextElement


# ============================================================
# AGENTES
# ============================================================

class AgenteSuciedad(Agent):
    """Agente que representa suciedad con un 'valor' (int)"""
    def __init__(self, unique_id, model, valor=1):
        super().__init__(unique_id, model)
        self.valor = valor  # 1, 2 o 3

    def step(self):
        return


class AgenteObstaculo(Agent):
    """Representa un obstáculo fijo que bloquea el paso."""
    def __init__(self, unique_id, model):
        super().__init__(unique_id, model)

    def step(self):
        return


class AgenteMarcaVisitado(Agent):
    """Indicador visual de celda visitada (opcional)."""
    def __init__(self, unique_id, model):
        super().__init__(unique_id, model)

    def step(self):
        return


class AgenteLimpiador(Agent):
    """Agente que recuerda celdas visitadas, evita obstáculos y limpia suciedad con valores."""
    def __init__(self, unique_id, model):
        super().__init__(unique_id, model)
        self.visitados = set()
        self.puntos_limpieza = 0  # suma de valores limpiados
        self.pasos = 0

    def step(self):
        x, y = self.pos
        self.pasos += 1

        # registrar visita
        if (x, y) not in self.visitados:
            self.visitados.add((x, y))
            self.model.visitados_global.add((x, y))
            # poner marcador visual (opcional)
            try:
                marcador = AgenteMarcaVisitado(self.model.obtener_id(), self.model)
                self.model.grid.place_agent(marcador, (x, y))
                self.model.schedule.add(marcador)
            except Exception:
                pass

        # si hay suciedad en la celda, limpiarla (acumula puntos)
        contenido = self.model.grid.get_cell_list_contents([self.pos])
        suciedades = [o for o in contenido if isinstance(o, AgenteSuciedad)]
        if suciedades:
            for s in suciedades:
                # sumar puntos según valor
                self.puntos_limpieza += getattr(s, "valor", 1)
                # remover suciedad del grid y del schedule si es posible
                try:
                    self.model.grid.remove_agent(s)
                except Exception:
                    pass
                try:
                    self.model.schedule.remove(s)
                except Exception:
                    pass
                # actualizar contador global en el modelo
                if hasattr(self.model, "suciedad_restante"):
                    self.model.suciedad_restante = max(0, self.model.suciedad_restante - 1)
            # se queda limpiando este turno
            return

        # decidir movimiento: obtener vecinos ortogonales
        vecinos = self.model.grid.get_neighborhood(self.pos, moore=False, include_center=False)

        # filtrar vecinos válidos (no fuera del grid y sin obstáculo)
        vecinos_validos = []
        for v in vecinos:
            cell_contents = self.model.grid.get_cell_list_contents([v])
            if any(isinstance(o, AgenteObstaculo) for o in cell_contents):
                continue  # evitar obstáculo
            vecinos_validos.append(v)

        if not vecinos_validos:
            # si no hay movimientos válidos, quedarse
            return

        # Priorizar: vecinos NO visitados por este agente
        no_visitados = [v for v in vecinos_validos if v not in self.visitados]

        # Dentro de los candidatos, preferir celdas con mayor valor de suciedad visible
        def valor_en_celda(pos):
            contenido = self.model.grid.get_cell_list_contents([pos])
            vals = [getattr(o, "valor", 0) for o in contenido if isinstance(o, AgenteSuciedad)]
            return max(vals) if vals else 0

        candidato = None
        if no_visitados:
            # elegir entre no visitados: el que tenga mayor suciedad (valor), si hay empate azar
            mejores = sorted(no_visitados, key=lambda p: valor_en_celda(p), reverse=True)
            top_val = valor_en_celda(mejores[0])
            top_candidatos = [p for p in mejores if valor_en_celda(p) == top_val]
            candidato = random.choice(top_candidatos)
        else:
            # todos visitados: elegir entre validos el que tenga mayor valor de suciedad o aleatorio
            mejores = sorted(vecinos_validos, key=lambda p: valor_en_celda(p), reverse=True)
            top_val = valor_en_celda(mejores[0])
            top_candidatos = [p for p in mejores if valor_en_celda(p) == top_val]
            candidato = random.choice(top_candidatos)

        # mover
        try:
            self.model.grid.move_agent(self, candidato)
        except Exception:
            pass


# -----------------------
# MODELO
# -----------------------

class ModeloLimpiezaMejorado(Model):
    """Modelo con suciedad con valores, obstáculos y agente limpiador con memoria."""
    def __init__(self, ancho=10, alto=10, num_suciedad=12, num_obstaculos=10):
        super().__init__()
        self.ancho = ancho
        self.alto = alto
        self.grid = MultiGrid(ancho, alto, torus=False)
        self.schedule = RandomActivation(self)
        self._id_contador = 0

        # conjunto global de celdas visitadas (útil para métricas)
        self.visitados_global = set()

        # Creamos contadores para estadísticas
        self.suciedad_inicial = num_suciedad
        self.suciedad_restante = num_suciedad

        # crear agente limpiador en centro
        inicio = (ancho // 2, alto // 2)
        limpiador = AgenteLimpiador(self.obtener_id(), self)
        self.grid.place_agent(limpiador, inicio)
        self.schedule.add(limpiador)
        self.limpiador = limpiador

        # generar obstáculos en posiciones aleatorias (evitar la celda inicial)
        obst_pos = set()
        while len(obst_pos) < num_obstaculos:
            x = random.randint(0, ancho - 1)
            y = random.randint(0, alto - 1)
            if (x, y) == inicio:
                continue
            obst_pos.add((x, y))
        for pos in obst_pos:
            o = AgenteObstaculo(self.obtener_id(), self)
            self.grid.place_agent(o, pos)
            self.schedule.add(o)

        # generar suciedad con valores (1..3), evitando la celda inicial y lugares con obstáculo
        suc_pos = set()
        while len(suc_pos) < num_suciedad:
            x = random.randint(0, ancho - 1)
            y = random.randint(0, alto - 1)
            if (x, y) == inicio or (x, y) in obst_pos:
                continue
            suc_pos.add((x, y))
        for pos in suc_pos:
            valor = random.randint(1, 3)  # valor de la suciedad
            s = AgenteSuciedad(self.obtener_id(), self, valor=valor)
            self.grid.place_agent(s, pos)
            self.schedule.add(s)

        self.running = True

    def obtener_id(self):
        self._id_contador += 1
        return self._id_contador

    def step(self):
        self.schedule.step()


# -----------------------
# VISUALIZACIÓN
# -----------------------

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
    """Panel de estadísticas a la derecha con formato HTML."""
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
          <h3 style="margin:0 0 8px 0;">Estadísticas - Ejercicio 1</h3>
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


# parámetros visuales
GRID_W = 12
GRID_H = 12
WINDOW = 600

grid = CanvasGrid(portrayal_agente, GRID_W, GRID_H, WINDOW, WINDOW)
panel = PanelEstadisticasHTML()

server = ModularServer(
    ModeloLimpiezaMejorado,
    [grid, panel],
    "Ejercicio 1 Mejorado - Agente Limpiador",
    {"ancho": GRID_W, "alto": GRID_H, "num_suciedad": 16, "num_obstaculos": 18}
)


if __name__ == "__main__":
    server.port = 8521
    print("Abrir en el navegador: http://127.0.0.1:8521")
    server.launch()
