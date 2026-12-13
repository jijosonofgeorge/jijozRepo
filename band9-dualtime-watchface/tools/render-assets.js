#!/usr/bin/env node
/*
 * Renders every image layer of the "Dual Time Pro" watch face for the Huawei Band 9
 * (194 x 368 px AMOLED) as transparent PNGs, ready to import into Huawei Theme Studio.
 *
 *   node tools/render-assets.js            -> writes ./assets and ./layout.json
 *   ACCENT=#7CFFB2 ACCENT2=#2BD9A0 node tools/render-assets.js   (other colour theme)
 *
 * Requires Node 18+ and Playwright (npm i playwright && npx playwright install chromium).
 * Uses the Inter font if installed (https://rsms.me/inter); falls back to system sans.
 */
const fs = require("fs");
const path = require("path");
const { chromium } = require("playwright");

const ROOT = path.resolve(__dirname, "..");
const OUT = path.join(ROOT, "assets");
const W = 194, H = 368;

const C = {
  accent: process.env.ACCENT || "#36D1DC",
  accent2: process.env.ACCENT2 || "#5B86E5",
  white: "#FFFFFF",
  muted: "#8A93A6",
  red: "#FF4D4F",
  yellow: "#FFC53D",
  green: "#52E07A",
  card: "#0F1218",
  tz2Card: "#0F1219", // flat, so the opaque dual-time digits blend in exactly
  cardLine: "#1C212C",
};
const FONT = `Inter, "Inter Display", system-ui, sans-serif`;

// Battery rule from the spec: 0-10 red, 11-20 yellow, 21-100 green.
const battColor = v => (v <= 10 ? C.red : v <= 20 ? C.yellow : C.green);

// ---------------------------------------------------------------- layout
// Every position is in watch pixels (origin top-left). Mirrors preview/index.html.
const LAYOUT = {
  device: "HUAWEI Band 9", resolution: [W, H], shape: "rounded-rectangle",
  elements: [
    { id: "background", type: "image", file: "background.png", x: 0, y: 0 },
    { id: "date_week", type: "weekday images (week/, 7 frames Mon..Sun)", dir: "week/", x: 12, y: 12 },
    { id: "date_day", type: "day of month, 2 digits", dir: "digits_date/", x: 37, y: 12, digitW: 8, h: 12 },
    { id: "date_month", type: "month images (month/, 12 frames Jan..Dec)", dir: "month/", x: 56, y: 12 },
    { id: "battery_chip", type: "Selected Res, Power Enum (22 slots)", dir: "battchip/", x: 132, y: 11, w: 52, h: 14, note: "01-11 = 0..100%, 12-22 = charging 0..100%. Red <10, yellow 10-19, green 20+." },
    { id: "battery_number", type: "Combined Res, battery %, right-aligned", dir: "digits_batt/", x: 174, y: 12, digitW: 6, h: 12, note: "X is the right edge (right-align)." },
    { id: "tz1_label", type: "time-zone / city name (zone 1 = phone/local time)", x: 12, y: 40, color: C.accent },
    { id: "tz1_hour", type: "hour (2 digits) image digits", dir: "digits_big/", x: 12, y: 52, digitW: 30, h: 52 },
    { id: "tz1_colon", type: "image (blinks if supported)", file: "digits_big/colon.png", x: 72, y: 52 },
    { id: "tz1_minute", type: "minute (2 digits) image digits", dir: "digits_big/", x: 86, y: 52, digitW: 30, h: 52 },
    { id: "tz1_second", type: "second (2 digits) image digits", dir: "digits_sec/", x: 150, y: 82, digitW: 12, h: 20 },
    { id: "tz1_ampm", type: "AM/PM image (12-h mode only)", dir: "ampm/", x: 150, y: 66 },
    { id: "second_bar", type: "second progress image list (60 frames)", dir: "secbar/", x: 12, y: 112, w: 170, h: 2 },
    { id: "tz2_label", type: "second time zone city name", x: 21, y: 137, color: C.accent2 },
    { id: "tz2_hour", type: "dual-time hour", dir: "digits_tz2/", x: 21, y: 152, digitW: 18, h: 30 },
    { id: "tz2_colon", type: "image", file: "digits_tz2/colon.png", x: 57, y: 152 },
    { id: "tz2_minute", type: "dual-time minute", dir: "digits_tz2/", x: 65, y: 152, digitW: 18, h: 30 },
    { id: "tz2_second", type: "dual-time second (if offered; else hide)", dir: "digits_tz2_sec/", x: 103, y: 166, digitW: 8, h: 14 },
    { id: "slot_left", type: "editable widget slot", x: 10, y: 204, w: 88, h: 74, default: "steps", options: ["steps", "weather", "heart", "calories", "battery", "none"] },
    { id: "slot_right", type: "editable widget slot", x: 96, y: 204, w: 88, h: 74, default: "weather", options: ["steps", "weather", "heart", "calories", "battery", "none"] },
    { id: "slot_bottom", type: "editable widget slot", x: 10, y: 284, w: 174, h: 72, default: "weather (detailed)", options: ["weather (detailed)", "steps", "heart", "calories", "none"] },
  ],
  widgets: {
    steps: { icon: "icons/steps.png", number: "digits_small/ (19 px)", progress: "stepbar/ (11 frames, 0..100% of goal)" },
    weather: { icon: "weather/ (see weather/README.txt for order)", temperature: "digits_small/ + digits_small/degree.png" },
    heart: { icon: "icons/heart.png", number: "digits_small/" },
    calories: { icon: "icons/fire.png", number: "digits_small/" },
  },
  colors: C,
};

