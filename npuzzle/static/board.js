// Tabuleiro desenhado em SVG. Cada peça leva impresso o trecho da espiral
// que passa por ela na solução: quando tudo encaixa, o caracol aparece.

const SVG = "http://www.w3.org/2000/svg";

function svg(name, attributes) {
  const node = document.createElementNS(SVG, name);
  for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
  return node;
}

/** Trecho da espiral em uma casa, entre a casa anterior e a seguinte. */
function band(position, order, size) {
  const at = order.indexOf(position);
  const edge = (other) => {
    if (other === undefined) return null;
    const dx = (other % size) - (position % size);
    const dy = Math.floor(other / size) - Math.floor(position / size);
    return `${50 + dx * 50} ${50 + dy * 50}`;
  };
  const from = edge(order[at - 1]);
  const to = edge(order[at + 1]);
  const open = !from || !to;
  const d = open ? `M50 50 L${from ?? to}` : `M${from} Q50 50 ${to}`;
  return svg("path", { d, class: "band", "stroke-linecap": open ? "round" : "butt" });
}

function canvas() {
  return svg("svg", { viewBox: "0 0 100 100", "aria-hidden": "true" });
}

export class Board {
  /** `onMove(peça)` torna o tabuleiro jogável. */
  constructor(root, { size, goal, state, onMove }) {
    Object.assign(this, { size, goal, onMove, state: [...state], enabled: Boolean(onMove) });
    const order = goal
      .map((tile, position) => [tile || goal.length, position])
      .sort((a, b) => a[0] - b[0])
      .map(([, position]) => position);

    const cells = document.createElement("div");
    cells.className = "cells";
    cells.style.setProperty("--n", size);

    goal.forEach((_, position) => {
      const groove = this.#cell("div", "groove", position);
      const art = canvas();
      art.append(band(position, order, size));
      groove.append(art);
      cells.append(groove);
    });

    this.tiles = new Map();
    state.forEach((tile, position) => {
      if (!tile) return;
      const node = this.#cell(onMove ? "button" : "div", "tile", position);
      const art = canvas();
      const clip = `clip-${root.id}-${tile}`;
      const shape = { x: 1, y: 1, width: 98, height: 98, rx: 13 };
      const clipPath = svg("clipPath", { id: clip });
      clipPath.append(svg("rect", shape));
      const stripe = svg("g", { "clip-path": `url(#${clip})` });
      stripe.append(band(goal.indexOf(tile), order, size));
      const number = svg("text", { x: 50, y: 66 });
      number.textContent = tile;
      art.append(clipPath, svg("rect", { ...shape, class: "face" }), stripe, number);
      node.append(art);
      if (onMove) {
        node.type = "button";
        node.setAttribute("aria-label", `Peça ${tile}`);
        node.addEventListener("click", () => this.push(tile));
      }
      this.tiles.set(tile, node);
      cells.append(node);
    });
    root.replaceChildren(cells);
    if (!onMove) {
      root.setAttribute("role", "img");
      root.setAttribute("aria-label", `Tabuleiro ${size} por ${size}`);
    }
    this.#markHome();
  }

  #cell(tag, kind, position) {
    const node = document.createElement(tag);
    node.className = `cell ${kind}`;
    this.#place(node, position);
    return node;
  }

  #place(node, position) {
    node.style.setProperty("--row", Math.floor(position / this.size));
    node.style.setProperty("--col", position % this.size);
  }

  #markHome() {
    for (const [tile, node] of this.tiles) {
      node.classList.toggle("home", this.state.indexOf(tile) === this.goal.indexOf(tile));
    }
  }

  get solved() {
    return this.state.every((tile, position) => tile === this.goal[position]);
  }

  /** Desliza uma peça vizinha ao vazio, sem avisar `onMove`. */
  slide(tile) {
    const from = this.state.indexOf(tile);
    const blank = this.state.indexOf(0);
    this.state[blank] = tile;
    this.state[from] = 0;
    this.#place(this.tiles.get(tile), blank);
    this.#markHome();
  }

  /** Jogada da pessoa: empurra a peça e as que estiverem entre ela e o vazio. */
  push(tile) {
    const from = this.state.indexOf(tile);
    const blank = this.state.indexOf(0);
    const sameRow = Math.floor(from / this.size) === Math.floor(blank / this.size);
    const sameCol = from % this.size === blank % this.size;
    if (!sameRow && !sameCol) return;
    const step = (sameRow ? 1 : this.size) * Math.sign(from - blank);
    for (let next = blank + step; this.enabled; next += step) {
      const moving = this.state[next];
      this.slide(moving);
      this.onMove(moving);
      if (next === from) break;
    }
  }

  /** Move para o vazio a peça que anda na direção (dx, dy). */
  nudge(dx, dy) {
    const blank = this.state.indexOf(0);
    const col = (blank % this.size) - dx;
    const row = Math.floor(blank / this.size) - dy;
    if (col < 0 || row < 0 || col >= this.size || row >= this.size) return;
    this.push(this.state[row * this.size + col]);
  }
}
