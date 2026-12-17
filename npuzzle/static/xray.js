import { get } from "./api.js";
import { Board } from "./board.js";
import { currentBoard } from "./duel.js";

const RUNS = [
  ["uniform", "Custo uniforme, sem palpite"],
  ["misplaced", "A* com peças fora do lugar"],
  ["manhattan", "A* com distância Manhattan"],
  ["linear", "A* com conflito linear"],
  ["greedy", "Gulosa com Manhattan"],
];
const RAMP = [[185, 200, 242], [47, 75, 216], [16, 26, 82]];
const DURATION = 7000;
const MARGIN = { left: 26, right: 6, top: 6, bottom: 20 };

const $ = (id) => document.getElementById(id);
const number = (n) => n.toLocaleString("pt-BR");

let view = null; // { panels, lastFrame, bounds, maxSelected, maxG, maxH, maxCount }
let frame = 0;
let animation = 0;
let request = 0;

function shade(count, max) {
  const t = max > 1 ? (Math.log(count) / Math.log(max)) * (RAMP.length - 1) : 0;
  const i = Math.min(Math.floor(t), RAMP.length - 2);
  const mix = RAMP[i].map((c, k) => Math.round(c + (RAMP[i + 1][k] - c) * (t - i)));
  return `rgb(${mix})`;
}

/** Soma os quadros até `last`: "g,h" -> posições examinadas. */
function cellsUntil(data, last) {
  const cells = new Map();
  for (const entries of data.frames.slice(0, last + 1)) {
    for (const [g, h, n] of entries) cells.set(`${g},${h}`, (cells.get(`${g},${h}`) ?? 0) + n);
  }
  return cells;
}

function cellSize(canvas) {
  const width = canvas.clientWidth - MARGIN.left - MARGIN.right;
  const height = canvas.clientHeight - MARGIN.top - MARGIN.bottom;
  return { cellW: width / (view.maxG + 1), cellH: height / (view.maxH + 1) };
}

function draw(panel) {
  const { canvas, data } = panel;
  const ratio = devicePixelRatio || 1;
  canvas.width = canvas.clientWidth * ratio;
  canvas.height = canvas.clientHeight * ratio;
  const ctx = canvas.getContext("2d");
  ctx.scale(ratio, ratio);
  const { cellW, cellH } = cellSize(canvas);
  const x = (g) => MARGIN.left + g * cellW;
  const y = (h) => MARGIN.top + (view.maxH - h) * cellH;
  const bottom = y(0) + cellH;

  panel.cells = cellsUntil(data, frame);
  for (const [key, count] of panel.cells) {
    const [g, h] = key.split(",").map(Number);
    ctx.fillStyle = shade(count, view.maxCount);
    ctx.fillRect(x(g), y(h), Math.max(cellW - 0.5, 1), Math.max(cellH - 0.5, 1));
  }

  ctx.strokeStyle = "#b4c2d8";
  ctx.beginPath();
  ctx.moveTo(MARGIN.left - 0.5, MARGIN.top);
  ctx.lineTo(MARGIN.left - 0.5, bottom + 0.5);
  ctx.lineTo(x(view.maxG) + cellW, bottom + 0.5);
  ctx.stroke();
  ctx.fillStyle = "#4a5478";
  ctx.font = "12px Rubik, sans-serif";
  ctx.textAlign = "right";
  ctx.fillText(view.maxH, MARGIN.left - 5, MARGIN.top + 10);
  ctx.fillText("0", MARGIN.left - 5, bottom);
  ctx.fillText(view.maxG, x(view.maxG) + cellW, bottom + 15);

  const done = frame >= data.frames.length - 1;
  if (done && data.solved) {
    for (const [color, width] of [["#17204d", 5], ["#ffc42e", 2.5]]) {
      ctx.strokeStyle = color;
      ctx.lineWidth = width;
      ctx.lineJoin = "round";
      ctx.beginPath();
      for (const [g, h] of data.path) ctx.lineTo(x(g) + cellW / 2, y(h) + cellH / 2);
      ctx.stroke();
    }
  }
  panel.outcome.textContent = !done
    ? "Procurando…"
    : data.solved
      ? `Resolveu após ${number(data.selected)} posições`
      : `Parou no limite, após ${number(data.selected)} posições`;
}

function show(next) {
  frame = next;
  $("xray-scrub").value = frame;
  $("xray-count").textContent = number(Math.min(view.bounds[frame], view.maxSelected));
  view.panels.forEach(draw);
}

