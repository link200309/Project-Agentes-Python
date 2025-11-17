"""
agents.py

Agentes del sistema:
- AgenteComida
- AgenteObstaculo
- AgenteMultiRecolector
"""

import random
from collections import deque, defaultdict
from typing import Tuple
from mesa import Agent

# Activa prints de depuración si quieres
DEBUG = False


class AgenteComida(Agent):
    """Representa comida con un valor (1..3)."""
    def __init__(self, unique_id, model, valor=1):
        super().__init__(unique_id, model)
        self.valor = valor

    def step(self):
        pass


class AgenteObstaculo(Agent):
    """Obstáculo estático."""
    def __init__(self, unique_id, model):
        super().__init__(unique_id, model)

    def step(self):
        pass


class AgenteMultiRecolector(Agent):
    """
    Agente recolector:
    - energía, plan, mensajes y mapa de comida (memoria).
    - decide objetivos, planifica con BFS y recoge comida.
    """
    def __init__(self, unique_id, model, energia=100):
        super().__init__(unique_id, model)
        self.energia = energia
        self.comida_recolectada = 0
        self.plan = []                      # lista de acciones: "arriba","abajo","izquierda","derecha"
        self.mensajes = []                  # bandeja de mensajes
        self.mapa_comida = defaultdict(int) # memoria espacial de comida
        self.objetivo = None                # tupla (x,y)
        self.reservas_recibidas = set()
        self.pasos = 0

    # ---------- comunicación ----------
    def enviar_mensaje(self, destinatarios, tipo, contenido):
        for ag in destinatarios:
            ag.recibir_mensaje(self.unique_id, tipo, contenido)

    def recibir_mensaje(self, remitente_id, tipo, contenido):
        self.mensajes.append({'de': remitente_id, 'tipo': tipo, 'contenido': contenido})

    def procesar_mensajes(self):
        comidas_reportadas = []
        reservas = set()
        for msg in self.mensajes:
            if msg['tipo'] == 'comida_encontrada':
                comidas_reportadas.append(tuple(msg['contenido']))
            elif msg['tipo'] == 'objetivo_reservado':
                reservas.add(tuple(msg['contenido']))
        self.mensajes.clear()
        self.reservas_recibidas = reservas
        return comidas_reportadas

    # ---------- percepción ----------
    def percibir_local(self, radio=5):
        """Percibe comida dentro del radio Manhattan y actualiza mapa_comida."""
        visibles = []
        x0, y0 = self.pos
        for dx in range(-radio, radio + 1):
            max_dy = radio - abs(dx)
            for dy in range(-max_dy, max_dy + 1):
                x = x0 + dx
                y = y0 + dy
                if 0 <= x < self.model.ancho and 0 <= y < self.model.alto:
                    contenido = self.model.grid.get_cell_list_contents([(x, y)])
                    for obj in contenido:
                        if isinstance(obj, AgenteComida):
                            pos = (x, y)
                            visibles.append(pos)
                            self.mapa_comida[pos] += 1
        visibles = list(dict.fromkeys(visibles))
        if DEBUG:
            print(f"[AG{self.unique_id}] percibido: {visibles}")
        return visibles

    # ---------- planificación BFS ----------
    def planificar_ruta(self, objetivo: Tuple[int, int]):
        """BFS simple que devuelve lista de acciones hasta objetivo (o [] si no hay ruta)."""
        if objetivo is None:
            return []

        inicio = self.pos
        ancho, alto = self.model.ancho, self.model.alto
        cola = deque([(inicio, [])])
        visitados = {inicio}

        while cola:
            (x, y), camino = cola.popleft()
            if (x, y) == objetivo:
                return camino
            for dx, dy, accion in [(0, -1, "arriba"), (0, 1, "abajo"), (-1, 0, "izquierda"), (1, 0, "derecha")]:
                nx, ny = x + dx, y + dy
                if 0 <= nx < ancho and 0 <= ny < alto and (nx, ny) not in visitados:
                    contenido = self.model.grid.get_cell_list_contents([(nx, ny)])
                    if any(isinstance(o, AgenteObstaculo) for o in contenido):
                        continue
                    visitados.add((nx, ny))
                    cola.append(((nx, ny), camino + [accion]))
        return []

    # ---------- decisión y actuación ----------
    def decidir_y_actuar(self):
        if self.energia <= 0:
            return

        self.pasos += 1

        # 1) procesar mensajes entrantes
        comidas_reportadas = self.procesar_mensajes()
        for pos in comidas_reportadas:
            self.mapa_comida[tuple(pos)] += 1

        # 2) percibir localmente (usa perception_radius del modelo si existe)
        radio = getattr(self.model, "perception_radius", 5)
        visibles = self.percibir_local(radio=radio)

        # 3) reportar si cooperativo
        if visibles and self.model.modo == "cooperativo":
            otros = [a for a in self.model.agentes if a.unique_id != self.unique_id]
            for pos in visibles:
                self.enviar_mensaje(otros, 'comida_encontrada', pos)

        # 4) elegir objetivo si no tiene
        if not self.objetivo:
            candidatos = []
            for p in set(visibles):
                contenidos = self.model.grid.get_cell_list_contents([p])
                if any(isinstance(o, AgenteComida) for o in contenidos):
                    candidatos.append(p)

            memoria_sorted = sorted(self.mapa_comida.items(), key=lambda kv: kv[1], reverse=True)
            memoria_candidatos = []
            for pos, cnt in memoria_sorted:
                if cnt <= 0:
                    continue
                contenidos = self.model.grid.get_cell_list_contents([pos])
                if any(isinstance(o, AgenteComida) for o in contenidos) and pos not in candidatos:
                    memoria_candidatos.append(pos)

            combinacion = candidatos + memoria_candidatos

            if self.model.modo == "cooperativo":
                combinacion = [p for p in combinacion if tuple(p) not in self.model.objetivos_reservados_global]

            if combinacion:
                elegido = min(combinacion, key=lambda p: abs(p[0] - self.pos[0]) + abs(p[1] - self.pos[1]))
                self.objetivo = tuple(elegido)
                if self.model.modo == "cooperativo":
                    self.model.objetivos_reservados_global.add(self.objetivo)
                    otros = [a for a in self.model.agentes if a.unique_id != self.unique_id]
                    self.enviar_mensaje(otros, 'objetivo_reservado', self.objetivo)
                if DEBUG:
                    print(f"[AG{self.unique_id}] elegido objetivo: {self.objetivo}")

        # 5) planificar si hace falta
        if self.objetivo and not self.plan:
            self.plan = self.planificar_ruta(self.objetivo)
            if DEBUG:
                print(f"[AG{self.unique_id}] plan: {self.plan}")
            if not self.plan:
                # liberar reserva si cooperativo
                if self.model.modo == "cooperativo" and self.objetivo in self.model.objetivos_reservados_global:
                    try:
                        self.model.objetivos_reservados_global.remove(self.objetivo)
                    except KeyError:
                        pass
                self.objetivo = None

        # 6) ejecutar siguiente acción o moverse al azar
        accion = None
        if self.plan:
            accion = self.plan.pop(0)
        else:
            vecinos = self.model.grid.get_neighborhood(self.pos, moore=False, include_center=False)
            validos = []
            for v in vecinos:
                cont = self.model.grid.get_cell_list_contents([v])
                if not any(isinstance(o, AgenteObstaculo) for o in cont):
                    validos.append(v)
            if validos:
                destino = random.choice(validos)
                dx = destino[0] - self.pos[0]
                dy = destino[1] - self.pos[1]
                if dx == 1:
                    accion = "derecha"
                elif dx == -1:
                    accion = "izquierda"
                elif dy == 1:
                    accion = "abajo"
                elif dy == -1:
                    accion = "arriba"

        # 7) actuar
        if accion:
            self.mover_segun_accion(accion)
        else:
            self.energia -= 1

    def mover_segun_accion(self, accion):
        if self.energia <= 0:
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
            contenido = self.model.grid.get_cell_list_contents([destino])
            if any(isinstance(o, AgenteObstaculo) for o in contenido):
                self.energia -= 1
                return
            try:
                self.model.grid.move_agent(self, destino)
            except Exception:
                pass
            self.energia -= 1

            # comprobar comida en la nueva celda
            cell = self.model.grid.get_cell_list_contents([destino])
            comidas = [o for o in cell if isinstance(o, AgenteComida)]
            if comidas:
                for c in comidas:
                    valor = getattr(c, "valor", 1)
                    self.comida_recolectada += 1
                    self.energia += 5 * valor
                    try:
                        self.model.grid.remove_agent(c)
                    except Exception:
                        pass
                    try:
                        self.model.schedule.remove(c)
                    except Exception:
                        pass
                    if hasattr(self.model, "comida_restante"):
                        self.model.comida_restante = max(0, self.model.comida_restante - 1)

                    # limpiar estado en todos los agentes y reservas globales
                    pos_rec = tuple(destino)
                    for ag in self.model.agentes:
                        if pos_rec in ag.mapa_comida:
                            try:
                                del ag.mapa_comida[pos_rec]
                            except KeyError:
                                pass
                        if getattr(ag, "objetivo", None) == pos_rec:
                            ag.objetivo = None
                            ag.plan = []

                    if pos_rec in self.model.objetivos_reservados_global:
                        try:
                            self.model.objetivos_reservados_global.remove(pos_rec)
                        except KeyError:
                            pass

                    if self.objetivo == pos_rec:
                        self.objetivo = None
                        self.plan = []
        else:
            self.energia -= 1

    def step(self):
        self.decidir_y_actuar()
