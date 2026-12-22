import { THEMES, dotMatrix } from "./themes.js";
import { coordinates, watchWeather } from "./weather.js";

function element(tag, className, ...children) {
  const el = document.createElement(tag);
  if (className) el.className = className;
  el.append(...children);
  return el;
}

// Small displays redraw slowly, so leave text that did not change alone.
function setText(el, text) {
  if (el.textContent !== text) el.textContent = text;
}

export default class DigitalClock extends HTMLElement {
  #timer;
  #stopWeather;

  connectedCallback() {
    const { hour12, seconds, weather, timeFont, dateFont } = this.settings;
    const name = Object.hasOwn(THEMES, this.settings.theme) ? this.settings.theme : "basic";
    const theme = THEMES[name];
    const timeZone = this.pluginSettings.timeZone || undefined;
    const timeFormat = new Intl.DateTimeFormat("ko-KR", {
      timeZone,
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
      ...(hour12 ? { hour12: true } : { hourCycle: "h23" }),
    });
    const dateFormat = new Intl.DateTimeFormat("ko-KR", {
      timeZone,
      month: "long",
      day: "numeric",
      weekday: "long",
    });

    const ampm = element("span", "ampm");
    const hour = element("span", "h");
    const minute = element("span", "m");
    const second = element("span", "s");
    const matrix = name === "dot" ? dotMatrix(seconds ? 8 : 5) : null;
    const time = element("div", "time", ampm);
    if (matrix) time.append(matrix.svg);
    else time.append(hour, element("span", "c", ":"), minute, ...(seconds ? [element("span", "c", ":"), second] : []));
    const date = element("div", "date");
    const weatherBox = element("div", "weather");
    const parts = [time, date, weatherBox];
    const face = element("div", "face", ...(name === "fluent" ? [element("div", "card", ...parts)] : parts));
    face.classList.toggle("half", hour12);
    face.classList.toggle("long", seconds);
    face.classList.add("dry");

    const pick = (chosen, own) => `var(--nb-font-${chosen === "body" ? own : chosen})`;
    time.style.fontFamily = pick(timeFont, theme.timeFont);
    date.style.fontFamily = weatherBox.style.fontFamily = pick(dateFont, theme.dateFont);

    const style = element("style", "", theme.css);
    const root = this.shadowRoot ?? this.attachShadow({ mode: "open" });
    root.replaceChildren(style, face);

    let shown;
    const tick = () => {
      const now = new Date();
      const part = Object.fromEntries(timeFormat.formatToParts(now).map(({ type, value }) => [type, value]));
      setText(ampm, part.dayPeriod ?? "");
      if (matrix) {
        const text = [part.hour, part.minute, ...(seconds ? [part.second] : [])].join(":");
        if (text !== shown) matrix.show((shown = text));
      } else {
        setText(hour, part.hour);
        setText(minute, part.minute);
        setText(second, part.second);
      }
      setText(date, dateFormat.format(now));
      this.#timer = setTimeout(tick, 1000 - now.getMilliseconds());
    };
    tick();

    if (!weather) return;
    const place = coordinates(this.pluginSettings);
    if (place) {
      this.#stopWeather = watchWeather(place, (report) => {
        weatherBox.replaceChildren(...(report ? weatherParts(report) : []));
        face.classList.toggle("dry", !report);
      });
    } else {
      weatherBox.append(element("div", "hint", "공통 설정에서 날씨 지역의 위도와 경도를 입력하세요"));
      face.classList.remove("dry");
    }
  }

  disconnectedCallback() {
    clearTimeout(this.#timer);
    this.#stopWeather?.();
    this.#stopWeather = undefined;
  }
}

function weatherParts({ icon, label, now, high, low }) {
  const degrees = (value) => `${Math.round(value)}°`;
  const holder = document.createElement("template");
  holder.innerHTML = `<svg viewBox="0 0 24 24" role="img">${icon}</svg>`;
  const svg = holder.content.firstChild;
  svg.setAttribute("aria-label", label);
  return [
    svg,
    element("div", "now", degrees(now)),
    element("div", "range", element("span", "", `최고 ${degrees(high)}`), element("span", "", `최저 ${degrees(low)}`)),
    element("div", "credit", "Open-Meteo · CC\u00a0BY\u00a04.0"),
  ];
}