function play() {
  cancelAnimationFrame(animation);
  const last = view.lastFrame;
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) {
    show(last);
    return;
  }
  const began = performance.now();
  const step = (now) => {
    const progress = Math.min(Math.max(now - began, 0) / DURATION, 1);
    show(Math.round(progress * last));
    if (progress < 1) animation = requestAnimationFrame(step);
  };
  animation = requestAnimationFrame(step);
}

function hover(panel, event) {
  const box = panel.canvas.getBoundingClientRect();
  const { cellW, cellH } = cellSize(panel.canvas);
  const g = Math.floor((event.clientX - box.left - MARGIN.left) / cellW);
  const h = view.maxH - Math.floor((event.clientY - box.top - MARGIN.top) / cellH);
  const count = panel.cells.get(`${g},${h}`);
  panel.tip.hidden = !count;
  if (count) {
    const positions = count === 1 ? "posição" : "posições";
    panel.tip.textContent = `${number(count)} ${positions} com ${g} movimentos feitos e distância ${h}`;
  }
}

function makePanel(name, data) {
  const root = document.createElement("article");
  root.className = "panel";
  const title = document.createElement("h3");
  title.textContent = name;
  const outcome = document.createElement("p");
  outcome.className = "outcome";
  const canvas = document.createElement("canvas");
  canvas.setAttribute("role", "img");
  canvas.setAttribute("aria-label", `Mapa das posições examinadas: ${name}. Os números estão na tabela.`);
  const tip = document.createElement("p");
  tip.className = "tip";
  tip.hidden = true;
  root.append(title, outcome, canvas, tip);
  const panel = { root, canvas, outcome, tip, data, cells: new Map() };
  canvas.addEventListener("pointermove", (event) => hover(panel, event));
  canvas.addEventListener("pointerleave", () => (tip.hidden = true));
  return panel;
}

function fillTable(results) {
  const rows = results.map((data, i) => {
    const row = document.createElement("tr");
    const head = document.createElement("th");
    head.scope = "row";
    head.textContent = RUNS[i][1];
    row.append(head);
    const moves = data.solved ? number(data.moves) : "não terminou";
    for (const value of [number(data.selected), number(data.maxStates), moves]) {
      row.insertCell().textContent = value;
    }
    return row;
  });
  $("results").replaceChildren(...rows);
}

async function analyse() {
  const puzzle = currentBoard();
  if (!puzzle) {
    $("xray-status").textContent = "Comece um duelo primeiro: a análise usa o tabuleiro dele.";
    return;
  }
  const mine = ++request;
  cancelAnimationFrame(animation);
  $("xray-status").textContent = "Rodando as cinco buscas no servidor…";
  let results;
  try {
    results = await Promise.all(
      RUNS.map(([run]) => get("/api/trace", { board: puzzle.board.join(","), run })),
    );
  } catch (error) {
    if (mine === request) $("xray-status").textContent = error.message;
    return;
  }
  if (mine !== request) return;

  new Board($("xray-board"), { size: puzzle.size, goal: puzzle.goal, state: puzzle.board });
  const entries = results.flatMap((data) => data.frames.flat());
  const panels = results.map((data, i) => makePanel(RUNS[i][1], data));
  const lastFrame = Math.max(...results.map((data) => data.frames.length)) - 1;
  view = {
    panels,
    lastFrame,
    bounds: results[0].bounds,
    maxSelected: Math.max(...results.map((data) => data.selected)),
    maxG: entries.reduce((max, [g]) => Math.max(max, g), 0),
    maxH: entries.reduce((max, [, h]) => Math.max(max, h), 0),
    maxCount: Math.max(...results.flatMap((data) => [...cellsUntil(data, lastFrame).values()])),
  };
  $("panels").replaceChildren(...panels.map((panel) => panel.root));
  $("scale-max").textContent = number(view.maxCount);
  $("xray-status").textContent = "";
  $("xray-scrub").max = lastFrame;
  $("xray-scrub").disabled = $("xray-play").disabled = false;
  fillTable(results);
  play();
}

export function setupXray() {
  $("xray-load").addEventListener("click", analyse);
  $("xray-play").addEventListener("click", play);
  $("xray-scrub").addEventListener("input", (event) => {
    cancelAnimationFrame(animation);
    show(Number(event.target.value));
  });
  addEventListener("resize", () => view?.panels.forEach(draw));
  // A primeira análise roda sozinha quando a seção aparece.
  const observer = new IntersectionObserver(
    ([entry]) => {
      if (!entry.isIntersecting || !currentBoard()) return;
      observer.disconnect();
      if (!view) analyse();
    },
    { threshold: [0.1, 0.3, 0.5] },
  );
  observer.observe($("xray"));
}
