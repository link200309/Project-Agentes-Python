"""
Ejercicio 3 - Sistema Multi-Agente Cooperativo / Competitivo (único archivo)

Modificaciones:
- Selector en la UI para cambiar entre "cooperativo" y "competitivo".
- Selector en la UI (slider) para elegir la cantidad de agentes (n_agentes).
- El resto de la lógica se mantiene igual (reservas, limpieza de mapas, BFS, etc.).
"""

import random
from collections import deque, defaultdict

from mesa import Agent, Model
from mesa.space import MultiGrid
from mesa.time import RandomActivation

from mesa.visualization.modules import CanvasGrid
from mesa.visualization.ModularVisualization import ModularServer
from mesa.visualization.modules import TextElement
from mesa.visualization.UserParam import UserSettableParameter

# Activa para ver prints de depuración en consola
DEBUG = False


# -----------------------
# OTROS AGENTES (COMIDA / OBSTÁCULO)
# -----------------------

class AgenteComida(Agent):
    def __init__(self, unique_id, model, valor=1):
        super().__init__(unique_id, model)
        self.valor = valor

    def step(self):
        pass


class AgenteObstaculo(Agent):
    def __init__(self, unique_id, model):
        super().__init__(unique_id, model)

    def step(self):
        pass


# -----------------------
# AGENTE MULTI-RECOLECTOR
# -----------------------

