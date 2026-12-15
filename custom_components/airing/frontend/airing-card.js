/**
 * Airing card for Home Assistant: one tile per room, a house banner and
 * today's journal. Served and loaded by the Airing integration; no Lovelace
 * resource to add. Data comes from the integration's websocket commands.
 *
 * Plain web components (no build step). The rendering functions are pure and
 * exported, so they are tested on fixed data without a browser.
 */

export const CARD_VERSION = "1.1.0";

const STRINGS = {
  en: {
    title: "Airing",
    not_loaded: "Airing is not loaded.",
    loading: "Loading…",
    no_rooms: "No room to show.",
    advice_open_to_dry: "Open to dry",
    advice_open_to_cool: "Open to cool",
    advice_open_to_ventilate: "Open to renew the air",
    advice_close: "You can close",
    advice_nothing: "Nothing to do",
    advice_unknown: "No data",
    open_since: "Open for {duration}",
    closed: "Closed",
    not_tracked: "Not followed",
    temperature: "Temperature",
    humidity: "Humidity",
    absolute_humidity: "Absolute humidity",
    excess: "Excess",
    outside: "outside",
    mode_label: "Motorized windows",
    mode_notify: "Notify",
    mode_automatic: "Automatic",
    mode_off: "Off",
    reason_dry: "dry",
    reason_cool: "cool",
    reason_co2: "renew the air",
    co2: "CO2",
    and: " and ",
    automatic_opening: "Opened automatically at {position} % to {reasons}",
    closes_at: "closes at {time}",
    no_close_time: "no closing time",
    ok: "Ok",
    open: "Open",
    close: "Close",
    rain: "Rain",
    no_rain: "No rain",
    gusts: "Gusts {value} km/h",
    outdoor: "Outside {temperature} °C",
    night: "Night",
    someone_home: "Someone home",
    nobody_home: "Nobody home",
    forgotten: "Forgotten: {windows}",
    forgotten_rain: "rain",
    forgotten_cold: "cold",
    forgotten_heat: "heat",
    night_cooling: "Night cooling",
    night_cooling_active: "Night cooling: {windows}",
    notifications: "Notifications",
    notifications_suspended: "Notifications suspended",
    safety_rain: "Windows kept closed: rain",
    safety_wind: "Windows kept closed: wind",
    journal: "Today",
    legend_opening: "Opening",
    legend_automatic: "Automatic",
    legend_opportunity: "Opportunity",
    legend_missed: "Missed",
    summary_nothing: "Nothing yet today.",
    summary_openings: "{count} opening(s), {useful} useful",
    summary_automatic: "{count} automatic",
    summary_missed: "{count} missed opportunity(ies)",
    useful: "useful",
    automatic_short: "auto",
    unit_minutes: "{minutes} min",
    unit_hours: "{hours} h {minutes}",
    editor_entry: "Airing entry (optional)",
    editor_title: "Title",
    editor_rooms: "Rooms (all when empty; drag to order)",
    editor_show_house: "Show the house banner",
    editor_show_journal: "Show today's journal",
    editor_compact: "Compact tiles",
    card_description: "When to air, why, and when to close, room by room.",
  },
  fr: {
    title: "Aération",
    not_loaded: "Airing n'est pas chargé.",
    loading: "Chargement…",
    no_rooms: "Aucune pièce à afficher.",
    advice_open_to_dry: "Ouvrir pour assécher",
    advice_open_to_cool: "Ouvrir pour rafraîchir",
    advice_open_to_ventilate: "Ouvrir pour renouveler l'air",
    advice_close: "Tu peux refermer",
    advice_nothing: "Rien à faire",
    advice_unknown: "Pas de données",
    open_since: "Ouverte depuis {duration}",
    closed: "Fermée",
    not_tracked: "Suivi coupé",
    temperature: "Température",
    humidity: "Humidité",
    absolute_humidity: "Humidité absolue",
    excess: "Excès",
    outside: "dehors",
    mode_label: "Fenêtres motorisées",
    mode_notify: "Notification",
    mode_automatic: "Automatique",
    mode_off: "Désactivé",
    reason_dry: "assécher",
    reason_cool: "rafraîchir",
    reason_co2: "renouveler l'air",
    co2: "CO2",
    and: " et ",
    automatic_opening: "Ouverte automatiquement à {position} % pour {reasons}",
    closes_at: "fermeture prévue à {time}",
    no_close_time: "sans heure de fermeture",
    ok: "Ok",
    open: "Ouvrir",
    close: "Fermer",
    rain: "Pluie",
    no_rain: "Pas de pluie",
    gusts: "Rafales {value} km/h",
    outdoor: "Dehors {temperature} °C",
    night: "Nuit",
    someone_home: "Quelqu'un à la maison",
    nobody_home: "Personne à la maison",
    forgotten: "Oubliées : {windows}",
    forgotten_rain: "pluie",
    forgotten_cold: "froid",
    forgotten_heat: "chaleur",
    night_cooling: "Rafraîchissement de nuit",
    night_cooling_active: "Rafraîchissement de nuit : {windows}",
    notifications: "Notifications",
    notifications_suspended: "Notifications suspendues",
    safety_rain: "Fenêtres gardées fermées : pluie",
    safety_wind: "Fenêtres gardées fermées : vent",
    journal: "Aujourd'hui",
    legend_opening: "Ouverture",
    legend_automatic: "Automatique",
    legend_opportunity: "Occasion",
    legend_missed: "Manquée",
    summary_nothing: "Rien pour l'instant aujourd'hui.",
    summary_openings: "{count} ouverture(s), dont {useful} utile(s)",
    summary_automatic: "{count} automatique(s)",
    summary_missed: "{count} occasion(s) manquée(s)",
    useful: "utile",
    automatic_short: "auto",
    unit_minutes: "{minutes} min",
    unit_hours: "{hours} h {minutes}",
    editor_entry: "Entrée Airing (facultatif)",
    editor_title: "Titre",
    editor_rooms: "Pièces (toutes si vide ; glisser pour l'ordre)",
    editor_show_house: "Afficher le bandeau maison",
    editor_show_journal: "Afficher le journal du jour",
    editor_compact: "Tuiles compactes",
    card_description: "Quand aérer, pourquoi, et quand refermer, pièce par pièce.",
  },
};

