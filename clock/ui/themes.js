// Each theme is a stylesheet over the same markup, except "dot", which also draws its digits.
const BASE = `
  * { box-sizing: border-box; }
  .ampm:empty, .weather:empty { display: none; }
  .time { font-variant-numeric: tabular-nums; white-space: nowrap; }
  .weather {
    display: grid;
    grid-template-columns: auto auto auto;
    align-items: center;
    column-gap: calc(1.6 * var(--u));
    font-variant-numeric: tabular-nums;
    line-height: 1.2;
    text-align: left;
    white-space: nowrap;
  }
  .weather svg {
    width: calc(11 * var(--u));
    fill: none;
    stroke: currentColor;
    stroke-width: var(--stroke, 1.6);
    stroke-linecap: round;
    stroke-linejoin: round;
  }
  .accent { stroke: var(--accent, currentColor); }
  .now { font-size: calc(9 * var(--u)); }
  .range { font-size: calc(4.2 * var(--u)); color: var(--quiet); }
  .range span { display: block; }
  .credit { grid-column: 1 / -1; margin-top: calc(.6 * var(--u)); font-size: max(8px, calc(2.8 * var(--u))); color: var(--quiet); }
  .hint { grid-column: 1 / -1; font-size: calc(4.2 * var(--u)); color: var(--quiet); white-space: normal; max-width: calc(48 * var(--u)); }
`;

// The full-screen themes are drawn on a 100u wide, 66.7u high canvas that fits any widget size.
// The core styles the element from outside, so taking over its layout needs !important.
const FULL = `
  :host {
    --u: min(1cqi, 1.5cqb);
    container-type: size !important;
    display: block !important;
    overflow: hidden;
  }
  .face { height: 100%; padding: calc(5 * var(--u)); background: var(--back); color: var(--ink); text-align: left; }
  .time { line-height: 1; }
  .date { font-size: calc(5 * var(--u)); }
`;

const basic = `
  :host { --u: 1cqi; --quiet: var(--nb-muted); }
  .time { font-size: 26cqi; font-weight: 600; line-height: 1.1; }
  .long .time { font-size: 19cqi; }
  .half .time { font-size: 16cqi; }
  .half.long .time { font-size: 9cqi; }
  .ampm::after { content: " "; }
  .date { font-size: 6cqi; color: var(--nb-muted); }
  .weather { justify-content: center; margin-top: 2.5cqi; }
  .credit { text-align: center; }
`;

const standby = `${FULL}
  :host { --back: #000; --ink: #fff; --quiet: #a1a1a6; --accent: #ff9f0a; --stroke: 2; }
  .face {
    display: grid;
    grid-template: 1fr auto / 1fr auto;
    align-items: center;
  }
  .time {
    grid-column: 1 / -1;
    justify-self: center;
    color: var(--accent);
    font-size: calc(33 * var(--u));
    font-weight: 700;
    letter-spacing: -.03em;
  }
  .long .time { font-size: calc(21 * var(--u)); }
  .half .time { font-size: calc(27 * var(--u)); }
  .half.long .time { font-size: calc(17.5 * var(--u)); }
  .ampm { margin-right: calc(2 * var(--u)); color: var(--ink); font-size: calc(6 * var(--u)); letter-spacing: 0; }
  .date { font-weight: 600; }
  .now { font-weight: 700; }
  .credit { text-align: right; }
  .dry .date { grid-column: 1 / -1; justify-self: center; font-size: calc(7 * var(--u)); }
`;

