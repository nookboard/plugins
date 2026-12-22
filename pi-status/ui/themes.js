// The clock plugin's themes, applied to a few readings. Keep the colors in step with clock/ui/themes.js.
// Each theme is a stylesheet over the same markup, except "dot", which also draws the temperature.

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
  .face { display: grid; place-content: center; height: 100%; background: var(--back); color: var(--ink); }
  .card {
    display: grid;
    grid-template: minmax(0, 1fr) auto / calc(33 * var(--u)) minmax(0, 1fr);
    gap: calc(2 * var(--u)) calc(5 * var(--u));
    width: calc(100 * var(--u));
    height: calc(66.6 * var(--u));
    padding: calc(5 * var(--u));
  }
  .side { display: grid; align-content: center; justify-items: center; gap: calc(2 * var(--u)); min-width: 0; }
  .side .label { font-size: calc(5 * var(--u)); }
  .degrees {
    position: relative;
    margin-right: calc(3 * var(--u));
    font-size: calc(21 * var(--u));
    font-variant-numeric: tabular-nums;
    font-weight: 700;
    line-height: 1;
    letter-spacing: -.03em;
  }
  .unit { position: absolute; left: 100%; top: 0; font-size: .5em; }
  .meters { display: grid; grid-template-columns: minmax(0, 1fr); align-content: space-evenly; min-width: 0; }
  .meter { display: grid; grid-template-columns: auto 1fr; align-items: baseline; row-gap: calc(1.4 * var(--u)); white-space: nowrap; }
  .meter .label, .value { font-size: calc(4.6 * var(--u)); line-height: 1.2; }
  .label { color: var(--quiet); }
  .value { font-variant-numeric: tabular-nums; font-weight: 600; text-align: right; }
  .track { grid-column: 1 / -1; height: calc(2.6 * var(--u)); border-radius: calc(1.3 * var(--u)); background: var(--track); overflow: hidden; }
  .fill { height: 100%; border-radius: inherit; background: var(--accent); }
  .high .degrees, .high .value { color: var(--alarm); }
  .high .fill { background: var(--alarm); }
  .note {
    grid-column: 1 / -1;
    color: var(--quiet);
    font-size: calc(4.4 * var(--u));
    line-height: 1.3;
    text-align: center;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .problem { color: var(--alarm); font-weight: 700; }
  .old .side, .old .meters { opacity: .45; }
`;

const basic = `
  :host {
    --back: transparent; --ink: var(--nb-fg); --quiet: var(--nb-muted);
    --accent: var(--nb-fg); --track: rgb(127 127 127 / .3); --alarm: #ff8a80;
  }
  .degrees { font-weight: 600; }
`;

const standby = `
  :host { --back: #000; --ink: #fff; --quiet: #a1a1a6; --accent: #ff9f0a; --track: #2c2c2e; --alarm: #ff6961; }
  .degrees { color: var(--accent); }
  .label, .note { font-weight: 600; }
`;

const material = `
  :host { --back: #f5fafb; --ink: #051f23; --quiet: #3f484a; --accent: #006876; --track: #a9ccd2; --alarm: #ba1a1a; }
  .card { column-gap: calc(2.5 * var(--u)); padding: calc(4 * var(--u)); }
  .side, .meters { border-radius: calc(6 * var(--u)); }
  .side { background: #9eeffd; }
  .meters { padding: 0 calc(4 * var(--u)); background: #cde7ec; }
  .degrees { color: var(--accent); font-weight: 800; }
  .label, .value, .note { font-weight: 700; }
`;

const fluent = `
  :host {
    --back: linear-gradient(135deg, #b4d6fa, #d9d2f3); --ink: #242424; --quiet: #616161;
    --accent: #0f6cbd; --track: #e0e0e0; --alarm: #c50f1f;
  }
  .card {
    width: calc(92 * var(--u));
    height: calc(58.6 * var(--u));
    padding: calc(4 * var(--u));
    column-gap: calc(3.5 * var(--u));
    border-radius: calc(2.4 * var(--u));
    background: #fff;
    box-shadow: 0 calc(.8 * var(--u)) calc(2 * var(--u)) rgb(0 0 0 / .14);
  }
  .degrees { color: var(--accent); font-weight: 600; }
  .note { padding-top: calc(2 * var(--u)); border-top: 1px solid #d1d1d1; }
`;

const dot = `
  :host { --back: #000; --ink: #fff; --quiet: #a3a3a3; --accent: #fff; --track: #262626; --alarm: #ff4538; }
  .side { justify-items: start; gap: calc(4 * var(--u)); }
  .degrees { width: 82%; margin: 0; }
  .unit { font-size: calc(10 * var(--u)); color: #ff4538; }
  .dots { display: block; width: 100%; fill: #262626; }
  .dots .on { fill: var(--ink); }
  .high .dots .on { fill: var(--alarm); }
  .track, .fill { border-radius: 0; }
  /* Cuts the bar into squares. */
  .track { -webkit-mask: repeating-linear-gradient(90deg, #000 0 calc(2 * var(--u)), transparent 0 calc(2.6 * var(--u))); }
`;

const flip = `
  :host { --back: #f2b632; --ink: #1d1b16; --quiet: #3d3414; --accent: #1d1b16; --track: #c99420; --alarm: #8f1408; }
  .label, .value, .note { font-weight: 700; }
  .degrees {
    width: 100%;
    margin: 0;
    border-radius: calc(2.5 * var(--u));
    background: linear-gradient(#2b2924 50%, #1d1b16 50%);
    color: #f7f5ef;
    line-height: calc(35 * var(--u));
    text-align: center;
  }
  .degrees::after {
    content: "";
    position: absolute;
    inset: calc(50% - .4 * var(--u)) 0 auto;
    height: calc(.8 * var(--u));
    background: #0b0a08;
  }
  .unit { left: auto; right: calc(1.5 * var(--u)); top: calc(1 * var(--u)); font-size: calc(9 * var(--u)); line-height: 1; }
  .high .degrees { color: #ff8a70; }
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

/** Draws a number below 100 as two dot matrix digits, or only unlit dots for null. */
export function dotNumber(number) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 11 7");
  svg.setAttribute("class", "dots");
  svg.setAttribute("role", "img");
  svg.setAttribute("aria-label", number ?? "–");
  const digits = number === null ? "00" : String(Math.min(99, Math.max(0, number))).padStart(2, "0");
  [...digits].forEach((digit, i) => {
    [...GLYPHS[digit].replaceAll(" ", "")].forEach((bit, j) => {
      const circle = document.createElementNS(svg.namespaceURI, "circle");
      circle.setAttribute("cx", i * 6 + (j % 5) + 0.5);
      circle.setAttribute("cy", Math.floor(j / 5) + 0.5);
      circle.setAttribute("r", 0.42);
      if (bit === "1" && number !== null) circle.classList.add("on");
      svg.append(circle);
    });
  });
  return svg;
}