export const DEFAULT_CONFIG = {
  show_house: true,
  show_journal: true,
  compact: false,
};

// ---------------------------------------------------------------- helpers

export function language(lang) {
  return lang && String(lang).toLowerCase().startsWith("fr") ? "fr" : "en";
}

export function t(lang, key, values = {}) {
  const table = STRINGS[language(lang)];
  const template = table[key] ?? STRINGS.en[key] ?? key;
  return template.replace(/\{(\w+)\}/g, (_, name) =>
    values[name] === undefined || values[name] === null ? "?" : String(values[name]),
  );
}

export function escapeHtml(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

export function formatNumber(lang, value, digits = 1) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) {
    return "–";
  }
  return new Intl.NumberFormat(language(lang), {
    minimumFractionDigits: 0,
    maximumFractionDigits: digits,
  }).format(Number(value));
}

export function formatTime(lang, iso, timeZone) {
  if (!iso) return "–";
  const options = { hour: "2-digit", minute: "2-digit", hour12: false };
  if (timeZone) options.timeZone = timeZone;
  return new Intl.DateTimeFormat(language(lang), options).format(new Date(iso));
}

export function formatDuration(lang, minutes) {
  const total = Math.max(0, Math.round(minutes));
  if (total < 60) return t(lang, "unit_minutes", { minutes: total });
  const hours = Math.floor(total / 60);
  const rest = String(total % 60).padStart(2, "0");
  return t(lang, "unit_hours", { hours, minutes: rest });
}

function minutesBetween(startIso, end) {
  return (end.getTime() - new Date(startIso).getTime()) / 60000;
}

function reasonsText(lang, reasons) {
  return (reasons || []).map((r) => t(lang, `reason_${r}`)).join(t(lang, "and"));
}

/** Rooms to show, in the order of the card configuration. */
export function selectRooms(data, config) {
  const rooms = data?.rooms || [];
  const wanted = config?.rooms;
  if (!Array.isArray(wanted) || wanted.length === 0) return rooms;
  const result = [];
  for (const value of wanted) {
    const key = String(value).toLowerCase();
    const room = rooms.find((r) => r.id === value || r.name.toLowerCase() === key);
    if (room && !result.includes(room)) result.push(room);
  }
  return result;
}

// ---------------------------------------------------------------- tiles

const ADVICE_CLASS = {
  open_to_dry: "dry",
  open_to_cool: "cool",
  open_to_ventilate: "co2",
  close: "close",
  nothing: "ok",
};

function value(label, text) {
  return `<div class="value"><span class="label">${escapeHtml(label)}</span><span>${escapeHtml(text)}</span></div>`;
}

