# Terminal design · benchmark, styles and roadmap

Owner: `design-director` (`.claude/agents/design-director.md`). Where things live is `docs/STRUCTURE.md` (`terminal-organizer`); this file is how they look. Written 23 Dec 2026 on `main` at #10. Nothing here changes `index.html` until the owner picks a style.

## Benchmark (patterns only, never branding)

| Reference | Pattern worth taking | Why it matters for Sokovia |
|---|---|---|
| Bloomberg Terminal | Colour only for meaning; colour-blind-safe palette; keyboard-first command line; "conceal complexity" (power stays one key away, not on screen) | Today every header is amber and every label is uppercase, so colour stops meaning anything |
| LSEG Workspace (Eikon retired June 2025) | Card dashboards, sentence-case titles, saved layouts, one search box for everything | Our side menu + command line + search are three entries for the same thing |
| Koyfin | Clean graphite dark theme, generous rows, KPI tiles, dashboards a user builds | Proof that a terminal can be calm and still dense enough for pros |
| TradingView | Theme tokens for the chart (background, grid, candles, axis ink), watchlist side panel, pill timeframes | Charts already follows it; the rest of the page doesn't match Charts |
| FactSet / research houses | Printed-report look: rules instead of boxes, serif titles, white paper | A light theme that prints is a selling point for macro research |
| Modern trading apps (crypto-native exchanges) | Glass panels, gradients, big numbers, pill controls, strong empty states | What a younger buyer expects from a product page and a demo |

