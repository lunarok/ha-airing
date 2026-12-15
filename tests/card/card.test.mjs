// Rendering tests of the Lovelace card on fixed data:
// node --test tests/card/*.test.mjs
import assert from "node:assert/strict";
import { test } from "node:test";

import {
  formatDuration,
  journalSummary,
  renderCard,
  selectRooms,
  timelineSegments,
} from "../../custom_components/airing/frontend/airing-card.js";
import { DATA, NOW } from "./fixtures.mjs";

const EN = { lang: "en", now: NOW, timeZone: "UTC" };
const FR = { lang: "fr", now: NOW, timeZone: "UTC" };

function tile(html, roomId) {
  const start = html.indexOf(`data-room-id="${roomId}"`);
  assert.ok(start > 0, `tile ${roomId} rendered`);
  const next = html.indexOf('<div class="tile', start);
  return html.slice(start, next > 0 ? next : html.indexOf('<div class="journal', start));
}

test("one tile per room, in the configured order", () => {
  const rooms = selectRooms(DATA, { rooms: ["landing", "Bedroom", "unknown"] });
  assert.deepEqual(
    rooms.map((r) => r.id),
    ["landing", "bedroom"],
  );
  assert.equal(selectRooms(DATA, {}).length, 3);
});

test("automatic opening with position, closing time and Close button", () => {
  const html = renderCard(DATA, {}, EN);
  const bedroom = tile(html, "bedroom");
  assert.match(bedroom, /Opened automatically at 40 % to dry, closes at 14:10/);
  assert.match(bedroom, /data-action="close"/);
  assert.doesNotMatch(bedroom, /data-action="open"/);
  assert.match(bedroom, /<option value="automatic" selected>Automatic<\/option>/);
  assert.match(bedroom, /Open for 20 min/);
});

test("room without humidity shows no humidity values", () => {
  const html = renderCard(DATA, {}, EN);
  const landing = tile(html, "landing");
  assert.match(landing, /26.3 °C/);
  assert.doesNotMatch(landing, /Humidity|g\/m³|Excess/);
  assert.match(landing, /Open to cool/);
  assert.match(landing, /data-action="ok"/);
  assert.match(landing, /data-action="open"/);
  const bedroom = tile(html, "bedroom");
  assert.match(bedroom, /Absolute humidity/);
});

test("room without motorized window has no mode selector; names are escaped", () => {
  const html = renderCard(DATA, {}, EN);
  const living = tile(html, "living");
  assert.doesNotMatch(living, /<select/);
  assert.match(living, /Living room &lt;b&gt;/);
  assert.match(living, /Not followed/);
});

test("house banner: forgotten window and switches", () => {
  const html = renderCard(DATA, {}, EN);
  assert.match(html, /Forgotten: Kitchen window \(rain\)/);
  assert.match(html, /data-toggle="switch.airing_night_cooling"/);
  assert.match(html, /data-toggle="switch.airing_suspend_notifications"/);
  const hidden = renderCard(DATA, { show_house: false }, EN);
  assert.doesNotMatch(hidden, /class="house"/);
});

test("house banner: one chip per forgotten reason, with its icon", () => {
  const data = {
    ...DATA,
    house: {
      ...DATA.house,
      forgotten: [
        { name: "Kitchen window", reason: "rain" },
        { name: "Bedroom window", reason: "heat" },
      ],
    },
  };
  const html = renderCard(data, {}, EN);
  assert.match(html, /mdi:weather-pouring.*Forgotten: Kitchen window \(rain\)/s);
  assert.match(html, /mdi:sun-thermometer"><\/ha-icon><span>Forgotten: Bedroom window \(heat\)/);
  const fr = renderCard(data, {}, { ...EN, lang: "fr" });
  assert.match(fr, /Bedroom window \(chaleur\)/);
});

test("today's journal marks automatic openings", () => {
  const rooms = selectRooms(DATA, {});
  const segments = timelineSegments(DATA, rooms, NOW);
  const kinds = (id) => segments[id].map((s) => s.kind).sort();
  assert.deepEqual(kinds("bedroom"), ["automatic", "automatic"]); // journal + ongoing
  assert.deepEqual(kinds("landing"), ["missed", "opening", "opportunity"]);
  const html = renderCard(DATA, {}, EN);
  assert.match(html, /<span class="badge auto">auto<\/span>/);
  assert.match(html, /12.8 → 10.9 g\/m³/);
  assert.match(html, /25.5 → 25.1 °C/);
  assert.equal(
    journalSummary("en", DATA.journal.entries, rooms),
    "2 opening(s), 1 useful · 1 automatic · 1 missed opportunity(ies)",
  );
  assert.doesNotMatch(renderCard(DATA, { show_journal: false }, EN), /class="journal"/);
});

test("French texts and number format", () => {
  const html = renderCard(DATA, {}, FR);
  assert.match(html, /Ouverte automatiquement à 40 % pour assécher, fermeture prévue à 14:10/);
  assert.match(html, /Ouvrir pour rafraîchir/);
  assert.match(html, />Fermer</);
  assert.match(html, />Ouvrir</);
  assert.match(html, /12,1 g\/m³/);
  assert.match(html, /Aération/);
  assert.equal(formatDuration("fr", 75), "1 h 15");
});

test("loading and not loaded", () => {
  assert.match(renderCard(null, {}, EN), /Loading/);
  assert.match(renderCard({ loaded: false }, {}, FR), /Airing n&#39;est pas chargé/);
});

test("room with CO2 shows its value and the advice to renew the air", () => {
  const room = {
    ...DATA.rooms[1],
    id: "kids",
    name: "Kids room",
    has_co2: true,
    co2: 1350,
    advice: "open_to_ventilate",
    opportunity: true,
    reasons: ["co2"],
    reason_text: "renouveler l'air (CO2 1350 ppm)",
  };
  const data = { ...DATA, rooms: [room] };
  const fr = tile(renderCard(data, {}, FR), "kids");
  // French groups thousands with a narrow no-break space.
  assert.match(fr, /CO2<\/span><span>1\s350 ppm/);
  assert.match(fr, /class="advice co2">Ouvrir pour renouveler l&#39;air/);
  assert.match(fr, /renouveler l&#39;air \(CO2 1350 ppm\)/);
  const en = tile(renderCard(data, {}, EN), "kids");
  assert.match(en, /Open to renew the air/);
  // Rooms without CO2 show no CO2 value.
  assert.doesNotMatch(tile(renderCard(DATA, {}, EN), "landing"), /ppm/);
});