export function renderRoom(room, data, config, opts) {
  const lang = opts.lang;
  const now = opts.now;
  const outdoor = data.house || {};
  const advice = room.advice || "unknown";
  const adviceClass = ADVICE_CLASS[advice] || "unknown";
  const openText = room.is_open
    ? room.open_since
      ? t(lang, "open_since", {
          duration: formatDuration(lang, minutesBetween(room.open_since, now)),
        })
      : t(lang, "open_since", { duration: "?" })
    : t(lang, "closed");
  const icon = room.is_open ? "mdi:window-open-variant" : "mdi:window-closed-variant";
  const detail =
    advice === "close" ? room.close_text : room.opportunity ? room.reason_text : null;

  const values = [];
  if (!config.compact) {
    values.push(value(t(lang, "temperature"), `${formatNumber(lang, room.temperature)} °C`));
    if (room.has_humidity) {
      values.push(value(t(lang, "humidity"), `${formatNumber(lang, room.humidity, 0)} %`));
      values.push(
        value(
          t(lang, "absolute_humidity"),
          `${formatNumber(lang, room.absolute_humidity)} g/m³ (${formatNumber(
            lang,
            outdoor.outdoor_absolute_humidity,
          )} ${t(lang, "outside")})`,
        ),
      );
      values.push(value(t(lang, "excess"), `${formatNumber(lang, room.excess)} g/m³`));
    }
    if (room.has_co2) {
      values.push(value(t(lang, "co2"), `${formatNumber(lang, room.co2, 0)} ppm`));
    }
  }

  let automatic = "";
  if (room.automatic) {
    const auto = room.automatic;
    const closes = auto.closes_at
      ? t(lang, "closes_at", { time: formatTime(lang, auto.closes_at, opts.timeZone) })
      : t(lang, "no_close_time");
    automatic = `<div class="automatic"><ha-icon icon="mdi:robot-outline"></ha-icon><span>${escapeHtml(
      t(lang, "automatic_opening", {
        position: auto.position,
        reasons: reasonsText(lang, auto.reasons) || "–",
      }),
    )}, ${escapeHtml(closes)}</span></div>`;
  }

  let mode = "";
  if (room.covers) {
    const options = (data.window_modes || ["notify", "automatic", "off"])
      .map(
        (m) =>
          `<option value="${escapeHtml(m)}"${m === room.window_mode ? " selected" : ""}>${escapeHtml(
            t(lang, `mode_${m}`),
          )}</option>`,
      )
      .join("");
    mode = `<label class="mode"><span>${escapeHtml(t(lang, "mode_label"))}</span><select data-room="${escapeHtml(
      room.id,
    )}" aria-label="${escapeHtml(t(lang, "mode_label"))}">${options}</select></label>`;
  }

  const buttons = [];
  for (const action of ["ok", "open", "close"]) {
    if (room[`can_${action}`]) {
      buttons.push(
        `<button class="action ${action}" data-action="${action}" data-room="${escapeHtml(
          room.id,
        )}">${escapeHtml(t(lang, action))}</button>`,
      );
    }
  }

  return `<div class="tile${room.tracked ? "" : " untracked"}${room.is_open ? " is-open" : ""}" data-room-id="${escapeHtml(room.id)}">
  <div class="head">
    <ha-icon class="window" icon="${icon}"></ha-icon>
    <div class="name"><div class="title">${escapeHtml(room.name)}</div><div class="since">${escapeHtml(
      room.tracked ? openText : `${openText} · ${t(lang, "not_tracked")}`,
    )}</div></div>
  </div>
  <div class="advice ${adviceClass}">${escapeHtml(t(lang, `advice_${advice}`))}${
    detail ? `<span class="detail">${escapeHtml(detail)}</span>` : ""
  }</div>
  ${values.length ? `<div class="values">${values.join("")}</div>` : ""}
  ${automatic}
  ${mode}
  ${buttons.length ? `<div class="buttons">${buttons.join("")}</div>` : ""}
</div>`;
}

// ---------------------------------------------------------------- house

const FORGOTTEN_REASONS = ["rain", "cold", "heat"];
const FORGOTTEN_ICONS = {
  rain: "mdi:weather-pouring",
  cold: "mdi:snowflake-thermometer",
  heat: "mdi:sun-thermometer",
};

function chip(text, cls = "", icon = "", attrs = "") {
  const tag = attrs ? "button" : "span";
  return `<${tag} class="chip ${cls}"${attrs}>${
    icon ? `<ha-icon icon="${icon}"></ha-icon>` : ""
  }<span>${escapeHtml(text)}</span></${tag}>`;
}