class AgenteMultiRecolector(Agent):
    def __init__(self, unique_id, model, energia=100):
        super().__init__(unique_id, model)
        self.energia = energia
        self.comida_recolectada = 0
        self.plan = []
        self.mensajes = []
        self.mapa_comida = defaultdict(int)
        self.objetivo = None
        self.reservas_recibidas = set()
        self.pasos = 0

    # Comunicación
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

    # Percepción y memoria
    def percibir_local(self, radio=5):
        """Percibe comida en el radio (Manhattan) y actualiza mapa_comida."""
        visibles = []
        x0, y0 = self.pos
        # iterar solo las celdas dentro del radio Manhattan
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
        # eliminar duplicados manteniendo orden
        visibles = list(dict.fromkeys(visibles))
        if DEBUG:
            print(f"[AG{self.unique_id}] percibido: {visibles}")
        return visibles

    # BFS
    def planificar_ruta(self, objetivo):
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
            for dx, dy, accion in [(0, -1, "arriba"), (0, 1, "abajo"),
                                   (-1, 0, "izquierda"), (1, 0, "derecha")]:
                nx, ny = x + dx, y + dy
                if 0 <= nx < ancho and 0 <= ny < alto and (nx, ny) not in visitados:
                    contenido = self.model.grid.get_cell_list_contents([(nx, ny)])
                    if any(isinstance(o, AgenteObstaculo) for o in contenido):
                        continue
                    visitados.add((nx, ny))
                    cola.append(((nx, ny), camino + [accion]))
        return []

    # Decisión y actuación
    def decidir_y_actuar(self):
        if self.energia <= 0:
            return

        self.pasos += 1

        # 1. Procesar mensajes
        comidas_reportadas = self.procesar_mensajes()
        for pos in comidas_reportadas:
            self.mapa_comida[tuple(pos)] += 1

        # 2. Percibir
        visibles = self.percibir_local(radio=5)

        # 3. Reportar (si cooperativo)
        if visibles and self.model.modo == "cooperativo":
            otros = [a for a in self.model.agentes_lista if a.unique_id != self.unique_id]
            for pos in visibles:
                self.enviar_mensaje(otros, 'comida_encontrada', pos)

        # 4. Si no tiene objetivo, elegir uno
        if not self.objetivo:
            # candidatos visibles (solo posiciones con comida real)
            candidatos = []
            for p in set(visibles):
                # verificar que la comida sigue ahí
                contenidos = self.model.grid.get_cell_list_contents([p])
                if any(isinstance(o, AgenteComida) for o in contenidos):
                    candidatos.append(p)

            # memoria: posiciones con conteo > 0, **filtrando** por existencia real de comida
            memoria_sorted = sorted(self.mapa_comida.items(), key=lambda kv: kv[1], reverse=True)
            memoria_candidatos = []
            for pos, cnt in memoria_sorted:
                if cnt <= 0:
                    continue
                contenidos = self.model.grid.get_cell_list_contents([pos])
                if any(isinstance(o, AgenteComida) for o in contenidos) and pos not in candidatos:
                    memoria_candidatos.append(pos)

            combinacion = candidatos + memoria_candidatos

            # eliminar objetivos ya reservados por otros (si cooperativo)
            if self.model.modo == "cooperativo":
                combinacion = [p for p in combinacion if tuple(p) not in self.model.objetivos_reservados_global]

            if combinacion:
                objetivo_elegido = min(combinacion, key=lambda p: abs(p[0] - self.pos[0]) + abs(p[1] - self.pos[1]))
                self.objetivo = tuple(objetivo_elegido)
                if self.model.modo == "cooperativo":
                    self.model.objetivos_reservados_global.add(self.objetivo)
                    otros = [a for a in self.model.agentes_lista if a.unique_id != self.unique_id]
                    self.enviar_mensaje(otros, 'objetivo_reservado', self.objetivo)
                if DEBUG:
                    print(f"[AG{self.unique_id}] objetivo elegido: {self.objetivo}")

        # 5. Planificar si hace falta
        if self.objetivo and not self.plan:
            self.plan = self.planificar_ruta(self.objetivo)
            if DEBUG:
                print(f"[AG{self.unique_id}] plan: {self.plan}")

            # si no hay ruta, liberar objetivo
            if not self.plan:
                if self.model.modo == "cooperativo" and self.objetivo in self.model.objetivos_reservados_global:
                    try:
                        self.model.objetivos_reservados_global.remove(self.objetivo)
                    except KeyError:
                        pass
                if DEBUG:
                    print(f"[AG{self.unique_id}] liberando objetivo imposible: {self.objetivo}")
                self.objetivo = None

        # 6. Ejecutar siguiente acción o moverse al azar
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

        # 7. Actuar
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

            # tras mover, verificar comida en la nueva celda
            contenido_actual = self.model.grid.get_cell_list_contents([self.pos])
            comidas = [o for o in contenido_actual if isinstance(o, AgenteComida)]
            if comidas:
                for c in comidas:
                    valor = getattr(c, "valor", 1)
                    self.comida_recolectada += 1
                    self.energia += 5 * valor
                    # remover comida
                    try:
                        self.model.grid.remove_agent(c)
                    except Exception:
                        pass
                    try:
                        self.model.schedule.remove(c)
                    except Exception:
                        pass
                    # actualizar contador global
                    if hasattr(self.model, "comida_restante"):
                        self.model.comida_restante = max(0, self.model.comida_restante - 1)

                    # LIMPIAR ESTADO EN TODOS LOS AGENTES: evitar que persigan casillas vacías
                    posicion_recogida = tuple(self.pos)
                    # borrar de mapa_comida de cada agente y liberar objetivos reservados
                    for ag in self.model.agentes_lista:
                        if posicion_recogida in ag.mapa_comida:
                            try:
                                del ag.mapa_comida[posicion_recogida]
                            except KeyError:
                                pass
                        # si otro agente tenía ese objetivo, limpiarlo
                        if getattr(ag, "objetivo", None) == posicion_recogida:
                            ag.objetivo = None
                            ag.plan = []
                    # eliminar de reservas globales si estaba reservado
                    if posicion_recogida in self.model.objetivos_reservados_global:
                        try:
                            self.model.objetivos_reservados_global.remove(posicion_recogida)
                        except KeyError:
                            pass

                    # si el agente que recogió tenía ese objetivo, limpiarlo también
                    if self.objetivo and tuple(self.pos) == tuple(self.objetivo):
                        self.objetivo = None
                        self.plan = []

        else:
            self.energia -= 1

    def step(self):
        self.decidir_y_actuar()


# -----------------------
# MODELO
# -----------------------

