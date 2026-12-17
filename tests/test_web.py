import pytest
from fastapi.testclient import TestClient

from npuzzle.web import BOUNDS, RUNS, app

client = TestClient(app)
BOARD = "3,2,6,1,4,0,8,7,5"


@pytest.mark.parametrize("size", [3, 4])
@pytest.mark.parametrize("level", ["easy", "medium", "hard"])
def test_duel_ai_moves_solve_the_board(size, level):
    data = client.get("/api/duel", params={"size": size, "level": level}).json()
    state = data["board"]
    for tile in data["ai"]["moves"]:
        blank, src = state.index(0), state.index(tile)
        assert abs(blank % size - src % size) + abs(blank // size - src // size) == 1
        state[blank], state[src] = tile, 0
    assert state == data["goal"]
    assert len(data["ai"]["moves"]) >= data["optimal"]
    if level == "hard":
        assert len(data["ai"]["moves"]) == data["optimal"]


@pytest.mark.parametrize("run", RUNS)
def test_trace_frames_account_for_every_state(run):
    data = client.get("/api/trace", params={"board": BOARD, "run": run}).json()
    assert data["solved"]
    sizes = [sum(n for _, _, n in frame) for frame in data["frames"]]
    assert sum(sizes) == data["selected"]
    for last in range(len(sizes) - 1):
        assert sum(sizes[: last + 1]) == BOUNDS[last]
    assert data["path"][-1] == [data["moves"], 0]


@pytest.mark.parametrize(
    "board",
    ["", "a,b", "1,2,3", "1,2,3,4,5,6,7,8,8", "2,1,3,8,0,4,7,6,5", "1,2,3,8,0,4,7,6,-5"],
)
def test_trace_rejects_bad_boards(board):
    response = client.get("/api/trace", params={"board": board, "run": "linear"})
    assert response.status_code == 422
    assert isinstance(response.json()["detail"], str)


def test_bad_parameters_and_page():
    assert client.get("/api/duel", params={"size": 9}).status_code == 422
    assert "caracol" in client.get("/").text