export function renderHouse(data, opts) {
  const lang = opts.lang;
  const house = data.house || {};
  const chips = [];
  if (house.outdoor_temperature !== null && house.outdoor_temperature !== undefined) {
    chips.push(
      chip(
        t(lang, "outdoor", { temperature: formatNumber(lang, house.outdoor_temperature) }),
        "",
        "mdi:thermometer",
      ),
    );
  }
  chips.push(
    house.raining
      ? chip(t(lang, "rain"), "info", "mdi:weather-pouring")
      : chip(t(lang, "no_rain"), "", "mdi:weather-partly-cloudy"),
  );
  if (house.gust !== null && house.gust !== undefined) {
    chips.push(
      chip(
        t(lang, "gusts", { value: formatNumber(lang, house.gust, 0) }),
        house.safety === "wind" ? "warning" : "",
        "mdi:weather-windy",
      ),
    );
  }
  if (house.safety) {
    chips.push(chip(t(lang, `safety_${house.safety}`), "warning", "mdi:shield-alert-outline"));
  }
  if (house.night) chips.push(chip(t(lang, "night"), "", "mdi:weather-night"));
  chips.push(
    house.someone_home
      ? chip(t(lang, "someone_home"), "", "mdi:home-account")
      : chip(t(lang, "nobody_home"), "", "mdi:home-outline"),
  );
  // One chip per reason, with the icon of the reason.
  for (const reason of FORGOTTEN_REASONS) {
    const forgotten = (house.forgotten || []).filter((f) => f.reason === reason);
    if (!forgotten.length) continue;
    const windows = forgotten
      .map((f) => `${f.name} (${t(lang, `forgotten_${f.reason}`)})`)
      .join(", ");
    chips.push(chip(t(lang, "forgotten", { windows }), "error", FORGOTTEN_ICONS[reason]));
  }
  const cooling = house.night_cooling || {};
  if (cooling.active) {
    chips.push(
      chip(
        t(lang, "night_cooling_active", { windows: (cooling.windows || []).join(", ") || "–" }),
        "cool",
        "mdi:snowflake",
      ),
    );
  }
  const toggles = [];
  if (cooling.available && cooling.entity) {
    toggles.push(
      chip(
        t(lang, "night_cooling"),
        cooling.enabled ? "toggle on" : "toggle",
        cooling.enabled ? "mdi:snowflake" : "mdi:snowflake-off",
        ` data-toggle="${escapeHtml(cooling.entity)}" aria-pressed="${cooling.enabled}"`,
      ),
    );
  }
  if (house.suspend_entity) {
    const suspended = house.notifications_suspended;
    toggles.push(
      chip(
        t(lang, suspended ? "notifications_suspended" : "notifications"),
        suspended ? "toggle" : "toggle on",
        suspended ? "mdi:bell-off-outline" : "mdi:bell-outline",
        ` data-toggle="${escapeHtml(house.suspend_entity)}" aria-pressed="${!suspended}"`,
      ),
    );
  }
  return `<div class="house">${chips.join("")}${toggles.join("")}</div>`;
}

// ---------------------------------------------------------------- journal

/** Segments of the day's timeline, per room id, as fractions of the day. */
export function timelineSegments(data, rooms, now) {
  const journal = data.journal || {};
  const start = new Date(journal.day_start).getTime();
  const end = new Date(journal.day_end).getTime();
  const span = end - start;
  const nowMs = now.getTime();
  const position = (iso) => Math.min(1, Math.max(0, (new Date(iso).getTime() - start) / span));
  const result = {};
  for (const room of rooms) result[room.id] = [];
  const add = (roomId, kind, from, to, entry = null) => {
    if (!(roomId in result)) return;
    const left = position(from);
    const right = position(to);
    if (right <= 0 || left >= 1) return;
    result[roomId].push({ kind, left, width: Math.max(right - left, 0.004), entry, from, to });
  };
  for (const entry of journal.entries || []) {
    if (entry.type === "missed") add(entry.room_id, "missed", entry.start, entry.end, entry);
    else add(entry.room_id, entry.automatic ? "automatic" : "opening", entry.start, entry.end, entry);
  }
  const nowIso = new Date(nowMs).toISOString();
  for (const room of rooms) {
    if (room.opportunity && room.opportunity_since) {
      add(room.id, "opportunity", room.opportunity_since, nowIso);
    }
    if (room.is_open && room.open_since) {
      add(room.id, room.automatic ? "automatic" : "opening", room.open_since, nowIso);
    }
  }
  return result;
}

export function journalSummary(lang, entries, rooms) {
  const wanted = new Set(rooms.map((r) => r.id));
  const mine = (entries || []).filter((e) => wanted.has(e.room_id));
  const openings = mine.filter((e) => e.type === "opening");
  const missed = mine.filter((e) => e.type === "missed").length;
  const automatic = openings.filter((e) => e.automatic).length;
  const parts = [];
  if (openings.length) {
    parts.push(
      t(lang, "summary_openings", {
        count: openings.length,
        useful: openings.filter((e) => e.useful).length,
      }),
    );
  }
  if (automatic) parts.push(t(lang, "summary_automatic", { count: automatic }));
  if (missed) parts.push(t(lang, "summary_missed", { count: missed }));
  return parts.length ? parts.join(" · ") : t(lang, "summary_nothing");
}

