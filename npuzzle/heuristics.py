"""Heurísticas admissíveis: nunca superestimam os movimentos que faltam.

Cada uma sabe calcular o valor do zero (`full`) e atualizá-lo depois de um
único movimento (`after_move`), o que evita reprocessar o tabuleiro inteiro.
"""

from bisect import bisect_left

from .board import State, goal_state


class TileSum:
    """Base para heurísticas que somam um custo independente por peça."""

    def __init__(self, size: int):
        self.size = size
        self.goal_pos = [0] * (size * size)
        for pos, value in enumerate(goal_state(size)):
            self.goal_pos[value] = pos
        # cost[peça][posição]; o vazio (0) nunca conta, senão a heurística
        # poderia superestimar: um movimento desloca a peça E o vazio.
        self.cost = [[0] * (size * size)] + [
            [self.tile_cost(pos, self.goal_pos[tile]) for pos in range(size * size)]
            for tile in range(1, size * size)
        ]

    def tile_cost(self, pos: int, goal: int) -> int:
        raise NotImplementedError

    def full(self, state: State) -> int:
        return sum(self.cost[tile][pos] for pos, tile in enumerate(state))

    def after_move(self, h: int, old: State, new: State, tile: int, src: int, dst: int) -> int:
        """h de `new`, sabendo que `tile` foi de `src` para `dst`."""
        cost = self.cost[tile]
        return h + cost[dst] - cost[src]


class Misplaced(TileSum):
    """Peças fora do lugar.

    Admissível: cada peça fora do lugar precisa se mover ao menos uma vez, e
    cada movimento desloca uma única peça.
    """

    def tile_cost(self, pos: int, goal: int) -> int:
        return int(pos != goal)


class Manhattan(TileSum):
    """Soma das distâncias horizontais e verticais até o destino.

    Admissível: um movimento aproxima uma única peça em no máximo uma casa.
    """

    def tile_cost(self, pos: int, goal: int) -> int:
        row, col = divmod(pos, self.size)
        goal_row, goal_col = divmod(goal, self.size)
        return abs(row - goal_row) + abs(col - goal_col)


class LinearConflict(Manhattan):
    """Manhattan + 2 por peça que precisa sair da linha para outra passar.

    Se duas peças já estão na linha de destino, mas em ordem invertida, uma
    delas tem de sair e voltar: 2 movimentos que a Manhattan não enxerga.
    Admissível: contamos o MÍNIMO de peças a retirar (as que sobram fora da
    maior subsequência crescente). Os desvios de uma linha são verticais e os
    de uma coluna são horizontais, portanto nunca são contados duas vezes.
    """

    def __init__(self, size: int):
        super().__init__(size)
        self._cache: dict[tuple[int, State], int] = {}

    def _row(self, state: State, row: int) -> int:
        return self._line(row, state[row * self.size : (row + 1) * self.size])

    def _col(self, state: State, col: int) -> int:
        return self._line(self.size + col, state[col :: self.size])

    def _line(self, line: int, tiles: State) -> int:
        """Linhas usam índices 0..n-1 e colunas usam n..2n-1."""
        key = (line, tiles)
        cached = self._cache.get(key)
        if cached is not None:
            return cached

        targets = []
        for tile in tiles:
            if not tile:
                continue
            goal_row, goal_col = divmod(self.goal_pos[tile], self.size)
            if line < self.size and goal_row == line:
                targets.append(goal_col)
            elif line >= self.size and goal_col == line - self.size:
                targets.append(goal_row)

        increasing: list[int] = []  # maior subsequência crescente
        for target in targets:
            at = bisect_left(increasing, target)
            increasing[at : at + 1] = [target]

        penalty = 2 * (len(targets) - len(increasing))
        if len(self._cache) < 200_000:
            self._cache[key] = penalty
        return penalty

    def full(self, state: State) -> int:
        return super().full(state) + sum(
            self._row(state, i) + self._col(state, i) for i in range(self.size)
        )

    def after_move(self, h: int, old: State, new: State, tile: int, src: int, dst: int) -> int:
        cost = self.cost[tile]
        h += cost[dst] - cost[src]
        size = self.size
        # A ordem das peças só muda nas duas linhas (ou colunas) que o
        # movimento cruza; na direção do próprio movimento ela é a mesma.
        if abs(src - dst) == 1:
            a, b, conflict = src % size, dst % size, self._col
        else:
            a, b, conflict = src // size, dst // size, self._row
        return h + conflict(new, a) + conflict(new, b) - conflict(old, a) - conflict(old, b)


HEURISTICS: dict[str, type[TileSum]] = {
    "manhattan": Manhattan,
    "linear": LinearConflict,
    "misplaced": Misplaced,
}
