import pytest
from fastapi.testclient import TestClient

from npuzzle.web.api import RUNS, app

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


def test_compare_reports_every_search():
    rows = client.get("/api/compare", params={"board": BOARD}).json()
    assert [row["run"] for row in rows] == list(RUNS)
    moves = {row["run"]: row["moves"] for row in rows}
    assert moves["misplaced"] == moves["manhattan"] == moves["linear"] == 15
    assert moves["greedy"] >= 15
    assert all(0 < row["selected"] <= row["maxStates"] for row in rows)


@pytest.mark.parametrize(
    "board",
    ["", "a,b", "1,2,3", "1,2,3,4,5,6,7,8,8", "2,1,3,8,0,4,7,6,5", "1,2,3,8,0,4,7,6,-5"],
)
def test_compare_rejects_bad_boards(board):
    response = client.get("/api/compare", params={"board": board})
    assert response.status_code == 422
    assert isinstance(response.json()["detail"], str)


def test_bad_parameters_and_page():
    assert client.get("/api/duel", params={"size": 9}).status_code == 422
    assert "caracol" in client.get("/").text