function effect(lang, entry) {
  const ahBefore = entry.absolute_humidity_before;
  const ahAfter = entry.absolute_humidity_after;
  if (ahBefore !== null && ahBefore !== undefined && ahAfter !== null && ahAfter !== undefined) {
    return `${formatNumber(lang, ahBefore)} → ${formatNumber(lang, ahAfter)} g/m³`;
  }
  const tBefore = entry.temperature_before;
  const tAfter = entry.temperature_after;
  if (tBefore !== null && tBefore !== undefined && tAfter !== null && tAfter !== undefined) {
    return `${formatNumber(lang, tBefore)} → ${formatNumber(lang, tAfter)} °C`;
  }
  return "";
}

export function renderJournal(data, rooms, config, opts) {
  const lang = opts.lang;
  const now = opts.now;
  const journal = data.journal || {};
  const segments = timelineSegments(data, rooms, now);
  const start = new Date(journal.day_start).getTime();
  const end = new Date(journal.day_end).getTime();
  const nowLeft = Math.min(1, Math.max(0, (now.getTime() - start) / (end - start)));
  const pct = (v) => `${(v * 100).toFixed(2)}%`;

  const rows = rooms
    .map((room) => {
      const bars = (segments[room.id] || [])
        .map((s) => {
          const label = `${formatTime(lang, s.from, opts.timeZone)}–${formatTime(
            lang,
            s.to,
            opts.timeZone,
          )} · ${t(lang, `legend_${s.kind}`)}`;
          return `<div class="seg ${s.kind}${s.entry && s.entry.useful ? " useful" : ""}" style="left:${pct(
            s.left,
          )};width:${pct(s.width)}" title="${escapeHtml(label)}"></div>`;
        })
        .join("");
      return `<div class="row"><div class="room">${escapeHtml(room.name)}</div><div class="track">${bars}<div class="now" style="left:${pct(
        nowLeft,
      )}"></div></div></div>`;
    })
    .join("");

  const ticks = [0, 6, 12, 18, 24]
    .map((h) => `<span style="left:${pct(h / 24)}">${String(h).padStart(2, "0")}</span>`)
    .join("");
  const legend = ["opening", "automatic", "opportunity", "missed"]
    .map((k) => `<span class="key"><i class="seg ${k}"></i>${escapeHtml(t(lang, `legend_${k}`))}</span>`)
    .join("");

  const wanted = new Set(rooms.map((r) => r.id));
  const openings = (journal.entries || []).filter(
    (e) => e.type === "opening" && wanted.has(e.room_id),
  );
  let list = "";
  if (!config.compact && openings.length) {
    list = `<ul class="openings">${openings
      .slice(-8)
      .reverse()
      .map((e) => {
        const badges = [
          e.automatic ? `<span class="badge auto">${escapeHtml(t(lang, "automatic_short"))}</span>` : "",
          e.useful ? `<span class="badge useful">${escapeHtml(t(lang, "useful"))}</span>` : "",
        ].join("");
        const fx = effect(lang, e);
        return `<li><span class="time">${escapeHtml(
          formatTime(lang, e.start, opts.timeZone),
        )}</span> ${escapeHtml(e.room)} · ${escapeHtml(
          formatDuration(lang, e.duration_min),
        )}${fx ? ` · ${escapeHtml(fx)}` : ""} ${badges}</li>`;
      })
      .join("")}</ul>`;
  }

  return `<div class="journal">
  <div class="journal-head"><span class="journal-title">${escapeHtml(t(lang, "journal"))}</span><span class="summary">${escapeHtml(
    journalSummary(lang, journal.entries, rooms),
  )}</span></div>
  <div class="timeline">${rows}<div class="row"><div></div><div class="ticks">${ticks}</div></div></div>
  <div class="legend">${legend}</div>
  ${list}
</div>`;
}

// ---------------------------------------------------------------- card

export function renderCard(data, config, opts) {
  const cfg = { ...DEFAULT_CONFIG, ...(config || {}) };
  const lang = opts.lang;
  const title = cfg.title ?? t(lang, "title");
  let body;
  if (!data) {
    body = `<div class="message">${escapeHtml(t(lang, "loading"))}</div>`;
  } else if (data.loaded === false) {
    body = `<div class="message">${escapeHtml(t(lang, "not_loaded"))}</div>`;
  } else {
    const rooms = selectRooms(data, cfg);
    const parts = [];
    if (cfg.show_house) parts.push(renderHouse(data, opts));
    parts.push(
      rooms.length
        ? `<div class="tiles${cfg.compact ? " compact" : ""}">${rooms
            .map((room) => renderRoom(room, data, cfg, opts))
            .join("")}</div>`
        : `<div class="message">${escapeHtml(t(lang, "no_rooms"))}</div>`,
    );
    if (cfg.show_journal && rooms.length) parts.push(renderJournal(data, rooms, cfg, opts));
    body = parts.join("");
  }
  return `<ha-card>${title ? `<h1 class="card-header">${escapeHtml(title)}</h1>` : ""}<div class="content">${body}</div></ha-card>`;
}

