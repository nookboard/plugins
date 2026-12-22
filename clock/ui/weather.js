// Current weather from Open-Meteo, shared by every clock that shows the same place.
const PLACES = {
  seoul: [37.57, 126.98],
  busan: [35.18, 129.08],
  incheon: [37.46, 126.71],
  daegu: [35.87, 128.6],
  daejeon: [36.35, 127.38],
  gwangju: [35.16, 126.85],
  ulsan: [35.54, 129.31],
  sejong: [36.48, 127.29],
  suwon: [37.26, 127.03],
  chuncheon: [37.88, 127.73],
  gangneung: [37.75, 128.88],
  cheongju: [36.64, 127.49],
  jeonju: [35.82, 127.15],
  jeju: [33.5, 126.53],
  tokyo: [35.68, 139.69],
  shanghai: [31.23, 121.47],
  london: [51.51, -0.13],
  paris: [48.85, 2.35],
  newyork: [40.71, -74.01],
  losangeles: [34.05, -118.24],
};
const REFRESH_MS = 15 * 60_000;
const RETRY_MS = 60_000;
const STALE_MS = 2 * 60 * 60_000;

const feeds = new Map();

/** Returns [latitude, longitude], or null when a custom place has no coordinates yet. */
export function coordinates({ weatherPlace, weatherLatitude, weatherLongitude }) {
  if (weatherPlace !== "custom") return PLACES[weatherPlace] ?? PLACES.seoul;
  const place = [weatherLatitude, weatherLongitude];
  return place.every(Number.isFinite) ? place : null;
}

async function load([latitude, longitude]) {
  const query = new URLSearchParams({
    latitude,
    longitude,
    current: "temperature_2m,weather_code,is_day",
    daily: "temperature_2m_max,temperature_2m_min",
    timezone: "auto",
    forecast_days: 1,
  });
  const response = await fetch(`https://api.open-meteo.com/v1/forecast?${query}`, {
    signal: AbortSignal.timeout(10_000),
  });
  if (!response.ok) throw new Error(`Open-Meteo: HTTP ${response.status}`);
  const { current, daily } = await response.json();
  const weather = {
    now: current.temperature_2m,
    high: daily.temperature_2m_max[0],
    low: daily.temperature_2m_min[0],
    ...condition(current.weather_code, current.is_day === 1),
  };
  if (![weather.now, weather.high, weather.low].every(Number.isFinite)) throw new Error("Open-Meteo: no temperature");
  return weather;
}

/** Calls listener with the weather, or null once it is too old to show. Returns a function that stops it. */
export function watchWeather(place, listener) {
  const key = place.join();
  let feed = feeds.get(key);
  if (!feed) feeds.set(key, (feed = { listeners: new Set(), weather: null, loadedAt: -Infinity, timer: 0, loading: false }));

  const refresh = async () => {
    feed.loading = true;
    try {
      feed.weather = await load(place);
      feed.loadedAt = Date.now();
    } catch (error) {
      console.warn(error);
      if (Date.now() - feed.loadedAt > STALE_MS) feed.weather = null;
    }
    feed.loading = false;
    for (const notify of feed.listeners) notify(feed.weather);
    schedule();
  };
  const schedule = () => {
    clearTimeout(feed.timer);
    if (!feed.listeners.size) return;
    const age = Date.now() - feed.loadedAt;
    feed.timer = setTimeout(refresh, age < REFRESH_MS ? REFRESH_MS - age : RETRY_MS);
  };

  feed.listeners.add(listener);
  const age = Date.now() - feed.loadedAt;
  if (feed.weather && age < STALE_MS) listener(feed.weather);
  if (!feed.loading) {
    if (age < REFRESH_MS) schedule();
    else refresh();
  }
  return () => {
    feed.listeners.delete(listener);
    if (!feed.listeners.size) clearTimeout(feed.timer);
  };
}

const CLOUD = '<path d="M7 19h10a4 4 0 0 0 .6-7.95A6 6 0 0 0 6.1 12.1 3.5 3.5 0 0 0 7 19Z"/>';
const HIGH_CLOUD = '<path d="M7 15h10a4 4 0 0 0 .6-7.95A6 6 0 0 0 6.1 8.1 3.5 3.5 0 0 0 7 15Z"/>';
const SUN = '<g class="accent"><circle cx="12" cy="12" r="4.2"/><path d="M12 2.5v2M12 19.5v2M2.5 12h2M19.5 12h2M5.3 5.3l1.4 1.4M17.3 17.3l1.4 1.4M5.3 18.7l1.4-1.4M17.3 6.7l1.4-1.4"/></g>';
const MOON = '<path class="accent" d="M19.5 14.5A8 8 0 0 1 9.5 4.5a8 8 0 1 0 10 10Z"/>';
const SMALL_SUN = '<path class="accent" d="M13.6 6.3a3.6 3.6 0 0 1 6 3.6M16.8 1.6v1.6M22.6 7.4H21M20.9 3.3l-1.2 1.2"/>';
const SMALL_MOON = '<path class="accent" d="M15 5.6a4.6 4.6 0 0 1 2.4-4 5 5 0 0 0 5 5.9 4.6 4.6 0 0 1-2 1.9"/>';
const ICONS = {
  clearDay: SUN,
  clearNight: MOON,
  partlyDay: SMALL_SUN + CLOUD,
  partlyNight: SMALL_MOON + CLOUD,
  cloudy: CLOUD,
  fog: HIGH_CLOUD + '<path d="M5 18.5h14M8 21.5h8"/>',
  rain: HIGH_CLOUD + '<path class="accent" d="M8.5 18l-1 3M12.5 18l-1 3M16.5 18l-1 3"/>',
  snow: HIGH_CLOUD + '<path class="accent" d="M8 18.5v.01M12 18.5v.01M16 18.5v.01M10 21.5v.01M14 21.5v.01" stroke-width="2.2"/>',
  storm: HIGH_CLOUD + '<path class="accent" d="M12.8 16.5l-2.6 3h3.2l-2.2 3"/>',
};

/** WMO weather codes, as listed in the Open-Meteo documentation. */
function condition(code, day) {
  if (code <= 1) return { label: "맑음", icon: day ? ICONS.clearDay : ICONS.clearNight };
  if (code === 2) return { label: "구름 조금", icon: day ? ICONS.partlyDay : ICONS.partlyNight };
  if (code === 3) return { label: "흐림", icon: ICONS.cloudy };
  if (code === 45 || code === 48) return { label: "안개", icon: ICONS.fog };
  if ((code >= 71 && code <= 77) || code === 85 || code === 86) return { label: "눈", icon: ICONS.snow };
  if (code >= 95) return { label: "뇌우", icon: ICONS.storm };
  if (code >= 51 && code <= 82) return { label: "비", icon: ICONS.rain };
  return { label: "", icon: ICONS.cloudy };
}
