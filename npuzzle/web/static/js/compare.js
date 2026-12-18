import { get } from "./api.js";
import { currentBoard } from "./duel.js";

const NAMES = {
  uniform: "Custo uniforme, sem palpite",
  misplaced: "A* com peças fora do lugar",
  manhattan: "A* com distância Manhattan",
  linear: "A* com conflito linear",
  greedy: "Gulosa com Manhattan",
};

const $ = (id) => document.getElementById(id);
const number = (n) => n.toLocaleString("pt-BR");

let compared = null; // tabuleiro a que a tabela se refere
let visible = false;

function fillTable(results) {
  const rows = results.map((result) => {
    const row = document.createElement("tr");
    const head = document.createElement("th");
    head.scope = "row";
    head.textContent = NAMES[result.run];
    row.append(head);
    const moves = result.moves === null ? "não terminou" : number(result.moves);
    for (const value of [number(result.selected), number(result.maxStates), moves]) {
      row.insertCell().textContent = value;
    }
    return row;
  });
  $("results").replaceChildren(...rows);
}

/** Compara as buscas no tabuleiro do duelo, só quando a seção está à vista. */
async function refresh() {
  const puzzle = currentBoard();
  if (!visible || !puzzle || puzzle === compared) return;
  compared = puzzle;
  $("compare-status").textContent = "Rodando as cinco buscas no servidor…";
  try {
    const results = await get("/api/compare", { board: puzzle.board.join(",") });
    if (compared !== puzzle) return; // começou outro duelo enquanto isso
    fillTable(results);
    $("compare-status").textContent = "";
  } catch (error) {
    if (compared !== puzzle) return;
    compared = null; // tenta de novo quando a seção reaparecer
    $("results").replaceChildren();
    $("compare-status").textContent = error.message;
  }
}

export function setupCompare() {
  document.addEventListener("newduel", refresh);
  new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting;
    refresh();
  }).observe($("compare"));
}