export const STYLES = `
:host { display: block; }
ha-card { overflow: hidden; }
.card-header { margin: 0; padding: 12px 16px 0; font-size: var(--ha-card-header-font-size, 1.5rem); font-weight: 400; color: var(--ha-card-header-color, var(--primary-text-color)); }
.content { color: var(--primary-text-color); padding: 12px 16px 16px; display: flex; flex-direction: column; gap: 12px; }
.message { color: var(--secondary-text-color); }
ha-icon { --mdc-icon-size: 18px; }
.house { display: flex; flex-wrap: wrap; gap: 6px; }
.chip { display: inline-flex; align-items: center; gap: 4px; padding: 3px 10px; border-radius: 14px; font: inherit; font-size: 0.85rem; background: var(--secondary-background-color); color: var(--primary-text-color); border: 1px solid transparent; }
button.chip { cursor: pointer; border-color: var(--divider-color); background: transparent; }
.chip.toggle.on { border-color: var(--primary-color); color: var(--primary-color); }
.chip.info { background: rgba(var(--rgb-info-color, 3, 155, 229), 0.15); }
.chip.cool { background: rgba(var(--rgb-info-color, 3, 155, 229), 0.15); }
.chip.warning { background: rgba(var(--rgb-warning-color, 255, 166, 0), 0.2); }
.chip.error { background: var(--error-color, #db4437); color: var(--text-primary-color, #fff); }
.tiles { display: grid; grid-template-columns: repeat(auto-fill, minmax(230px, 1fr)); gap: 10px; }
.tile { border: 1px solid var(--divider-color); border-radius: var(--ha-card-border-radius, 12px); padding: 10px 12px; display: flex; flex-direction: column; gap: 8px; }
.tile.untracked { opacity: 0.6; }
.tile.is-open .window { color: var(--warning-color, #ffa600); }
.head { display: flex; gap: 10px; align-items: center; }
.head .window { --mdc-icon-size: 26px; color: var(--secondary-text-color); }
.title { font-weight: 500; }
.since { font-size: 0.8rem; color: var(--secondary-text-color); }
.advice { border-radius: 8px; padding: 6px 8px; font-weight: 500; display: flex; flex-direction: column; gap: 2px; background: var(--secondary-background-color); }
.advice .detail { font-weight: 400; font-size: 0.8rem; }
.advice.dry { background: rgba(var(--rgb-info-color, 3, 155, 229), 0.18); }
.advice.cool { background: rgba(0, 172, 193, 0.18); }
.advice.co2 { background: rgba(126, 87, 194, 0.18); }
.advice.close { background: rgba(var(--rgb-warning-color, 255, 166, 0), 0.22); }
.advice.ok { background: rgba(var(--rgb-success-color, 67, 160, 71), 0.16); }
.values { display: grid; grid-template-columns: 1fr; gap: 2px; font-size: 0.85rem; }
.value { display: flex; justify-content: space-between; gap: 8px; }
.value .label { color: var(--secondary-text-color); white-space: nowrap; }
.value span:last-child { text-align: right; }
.compact .tile { gap: 6px; }
.automatic { display: flex; gap: 6px; align-items: flex-start; font-size: 0.85rem; color: var(--primary-color); }
.mode { display: flex; justify-content: space-between; align-items: center; gap: 8px; font-size: 0.85rem; color: var(--secondary-text-color); }
.mode select { font: inherit; color: var(--primary-text-color); background: var(--card-background-color, var(--primary-background-color)); border: 1px solid var(--divider-color); border-radius: 6px; padding: 2px 4px; }
.buttons { display: flex; gap: 6px; flex-wrap: wrap; }
button.action { font: inherit; font-size: 0.85rem; cursor: pointer; border-radius: 16px; padding: 4px 14px; border: 1px solid var(--primary-color); background: transparent; color: var(--primary-color); }
button.action.open { background: var(--primary-color); color: var(--text-primary-color, #fff); }
button.action.close { border-color: var(--warning-color, #ffa600); color: var(--primary-text-color); }
button:disabled { opacity: 0.5; cursor: progress; }
.journal { display: flex; flex-direction: column; gap: 6px; }
.journal-head { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 6px; align-items: baseline; }
.journal-title { font-weight: 500; }
.summary { font-size: 0.85rem; color: var(--secondary-text-color); }
.timeline { display: flex; flex-direction: column; gap: 4px; }
.row { display: grid; grid-template-columns: minmax(70px, 22%) 1fr; gap: 8px; align-items: center; font-size: 0.8rem; }
.row .room { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.track { position: relative; height: 14px; border-radius: 4px; background: var(--secondary-background-color); }
.seg { position: absolute; top: 0; bottom: 0; border-radius: 3px; }
.seg.opening { background: var(--primary-color); }
.seg.automatic { background: repeating-linear-gradient(135deg, var(--primary-color) 0 4px, rgba(0, 172, 193, 0.9) 4px 8px); }
.seg.opportunity { background: repeating-linear-gradient(45deg, rgba(var(--rgb-info-color, 3, 155, 229), 0.45) 0 3px, transparent 3px 6px); }
.seg.missed { background: repeating-linear-gradient(45deg, var(--warning-color, #ffa600) 0 3px, rgba(255, 166, 0, 0.35) 3px 6px); }
.now { position: absolute; top: -2px; bottom: -2px; width: 2px; background: var(--error-color, #db4437); }
.ticks { position: relative; height: 14px; font-size: 0.7rem; color: var(--secondary-text-color); }
.ticks span { position: absolute; transform: translateX(-50%); }
.ticks span:first-child { transform: none; }
.ticks span:last-child { transform: translateX(-100%); }
.legend { display: flex; flex-wrap: wrap; gap: 10px; font-size: 0.75rem; color: var(--secondary-text-color); }
.legend .key { display: inline-flex; align-items: center; gap: 4px; }
.legend .seg { position: static; display: inline-block; width: 16px; height: 10px; }
.openings { margin: 0; padding: 0; list-style: none; font-size: 0.8rem; display: flex; flex-direction: column; gap: 2px; }
.openings .time { color: var(--secondary-text-color); font-variant-numeric: tabular-nums; }
.badge { font-size: 0.7rem; border-radius: 8px; padding: 0 6px; margin-left: 2px; }
.badge.auto { background: rgba(0, 172, 193, 0.2); }
.badge.useful { background: rgba(var(--rgb-success-color, 67, 160, 71), 0.2); }
`;

