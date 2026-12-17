"""API do duelo e do raio-X, e os arquivos da página.

Toda busca feita aqui tem limite de estados: o servidor é pequeno e qualquer
visitante pode pedir uma. Não há sessão; cada resposta se basta.
"""

import random
from bisect import bisect_left
from collections.abc import Iterator
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path
from threading import BoundedSemaphore
from typing import Annotated, Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.staticfiles import StaticFiles

from .board import (
    PuzzleError,
    State,
    goal_state,
    is_solvable,
    make_state,
    random_state,
    scramble,
)
from .heuristics import HEURISTICS, TileSum
from .search import Result, moved_tiles, search

MAX_STATES = 40_000
Level = Literal["easy", "medium", "hard"]
Run = Literal["uniform", "misplaced", "manhattan", "linear", "greedy"]

# nível: (estratégia, heurística, ms por movimento em 3x3, idem em 4x4)
LEVELS: dict[Level, tuple[str, str, int, int]] = {
    "easy": ("greedy", "manhattan", 1800, 3000),
    "medium": ("weighted", "linear", 1800, 3000),
    "hard": ("astar", "linear", 1000, 1800),
}
RUNS: dict[Run, tuple[str, str]] = {
    "uniform": ("uniform", "manhattan"),
    "misplaced": ("astar", "misplaced"),
    "manhattan": ("astar", "manhattan"),
    "linear": ("astar", "linear"),
    "greedy": ("greedy", "manhattan"),
}

app = FastAPI(title="N-Puzzle-vs-IA", description="Jogue contra uma busca A*.")
_slots = BoundedSemaphore(2)


@contextmanager
def search_slot() -> Iterator[None]:
    """No máximo duas buscas ao mesmo tempo, para não esgotar a memória."""
    if not _slots.acquire(timeout=15):
        raise HTTPException(503, "Muita gente jogando agora. Tente de novo em instantes.")
    try:
        yield
    finally:
        _slots.release()


@lru_cache
def heuristic(name: str, size: int) -> TileSum:
    return HEURISTICS[name](size)


def new_puzzle(size: int) -> tuple[State, Result]:
    """Sorteia um tabuleiro interessante cujo ótimo conseguimos provar."""
    rng = random.Random()
    low, high = (16, 26) if size == 3 else (24, 34)
    while True:
        board = random_state(3, rng) if size == 3 else scramble(size, 40, rng)
        best = search(board, size, heuristic("linear", size), "astar", MAX_STATES)
        if best.solved and low <= best.moves <= high:
            return board, best


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/duel")
def duel(size: Annotated[int, Query(ge=3, le=4)] = 3, level: Level = "easy") -> dict:
    strategy, name, pace_3, pace_4 = LEVELS[level]
    with search_slot():
        board, best = new_puzzle(size)
        rival = best
        if strategy != "astar":
            rival = search(board, size, heuristic(name, size), strategy, MAX_STATES)
            if not rival.solved:
                rival = best
    return {
        "size": size,
        "board": list(board),
        "goal": list(goal_state(size)),
        "optimal": best.moves,
        "ai": {"moves": moved_tiles(rival.path), "pace": pace_3 if size == 3 else pace_4},
    }


def frame_bounds() -> list[int]:
    """Quadros em progressão geométrica: 1, 2, 3... 40 mil.

    São iguais para todas as buscas, então no mesmo quadro todas examinaram
    a mesma quantidade de tabuleiros (ou já terminaram).
    """
    bounds = [1]
    while bounds[-1] < MAX_STATES:
        bounds.append(min(MAX_STATES, max(bounds[-1] + 1, int(bounds[-1] * 1.12))))
    return bounds


BOUNDS = frame_bounds()


@lru_cache(maxsize=128)
def trace(board: State, size: int, run: Run) -> dict:
    """Refaz a busca anotando onde cada estado examinado cai no gráfico.

    Eixos: g (movimentos desde o início) e distância Manhattan até o fim. A
    medida vertical é a mesma em todas as buscas, para serem comparáveis.
    """
    strategy, name = RUNS[run]
    ruler = heuristic("manhattan", size)
    frames: list[dict[tuple[int, int], int]] = []
    count = 0

    def record(state: State, g: int) -> None:
        nonlocal count
        count += 1
        index = bisect_left(BOUNDS, count)
        while len(frames) <= index:
            frames.append({})
        cell = (g, ruler.full(state))
        frames[index][cell] = frames[index].get(cell, 0) + 1

    result = search(board, size, heuristic(name, size), strategy, MAX_STATES, record)
    return {
        "solved": result.solved,
        "selected": result.selected,
        "maxStates": result.max_states,
        "moves": result.moves if result.solved else None,
        "path": [[g, ruler.full(state)] for g, state in enumerate(result.path)],
        "frames": [[[g, h, n] for (g, h), n in frame.items()] for frame in frames],
        "bounds": BOUNDS,
    }


@app.get("/api/trace")
def trace_endpoint(board: Annotated[str, Query(max_length=60)], run: Run) -> dict:
    """`board` são os números separados por vírgula, linha a linha."""
    try:
        values = [int(value) for value in board.split(",")]
    except ValueError:
        raise HTTPException(422, "Tabuleiro inválido: use números separados por vírgula.") from None
    size = {9: 3, 16: 4}.get(len(values))
    if size is None:
        raise HTTPException(422, "O raio-X aceita tabuleiros 3x3 e 4x4.")
    try:
        state = make_state(values, size)
    except PuzzleError as error:
        raise HTTPException(422, f"Tabuleiro inválido: {error}.") from None
    if not is_solvable(state, size):
        raise HTTPException(422, "Este tabuleiro não tem solução.")
    with search_slot():
        return trace(state, size, run)


app.mount("/", StaticFiles(directory=Path(__file__).parent / "static", html=True))
