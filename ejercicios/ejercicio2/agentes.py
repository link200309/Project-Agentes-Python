# agents2.py
import random
from collections import deque
from mesa import Agent

class AgenteComida(Agent):
    """Representa una fuente de comida con un valor (1..3)."""
    def __init__(self, unique_id, model, valor=1):
        super().__init__(unique_id, model)
        self.valor = valor

    def step(self):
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
        vecinos = self.model.grid.get_neighborhood(self.pos, moore=False, include_center=False)
        validos = []
        for v in vecinos:
            contenido = self.model.grid.get_cell_list_contents([v])
            if not any(isinstance(o, AgenteObstaculo) for o in contenido):
                validos.append(v)
        if not validos:
            return None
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
                # movimiento bloqueado, perder energía por intento
                self.energia -= 1
                return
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
        if self.energia <= 0:
            return
        accion = self.decidir()
        self.actuar(accion)
