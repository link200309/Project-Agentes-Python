"""
Ejercicio 2 - Agente Recolector con planificación (BFS), energía y visualización Mesa

Ejecutar:
    python ejercicio2_recolector.py

Requiere:
    pip install mesa==1.2.1
"""

import random
from collections import deque

from mesa import Agent, Model
from mesa.space import MultiGrid
from mesa.time import RandomActivation

from mesa.visualization.modules import CanvasGrid
from mesa.visualization.ModularVisualization import ModularServer
from mesa.visualization.modules import TextElement


# -----------------------
# AGENTES
# -----------------------

class AgenteComida(Agent):
    """Representa una fuente de comida con un valor (1..3)."""
    def __init__(self, unique_id, model, valor=1):
        super().__init__(unique_id, model)
        self.valor = valor

    def step(self):
        # La comida no actúa por sí misma
        pass


class AgenteObstaculo(Agent):
    """Obstáculo estático que bloquea el paso."""
    def __init__(self, unique_id, model):
        super().__init__(unique_id, model)

    def step(self):
        pass


class AgenteRecolector(Agent):
    """
    Agente que planifica rutas hacia comida usando BFS.
    - Tiene energía que disminuye por paso.
    - Al recoger comida gana energía.
    - Mantiene un plan (lista de direcciones).
    """
    def __init__(self, unique_id, model, energia_inicial=100):
        super().__init__(unique_id, model)
        self.energia = energia_inicial
        self.comida_recolectada = 0
        self.plan = []  # lista de direcciones: "arriba", "abajo", "izquierda", "derecha"

    def percibir(self, radio=5):
        """Devuelve lista de posiciones de comida visibles dentro de 'radio' (Manhattan)."""
        visibles = []
        x0, y0 = self.pos
        for cell, x, y in self.model.grid.coord_iter():
            for obj in cell:
                if isinstance(obj, AgenteComida):
                    dist = abs(x - x0) + abs(y - y0)
                    if dist <= radio:
                        visibles.append((x, y))
        return visibles

    def planificar_ruta(self, objetivo):
        """BFS para encontrar secuencia de movimientos hasta 'objetivo'. Devuelve lista de direcciones."""
        if objetivo is None:
            return []

        inicio = self.pos
        ancho, alto = self.model.ancho, self.model.alto

        cola = deque()
        cola.append((inicio, []))
        visitados = {inicio}

        while cola:
            (x, y), camino = cola.popleft()
            if (x, y) == objetivo:
                return camino

            # vecinos 4-direcciones con su etiqueta de movimiento
            for dx, dy, accion in [(0, -1, "arriba"), (0, 1, "abajo"), (-1, 0, "izquierda"), (1, 0, "derecha")]:
                nx, ny = x + dx, y + dy
                if 0 <= nx < ancho and 0 <= ny < alto and (nx, ny) not in visitados:
                    # verificar obstáculo en (nx, ny)
                    contenido = self.model.grid.get_cell_list_contents([(nx, ny)])
                    if any(isinstance(o, AgenteObstaculo) for o in contenido):
                        continue
                    visitados.add((nx, ny))
                    cola.append(((nx, ny), camino + [accion]))
        # sin camino
        return []

    def decidir(self):
        """Decide la siguiente acción: construir plan si no existe, o tomar siguiente paso del plan."""
        if self.energia <= 0:
            return None

        # si hay plan, ejecutar siguiente paso
        if self.plan:
            return self.plan.pop(0)

        # si no hay plan, percibir y planificar
        visibles = self.percibir(radio=5)
        if visibles:
            # elegir objetivo más cercano (Manhattan)
            objetivo = min(visibles, key=lambda p: abs(p[0] - self.pos[0]) + abs(p[1] - self.pos[1]))
            self.plan = self.planificar_ruta(objetivo)
            if self.plan:
                return self.plan.pop(0)

        # si no hay objetivo visible -> moverse aleatoriamente evitando obstáculos
        # generar vecinos válidos
        vecinos = self.model.grid.get_neighborhood(self.pos, moore=False, include_center=False)
        validos = []
        for v in vecinos:
            contenido = self.model.grid.get_cell_list_contents([v])
            if not any(isinstance(o, AgenteObstaculo) for o in contenido):
                validos.append(v)
        if not validos:
            return None
        # escoger movimiento aleatorio
        destino = random.choice(validos)
        dx = destino[0] - self.pos[0]
        dy = destino[1] - self.pos[1]
        if dx == 1:
            return "derecha"
        if dx == -1:
            return "izquierda"
        if dy == 1:
            return "abajo"
        if dy == -1:
            return "arriba"
        return None

    def actuar(self, accion):
        """Ejecutar acción traducida a movimiento o permanecer; recolectar si hay comida."""
        if accion is None or self.energia <= 0:
            return

        # mover según acción si es válida
        x, y = self.pos
        destino = None
        if accion == "arriba" and y > 0:
            destino = (x, y - 1)
        elif accion == "abajo" and y < self.model.alto - 1:
            destino = (x, y + 1)
        elif accion == "izquierda" and x > 0:
            destino = (x - 1, y)
        elif accion == "derecha" and x < self.model.ancho - 1:
            destino = (x + 1, y)

        if destino:
            # verificar obstáculo
            contenido = self.model.grid.get_cell_list_contents([destino])
            if any(isinstance(o, AgenteObstaculo) for o in contenido):
                # movimiento bloqueado, perderemos energía por intento
                self.energia -= 1
                return
            # mover
            try:
                self.model.grid.move_agent(self, destino)
            except Exception:
                pass
            # gasto por movimiento
            self.energia -= 1
        else:
            # no se mueve, consume una pequeña energía por paso inactivo
            self.energia -= 1

        # si hay comida en la nueva posición, recolectar
        contenido_actual = self.model.grid.get_cell_list_contents([self.pos])
        comidas = [o for o in contenido_actual if isinstance(o, AgenteComida)]
        if comidas:
            for c in comidas:
                # ganar energía y contar comida recolectada
                valor = getattr(c, "valor", 1)
                self.comida_recolectada += 1
                self.energia += 10 * valor  # regla: gana 10*valor de energía
                # remover comida del grid y schedule
                try:
                    self.model.grid.remove_agent(c)
                except Exception:
                    pass
                try:
                    self.model.schedule.remove(c)
                except Exception:
                    pass
                # actualizar contador global en el modelo
                if hasattr(self.model, "comida_restante"):
                    self.model.comida_restante = max(0, self.model.comida_restante - 1)
            # al recoger, limpiar plan (puede haber cambiado)
            self.plan = []

    def step(self):
        # ciclo percibir -> decidir -> actuar
        if self.energia <= 0:
            return
        accion = self.decidir()
        self.actuar(accion)


