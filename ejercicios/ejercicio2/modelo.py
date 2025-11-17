# model2.py
import random
from mesa import Model
from mesa.space import MultiGrid
from mesa.time import RandomActivation

from agentes import AgenteComida, AgenteObstaculo, AgenteRecolector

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