// ---------------------------------------------------------------- elements

const BaseElement = typeof HTMLElement === "undefined" ? class {} : HTMLElement;

export class AiringCard extends BaseElement {
  constructor() {
    super();
    this._config = { ...DEFAULT_CONFIG };
    this._data = null;
    this._unsub = null;
    this._subscribing = false;
    this._subscribedFor = null;
    this._timer = null;
    this._renderPending = false;
    // Server clock minus browser clock: durations follow the server.
    this._clockOffset = 0;
  }

  static getConfigElement() {
    return document.createElement("airing-card-editor");
  }

  static getStubConfig() {
    return {};
  }

  setConfig(config) {
    if (!config || typeof config !== "object") throw new Error("Invalid configuration");
    const changedEntry = (config.entry || null) !== (this._config.entry || null);
    this._config = { ...DEFAULT_CONFIG, ...config };
    if (changedEntry) this._unsubscribe();
    this._subscribe();
    this._render();
  }

  set hass(hass) {
    const first = !this._hass;
    this._hass = hass;
    this._subscribe();
    if (first) this._render();
  }

  get hass() {
    return this._hass;
  }

  getCardSize() {
    const rooms = this._data ? selectRooms(this._data, this._config).length : 2;
    return 2 + Math.ceil(rooms / 2) * 3 + (this._config.show_journal ? 3 : 0);
  }

  getGridOptions() {
    return { columns: 12, min_columns: 6 };
  }

  connectedCallback() {
    this._subscribe();
    this._timer = setInterval(() => this._render(), 60000);
  }

  disconnectedCallback() {
    this._unsubscribe();
    clearInterval(this._timer);
    this._timer = null;
  }

  get _lang() {
    return language(this._hass?.locale?.language || this._hass?.language);
  }

  async _subscribe() {
    if (!this._hass || !this.isConnected || this._subscribing) return;
    const key = `${this._config.entry || ""}|${this._lang}`;
    if (this._unsub && this._subscribedFor === key) return;
    this._unsubscribe();
    this._subscribing = true;
    const message = { type: "airing/subscribe", language: this._lang };
    if (this._config.entry) message.entry_id = this._config.entry;
    try {
      this._unsub = await this._hass.connection.subscribeMessage((data) => {
        this._data = data;
        if (data && data.now) this._clockOffset = new Date(data.now).getTime() - Date.now();
        this._render();
      }, message);
      this._subscribedFor = key;
    } catch (err) {
      this._data = { loaded: false };
      this._render();
    } finally {
      this._subscribing = false;
    }
  }

  _unsubscribe() {
    if (this._unsub) {
      const unsub = this._unsub;
      this._unsub = null;
      Promise.resolve(unsub()).catch(() => {});
    }
    this._subscribedFor = null;
  }