# -----------------------
# MODELO
# -----------------------

class ModeloRecoleccion(Model):
    """Modelo que contiene comida, obstáculos y el agente recolector."""
    def __init__(self, ancho=10, alto=10, num_comida=10, num_obstaculos=8):
        super().__init__()
        self.ancho = ancho
        self.alto = alto
        self.grid = MultiGrid(ancho, alto, torus=False)
        self.schedule = RandomActivation(self)
        self._id_contador = 0

        # métricas globales
        self.comida_inicial = num_comida
        self.comida_restante = num_comida

        # crear agente recolector en esquina superior izquierda (0,0)
        inicio = (0, 0)
        recolector = AgenteRecolector(self.obtener_id(), self)
        self.grid.place_agent(recolector, inicio)
        self.schedule.add(recolector)
        self.recolector = recolector

        # generar obstáculos aleatorios (evitar inicio)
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

        # generar comida en posiciones aleatorias (evitar inicio y obstáculos)
        comida_pos = set()
        while len(comida_pos) < num_comida:
            x = random.randint(0, ancho - 1)
            y = random.randint(0, alto - 1)
            if (x, y) == inicio or (x, y) in obst_pos:
                continue
            comida_pos.add((x, y))
        for pos in comida_pos:
            valor = random.randint(1, 3)
            c = AgenteComida(self.obtener_id(), self, valor=valor)
            self.grid.place_agent(c, pos)
            self.schedule.add(c)

        self.running = True

    def obtener_id(self):
        self._id_contador += 1
        return self._id_contador

    def step(self):
        # si se acabó la comida o el recolector no tiene energía, detenemos
        if getattr(self, "comida_restante", 0) <= 0:
            self.running = False
            return
        if self.recolector.energia <= 0:
            self.running = False
            return
        self.schedule.step()


# -----------------------
# VISUALIZACIÓN
# -----------------------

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


# -----------------------
# SERVER / EJECUCIÓN
# -----------------------

def main():
    GRID_W = 12
    GRID_H = 12
    WINDOW = 600

    grid = CanvasGrid(portrayal_agente, GRID_W, GRID_H, WINDOW, WINDOW)
    panel = PanelRecolector()

    server = ModularServer(
        ModeloRecoleccion,
        [grid, panel],
        "Ejercicio 2 - Agente Recolector (Planificación BFS)",
        {"ancho": GRID_W, "alto": GRID_H, "num_comida": 12, "num_obstaculos": 12}
    )

    server.port = 8521
    print("Abrir en el navegador: http://127.0.0.1:8521")
    server.launch()


if __name__ == "__main__":
    main()
