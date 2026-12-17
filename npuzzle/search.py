"""Busca pelo melhor primeiro: um algoritmo, quatro estratégias.

Todas ordenam a fronteira por  f = peso_g * g + peso_h * h :

    custo uniforme  f = g          ótima, mas cega
    A*              f = g + h      ótima com heurística admissível
    A* ponderada    f = g + 2h     no máximo 2x o ótimo, bem mais rápida
    gulosa          f = h          rápida, sem garantia de qualidade
"""

from collections.abc import Callable
from dataclasses import dataclass, field
from heapq import heappop, heappush

from .board import State, goal_state, neighbors
from .heuristics import TileSum

STRATEGIES: dict[str, tuple[int, int]] = {
    "astar": (1, 1),
    "weighted": (1, 2),
    "greedy": (0, 1),
    "uniform": (1, 0),
}


@dataclass
class Result:
    solved: bool
    selected: int  # complexidade em tempo: estados retirados de "opened"
    max_states: int  # complexidade em espaço: estados simultâneos na memória
    path: list[State] = field(default_factory=list)

    @property
    def moves(self) -> int:
        return len(self.path) - 1


def search(
    start: State,
    size: int,
    heuristic: TileSum,
    strategy: str = "astar",
    max_states: int | None = None,
    on_select: Callable[[State, int], None] | None = None,
) -> Result:
    """Procura um caminho de `start` até o caracol.

    `max_states` limita os estados na memória; ao atingi-lo, a busca devolve
    `solved=False`. `on_select(estado, g)` é chamado a cada estado
    selecionado, e é por ele que o raio-X acompanha a busca.
    """
    g_weight, h_weight = STRATEGIES[strategy]
    goal = goal_state(size)
    adjacent = neighbors(size)
    repack = type(start)

    # opened: heap com remoção preguiçosa. Em vez de alterar uma entrada,
    # inserimos outra melhor e ignoramos a antiga quando ela aparecer.
    # No empate de f, o menor h vem antes: está mais perto do objetivo.
    h = heuristic.full(start)
    opened = [(h_weight * h, h, 0, start, 0)]
    cost: dict[State, int] = {start: 0}  # todo estado conhecido e seu melhor g
    parent: dict[State, State | None] = {start: None}
    closed: set[State] = set()
    order = 0
    selected = 0

    while opened:
        _, h, _, state, g = heappop(opened)
        if state in closed or g > cost[state]:
            continue
        selected += 1
        if on_select:
            on_select(state, g)
        if state == goal:
            return Result(True, selected, len(cost), _rebuild(parent, state))
        closed.add(state)

        blank = state.index(0)
        new_g = g + 1
        for src in adjacent[blank]:
            tile = state[src]
            cells = list(state)
            cells[blank], cells[src] = tile, 0
            child = repack(cells)

            known = cost.get(child)
            if known is None:
                if max_states is not None and len(cost) >= max_states:
                    return Result(False, selected, len(cost))
            elif g_weight * new_g >= g_weight * known:
                continue  # não melhora f (na gulosa, nunca melhora)
            else:
                closed.discard(child)  # caminho melhor: reabre o estado

            cost[child] = new_g
            parent[child] = state
            child_h = heuristic.after_move(h, state, child, tile, src, blank)
            order += 1
            f = g_weight * new_g + h_weight * child_h
            heappush(opened, (f, child_h, order, child, new_g))

    return Result(False, selected, len(cost))


def _rebuild(parent: dict[State, State | None], state: State | None) -> list[State]:
    path = []
    while state is not None:
        path.append(state)
        state = parent[state]
    return path[::-1]


def moved_tiles(path: list[State]) -> list[int]:
    """Traduz os estados do caminho na sequência de peças deslizadas."""
    return [before[after.index(0)] for before, after in zip(path, path[1:])]
