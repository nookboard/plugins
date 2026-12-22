// The clock plugin's themes, applied to a month. Keep the colors in step with clock/ui/themes.js.
// Each theme is a stylesheet over the same markup, except "dot", which also draws today's digits.

// Everything is drawn on a 100u wide, 66.7u high canvas that fits any widget size.
// The core styles the element from outside, so taking over its layout needs !important.
const BASE = `
  * { box-sizing: border-box; }
  :host {
    --u: min(1cqi, 1.5cqb);
    container-type: size !important;
    display: block !important;
    overflow: hidden;
  }
  .face { height: 100%; padding: calc(4 * var(--u)); background: var(--back); color: var(--ink); text-align: center; }
  .side { white-space: nowrap; }
  .title, .weekday { font-size: calc(5.4 * var(--u)); line-height: 1.3; }
  .day { font-variant-numeric: tabular-nums; line-height: 1; }
  .grid {
    display: grid;
    grid-template-columns: repeat(7, minmax(0, 1fr));
    grid-template-rows: auto;
    grid-auto-rows: minmax(0, 1fr);
    place-items: center;
    min-width: 0;
    min-height: 0;
    font-size: calc(4.4 * var(--u));
    font-variant-numeric: tabular-nums;
    line-height: 1;
  }
  .name { padding-bottom: calc(1.2 * var(--u)); color: var(--quiet); font-size: calc(3.6 * var(--u)); }
  .sun { color: var(--sun); }
  .sat { color: var(--sat); }
  .date { display: grid; place-content: center; width: calc(7.2 * var(--u)); height: calc(7.2 * var(--u)); border-radius: 50%; }
  .now { background: var(--accent); color: var(--on-accent); font-weight: 700; }
`;

// The month above the grid, for themes that do not show today's date large.
const STACKED = `
  .day { display: none; }
  .side { display: flex; align-items: baseline; justify-content: space-between; padding: 0 calc(2.5 * var(--u)) calc(1.5 * var(--u)); }
`;

// Today's date large on the left, the grid on the right.
const SPLIT = `
  .face { display: grid; grid-template: minmax(0, 1fr) / calc(33 * var(--u)) minmax(0, 1fr); gap: calc(3 * var(--u)); }
  .side { display: grid; align-content: center; justify-items: center; }
`;

const basic = `${STACKED}
  :host {
    --back: transparent; --ink: var(--nb-fg); --quiet: var(--nb-muted);
    --accent: var(--nb-fg); --on-accent: var(--nb-bg); --sun: #ff8a80; --sat: #8ab8ff;
  }
  .face { display: grid; grid-template-rows: auto minmax(0, 1fr); }
  .title { font-weight: 600; }
  .weekday { color: var(--quiet); font-size: calc(4.4 * var(--u)); }
`;

const standby = `${SPLIT}
  :host { --back: #000; --ink: #fff; --quiet: #a1a1a6; --accent: #ff9f0a; --on-accent: #000; --sun: #ff6961; --sat: #64a8ff; }
  .title, .weekday { font-weight: 600; }
  .title { color: var(--quiet); font-size: calc(4.4 * var(--u)); }
  .day { color: var(--accent); font-size: calc(26 * var(--u)); font-weight: 700; letter-spacing: -.03em; }
  .grid { font-weight: 600; }
`;

const material = `${SPLIT}
  :host { --back: #f5fafb; --ink: #051f23; --quiet: #3f484a; --accent: #006876; --on-accent: #fff; --sun: #ba1a1a; --sat: #2f4b9b; }
  .face { gap: calc(2.5 * var(--u)); }
  .side, .grid { border-radius: calc(6 * var(--u)); }
  .side { background: #9eeffd; }
  .title, .weekday { font-weight: 700; }
  .title { font-size: calc(4.4 * var(--u)); }
  .day { color: #006876; font-size: calc(24 * var(--u)); font-weight: 800; }
  .grid { padding: calc(3 * var(--u)) calc(2 * var(--u)) calc(2 * var(--u)); background: #cde7ec; font-weight: 700; }
`;

