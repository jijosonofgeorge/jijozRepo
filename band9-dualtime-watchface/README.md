# Dual Time Pro — watch face for the Huawei Band 9

A dark AMOLED watch face for the **HUAWEI Band 9** (1.47", **194 × 368 px**, HarmonyOS 4.2.x) with:

| Feature | How it works |
|---|---|
| **Dual digital time with seconds** | Zone 1 (large, the band's own time) and Zone 2 (a card, any city). Both show HH:MM:SS, 12 h or 24 h. |
| **Time zone of your choice** | Zone 2 uses the watch's dual-time / world-clock city, which you choose on the band or in the Huawei Health app. |
| **Battery %, colour-coded** | **0–10 % red**, **11–20 % yellow**, **21–100 % green**. Each percentage has its own image frame, so the colour switches at exactly 10/11 % and 20/21 %. |
| **Step count** | Number, progress bar and "% of goal". |
| **Weather** | Icon and temperature in the compact widget; the detailed widget adds high/low and humidity. |
| **Settings to change widgets** | Three editable slots (left, right, bottom wide): Steps, Weather, Heart rate, Calories, Battery, or Empty. Five accent colour themes. |

![preview](assets/cover_with_band.png)

---

## What's in this folder

```
band9-dualtime-watchface/
├── preview/index.html      ← interactive simulator (open in any browser)
├── assets/                 ← every image layer as a PNG, at native band resolution
│   ├── background.png          black base + glow + widget cards (194×368)
│   ├── background_aod.png      plain black for always-on display
│   ├── digits_big/             0-9 + colon, zone 1 hours/minutes (29×52)
│   ├── digits_big_aod/         dimmed digits for AOD
│   ├── digits_sec/             0-9, zone 1 seconds (accent colour)
│   ├── digits_tz2/             0-9 + colon, zone 2 hours/minutes
│   ├── digits_tz2_sec/         0-9, zone 2 seconds
│   ├── digits_small/           0-9, degree, minus, comma: widget numbers
│   ├── digits_meta/            0-9, %, /: small grey numbers
│   ├── ampm/                   AM / PM
│   ├── battery/                101 frames: battery_000.png … battery_100.png
│   ├── battbar/                21 frames (every 5 %) for the large Battery widget
│   ├── secbar/                 60 frames: second progress line
│   ├── stepbar/                11 frames: step-goal progress (0…100 %)
│   ├── weather/, weather_large/  16 weather conditions (see weather/README.txt)
│   ├── icons/                  steps, heart, fire
│   ├── labels/                 STEPS, WEATHER, HEART RATE, …
│   ├── preview_194x368.png     store / Theme Studio preview image
│   └── cover_with_band.png
├── layout.json             ← x/y position of every element, in band pixels
├── tools/render-assets.js  ← regenerates all assets (e.g. in another colour)
└── package.json
```

## 1. Try it in the browser

Open `preview/index.html`. You can:

- pick **Zone 1** and **Zone 2** from about 50 cities (offsets and "Tomorrow/Yesterday" update automatically)
- drag the **battery slider** to see the red, yellow and green states
- change what each **widget slot** shows, and the **accent colour**
- **long-press or right-click the watch** to open the on-watch widget editor, as on the real band

Settings are kept in the browser's local storage.

## 2. Build the real watch face in Huawei Theme Studio

> **Use the BMP images.** Theme Studio only accepts **BMP** files for band faces. Import from **`assets_bmp/`**, which has the same folders as `assets/`. Every BMP is 16-bit with even width and height, as Theme Studio requires. Images with transparency are A4R4G4B4; the backgrounds are 16-bit RGB565, which Theme Studio requires for backgrounds. To rebuild them after recolouring, run `python3 tools/png-to-bmp.py`.
>
> **Image budget: 790 KB in total.** BMPs are uncompressed. The core face (background, both clocks, 101 battery frames, steps, weather) uses about **620 KB**. Skip `secbar/` (87 KB), `weather_large/` (74 KB) and `background_aod.bmp` (140 KB). For the always-on face, use only `digits_big_aod/` on a plain black screen.

Huawei Band watch faces are built and packaged with **HUAWEI Theme Studio** (the watch face design tool from the HUAWEI Developers site, which needs a free Huawei developer account). It exports a signed `.hwt` package. Without that signing, the band will not accept a watch face, so this project gives you everything except the final export.

1. **New project**: choose *Watch face*, select **HUAWEI Band 9** (194 × 368). If Band 9 is not listed, update Theme Studio. Bands of the same generation use the same resolution.
2. **Background**: import `assets/background.png`. For always-on, set `background_aod.png` and `digits_big_aod/`.
3. **Zone 1 time**: add *Hour*, *Minute* and *Second* elements as image digits:
   - hour and minute → `digits_big/` (place them using `layout.json`: `tz1_hour`, `tz1_minute`)
   - colon → `digits_big/colon.png`
   - seconds → `digits_sec/`
   - AM/PM → `ampm/` (shown only in 12-hour mode)
4. **Second progress line**: add an image-list element bound to **seconds** with the 60 frames in `secbar/`.
5. **Zone 2 (dual time)**: add Theme Studio's **dual time / world clock** element and use `digits_tz2/` for hours and minutes. The city is whatever the user chooses on the band or in Health, so it is not fixed in the watch face.
   - **Seconds tip:** every time zone in the world is offset by whole minutes, so seconds are always the same in both zones. If the dual-time element has no seconds field, add a normal **Second** element with `digits_tz2_sec/` at the `tz2_second` position. It will always be correct.
6. **Battery**: add a **battery image list** with all 101 frames in `battery/` in order (`battery_000` → 0 %, `battery_100` → 100 %). The colour rule is built into the images:
   - `battery_000` – `battery_010` → red
   - `battery_011` – `battery_020` → yellow
   - `battery_021` – `battery_100` → green

   If your Theme Studio version limits how many images a list can hold, use 21 frames (every 5 %) instead. The colour then switches at 10 % and 20 % because each frame covers 5 %.
7. **Date**: add a *Week + Day + Month* text element at the `date` position (10 px, bold, colour `#B9C0CF`).
8. **Editable widget slots** (the "settings" feature): add three **editable / custom widget areas** at `slot_left`, `slot_right` and `slot_bottom`. For each one, add these options:
   - **Steps**: `icons/steps.png`, `labels/steps.png`, a step number using `digits_small/`, and `stepbar/` bound to step-goal %
   - **Weather**: `weather/` icon list bound to the weather type (order in `weather/README.txt`), plus temperature using `digits_small/` and `degree.png`
   - **Weather (detailed)**, bottom slot only: `weather_large/`, plus high/low and humidity
   - **Heart rate**: `icons/heart.png` and `digits_small/`
   - **Calories**: `icons/fire.png` and `digits_small/`
   - **Battery**: `battbar/` and `digits_small/`
   - **Empty**

   Set the defaults to Steps, Weather and Weather (detailed). The band user can then long-press the face → **Edit** (or use Health → Devices → Watch faces → *Edit*) to change each slot.
9. **Preview image**: use `assets/preview_194x368.png`.
10. **Test and export**: use Theme Studio's preview/simulator, then export the `.hwt`. You can install it on your band with Theme Studio's device-test flow, or publish it to the Huawei Health watch face store after review.

> **Compatibility note.** Theme Studio's element list differs between versions and devices. On some band firmware, the dual-time element and editable widget slots are limited or missing. If an element is missing for Band 9:
> - **No dual-time element**: a Zone 2 *fixed offset* (for example UTC+0) can be built from the hour element with an offset. The city is then fixed at design time, so make one variant per city.
> - **No editable slots**: make 2–3 *style* variants of the face (for example Steps+Weather, or Heart+Calories), which the user can switch between in the watch face settings.
>
> Every asset in this pack works for both approaches.

## 3. Change the colour theme

```bash
npm install            # installs Playwright
npx playwright install chromium
ACCENT=#7CFFB2 ACCENT2=#2BD9A0 npm run assets     # mint
ACCENT=#FF9A44 ACCENT2=#FC6076 npm run assets     # sunset
ACCENT=#B993FF ACCENT2=#6A82FB npm run assets     # violet
```

The script rewrites `assets/` and `layout.json`. For the sharpest digits, install the free [Inter](https://rsms.me/inter/) font before you run it.

## Design notes

- **AMOLED-friendly**: a true-black background and the brightest colour only on the time, which saves battery.
- **Hierarchy**: Zone 1 time (52 px) → Zone 2 card (30 px) → widgets (19 px) → labels (8–9 px), so you can read the main time at a glance.
- **Tabular digits**: every digit image has the same width, so the time does not shift as it changes.
- **Colour meaning**: the accent marks the time; red, yellow and green are used only for battery status.
