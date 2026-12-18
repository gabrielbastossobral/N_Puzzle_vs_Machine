"""API do duelo e da comparação de buscas, e os arquivos da página.

Toda busca feita aqui tem limite de estados: o servidor é pequeno e qualquer
visitante pode pedir uma. Não há sessão; cada resposta se basta.
"""

import random
from collections.abc import Iterator
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path
from threading import BoundedSemaphore
from typing import Annotated, Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.staticfiles import StaticFiles

from ..engine.board import (
    PuzzleError,
    State,
    goal_state,
    is_solvable,
    make_state,
    random_state,
    scramble,
)
from ..engine.heuristics import HEURISTICS, TileSum
from ..engine.search import Result, moved_tiles, search

MAX_STATES = 40_000
Level = Literal["easy", "medium", "hard"]

# nível: (estratégia, heurística, ms por movimento em 3x3, idem em 4x4)
LEVELS: dict[Level, tuple[str, str, int, int]] = {
    "easy": ("greedy", "manhattan", 1800, 3000),
    "medium": ("weighted", "linear", 1800, 3000),
    "hard": ("astar", "linear", 1000, 1800),
}
RUNS: dict[str, tuple[str, str]] = {
    "uniform": ("uniform", "manhattan"),
    "misplaced": ("astar", "misplaced"),
    "manhattan": ("astar", "manhattan"),
    "linear": ("astar", "linear"),
    "greedy": ("greedy", "manhattan"),
}

app = FastAPI(title="N-Puzzle", description="Jogue contra uma busca A*.")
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


@lru_cache(maxsize=128)
def compare(board: State, size: int) -> list[dict]:
    """Roda cada busca no mesmo tabuleiro e devolve os números de cada uma."""
    rows = []
    for run, (strategy, name) in RUNS.items():
        result = search(board, size, heuristic(name, size), strategy, MAX_STATES)
        rows.append(
            {
                "run": run,
                "selected": result.selected,
                "maxStates": result.max_states,
                "moves": result.moves if result.solved else None,
            }
        )
    return rows


@app.get("/api/compare")
def compare_endpoint(board: Annotated[str, Query(max_length=60)]) -> list[dict]:
    """`board` são os números separados por vírgula, linha a linha."""
    try:
        values = [int(value) for value in board.split(",")]
    except ValueError:
        raise HTTPException(422, "Tabuleiro inválido: use números separados por vírgula.") from None
    size = {9: 3, 16: 4}.get(len(values))
    if size is None:
        raise HTTPException(422, "A comparação aceita tabuleiros 3x3 e 4x4.")
    try:
        state = make_state(values, size)
    except PuzzleError as error:
        raise HTTPException(422, f"Tabuleiro inválido: {error}.") from None
    if not is_solvable(state, size):
        raise HTTPException(422, "Este tabuleiro não tem solução.")
    with search_slot():
        return compare(state, size)


app.mount("/", StaticFiles(directory=Path(__file__).parent / "static", html=True))