const fluent = `${STACKED}
  :host {
    --back: linear-gradient(135deg, #b4d6fa, #d9d2f3); --ink: #242424; --quiet: #616161;
    --accent: #0f6cbd; --on-accent: #fff; --sun: #c50f1f; --sat: #0f6cbd;
  }
  .card {
    display: grid;
    grid-template-rows: auto minmax(0, 1fr);
    height: 100%;
    padding: calc(2 * var(--u)) calc(3 * var(--u)) calc(1 * var(--u));
    border-radius: calc(2.4 * var(--u));
    background: #fff;
    box-shadow: 0 calc(.8 * var(--u)) calc(2 * var(--u)) rgb(0 0 0 / .14);
  }
  .side { margin-bottom: calc(1.2 * var(--u)); border-bottom: 1px solid #d1d1d1; }
  .title { color: var(--accent); font-weight: 600; }
  .weekday { font-size: calc(4.4 * var(--u)); }
  .date { width: calc(6.6 * var(--u)); height: calc(6.6 * var(--u)); }
`;

const dot = `${SPLIT}
  :host { --back: #000; --ink: #fff; --quiet: #a3a3a3; --accent: #ff4538; --on-accent: #000; --sun: #ff7a70; --sat: #a3a3a3; }
  .side { gap: calc(4 * var(--u)); justify-items: start; }
  .title { color: var(--quiet); font-size: calc(4.4 * var(--u)); }
  .day { width: 88%; }
  .weekday { color: var(--accent); }
  .dots { display: block; width: 100%; fill: #262626; }
  .dots .on { fill: var(--ink); }
`;

const flip = `${SPLIT}
  :host { --back: #f2b632; --ink: #1d1b16; --quiet: #3d3414; --accent: #1d1b16; --on-accent: #f7f5ef; --sun: #8f1408; --sat: #123f8c; }
  .side { gap: calc(2.5 * var(--u)); }
  .title, .weekday, .grid { font-weight: 700; }
  .title { font-size: calc(4.4 * var(--u)); }
  .day {
    position: relative;
    width: 100%;
    border-radius: calc(2.5 * var(--u));
    background: linear-gradient(#2b2924 50%, #1d1b16 50%);
    color: #f7f5ef;
    font-size: calc(24 * var(--u));
    font-weight: 700;
    line-height: calc(35 * var(--u));
  }
  .day::after {
    content: "";
    position: absolute;
    inset: calc(50% - .4 * var(--u)) 0 auto;
    height: calc(.8 * var(--u));
    background: #0b0a08;
  }
  .date { border-radius: calc(1.4 * var(--u)); }
`;

/** font replaces the default font, not one the user picked. */
export const THEMES = {
  basic: { css: BASE + basic, font: "body" },
  standby: { css: BASE + standby, font: "body" },
  material: { css: BASE + material, font: "square" },
  fluent: { css: BASE + fluent, font: "body" },
  dot: { css: BASE + dot, font: "tech" },
  flip: { css: BASE + flip, font: "tech" },
};

const GLYPHS = [
  "01110 10001 10011 10101 11001 10001 01110",
  "00100 01100 00100 00100 00100 00100 01110",
  "01110 10001 00001 00010 00100 01000 11111",
  "11111 00010 00100 00010 00001 10001 01110",
  "00010 00110 01010 10010 11111 00010 00010",
  "11111 10000 11110 00001 00001 10001 01110",
  "00110 01000 10000 11110 10001 10001 01110",
  "11111 00001 00010 00100 01000 01000 01000",
  "01110 10001 10001 01110 10001 10001 01110",
  "01110 10001 10001 01111 00001 00010 01100",
];

/** Draws a day of the month as two dot matrix digits. */
export function dotDay(day) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 11 7");
  svg.setAttribute("class", "dots");
  svg.setAttribute("role", "img");
  svg.setAttribute("aria-label", day);
  [...String(day).padStart(2, "0")].forEach((digit, i) => {
    [...GLYPHS[digit].replaceAll(" ", "")].forEach((bit, j) => {
      const circle = document.createElementNS(svg.namespaceURI, "circle");
      circle.setAttribute("cx", i * 6 + (j % 5) + 0.5);
      circle.setAttribute("cy", Math.floor(j / 5) + 0.5);
      circle.setAttribute("r", 0.42);
      if (bit === "1") circle.classList.add("on");
      svg.append(circle);
    });
  });
  return svg;
}