class ModeloMultiAgente(Model):
    def __init__(self, ancho=12, alto=12, n_agentes=3, num_comida=15, num_obstaculos=12, modo="cooperativo"):
        super().__init__()
        self.ancho = ancho
        self.alto = alto
        self.grid = MultiGrid(ancho, alto, torus=False)
        self.schedule = RandomActivation(self)
        self._id_contador = 0

        self.modo = modo  # "cooperativo" o "competitivo"

        # métricas globales
        self.comida_inicial = num_comida
        self.comida_restante = num_comida

        # lista de agentes (para comunicación)
        self.agentes_lista = []

        # reservas globales (posiciones reservadas por agentes cooperativos)
        self.objetivos_reservados_global = set()

        # crear agentes recolectores en posiciones dispersas
        iniciales = []
        # generar posiciones iniciales distintas
        while len(iniciales) < n_agentes:
            x = random.randint(0, ancho - 1)
            y = random.randint(0, alto - 1)
            if (x, y) not in iniciales:
                iniciales.append((x, y))

        for i, pos in enumerate(iniciales):
            agente = AgenteMultiRecolector(self.obtener_id(), self, energia=80)
            self.grid.place_agent(agente, pos)
            self.schedule.add(agente)
            self.agentes_lista.append(agente)

        # crear obstáculos
        obst_pos = set()
        while len(obst_pos) < num_obstaculos:
            x = random.randint(0, ancho - 1)
            y = random.randint(0, alto - 1)
            if (x, y) in obst_pos or (x, y) in iniciales:
                continue
            obst_pos.add((x, y))
        for pos in obst_pos:
            o = AgenteObstaculo(self.obtener_id(), self)
            self.grid.place_agent(o, pos)
            self.schedule.add(o)

        # crear comida en posiciones aleatorias evitando iniciales y obstáculos
        comida_pos = set()
        while len(comida_pos) < num_comida:
            x = random.randint(0, ancho - 1)
            y = random.randint(0, alto - 1)
            if (x, y) in comida_pos or (x, y) in obst_pos or (x, y) in iniciales:
                continue
            comida_pos.add((x, y))
        for pos in comida_pos:
            valor = random.randint(1, 3)
            c = AgenteComida(self.obtener_id(), self, valor=valor)
            self.grid.place_agent(c, pos)
            self.schedule.add(c)

        if DEBUG:
            print("INICIALIZACIÓN MODELO")
            print("Agentes:", [a.pos for a in self.agentes_lista])
            print("Obstáculos:", list(obst_pos)[:10])
            print("Comida:", list(comida_pos)[:10])

        self.running = True

    def obtener_id(self):
        self._id_contador += 1
        return self._id_contador

    def step(self):
        # detener cuando no hay comida o todos los agentes sin energía
        if self.comida_restante <= 0:
            self.running = False
            return
        all_dead = True
        for a in self.agentes_lista:
            if a.energia > 0:
                all_dead = False
                break
        if all_dead:
            self.running = False
            return

        self.schedule.step()


# -----------------------
# VISUALIZACIÓN
# -----------------------

def portrayal_agente(agent):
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
    def render(self, model):
        lines = []
        lines.append("<div style='font-family:Arial, sans-serif; padding:8px;'>")
        lines.append(f"<h3 style='margin:0 0 8px 0;'>Multi-Agente ({model.modo})</h3>")
        lines.append("<div style='background:#fbfbfb; padding:8px; border-radius:6px;'>")
        lines.append(f"<p style='margin:4px 0;'><strong>Comida inicial:</strong> {model.comida_inicial}</p>")
        lines.append(f"<p style='margin:4px 0;'><strong>Comida restante:</strong> {model.comida_restante}</p>")
        lines.append("<hr style='border:none; border-top:1px solid #eee; margin:6px 0;'>")
        for a in model.agentes_lista:
            lines.append(f"<p style='margin:4px 0;'><strong>Agente {a.unique_id}</strong> - Energía: {a.energia} | Recolectada: {a.comida_recolectada} | Paso: {a.pasos}</p>")
        lines.append("</div></div>")
        return "".join(lines)


# -----------------------
# SERVER / EJECUCIÓN
# -----------------------

def main():
    GRID_W = 14
    GRID_H = 14
    WINDOW = 650

    NUM_COMIDA = 12
    NUM_OBSTACULOS = 18
    DEFAULT_MODO = "competitivo"  # valor por defecto en la UI

    grid = CanvasGrid(portrayal_agente, GRID_W, GRID_H, WINDOW, WINDOW)
    panel = PanelMultiAgente()

    # -- AÑADIDO: selector de modo y selector de número de agentes en la interfaz --
    model_params = {
        "ancho": GRID_W,
        "alto": GRID_H,
        "n_agentes": UserSettableParameter("slider", "N agentes", 4, 1, 8, 1),
        "num_comida": NUM_COMIDA,
        "num_obstaculos": NUM_OBSTACULOS,
        "modo": UserSettableParameter("choice", "Modo", value=DEFAULT_MODO, choices=["cooperativo", "competitivo"]),
    }

    server = ModularServer(
        ModeloMultiAgente,
        [grid, panel],
        "Ejercicio 3 - Multi-Agente Cooperativo / Competitivo",
        model_params
    )

    server.port = 8521
    print("Abrir en el navegador: http://127.0.0.1:8521")
    server.launch()


if __name__ == "__main__":
    main()
