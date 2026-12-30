# Council v52 · Liquidation heatmap and candles (30 Dec 2026)

Ask (Pau): reach the sharpness of the reference (discrete per-bar blocks, only significant zones, size tiers, zones end when hit, right-edge profile); group and mark zones with the size of each pool; today it is confusing.
Members: charts-specialist, design-director, ux-inspector. Reference: /mnt/project-files/charts-v52/referencia-tradingdifferent.png.

| # | Item | Charts | Design | UX | Decision |
|---|------|--------|--------|----|----------|
| 1 | Zones instead of the smear: threshold (≥ p80 of non-zero cells and a $ floor), merge adjacent buckets, zone = {price range, born, consumed bar, $, long/short, venues} | yes | yes | yes | **ship** |
| 2 | 3 size tiers, solid fills | green/yellow/red | violet family (avoid clash with candles) | up/amb/dn | **ship** with blue · yellow · magenta (keeps the reference's pop, no green/red clash with candles); light-theme variants |
| 3 | One block per bar column with a ≥1 px gap; solid band under 3 px/bar | yes | yes | – | **ship** |
| 4 | Zone ends at the touching bar; faint 1 px trace for 20 bars after | ends | ends + trace | ends | **ship** |
| 5 | Labels: pill at the right edge of the price pane (never on the axis), `$293M · 62,940–62,990 · +5.2%`, max 3 above + 3 below, ≥ 18 px apart | yes | yes | yes | **ship** |
| 6 | Liquidation profile strip left of the price axis (pools still waiting), shorts above / longs below, biggest 3 highlighted | yes | yes | – | **ship** |
| 7 | Hover a zone → tooltip (range, $, longs/shorts, distance % and ATR, venue split, age, est.) | yes | – | yes | **ship** |
| 8 | Click a zone to pin it (dashed edges, toast when price enters, Esc clears) | – | – | yes | **ship** |
| 9 | Side panel = list of pools (range · $ · dist · exchanges), one 2-second line on top; RATIO and method paragraphs out (method in a fold), venues with no data hidden | – | – | yes | **ship** |
| 10 | Defaults: candles + liq pools only; flow signals, patterns and real-liq bubbles off by default; one-line legend; drop the «Est. liq ≈» header line and bottom caption | – | yes | yes | **ship** |
| 11 | Old smear kept as an option (mode «Heat») | keep | – | remove | **ship as option**, default «Pools» |
| 12 | Candles: TradingView body widths by px/bar, odd parity so the wick is centred, wick 1 device px (2 at dpr ≥ 2), border only on bodies ≥ 3 px, knockout of pool pixels under bodies | yes | yes | – | **ship** |
