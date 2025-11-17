import random
from mesa import Model
from mesa.space import MultiGrid
from mesa.time import RandomActivation

from agentes import AgenteLimpiador, AgenteSuciedad, AgenteObstaculo

class ModeloLimpieza(Model):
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
