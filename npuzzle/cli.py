"""Linha de comando: resolve um arquivo ou um tabuleiro aleatório."""

import argparse
import random
import sys
import time
from pathlib import Path

from .engine.board import is_solvable, parse, random_state, render, scramble
from .engine.heuristics import HEURISTICS
from .engine.search import STRATEGIES, search


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="main.py", description="Resolve o N-puzzle até a solução em caracol."
    )
    parser.add_argument("file", nargs="?", type=Path, help="arquivo com o tabuleiro inicial")
    parser.add_argument("-s", "--size", type=int, default=3, help="lado do tabuleiro aleatório")
    parser.add_argument("-H", "--heuristic", choices=HEURISTICS, default="manhattan")
    parser.add_argument("-a", "--algorithm", choices=STRATEGIES, default="astar")
    parser.add_argument(
        "--shuffle", type=int, metavar="N", help="embaralha N passos a partir da solução"
    )
    parser.add_argument("--unsolvable", action="store_true", help="gera um caso sem solução")
    parser.add_argument("--seed", type=int, help="repete o mesmo tabuleiro aleatório")
    parser.add_argument("--quiet", action="store_true", help="omite a sequência de estados")
    parser.add_argument(
        "--max-states",
        type=int,
        default=5_000_000,
        metavar="N",
        help="limite de estados na memória (padrão: %(default)s)",
    )
    return parser


def load(args: argparse.Namespace):
    if args.file:
        return parse(args.file.read_text(encoding="utf-8"))
    rng = random.Random(args.seed)
    if args.shuffle is not None:
        return scramble(args.size, args.shuffle, rng), args.size
    return random_state(args.size, rng, solvable=not args.unsolvable), args.size


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    args = build_parser().parse_args(argv)
    try:
        start, size = load(args)
    except (ValueError, OSError) as error:
        print(f"Erro: {error}", file=sys.stderr)
        return 2

    print(f"Estado inicial ({size}x{size}):\n{render(start, size)}\n")
    if not is_solvable(start, size):
        print("Este tabuleiro não tem solução.")
        return 1

    heuristic = HEURISTICS[args.heuristic](size)
    began = time.perf_counter()
    try:
        result = search(start, size, heuristic, args.algorithm, args.max_states)
    except KeyboardInterrupt:
        print("\nBusca interrompida.", file=sys.stderr)
        return 130
    elapsed = time.perf_counter() - began

    if result.solved and not args.quiet:
        print("Sequência de estados:")
        for step, state in enumerate(result.path):
            print(f"\n{step}:\n{render(state, size)}")
        print()

    print(f"Algoritmo: {args.algorithm}   Heurística: {args.heuristic}")
    print(f"Estados selecionados em opened (tempo): {result.selected}")
    print(f"Máximo de estados na memória (espaço): {result.max_states}")
    print(f"Duração: {elapsed:.3f} s")
    if not result.solved:
        print(
            f"Limite de {args.max_states} estados atingido sem chegar à solução. "
            "Tente -a greedy -H linear, a combinação mais rápida."
        )
        return 3
    print(f"Movimentos: {result.moves}")
    return 0