// ---------------------------------------------------------------- SVG snippets
const sunSVG = `<circle cx="12" cy="12" r="5" fill="#FFC53D"/>` +
  [0, 45, 90, 135, 180, 225, 270, 315].map(a => `<rect x="11.2" y="1" width="1.6" height="3.4" rx=".8" fill="#FFC53D" transform="rotate(${a} 12 12)"/>`).join("");
const cloud = (x = 0, y = 0, f = "#C9D3E3") => `<path transform="translate(${x} ${y})" d="M7 19a4.5 4.5 0 0 1-.6-9 6 6 0 0 1 11.4 1.4A3.8 3.8 0 0 1 17.5 19z" fill="${f}"/>`;
const moon = `<path d="M15 3a8 8 0 1 0 6 12A7 7 0 0 1 15 3z" fill="#E6E0B8"/>`;
const drops = (n, col = "#4FA3FF") => (n === 2 ? [9, 14] : [7, 11, 15]).map(x => `<rect x="${x}" y="17.5" width="1.6" height="4.5" rx=".8" fill="${col}" transform="rotate(15 ${x} 19)"/>`).join("");
const flakes = [7.5, 12, 16.5].map(x => `<circle cx="${x}" cy="20" r="1.3" fill="#fff"/>`).join("");
// Order follows the usual Huawei weather list; re-map in Theme Studio if your version differs.
const WEATHER = [
  ["00_sunny", sunSVG],
  ["01_clear_night", moon],
  ["02_partly_cloudy", `<g transform="translate(-3 -3) scale(.8)">${sunSVG}</g>` + cloud(2, 2)],
  ["03_partly_cloudy_night", `<g transform="translate(-2 -3) scale(.75)">${moon}</g>` + cloud(2, 2)],
  ["04_cloudy", cloud(-2, -3, "#8C97AA") + cloud(1, 1)],
  ["05_overcast", cloud(-2, -3, "#6B7487") + cloud(1, 1, "#8C97AA")],
  ["06_light_rain", cloud(0, -3) + drops(2)],
  ["07_heavy_rain", cloud(0, -3, "#8C97AA") + drops(3)],
  ["08_thunderstorm", cloud(0, -3, "#8C97AA") + `<path d="M12.5 15 9 20.5h3l-1 3.5 4-6h-3l1.5-3z" fill="#FFC53D"/>`],
  ["09_sleet", cloud(0, -3) + `<rect x="8" y="17.5" width="1.6" height="4.5" rx=".8" fill="#4FA3FF"/><circle cx="14" cy="20" r="1.3" fill="#fff"/>`],
  ["10_snow", cloud(0, -3) + flakes],
  ["11_fog", [8, 12, 16, 20].map((y, i) => `<rect x="${3 + (i % 2) * 2}" y="${y - 2}" width="${18 - (i % 2) * 4}" height="1.8" rx=".9" fill="#A9B3C4"/>`).join("")],
  ["12_haze", `<g transform="translate(0 -3)">${sunSVG}</g><rect x="3" y="17" width="18" height="1.8" rx=".9" fill="#A9B3C4"/><rect x="5" y="20.5" width="14" height="1.8" rx=".9" fill="#A9B3C4"/>`],
  ["13_windy", `<path d="M3 9h11a3 3 0 1 0-3-3M3 13h15a3 3 0 1 1-3 3M3 17h8" fill="none" stroke="#C9D3E3" stroke-width="1.8" stroke-linecap="round"/>`],
  ["14_sandstorm", `<path d="M3 9h11a3 3 0 1 0-3-3M3 13h15a3 3 0 1 1-3 3M3 17h8" fill="none" stroke="#D9B26A" stroke-width="1.8" stroke-linecap="round"/>`],
  ["15_unknown", `<circle cx="12" cy="12" r="9" fill="none" stroke="#8A93A6" stroke-width="1.6"/><text x="12" y="16.5" font-size="12" font-weight="700" text-anchor="middle" fill="#8A93A6" font-family="sans-serif">?</text>`],
];
const ICONS = {
  steps: [C.accent, `<path d="M8 2c1.7 0 3 2 3 4.5S9.9 11 8.5 11 5 9.4 5 6.5 6.3 2 8 2zm-1 10.5c1.4 0 3 .5 3 2.5 0 2.4-1 4.5-3 4.5s-2.5-1.6-2.5-3.5 1.1-3.5 2.5-3.5zM16 5c1.7 0 3 2 3 4.5S17.9 14 16.5 14 13 12.4 13 9.5 14.3 5 16 5zm-1 10.5c1.4 0 3 .5 3 2.5 0 2.4-1 4.5-3 4.5s-2.5-1.6-2.5-3.5 1.1-3.5 2.5-3.5z"/>`],
  heart: ["#FF5C7A", `<path d="M12 21s-7.5-4.6-9.6-9.3C.9 8.3 3 4 7 4c2.2 0 3.6 1.3 5 3 1.4-1.7 2.8-3 5-3 4 0 6.1 4.3 4.6 7.7C19.5 16.4 12 21 12 21z"/>`],
  fire: ["#FF9A44", `<path d="M12 2s5 4.5 5 10a5 5 0 0 1-10 0c0-2 1-3.5 1-3.5S9 11 11 11c0-4 1-9 1-9z"/>`],
};