  _render() {
    if (!this.shadowRoot) {
      this.attachShadow({ mode: "open" });
      this.shadowRoot.addEventListener("click", (ev) => this._onClick(ev));
      this.shadowRoot.addEventListener("change", (ev) => this._onChange(ev));
    }
    // Do not replace a select while the user is choosing.
    const active = this.shadowRoot.activeElement;
    if (active && active.tagName === "SELECT") {
      if (!this._renderPending) {
        this._renderPending = true;
        active.addEventListener(
          "blur",
          () => {
            this._renderPending = false;
            this._render();
          },
          { once: true },
        );
      }
      return;
    }
    const opts = {
      lang: this._lang,
      now: new Date(Date.now() + this._clockOffset),
      timeZone:
        this._hass?.locale?.time_zone === "local" ? undefined : this._hass?.config?.time_zone,
    };
    this.shadowRoot.innerHTML = `<style>${STYLES}</style>${renderCard(this._data, this._config, opts)}`;
  }

  _toast(message) {
    this.dispatchEvent(
      new CustomEvent("hass-notification", {
        detail: { message },
        bubbles: true,
        composed: true,
      }),
    );
  }

  async _call(message, button) {
    if (this._config.entry) message.entry_id = this._config.entry;
    if (button) button.disabled = true;
    try {
      await this._hass.callWS(message);
    } catch (err) {
      this._toast(err?.message || String(err));
      if (button) button.disabled = false;
    }
  }

  _onClick(ev) {
    const target = ev.target.closest("button");
    if (!target || !this._hass) return;
    if (target.dataset.action) {
      this._call(
        { type: "airing/room_action", room_id: target.dataset.room, action: target.dataset.action },
        target,
      );
    } else if (target.dataset.toggle) {
      this._hass.callService("switch", "toggle", { entity_id: target.dataset.toggle });
    }
  }

  _onChange(ev) {
    const select = ev.target;
    if (select.tagName !== "SELECT" || !select.dataset.room) return;
    this._call({ type: "airing/set_window_mode", room_id: select.dataset.room, mode: select.value });
  }
}

export class AiringCardEditor extends BaseElement {
  constructor() {
    super();
    this._config = {};
    this._rooms = [];
    this._loaded = false;
  }

  setConfig(config) {
    this._config = { ...config };
    this._render();
  }

  set hass(hass) {
    this._hass = hass;
    if (!this._loaded) {
      this._loaded = true;
      const message = { type: "airing/card_data" };
      if (this._config.entry) message.entry_id = this._config.entry;
      hass
        .callWS(message)
        .then((data) => {
          this._rooms = (data.rooms || []).map((r) => ({ value: r.id, label: r.name }));
          this._render();
        })
        .catch(() => {});
    }
    if (this._form) this._form.hass = hass;
    else this._render();
  }

  get _lang() {
    return language(this._hass?.locale?.language || this._hass?.language);
  }

  _schema() {
    return [
      { name: "entry", selector: { config_entry: { integration: "airing" } } },
      { name: "title", selector: { text: {} } },
      {
        name: "rooms",
        selector: { select: { multiple: true, reorder: true, mode: "list", options: this._rooms } },
      },
      {
        type: "grid",
        name: "",
        schema: [
          { name: "show_house", selector: { boolean: {} } },
          { name: "show_journal", selector: { boolean: {} } },
          { name: "compact", selector: { boolean: {} } },
        ],
      },
    ];
  }

  _render() {
    if (!this._hass) return;
    if (!this._form) {
      this._form = document.createElement("ha-form");
      this._form.computeLabel = (schema) => t(this._lang, `editor_${schema.name}`);
      this._form.addEventListener("value-changed", (ev) => {
        const config = { ...ev.detail.value };
        for (const key of Object.keys(config)) {
          if (config[key] === "" || (Array.isArray(config[key]) && !config[key].length)) {
            delete config[key];
          }
        }
        this._config = config;
        this.dispatchEvent(
          new CustomEvent("config-changed", { detail: { config }, bubbles: true, composed: true }),
        );
      });
      this.appendChild(this._form);
    }
    this._form.hass = this._hass;
    this._form.schema = this._schema();
    this._form.data = { ...DEFAULT_CONFIG, ...this._config };
  }
}

if (typeof customElements !== "undefined") {
  if (!customElements.get("airing-card")) customElements.define("airing-card", AiringCard);
  if (!customElements.get("airing-card-editor")) {
    customElements.define("airing-card-editor", AiringCardEditor);
  }
  window.customCards = window.customCards || [];
  if (!window.customCards.some((c) => c.type === "airing-card")) {
    const lang = language(navigator.language);
    window.customCards.push({
      type: "airing-card",
      name: t(lang, "title"),
      description: t(lang, "card_description"),
      preview: true,
      documentationURL: "https://github.com/lunarok/ha-airing/blob/main/docs/en/card.md",
    });
  }
}
