import { THEMES, dotDay } from "./themes.js";

const WEEKDAYS = ["일", "월", "화", "수", "목", "금", "토"];

function element(tag, className, ...children) {
  const el = document.createElement(tag);
  if (className) el.className = className;
  el.append(...children);
  return el;
}

function weekendClass(weekday) {
  return { 0: " sun", 6: " sat" }[weekday] ?? "";
}

function monthCells({ year, month, day }, firstWeekday) {
  const names = WEEKDAYS.map((_, i) => {
    const weekday = (firstWeekday + i) % 7;
    return element("div", `name${weekendClass(weekday)}`, WEEKDAYS[weekday]);
  });
  // UTC, so that no time zone or daylight saving change can shift a date.
  const startsOn = new Date(Date.UTC(year, month - 1, 1)).getUTCDay();
  const length = new Date(Date.UTC(year, month, 0)).getUTCDate();
  const dates = Array.from({ length }, (_, i) => {
    const cell = element("div", `date${weekendClass((startsOn + i) % 7)}`, String(i + 1));
    if (i + 1 === day) {
      cell.classList.add("now");
      cell.setAttribute("aria-current", "date");
    }
    return cell;
  });
  dates[0].style.gridColumnStart = ((startsOn - firstWeekday + 7) % 7) + 1;
  return [...names, ...dates];
}

export default class MonthCalendar extends HTMLElement {
  #timer;

  connectedCallback() {
    const { weekStart, titleFont, gridFont } = this.settings;
    const name = Object.hasOwn(THEMES, this.settings.theme) ? this.settings.theme : "basic";
    const theme = THEMES[name];
    const firstWeekday = weekStart === "monday" ? 1 : 0;
    const format = new Intl.DateTimeFormat("en-US", {
      timeZone: this.pluginSettings.timeZone || undefined,
      year: "numeric",
      month: "numeric",
      day: "numeric",
    });

    const title = element("div", "title");
    const day = element("div", "day");
    const weekday = element("div", "weekday");
    const side = element("div", "side", title, day, weekday);
    const grid = element("div", "grid");
    const parts = [side, grid];
    const face = element("div", "face", ...(name === "fluent" ? [element("div", "card", ...parts)] : parts));

    const pick = (chosen) => `var(--nb-font-${chosen === "body" ? theme.font : chosen})`;
    side.style.fontFamily = pick(titleFont);
    grid.style.fontFamily = pick(gridFont);

    const root = this.shadowRoot ?? this.attachShadow({ mode: "open" });
    root.replaceChildren(element("style", "", theme.css), face);

    let shown;
    // Checked every minute rather than once at midnight: a Pi has no clock of its own,
    // so the date can jump when it gets the time from the network after starting.
    const tick = () => {
      const now = new Date();
      const text = format.format(now);
      if (text !== shown) {
        shown = text;
        const [month, date, year] = text.split("/").map(Number);
        title.textContent = `${year}년 ${month}월`;
        day.replaceChildren(name === "dot" ? dotDay(date) : String(date));
        weekday.textContent = `${WEEKDAYS[new Date(Date.UTC(year, month - 1, date)).getUTCDay()]}요일`;
        grid.replaceChildren(...monthCells({ year, month, day: date }, firstWeekday));
      }
      this.#timer = setTimeout(tick, 60_000 - (now.getTime() % 60_000));
    };
    tick();
  }

  disconnectedCallback() {
    clearTimeout(this.#timer);
  }
}
