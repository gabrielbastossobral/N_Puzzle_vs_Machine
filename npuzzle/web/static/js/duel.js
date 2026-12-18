import { get } from "./api.js";
import { Board } from "./board.js";

const ABOUT = {
  easy: "Busca gulosa: só olha o palpite da distância que falta. Acha uma saída depressa, mas dá voltas.",
  medium: "A* ponderada: dá peso dobrado ao palpite. Joga perto do mínimo, sem garantia.",
  hard: "A* com conflito linear: joga sempre o menor número possível de movimentos.",
};
const KEYS = {
  arrowleft: [-1, 0], arrowright: [1, 0], arrowup: [0, -1], arrowdown: [0, 1],
  a: [-1, 0], d: [1, 0], w: [0, -1], s: [0, 1],
};

const $ = (id) => document.getElementById(id);
const plural = (n) => `${n} ${n === 1 ? "movimento" : "movimentos"}`;
const seconds = (ms) => `${Math.round(ms / 1000)} s`;

let game = null;
let request = 0;

export const currentBoard = () => game?.start ?? null;

export async function newDuel() {
  const mine = ++request; // só a resposta do último pedido vale
  const { size, level } = Object.fromEntries(new FormData($("setup")));
  stop();
  $("status").textContent = "Sorteando um tabuleiro…";
  let data;
  try {
    data = await get("/api/duel", { size, level });
  } catch (error) {
    if (mine === request) $("status").textContent = `${error.message} Depois, clique em Novo duelo.`;
    return;
  }
  if (mine !== request) return;

  const setup = { size: data.size, goal: data.goal, state: data.board };
  game = {
    start: { size: data.size, goal: data.goal, board: data.board },
    optimal: data.optimal,
    moves: 0,
    aiMoves: 0,
    startedAt: null,
    finishedAt: null,
    timer: null,
    ai: { ...data.ai, board: new Board($("ai"), setup) },
    player: new Board($("player"), { ...setup, onMove: playerMoved }),
  };
  new Board($("goal"), { ...setup, state: data.goal });
  $("ai-about").textContent = ABOUT[level];
  $("status").textContent = "A IA começa junto com o seu primeiro movimento.";
  showCounts();
  document.dispatchEvent(new Event("newduel"));
}

function stop() {
  if (!game) return;
  clearInterval(game.timer);
  game.player.enabled = false;
}

function showCounts() {
  $("player-count").textContent = plural(game.moves);
  $("ai-count").textContent = `${game.aiMoves} de ${plural(game.ai.moves.length)}`;
}

function playerMoved() {
  if (game.startedAt === null) {
    game.startedAt = performance.now();
    game.timer = setInterval(tick, 50);
    $("status").textContent = "Valendo!";
  }
  game.moves += 1;
  showCounts();
  if (game.player.solved) {
    game.player.enabled = false;
    game.finishedAt = performance.now() - game.startedAt;
    showResult();
  }
}

/** A IA joga pelo relógio, então não atrasa se a aba ficar em segundo plano. */
function tick() {
  const { moves, pace, board } = game.ai;
  const due = Math.min(moves.length, Math.floor((performance.now() - game.startedAt) / pace));
  if (due === game.aiMoves) return;
  while (game.aiMoves < due) board.slide(moves[game.aiMoves++]);
  showCounts();
  if (due < moves.length) return;
  clearInterval(game.timer);
  if (game.finishedAt === null) {
    $("status").textContent =
      `A IA terminou em ${seconds(moves.length * pace)}, com ${plural(moves.length)}. Termine o seu para comparar.`;
  }
}

function showResult() {
  const aiTotal = game.ai.moves.length;
  const won = game.finishedAt < aiTotal * game.ai.pace;
  const headline = won
    ? `Você venceu em ${seconds(game.finishedAt)}!`
    : `Caracol completo em ${seconds(game.finishedAt)}, mas a IA chegou antes.`;
  const quality =
    game.moves === game.optimal
      ? `Você usou ${plural(game.moves)}, o mínimo possível.`
      : `Você usou ${plural(game.moves)}, a IA precisa de ${aiTotal} e o mínimo possível é ${game.optimal}.`;
  const link = document.createElement("a");
  link.href = "#compare";
  link.textContent = "Veja como a IA pensou";
  $("status").replaceChildren(`${headline} ${quality} `, link);
}

function onKey(event) {
  if (!game?.player.enabled || event.ctrlKey || event.metaKey || event.altKey) return;
  const move = KEYS[event.key.toLowerCase()];
  if (!move || event.target.closest?.("select, input, a")) return;
  // Com o tabuleiro fora da tela, as setas continuam rolando a página.
  const box = $("player").getBoundingClientRect();
  const middle = (box.top + box.bottom) / 2;
  if (middle < 0 || middle > innerHeight) return;
  event.preventDefault();
  game.player.nudge(...move);
}

export function setupDuel() {
  $("setup").addEventListener("submit", (event) => {
    event.preventDefault();
    newDuel();
  });
  $("setup").addEventListener("change", (event) => {
    event.target.blur(); // devolve as setas do teclado ao tabuleiro
    newDuel();
  });
  document.addEventListener("keydown", onKey);
  return newDuel();
}
