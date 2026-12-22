import { THEMES, dotNumber } from "./themes.js";

// A Pi slows itself down from 80 degrees.
const HOT = 80;
const FULL = 0.9;

function element(tag, className, ...children) {
  const el = document.createElement(tag);
  if (className) el.className = className;
  el.append(...children);
  return el;
}

function meter(label) {
  const value = element("span", "value");
  const fill = element("div", "fill");
  const el = element("div", "meter", element("span", "label", label), value, element("div", "track", fill));
  return {
    el,
    show(share, text) {
      value.textContent = text;
      fill.style.width = `${Math.min(1, share ?? 0) * 100}%`;
      el.classList.toggle("high", share >= FULL);
    },
  };
}

const gigabytes = (bytes) => (bytes / 2 ** 30).toFixed(bytes < 10 * 2 ** 30 ? 1 : 0);

function amount(usage) {
  return usage ? [usage.used / usage.total, `${gigabytes(usage.used)} / ${gigabytes(usage.total)}GB`] : [null, "–"];
}

function duration(seconds) {
  const minutes = Math.floor(seconds / 60);
  const hours = Math.floor(minutes / 60);
  const days = Math.floor(hours / 24);
  if (days) return `${days}일 ${hours % 24}시간`;
  return hours ? `${hours}시간 ${minutes % 60}분` : `${minutes}분`;
}

/** The line at the bottom, and whether it is about a problem. */
function note({ status, state, error }) {
  if (status === "error" || status === "setup") return [error, true];
  if (status === "stopped") return ["저장하면 표시됩니다", false]; // Only in the preview.
  if (!state) return ["불러오는 중", false];
  if (state.undervoltage) return ["전원 전압이 부족합니다", true];
  return [`켜진 지 ${duration(state.uptime)}`, false];
}

export default class PiStatus extends HTMLElement {
  #update = () => {};

  constructor() {
    super();
    this.addEventListener("nb-backend", () => this.#update());
  }

  connectedCallback() {
    const name = Object.hasOwn(THEMES, this.settings.theme) ? this.settings.theme : "basic";
    const theme = THEMES[name];
    const degrees = element("div", "degrees");
    const side = element("div", "side", element("div", "label", "온도"), degrees);
    const cpu = meter("CPU");
    const memory = meter("메모리");
    const disk = meter("저장 공간");
    const meters = element("div", "meters", cpu.el, memory.el, disk.el);
    const bottom = element("div", "note");
    const face = element("div", "face", element("div", "card", side, meters, bottom));
    face.style.fontFamily = `var(--nb-font-${this.settings.font === "body" ? theme.font : this.settings.font})`;

    const root = this.shadowRoot ?? this.attachShadow({ mode: "open" });
    root.replaceChildren(element("style", "", theme.css), face);

    this.#update = () => {
      const { state } = this.backend;
      const temperature = state?.temperature ?? null;
      const rounded = temperature === null ? null : Math.round(temperature);
      degrees.replaceChildren(
        name === "dot" ? dotNumber(rounded) : element("span", "", rounded === null ? "–" : String(rounded)),
        element("span", "unit", "°"),
      );
      side.classList.toggle("high", temperature >= HOT);
      cpu.show(state?.cpu, state ? `${Math.round(state.cpu * 100)}%` : "–");
      memory.show(...amount(state?.memory));
      disk.show(...amount(state?.disk));
      const [text, problem] = note(this.backend);
      bottom.textContent = text;
      bottom.classList.toggle("problem", problem);
      face.classList.toggle("old", Boolean(state) && this.backend.status !== "running");
    };
    this.#update();
  }
}