// ---------------------------------------------------------------- render helpers
async function main() {
  fs.rmSync(OUT, { recursive: true, force: true });
  const browser = await chromium.launch();
  const page = await browser.newPage({ deviceScaleFactor: 1 });
  let count = 0;

  async function png(file, w, h, inner, bg = "transparent") {
    const html = `<!DOCTYPE html><html><head><style>
      html,body{margin:0;padding:0;background:${bg};}
      #c{width:${w}px;height:${h}px;position:relative;overflow:hidden;font-family:${FONT};
         -webkit-font-smoothing:antialiased;font-variant-numeric:tabular-nums;}
    </style></head><body><div id="c">${inner}</div></body></html>`;
    await page.setContent(html);
    await page.evaluate(() => document.fonts.ready);
    const dest = path.join(OUT, file);
    fs.mkdirSync(path.dirname(dest), { recursive: true });
    await page.locator("#c").screenshot({ path: dest, omitBackground: bg === "transparent" });
    count++;
  }
  // A digit glyph centred in a fixed-width cell (so all digits line up like tabular numbers).
  const glyph = (ch, size, weight, color, w, h, ls = 0) =>
    `<div style="width:${w}px;height:${h}px;display:flex;align-items:center;justify-content:center;
      font-size:${size}px;font-weight:${weight};color:${color};line-height:1;letter-spacing:${ls}px">${ch}</div>`;

  // bg: optional solid background colour (opaque digits that can cover a fixed "0" underneath)
  async function digitSet(dir, size, weight, color, w, h, extras = {}, bg = null) {
    const g = ch => bg ? `<div style="background:${bg}">${glyph(ch, size, weight, color, w, h)}</div>` : glyph(ch, size, weight, color, w, h);
    for (let d = 0; d <= 9; d++) await png(`${dir}/${d}.png`, w, h, g(d));
    // Theme Studio "Default Resource": a "--" (no data) image and a blank "Transparency Image"
    await png(`${dir}/dash.png`, w, h, g("–"));
    await png(`${dir}/empty.png`, w, h, "");
    for (const [name, [ch, col, cw]] of Object.entries(extras)) await png(`${dir}/${name}.png`, cw || w, h, glyph(ch, size, weight, col || color, cw || w, h));
  }

  // 1) Background: black AMOLED + accent glow + card outlines
  const card = (x, y, w, h, r = 16, fill = C.card, line = C.cardLine) =>
    `<div style="position:absolute;left:${x}px;top:${y}px;width:${w - 2}px;height:${h - 2}px;border-radius:${r}px;background:${fill};border:1px solid ${line}"></div>`;
  const bgInner = `
    <div style="position:absolute;inset:0;background:#000"></div>
    <div style="position:absolute;left:-40px;right:-40px;top:-40px;height:170px;
       background:radial-gradient(ellipse at 50% 0%, ${C.accent}42, transparent 70%)"></div>
    <div style="position:absolute;left:12px;top:112px;width:170px;height:2px;border-radius:2px;background:#1A1E27"></div>
    ${card(10, 128, 174, 66, 16, C.tz2Card, "#1F2532")}
    ${card(10, 204, 85, 74)} ${card(99, 204, 85, 74)} ${card(10, 284, 174, 72)}`;
  await png("background.png", W, H, bgInner, "#000");
  await png("background_aod.png", W, H, `<div style="position:absolute;inset:0;background:#000"></div>`, "#000");

  // 2) Digit sets
  await digitSet("digits_big", 52, 700, C.white, 30, 52, { colon: [":", C.accent, 14] });
  await digitSet("digits_big_aod", 52, 400, "#9AA4B5", 30, 52, { colon: [":", "#5E6778", 14] }); // dimmer for always-on
  await digitSet("digits_sec", 20, 600, C.accent, 12, 20);
  await digitSet("digits_tz2", 30, 700, C.white, 18, 30, { colon: [":", C.white, 8] });
  // Dual-time digits on the card colour: Theme Studio drops the leading zero of Dual Hour/Minute,
  // so these are right-aligned over a fixed "0" (digits_tz2_solid/0.bmp as a Single Res).
  await digitSet("digits_tz2_solid", 30, 700, C.white, 18, 30, {}, C.tz2Card);
  await digitSet("digits_tz2_sec", 14, 600, C.accent2, 8, 14);
  await digitSet("digits_small", 19, 700, C.white, 12, 20, { degree: ["°", C.white, 8], minus: ["−", C.white, 10], comma: [",", C.white, 6] });
  await digitSet("digits_meta", 9, 600, C.muted, 6, 12, { percent: ["%", C.muted, 10], slash: ["/", C.muted, 6] });
  // Date line "SAT 12 DEC": weekday + day digits + month, 10 px bold, letter-spaced
  const dateTxt = t => `<div style="width:26px;height:12px;font-size:10px;font-weight:600;letter-spacing:0.8px;color:#B9C0CF;line-height:12px;white-space:nowrap">${t}</div>`;
  const WEEK = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"];
  const MONTH = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"];
  for (let i = 0; i < 7; i++) await png(`week/${i + 1}_${WEEK[i].toLowerCase()}.png`, 26, 12, dateTxt(WEEK[i]));
  for (let i = 0; i < 12; i++) await png(`month/${String(i + 1).padStart(2, "0")}_${MONTH[i].toLowerCase()}.png`, 26, 12, dateTxt(MONTH[i]));
  await digitSet("digits_date", 10, 600, "#B9C0CF", 8, 12);
  for (const [n, t] of [["am", "AM"], ["pm", "PM"]])
    await png(`ampm/${n}.png`, 16, 10, `<div style="font-size:9px;font-weight:700;color:${C.muted};letter-spacing:.7px;line-height:10px">${t}</div>`);

  // 3) Battery: 101 frames (0..100%), pill icon + percentage, colour per the spec.
  for (let v = 0; v <= 100; v++) {
    const col = battColor(v), fw = Math.max(0.8, 13 * v / 100);
    const inner = `<div style="display:flex;align-items:center;justify-content:flex-end;gap:4px;width:52px;height:14px;color:${col}">
      <svg width="20" height="11" viewBox="0 0 20 11"><rect x=".75" y=".75" width="16.5" height="9.5" rx="2.5" fill="none" stroke="${col}" stroke-width="1.5"/>
      <rect x="18" y="3.5" width="1.6" height="4" rx=".8" fill="${col}"/><rect x="2.5" y="2.5" width="${fw}" height="6" rx="1.2" fill="${col}"/></svg>
      <span style="font-size:10px;font-weight:700;line-height:14px">${v}%</span></div>`;
    await png(`battery/battery_${String(v).padStart(3, "0")}.png`, 52, 14, inner);
  }
  // Battery chip for Theme Studio's "Power Enum" Selected Res (22 slots: 0..100% in 10% steps,
  // then Charging 0..100%). Tinted pill + icon + "%"; the exact number is a Combined Res on top
  // (digits_batt/, right-aligned, X = 174). Slot "N%" is assumed to cover N..N+9%, so:
  // 0% slot -> red (<10%), 10% slot -> yellow (10-19%), 20%+ -> green.
  const chipColor = v => (v < 10 ? C.red : v < 20 ? C.yellow : C.green);
  for (const charging of [false, true]) {
    for (let i = 0; i <= 10; i++) {
      const v = i * 10, col = chipColor(v), fw = Math.max(0.8, 10 * v / 100);
      const bolt = charging ? `<path d="M9.2 1.2 5.6 6h2.6l-1 3.8 3.8-5H8.4l1-3.6z" fill="#fff" stroke="${col}" stroke-width=".5"/>` : "";
      const inner = `<div style="position:relative;width:52px;height:14px;border-radius:7px;background:${col}2E">
        <svg style="position:absolute;left:4px;top:2.5px" width="17" height="9" viewBox="0 0 17 9">
          <rect x=".6" y=".6" width="13.8" height="7.8" rx="2" fill="none" stroke="${col}" stroke-width="1.2"/>
          <rect x="15" y="2.8" width="1.4" height="3.4" rx=".7" fill="${col}"/>
          <rect x="2" y="2" width="${fw}" height="5" rx="1" fill="${col}"/>${bolt}</svg>
        <div style="position:absolute;left:42px;top:0;font-size:9px;font-weight:700;line-height:14px;color:${col}">%</div></div>`;
      const n = String(i + 1 + (charging ? 11 : 0)).padStart(2, "0");
      await png(`battchip/${n}_${charging ? "chg" : ""}${String(v).padStart(3, "0")}.png`, 52, 14, inner);
    }
  }
  await digitSet("digits_batt", 9, 700, C.white, 6, 12);

  // Large battery widget bars (21 frames, every 5%) for the "Battery" widget slot
  for (let i = 0; i <= 20; i++) {
    const v = i * 5;
    await png(`battbar/battbar_${String(v).padStart(3, "0")}.png`, 66, 4,
      `<div style="width:66px;height:4px;border-radius:2px;background:#1E2430;overflow:hidden"><div style="width:${v}%;height:4px;border-radius:3px;background:${battColor(v)}"></div></div>`);
  }

  // 4) Progress bars
  for (let s = 0; s < 60; s++)
    await png(`secbar/sec_${String(s).padStart(2, "0")}.png`, 170, 2,
      `<div style="width:${(s / 59) * 170}px;height:2px;border-radius:2px;background:linear-gradient(90deg,${C.accent2},${C.accent})"></div>`);
  for (let i = 0; i <= 10; i++)
    await png(`stepbar/step_${String(i * 10).padStart(3, "0")}.png`, 66, 4,
      `<div style="width:66px;height:4px;border-radius:2px;background:#1E2430;overflow:hidden"><div style="width:${i * 10}%;height:4px;border-radius:3px;background:linear-gradient(90deg,${C.accent2},${C.accent})"></div></div>`);

  // 5) Icons + weather
  for (const [name, [col, p]] of Object.entries(ICONS))
    await png(`icons/${name}.png`, 12, 12, `<svg width="12" height="12" viewBox="0 0 24 24" fill="${col}">${p}</svg>`);
  for (const [name, svg] of WEATHER) {
    await png(`weather/${name}.png`, 26, 26, `<svg width="26" height="26" viewBox="0 0 24 24">${svg}</svg>`);
    await png(`weather_large/${name}.png`, 34, 34, `<svg width="34" height="34" viewBox="0 0 24 24">${svg}</svg>`);
  }
  fs.writeFileSync(path.join(OUT, "weather", "README.txt"),
    "Weather icon order (index = file prefix). Theme Studio asks for one image per weather type;\n" +
    "assign each file to the matching condition in its weather image list.\n\n" +
    WEATHER.map(([n]) => n).join("\n") + "\n");

  // 6) Labels (static text images, for Theme Studio versions without a free-text element)
  const label = (t, col) => `<div style="font-size:8.5px;font-weight:700;letter-spacing:1.2px;color:${col};line-height:10px;white-space:nowrap">${t}</div>`;
  for (const [f, t, c] of [["steps", "STEPS", C.accent], ["weather", "WEATHER", C.muted], ["heart", "HEART RATE", C.muted], ["calories", "CALORIES", C.muted], ["battery", "BATTERY", C.muted], ["home", "HOME", C.accent], ["dual", "DUAL TIME", C.accent2]])
    await png(`labels/${f}.png`, 80, 10, label(t, c));

  // 7) Preview + cover images straight from the live HTML preview
  const prev = await browser.newPage({ viewport: { width: 900, height: 1000 }, deviceScaleFactor: 1 });
  await prev.addInitScript(() => localStorage.setItem("band9face", JSON.stringify({ tz1: "Asia/Kolkata", tz2: "Europe/London" })));
  await prev.goto("file://" + path.join(ROOT, "preview", "index.html"));
  await prev.waitForTimeout(600);
  await prev.evaluate(() => { document.querySelector(".screen").style.transform = "none"; document.querySelector(".screen-wrap").style.cssText = "width:194px;height:368px;border-radius:0"; });
  await prev.locator(".screen").screenshot({ path: path.join(OUT, "preview_194x368.png") });
  const prev2 = await browser.newPage({ viewport: { width: 900, height: 1000 }, deviceScaleFactor: 2 });
  await prev2.addInitScript(() => localStorage.setItem("band9face", JSON.stringify({ tz1: "Asia/Kolkata", tz2: "Europe/London" })));
  await prev2.goto("file://" + path.join(ROOT, "preview", "index.html"));
  await prev2.waitForTimeout(600);
  await prev2.locator(".band").screenshot({ path: path.join(OUT, "cover_with_band.png") });
  count += 2;

  fs.writeFileSync(path.join(ROOT, "layout.json"), JSON.stringify(LAYOUT, null, 2) + "\n");
  await browser.close();
  console.log(`Rendered ${count} PNG files to ${path.relative(process.cwd(), OUT) || OUT} and wrote layout.json`);
}

main().catch(e => { console.error(e); process.exit(1); });