Sources: [Bloomberg · how UX designers conceal complexity](https://www.bloomberg.com/company/stories/how-bloomberg-terminal-ux-designers-conceal-complexity), [Bloomberg · designing for colour accessibility](https://www.techatbloomberg.com/blog/designing-the-terminal-for-color-accessibility/), [LSEG · Eikon withdrawn, Workspace](https://www.lseg.com/en/data-analytics/products/eikon-trading-software), [A-Team · LSEG Workspace UX strategy](https://a-teaminsight.com/blog/re-imagining-the-user-experience-lsegs-workspace-strategy/?brand=ati), [Koyfin review 2026](https://bullishbears.com/koyfin-review/), [TradingView theme builder](https://www.tradingview.com/widget-docs/theme-builder).

## What hurts today (from the screenshots in `proposals/shots/current-*`)
1. Amber is used for headers, labels, borders, keys and selection at once, so nothing stands out.
2. Uppercase everywhere (menus, headers, tabs, table heads): slow to read, feels 1990s rather than premium.
3. Three accents fight on every screen (amber, yellow, blue selection) plus red/green.
4. Many colours are hard-coded in the screens (`#0d0d0d`, `#1c1405`, `#140f02`, `#fafafa`…), so any theme other than Bloomberg looks half-finished (seen in the Ledger mock-up: the macro table needed patching).
5. Charts (TradingView-like, sentence case, black) and the rest (Bloomberg-like) look like two products.
6. A visitor's first view is a red "Public copy" toast over the data.

## The four proposals
Each is one CSS file in `proposals/styles/`, applied over the real page (`node tools/style_shots.js <name>`). Same data, same screens: only the look changes.

| | Idea | For whom | Tokens | Risks |
|---|---|---|---|---|
| **A · GRAPHITE** | Institutional workspace: graphite, one cobalt accent, soft cards, sentence case, Inter + JetBrains Mono | Buy-side PMs and analysts used to Workspace / Koyfin; the safest "sells to institutions" look | bg `#0e1014`, panel `#14171d`, line `#252a33`, ink `#e6e9ef`, accent `#6b93ff`, up `#2ecc8f`, down `#f0566a`, radius 10 | Less dense: ~18 rows per table instead of 22 |
| **B · PHOSPHOR** | Dense pro console: black, mono everywhere, one signal-teal, inverted selection, teal status bar | Traders who live on the keyboard; keeps the terminal soul without copying Bloomberg's amber | bg `#000`, line `#1d2320`, ink `#f2f5f3`, accent `#19e3b1`, down `#ff5c5c`, radius 0, rows 18 px | Teal = up colour, so up and accent share a hue; needs care in alerts |
| **C · LEDGER** | Research-house light: warm paper, navy ink, serif titles, rules instead of boxes, Sokovia red as brand and "down" | Macro research clients, printing, daytime, the newsletter audience; strongest brand identity | bg `#f4f1ea`, panel `#fbf9f4`, ink `#1a1e26`, accent navy `#1d3b6e`, brand/down `#b32d2f`, up `#1f7a4d`, Source Serif 4 + Source Sans 3 | Every hard-coded dark colour must go; Charts needs a light canvas |
| **D · AURORA** | Modern trading app: deep navy, glass cards, violet→cyan gradient, pills, big numbers, Space Grotesk | Product page, demos, retail-pro and crypto buyers | bg `#080b16` + glows, panel `#0f1424`, accent `#8f7dff` / `#5ee0ff`, up `#34e0a1`, down `#ff5d8f`, radius 14 | Can look "crypto"; gradients cost a little GPU; least sober for institutions |

Screenshots: `proposals/shots/<style>-<today|macro|brain|studio>.jpg`, gallery in `proposals/index.html`.

## Round 2 (owner: "none of the four convinces me")
Round 1 changed colour more than character. Round 2 pushes four directions further apart, including one layout change. Generated by one template (same structural rules, different tokens), so any of them becomes a real theme the same way.

| | Idea | For whom | Tokens | Risks |
|---|---|---|---|---|
| **E · OBSIDIAN** | Private-wealth luxury: near-black, champagne gold, hairlines, spaced small caps, Cormorant Garamond display numbers, DM Mono figures | Matches "Global Wealth & Infrastructure Partners": family offices, private banks | bg `#09090a`, line `#26231d`, ink `#ece8df`, accent `#c9a96e`, up `#7fc8a0`, down `#e07a6a`, radius 2 | Gold on black needs contrast care for small text |
| **F · SWISS** | International typographic style: white, black, one red; Inter Tight 900 titles, 3 px black rules, oversized KPIs, no boxes | Editorial, research and presentation; the most "designed" option | bg `#fff`, ink `#0a0a0a`, red `#d0021b`, up `#0a7a3e`, radius 0 | Light theme: hard-coded dark colours must go (as Ledger) |
| **G · COCKPIT** | Layout: side menu removed, one top function bar (F-keys) with every screen, full-width content; blue-steel with signal orange, IBM Plex Sans Condensed | Users with small screens and keyboard users; +206 px for data | bg `#0a1019`, panel `#0e1622`, accent `#ff7a1a`, up `#3ddc97`, down `#ff5a5f`, radius 3 | Needs `terminal-organizer`: the top bar must hold all groups (today it still shows the dead R LAB key) |
| **H · FROST** | Light SaaS workspace: grey canvas, white floating cards with soft shadows, blue accent, 30 px rows | Broadest market, daytime use, onboarding of non-terminal users | bg `#f3f5f9`, card `#fff`, ink `#111827`, accent `#2563eb`, up `#059669`, down `#e11d48`, radius 14 | Lowest density of all |

## Recommendation (round 1)
Ship **two themes, not five**: **A · Graphite** as the default (dark, sellable to institutions) and **C · Ledger** as the light/print theme (replaces "Light report"). Keep **Bloomberg** as a legacy option for the owner, drop "Sokovia". B and D are there to show the range; Phosphor can become a "Compact" density of Graphite rather than a theme.

## Roadmap (ranked)
1. **Tokens first**: move every hard-coded colour in `index.html` to the variables above (needed by any theme). No visual change for Bloomberg.
2. **Theme = variables + ~40 structural rules** in `<style id="terminal">`, picked in Look; one density setting (compact 18 / standard 24 / comfortable 28 px rows).
3. **Charts tokens** to `charts-specialist`: canvas background, grid, axis ink follow the theme (black stays for Bloomberg / Phosphor).
4. **First visit**: replace the red toast with a quiet banner ("Data as of 11:22 · sign in for live"), real empty states ("Needs the desktop engine" with one button) instead of dashes.
5. **Typography rules**: sentence case for titles, uppercase only for table heads; min 11 px for data; contrast checked by script (AA).
6. **Brand lock-up**: one logo + "SOKOVIA" word mark, product name for the market (e.g. "Sokovia Terminal"), favicon, loading screen.
7. **Navigation**: with `terminal-organizer`, merge the side menu search and the command line into one box (Ctrl+K / `/`).

## Brand mark on charts (v44)
Every chart carries a faint SOKOVIA mark (skyline + word mark), centred, about a third of the chart width, in the theme ink at 5.5 % (dark) or 7.5 % (light) opacity, behind the data. Charts draws it in the price pane only, never in axes or lower panes. It is part of exported PNGs. Do not add it to sparklines, KPI tiles, heat-map cells or the world map.
