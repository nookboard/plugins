export default class DigitalClock extends HTMLElement {
  #timer;

  connectedCallback() {
    const { hour12, seconds, timeFont, dateFont } = this.settings;
    const timeZone = this.pluginSettings.timeZone || undefined;
    const timeFormat = new Intl.DateTimeFormat("ko-KR", {
      timeZone,
      hour: "2-digit",
      minute: "2-digit",
      second: seconds ? "2-digit" : undefined,
      ...(hour12 ? { hour12: true } : { hourCycle: "h23" }),
    });
    const dateFormat = new Intl.DateTimeFormat("ko-KR", {
      timeZone,
      month: "long",
      day: "numeric",
      weekday: "long",
    });

    const size = 26 - (hour12 ? 10 : 0) - (seconds ? 7 : 0);
    const time = document.createElement("div");
    time.style.cssText = `font-family:var(--nb-font-${timeFont});font-size:${size}cqi;font-weight:600;line-height:1.1;font-variant-numeric:tabular-nums;white-space:nowrap`;
    const date = document.createElement("div");
    date.style.cssText = `font-family:var(--nb-font-${dateFont});font-size:6cqi;color:var(--nb-muted)`;
    this.replaceChildren(time, date);

    const tick = () => {
      const now = new Date();
      time.textContent = timeFormat.format(now);
      date.textContent = dateFormat.format(now);
      this.#timer = setTimeout(tick, 1000 - now.getMilliseconds());
    };
    tick();
  }

  disconnectedCallback() {
    clearTimeout(this.#timer);
  }
}