const material = `${FULL}
  :host { --back: #f5fafb; --ink: #051f23; --quiet: #3f484a; --accent: #006876; --stroke: 1.9; }
  .face {
    display: grid;
    grid-template: 2fr 3fr / 1fr calc(36 * var(--u));
    gap: calc(2.5 * var(--u));
    padding: calc(4 * var(--u));
  }
  .time, .date, .weather { border-radius: calc(6 * var(--u)); }
  .time {
    position: relative;
    grid-row: 1 / -1;
    display: grid;
    place-content: center;
    justify-items: center;
    background: #9eeffd;
    font-size: calc(29 * var(--u));
    font-weight: 800;
    line-height: .92;
  }
  .c { display: none; }
  .m { color: #006876; }
  .long .time { padding-right: calc(10 * var(--u)); }
  .s { position: absolute; right: calc(3 * var(--u)); bottom: calc(5 * var(--u)); font-size: calc(9 * var(--u)); }
  .half .time { font-size: calc(25 * var(--u)); }
  .ampm { font-size: calc(5.4 * var(--u)); line-height: 1.3; }
  .half .s { font-size: calc(9 * var(--u)); }
  .date {
    display: grid;
    align-content: center;
    padding: 0 calc(4 * var(--u));
    background: #cde7ec;
    font-size: calc(5.4 * var(--u));
    font-weight: 700;
    line-height: 1.3;
  }
  .dry .date { grid-row: 1 / -1; }
  .weather {
    grid-template-columns: auto 1fr;
    align-content: center;
    padding: 0 calc(3.5 * var(--u));
    background: #dae2ff;
  }
  .weather svg { width: calc(9.5 * var(--u)); }
  .now { font-size: calc(7.5 * var(--u)); font-weight: 800; }
  .range { grid-column: 1 / -1; }
  .range, .credit { white-space: normal; }
  .credit { font-size: max(7px, calc(2.4 * var(--u))); }
  .range span { display: inline-block; margin-right: .5em; font-size: calc(3.5 * var(--u)); white-space: nowrap; }
`;

const fluent = `${FULL}
  :host { --back: linear-gradient(135deg, #b4d6fa, #d9d2f3); --ink: #242424; --quiet: #616161; --accent: #0f6cbd; --stroke: 1.3; }
  .face { display: grid; }
  .card {
    display: grid;
    align-content: space-evenly;
    padding: calc(2 * var(--u)) calc(6 * var(--u));
    border-radius: calc(2.4 * var(--u));
    background: #fff;
    box-shadow: 0 calc(.8 * var(--u)) calc(2 * var(--u)) rgb(0 0 0 / .14);
  }
  .date { order: -1; color: var(--accent); font-weight: 600; }
  .time { font-size: calc(28 * var(--u)); font-weight: 300; letter-spacing: -.03em; margin-left: -.05em; }
  .long .time { font-size: calc(18.5 * var(--u)); }
  .half .time { font-size: calc(23 * var(--u)); }
  .half.long .time { font-size: calc(15 * var(--u)); }
  .ampm { margin: 0 calc(2 * var(--u)) 0 .2em; font-size: calc(6 * var(--u)); font-weight: 400; letter-spacing: 0; }
  .weather { justify-content: start; padding-top: calc(1.5 * var(--u)); border-top: 1px solid #d1d1d1; }
  .now { font-weight: 400; }
`;

const dot = `${FULL}
  :host { --back: #000; --ink: #fff; --quiet: #a3a3a3; --accent: #ff4538; --stroke: 1.5; }
  .face { display: grid; grid-template: 1fr auto / 1fr auto; align-items: center; }
  .time { grid-column: 1 / -1; }
  .ampm { display: block; margin-bottom: calc(3 * var(--u)); font-size: calc(5.4 * var(--u)); }
  .credit { text-align: right; }
  .dots { display: block; width: 100%; fill: #262626; }
  .dots .on { fill: var(--ink); }
  .dots .red.on { fill: var(--accent); }
  .dry .date { grid-column: 1 / -1; }
`;

