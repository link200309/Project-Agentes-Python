import random
from mesa import Agent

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
            # conservar también registro global a nivel de modelo
            try:
                self.model.visitados_global.add((x, y))
            except Exception:
                pass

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
