import random
from collections import deque

import pytest

from npuzzle.board import (
    PuzzleError,
    goal_state,
    is_solvable,
    neighbors,
    parse,
    random_state,
    scramble,
)
from npuzzle.cli import main
from npuzzle.heuristics import HEURISTICS
from npuzzle.search import moved_tiles, search


@pytest.fixture(scope="module")
def distances():
    """Distância exata de todos os 181.440 estados 3x3, por busca em largura."""
    goal = goal_state(3)
    found = {goal: 0}
    queue = deque([goal])
    while queue:
        state = queue.popleft()
        blank = state.index(0)
        for pos in neighbors(3)[blank]:
            cells = list(state)
            cells[blank], cells[pos] = cells[pos], 0
            child = bytes(cells)
            if child not in found:
                found[child] = found[state] + 1
                queue.append(child)
    return found


def test_goal_matches_subject():
    assert list(goal_state(3)) == [1, 2, 3, 8, 0, 4, 7, 6, 5]
    assert list(goal_state(4)) == [1, 2, 3, 4, 12, 13, 14, 5, 11, 0, 15, 6, 10, 9, 8, 7]
    assert list(goal_state(5))[10:15] == [15, 24, 0, 20, 7]


@pytest.mark.parametrize("name", HEURISTICS)
def test_heuristic_is_admissible_on_every_3x3(name, distances):
    assert len(distances) == 181_440
    heuristic = HEURISTICS[name](3)
    assert all(heuristic.full(state) <= exact for state, exact in distances.items())


@pytest.mark.parametrize("name", HEURISTICS)
@pytest.mark.parametrize("size", [3, 4, 5, 17])
def test_incremental_update_equals_full(name, size):
    rng = random.Random(size)
    heuristic = HEURISTICS[name](size)
    state = random_state(size, rng)
    h = heuristic.full(state)
    for _ in range(300):
        blank = state.index(0)
        src = rng.choice(neighbors(size)[blank])
        tile = state[src]
        cells = list(state)
        cells[blank], cells[src] = tile, 0
        new = type(state)(cells)
        h = heuristic.after_move(h, state, new, tile, src, blank)
        state = new
        assert h == heuristic.full(state)


def test_solvability_is_exact_on_3x3(distances):
    rng = random.Random(0)
    for _ in range(2000):
        values = list(range(9))
        rng.shuffle(values)
        assert is_solvable(bytes(values), 3) == (bytes(values) in distances)


@pytest.mark.parametrize("size", [3, 4, 5, 6, 17])
def test_generated_boards_have_requested_solvability(size):
    rng = random.Random(size)
    for _ in range(30):
        assert is_solvable(scramble(size, 101, rng), size)
        assert is_solvable(random_state(size, rng), size)
        assert not is_solvable(random_state(size, rng, solvable=False), size)


@pytest.mark.parametrize("strategy", ["astar", "weighted", "greedy", "uniform"])
@pytest.mark.parametrize("name", HEURISTICS)
def test_search_returns_valid_path(strategy, name, distances):
    rng = random.Random(1)
    for _ in range(5):
        start = random_state(3, rng)
        result = search(start, 3, HEURISTICS[name](3), strategy)
        assert result.path[0] == start and result.path[-1] == goal_state(3)
        for before, after in zip(result.path, result.path[1:]):
            assert after.index(0) in neighbors(3)[before.index(0)]
            assert sum(a != b for a, b in zip(before, after)) == 2
        assert len(moved_tiles(result.path)) == result.moves

        exact = distances[start]
        if strategy in ("astar", "uniform"):
            assert result.moves == exact
        if strategy == "weighted":
            assert exact <= result.moves <= 2 * exact


def test_state_limit_stops_search():
    start = random_state(4, random.Random(1))
    result = search(start, 4, HEURISTICS["misplaced"](4), max_states=1000)
    assert not result.solved and result.max_states == 1000


def test_large_board():
    start = scramble(17, 40, random.Random(1))
    assert search(start, 17, HEURISTICS["linear"](17), max_states=100_000).solved


def test_parse_subject_format():
    state, size = parse("# c\n3\n3 2 6 #another\n1 4 0\n 8  7 5\n\n")
    assert size == 3 and list(state) == [3, 2, 6, 1, 4, 0, 8, 7, 5]


@pytest.mark.parametrize(
    "text",
    [
        "",
        "# nada",
        "3 3\n",
        "2\n1 2\n3 0",
        "3\n1 2 3\n4 5 6",
        "3\n1 2 3\n4 5 6\n7 8",
        "3\n1 2 3\n4 5 6\n7 8 8",
        "3\n1 2 3\n4 5 6\n7 8 9",
        "3\n1 2 a\n4 5 6\n7 8 0",
        "3\n1 2 -3\n4 5 6\n7 8 0",
    ],
)
def test_parse_rejects_bad_input(text):
    with pytest.raises(PuzzleError):
        parse(text)


def test_cli(tmp_path, capsys):
    assert main(["examples/3-enunciado.txt"]) == 0
    assert "Movimentos: 15" in capsys.readouterr().out
    assert main(["examples/4-enunciado.txt"]) == 1
    assert "não tem solução" in capsys.readouterr().out
    assert main([str(tmp_path / "nada.txt")]) == 2
    assert main(["--size", "1"]) == 2