const flip = `${FULL}
  :host { --back: #f2b632; --ink: #1d1b16; --quiet: #3d3414; --accent: #1d1b16; --stroke: 1.9; }
  .face {
    display: grid;
    grid-template: 1fr auto / 1fr auto;
    align-items: center;
    row-gap: calc(2.5 * var(--u));
    padding: calc(4 * var(--u)) calc(5 * var(--u));
  }
  .time {
    position: relative;
    grid-column: 1 / -1;
    display: flex;
    gap: calc(2.5 * var(--u));
    color: #f7f5ef;
    font-size: calc(33 * var(--u));
    font-weight: 700;
  }
  .c { display: none; }
  .h, .m, .s {
    position: relative;
    flex: 1;
    height: calc(41 * var(--u));
    border-radius: calc(2.5 * var(--u));
    background: linear-gradient(#2b2924 50%, #1d1b16 50%);
    line-height: calc(41 * var(--u));
    text-align: center;
  }
  .h::after, .m::after, .s::after {
    content: "";
    position: absolute;
    inset: calc(50% - .4 * var(--u)) 0 auto;
    height: calc(.8 * var(--u));
    background: #0b0a08;
  }
  .long .time { font-size: calc(22 * var(--u)); }
  .ampm {
    position: absolute;
    z-index: 1;
    top: calc(2 * var(--u));
    left: calc(2.5 * var(--u));
    font-size: calc(4.2 * var(--u));
  }
  .date { font-weight: 700; }
  .now { font-weight: 700; }
  .credit { text-align: right; }
  .dry .date { grid-column: 1 / -1; justify-self: center; font-size: calc(7 * var(--u)); }
`;

/** timeFont and dateFont replace the default font, not one the user picked. */
export const THEMES = {
  basic: { css: BASE + basic, timeFont: "body", dateFont: "body" },
  standby: { css: BASE + standby, timeFont: "body", dateFont: "body" },
  material: { css: BASE + material, timeFont: "square", dateFont: "square" },
  fluent: { css: BASE + fluent, timeFont: "body", dateFont: "body" },
  dot: { css: BASE + dot, timeFont: "tech", dateFont: "tech" },
  flip: { css: BASE + flip, timeFont: "tech", dateFont: "tech" },
};

const GLYPHS = {
  0: "01110 10001 10011 10101 11001 10001 01110",
  1: "00100 01100 00100 00100 00100 00100 01110",
  2: "01110 10001 00001 00010 00100 01000 11111",
  3: "11111 00010 00100 00010 00001 10001 01110",
  4: "00010 00110 01010 10010 11111 00010 00010",
  5: "11111 10000 11110 00001 00001 10001 01110",
  6: "00110 01000 10000 11110 10001 10001 01110",
  7: "11111 00001 00010 00100 01000 01000 01000",
  8: "01110 10001 10001 01110 10001 10001 01110",
  9: "01110 10001 10001 01111 00001 00010 01100",
  ":": "0 0 1 0 1 0 0",
};

/** A dot matrix for "HH:MM" or "HH:MM:SS". Returns the SVG and a function that shows a text on it. */
export function dotMatrix(length) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  const cells = [];
  let x = 0;
  for (let i = 0; i < length; i++) {
    const colon = i % 3 === 2;
    const width = colon ? 1 : 5;
    const cell = [];
    for (let row = 0; row < 7; row++) {
      for (let column = 0; column < width; column++) {
        const circle = document.createElementNS(svg.namespaceURI, "circle");
        circle.setAttribute("cx", x + column + 0.5);
        circle.setAttribute("cy", row + 0.5);
        circle.setAttribute("r", 0.42);
        if (colon || i > 5) circle.classList.add("red");
        cell.push(circle);
      }
    }
    svg.append(...cell);
    cells.push(cell);
    x += width + 1;
  }
  svg.setAttribute("viewBox", `0 0 ${x - 1} 7`);
  svg.setAttribute("class", "dots");
  svg.setAttribute("role", "img");
  const show = (text) => {
    svg.setAttribute("aria-label", text);
    cells.forEach((cell, i) => {
      const bits = GLYPHS[text[i]].replaceAll(" ", "");
      cell.forEach((circle, j) => circle.classList.toggle("on", bits[j] === "1"));
    });
  };
  return { svg, show };
}
