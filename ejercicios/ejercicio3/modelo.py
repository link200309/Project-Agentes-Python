"""
model.py

Modelo multi-agente:
- Crea agentes, comida y obstáculos.
- Expone parámetros: ancho, alto, n_agentes, num_comida, num_obstaculos, modo.
"""

import random
from mesa import Model
from mesa.space import MultiGrid
from mesa.time import RandomActivation

from agentes import AgenteComida, AgenteObstaculo, AgenteMultiRecolector

DEBUG = False


class ModeloMultiAgente(Model):
    def __init__(self, ancho=14, alto=14, n_agentes=4, num_comida=14, num_obstaculos=12, modo="cooperativo", perception_radius=5):
        super().__init__()
        self.ancho = ancho
        self.alto = alto
        self.grid = MultiGrid(ancho, alto, torus=False)
        self.schedule = RandomActivation(self)
        self._id_contador = 0

        self.modo = modo
        self.perception_radius = perception_radius

        # métricas
        self.comida_inicial = num_comida
        self.comida_restante = num_comida

        # contenedores
        self.agentes = []                      # lista de agentes recolectores
        self.objetivos_reservados_global = set()

        # posiciones iniciales únicas para agentes
        iniciales = set()
        while len(iniciales) < n_agentes:
            iniciales.add((random.randint(0, ancho - 1), random.randint(0, alto - 1)))

        for pos in iniciales:
            ag = AgenteMultiRecolector(self.obtener_id(), self, energia=80)
            self.grid.place_agent(ag, pos)
            self.schedule.add(ag)
            self.agentes.append(ag)

        # crear obstáculos (no superponer con agentes)
        obst = set()
        while len(obst) < num_obstaculos:
            p = (random.randint(0, ancho - 1), random.randint(0, alto - 1))
            if p in iniciales:
                continue
            obst.add(p)
        for pos in obst:
            o = AgenteObstaculo(self.obtener_id(), self)
            self.grid.place_agent(o, pos)
            self.schedule.add(o)

        # crear comida
        comida = set()
        while len(comida) < num_comida:
            p = (random.randint(0, ancho - 1), random.randint(0, alto - 1))
            if p in iniciales or p in obst or p in comida:
                continue
            comida.add(p)
        for pos in comida:
            c = AgenteComida(self.obtener_id(), self, valor=random.randint(1, 3))
            self.grid.place_agent(c, pos)
            self.schedule.add(c)

        if DEBUG:
            print("INICIALIZACIÓN MODELO")
            print("Agentes:", [a.pos for a in self.agentes])
            print("Obstáculos:", list(obst)[:10])
            print("Comida:", list(comida)[:10])

        self.running = True

    def obtener_id(self):
        self._id_contador += 1
        return self._id_contador

    def step(self):
        # condiciones de parada
        if self.comida_restante <= 0:
            self.running = False
            return
        if all(a.energia <= 0 for a in self.agentes):
            self.running = False
            return
        self.schedule.step()
