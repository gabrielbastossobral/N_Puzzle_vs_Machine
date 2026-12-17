"""Tabuleiro: leitura, geração, solução em caracol e teste de solubilidade.

Um estado é uma sequência plana de inteiros (linha a linha), com 0 no vazio.
Até 16x16 cada valor cabe em um byte, então usamos `bytes`: hash rápido e
muito menos memória que uma tupla. Acima disso, caímos para `tuple`.
"""

import random
from collections.abc import Iterable, Sequence
from functools import lru_cache

State = bytes | tuple[int, ...]

MIN_SIZE = 3


class PuzzleError(ValueError):
    """Entrada inválida; a mensagem pode ser mostrada ao usuário."""


def pack(values: Iterable[int], size: int) -> State:
    return bytes(values) if size <= 16 else tuple(values)


@lru_cache(maxsize=64)
def goal_state(size: int) -> State:
    """Solução em caracol: 1, 2, 3... em espiral, com o vazio no fim."""
    cells = [0] * (size * size)
    row, col, d_row, d_col = 0, 0, 0, 1
    for value in range(1, size * size):
        cells[row * size + col] = value
        next_row, next_col = row + d_row, col + d_col
        inside = 0 <= next_row < size and 0 <= next_col < size
        if not inside or cells[next_row * size + next_col]:
            d_row, d_col = d_col, -d_row
        row, col = row + d_row, col + d_col
    return pack(cells, size)


@lru_cache(maxsize=64)
def neighbors(size: int) -> tuple[tuple[int, ...], ...]:
    """Para cada posição, as posições vizinhas (sem diagonais)."""
    result = []
    for pos in range(size * size):
        row, col = divmod(pos, size)
        near = []
        if row > 0:
            near.append(pos - size)
        if row < size - 1:
            near.append(pos + size)
        if col > 0:
            near.append(pos - 1)
        if col < size - 1:
            near.append(pos + 1)
        result.append(tuple(near))
    return tuple(result)


def is_solvable(state: State, size: int) -> bool:
    """Compara duas paridades que precisam ser iguais.

    Cada movimento é uma troca (inverte a paridade da permutação) e também
    desloca o vazio em uma casa (inverte a paridade da distância dele até o
    destino). Logo, só é possível chegar ao objetivo se as duas coincidem.
    """
    goal_pos = {value: pos for pos, value in enumerate(goal_state(size))}
    permutation = [goal_pos[value] for value in state]

    swaps = 0
    seen = [False] * len(permutation)
    for start in range(len(permutation)):
        length = 0
        pos = start
        while not seen[pos]:
            seen[pos] = True
            pos = permutation[pos]
            length += 1
        swaps += max(length - 1, 0)

    row, col = divmod(state.index(0), size)
    goal_row, goal_col = divmod(goal_pos[0], size)
    blank_distance = abs(row - goal_row) + abs(col - goal_col)
    return swaps % 2 == blank_distance % 2


def make_state(values: Sequence[int], size: int) -> State:
    """Valida os números e devolve o estado."""
    if size < MIN_SIZE:
        raise PuzzleError(f"o tamanho mínimo é {MIN_SIZE}, recebido {size}")
    if len(values) != size * size:
        raise PuzzleError(f"esperados {size * size} números, recebidos {len(values)}")
    if sorted(values) != list(range(size * size)):
        raise PuzzleError(f"use cada número de 0 a {size * size - 1} exatamente uma vez")
    return pack(values, size)


def parse(text: str) -> tuple[State, int]:
    """Lê o formato do enunciado: tamanho, depois linhas, com # comentando."""
    rows: list[list[int]] = []
    for number, line in enumerate(text.splitlines(), start=1):
        tokens = line.split("#", 1)[0].split()
        if not tokens:
            continue
        if not all(token.isascii() and token.isdigit() for token in tokens):
            raise PuzzleError(f"linha {number}: só são aceitos números inteiros positivos")
        rows.append([int(token) for token in tokens])

    if not rows:
        raise PuzzleError("arquivo vazio")
    if len(rows[0]) != 1:
        raise PuzzleError("a primeira linha deve conter só o tamanho do tabuleiro")
    size, grid = rows[0][0], rows[1:]
    if len(grid) != size:
        raise PuzzleError(f"esperadas {size} linhas, recebidas {len(grid)}")
    for index, row in enumerate(grid, start=1):
        if len(row) != size:
            raise PuzzleError(f"{index}ª linha do tabuleiro: esperados {size} números")
    return make_state([value for row in grid for value in row], size), size


def random_state(size: int, rng: random.Random, solvable: bool = True) -> State:
    """Permutação uniforme; ajusta a paridade trocando duas peças."""
    if size < MIN_SIZE:
        raise PuzzleError(f"o tamanho mínimo é {MIN_SIZE}, recebido {size}")
    values = list(range(size * size))
    rng.shuffle(values)
    if is_solvable(pack(values, size), size) != solvable:
        a, b = [pos for pos, value in enumerate(values) if value][:2]
        values[a], values[b] = values[b], values[a]
    return pack(values, size)


def scramble(size: int, steps: int, rng: random.Random) -> State:
    """Embaralha a partir da solução, sem desfazer o passo anterior."""
    if size < MIN_SIZE:
        raise PuzzleError(f"o tamanho mínimo é {MIN_SIZE}, recebido {size}")
    values = list(goal_state(size))
    blank, previous = values.index(0), -1
    for _ in range(steps):
        target = rng.choice([p for p in neighbors(size)[blank] if p != previous])
        values[blank], values[target] = values[target], 0
        previous, blank = blank, target
    return pack(values, size)


def render(state: State, size: int) -> str:
    width = len(str(size * size - 1))
    return "\n".join(
        " ".join(
            (str(value) if value else ".").rjust(width)
            for value in state[row * size : (row + 1) * size]
        )
        for row in range(size)
    )
