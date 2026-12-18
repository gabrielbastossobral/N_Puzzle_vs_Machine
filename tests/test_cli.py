from npuzzle.cli import main


def test_cli(tmp_path, capsys):
    assert main(["examples/3-enunciado.txt"]) == 0
    assert "Movimentos: 15" in capsys.readouterr().out
    assert main(["examples/4-enunciado.txt"]) == 1
    assert "não tem solução" in capsys.readouterr().out
    assert main([str(tmp_path / "nada.txt")]) == 2
    assert main(["--size", "1"]) == 2
