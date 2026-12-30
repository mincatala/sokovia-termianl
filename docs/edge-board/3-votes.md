# Edge board · 3 · Cross-examination and votes (round 2)

24 Dec 2026. No gate runs, no new hypotheses, no backtests. Not investment advice.
Scores 0-5: **P** edge plausibility (who pays, why it lasts against us) · **T** testability with our data and power · **Fe** feasibility for one retail person in Spain · **S** size vs effort.

## 1. Code check (`research/sokoresearch/gate.py`, `stats.py`, registry)
* **Confirmed: the DSR only counts trials with the same hypothesis id.** `evaluate()` line 74: `prev = [t for t in _trials() if t["hid"] == hid]`. `trial_srs` and `n_trials` are built from `prev` plus the current run. So H21 → H21b reset N from 8 to 8, not 16. The loophole is real.
* **Confirmed: one configuration cannot pass.** `pbo_cscv` returns `nan` when `N < 2`, and `not (nan <= 0.30)` adds "PBO nan > 0.30" to `why`. That is why H15 shows PBO "—". A single pre-registered rule (D, E, H-MS1) is rejected by construction.
* **Confirmed: void trials stay in σ_trials.** The `void_run` set is used only for the holdout flag (line 101-102). The comment says this is intentional; the side effect on H5's sr0 is what the statistician describes.
* **Correction to the recap:** `trials.ndjson` has 221 *lines*, but only **210 are configuration trials**. The other 11 are 10 `holdout_opened` lines and 1 `void_run` line. Largest per id: H5 27, H1 24, H2/H3/H4 18.
* BH-FDR runs only in the family listing (`status`), not in `evaluate`. A `findings/*.json` that says "passed" is therefore not yet FDR-cleared.

## 2. Access from Spain (not verified, no browsing; the owner must check)
* **Hyperliquid:** permissionless, no KYC. To our knowledge its front end blocks the US and some other jurisdictions, not Spain, but this can change. Perps are MiFID derivatives, so an unauthorised venue gives no investor protection and no recourse. Gains are taxable (IRPF savings base). Foreign crypto holdings over €50 k must be declared on Modelo 721. **Usable, probably; grey and unprotected.**
* **Binance derivatives for EEA retail:** we are uncertain they are available after MiCA and the earlier national restrictions. The "long Binance perp" hedge leg in D may not exist for Pau.
* **Polymarket:** it holds no DGOJ gambling licence. Several EU countries have blocked it, and we do not know Spain's current status. **Likely unlicensed gambling for a Spanish resident.** This is the weakest access of all six directions.
* **A:** US-domiciled ETFs (SPY, IEF) cannot be bought by EU retail under PRIIPs. Any expression of A has to use UCITS twins or futures. That is easy to fix, but it changes the cost assumptions.

## 3. Votes

| Seat | A | B | C | D | E | F | Ranking |
|---|---|---|---|---|---|---|---|
| Microstructure | 3·5·4·2 = 14 | 3·2·3·3 = 11 | 3·2·1·2 = 8 | 4·4·2·4 = 14 | 2·3·4·2 = 11 | 1·5·5·3 = 14 | D > A > F > B > E > C |
| Macro | 3·5·5·3 = 16 | 2·2·3·2 = 9 | 2·2·1·1 = 6 | 3·4·2·3 = 12 | 2·2·4·2 = 10 | 1·5·5·4 = 15 | A > F > D > E > B > C |
| Crypto | 3·4·4·2 = 13 | 3·2·3·3 = 11 | 2·2·1·2 = 7 | 3·5·2·3 = 13 | 2·2·5·1 = 10 | 1·5·5·3 = 14 | F > A > D > B > E > C |
| Statistician | 3·5·4·3 = 15 | 2·2·3·2 = 9 | 2·2·1·2 = 7 | 3·4·2·2 = 11 | 1·1·5·1 = 8 | 1·5·5·5 = 16 | F > A > D > B > E > C |
| Contrarian | 4·5·4·3 = 16 | 3·2·3·3 = 11 | 3·2·1·2 = 8 | 3·4·2·3 = 12 | 1·2·4·1 = 8 | 1·5·5·3 = 14 | A > F > D > B > C > E |

### Microstructure: objections, and what changed
* **To macro:** a 0.05-0.15 Sharpe gain on a small vol-managed book is worth tens of euros a year. The 2y continuation (1 bp gross) was never checked against the half-tick spread of a retail instrument.
* **To crypto:** a forward H19 that needs 13-30 years to confirm (statistician) can only kill, never confirm. That makes it a monitor, not a direction.
* **To the statistician:** F is right and earns nothing. A 2 bp execution saving on a few rebalances a year is rounding error.
* **To the contrarian:** stage 2 of A is short variance, the same crash put you charge D with, and it lacks D's funding income.
* **What changed:** B drops from 2nd to 4th. The crypto seat's own adverse-selection point stands, and 60 fills is under the statistician's 155 for a 2 bp effect. D stays 1st, but only as a test on `hl_funding_all` that already exists, reported with the tail stress next to the Sharpe.

### Macro: objections, and what changed
* **To microstructure:** 3-8 %/y over cash is a 2023-26 bull-market number. Funding went negative for months in 2022, which is not in HL's sample.
* **To crypto:** liquidation events cluster in a handful of cascade days. "1,500 events" over 20 coins may be fewer than 30 independent episodes.
* **To the statistician:** "thousands of days" of vol data still means about 3 vol crashes since 2011. QLIKE gains concentrate there, so the effective N is far smaller than the day count.
* **To the contrarian:** C depends on a venue that is probably unlicensed for Pau, and the liquidity rewards can be withdrawn at will.
* **What changed:** E drops to 4th. Macro concedes that freezing it costs nothing, and that it answers nothing before mid-2028. A stays 1st, but it must be scored on forecast loss at equal mean exposure. Its Sharpe gain (≈ 0.1) is below the 0.44 that 14 OOS years can detect.

### Crypto: objections, and what changed
* **To microstructure:** the Binance hedge leg may be unavailable to EEA retail, and an HL-spot hedge sits on a thin venue. We hold no ADL or venue-failure data to replay.
* **To macro:** SPY/IEF cannot be bought (PRIIPs). The 15-min intraday test also rests on a home PC that has to be up on exactly the release minutes.
* **To the statistician:** a 5 % QLIKE gain turns into a vol-targeting Sharpe gain that the literature finds fragile (Cederburg et al.). "Detectable but worthless" is the likely outcome.
* **To the contrarian:** the maker P&L in C is largely a platform subsidy (rewards), not a counterparty mispricing. It lasts only as long as Polymarket wants it to.
* **What changed:** yes. The power table moves H19-forward (E) from a direction to a kill switch. B stays, but only with the price-only control, and it ranks below A and D.

### Statistician: objections, and what changed
* **To microstructure:** as written, D (one config) fails the gate on PBO = NaN, whatever its merit. F has to come first. B's 60 fills cannot resolve a few-bp markout.
* **To macro:** a 52 % hit-rate kill at n = 150 sits inside one standard error (≈ 4 pp). Kill on the signed mean's t instead.
* **To crypto:** the price-only control in B is a second configuration and must be booked as one. Clustered events need block-bootstrap standard errors.
* **To the contrarian:** the benchmark "HAR + VIX/VIX1D over 2011-2025" is inconsistent, because VIX1D only exists from 2023. Use VIX over the full span, and VIX1D only in a 2023+ sub-test.
* **What changed:** partly. The statistician concedes that F produces no edge by itself and votes it 1st only as a precondition. The money conversion for A, and the minimum useful effect, go into the TOML.

### Contrarian: objections, and what changed
* **To microstructure:** a pass in D only proves 2023-26 had no venue blow-up. In B we are the slowest copy of HLP, so read HLP's history first. If the house didn't earn it, we won't.
* **To macro:** nobody pays for the event-day multiplier. It is public, and the "constrained holders" story is untested.
* **To crypto:** adding a liquidity filter to H19 makes it a new configuration, not "the same" strategy. B is market making in disguise, as the crypto seat itself admits.
* **To the statistician:** the bottleneck is the absence of a payer, not the gate. ≤ 4 ids a quarter may only mean failing more slowly.
* **What changed:** C drops to 5th on legality and invisible adverse selection. Stage 2 of A (the VRP trade) is deferred until stage 1 passes and a defined-risk expression is costed.

## 4. Tally

| Direction | Total score (max 100) | Borda (6 = 1st) | Final rank |
|---|---|---|---|
| **A** Predict size, not sign | **74** | **27** | 1 |
| **F** Fix the process first | 73 | 26 | 2 (precondition, not an edge) |
| **D** Funding/basis carry | 62 | 22 | 3 |
| **B** Maker after liquidations | 51 | 14 | 4 |
| **E** Forward-only freezes | 47 | 10 | 5 |
| **C** Polymarket market making | 36 | 6 | 6 |

Reading: A and F are tied in substance. F is unanimous as a precondition (it is the only unanimous result), and A is the first real research direction. D is a risk premium worth one honest test on data we already hold. B and E are recorder-dependent and long-dated: freeze them, spend nothing on them now. C is blocked on legality.

## 5. Unanswered objections
1. **Access and legality (B, C, D):** no seat can establish whether Pau may legally and practically use HL perps, Binance derivatives or Polymarket from Spain. This is an owner question, and it gates three of the six directions.
2. **D's tail is untestable:** with 3.5 years of HL data and no ADL or venue-failure history, no test can price the crash put. A pass would mean "no blow-up yet".
3. **Adverse selection in paper fills (B, C):** snapshot books cannot see queue position. Only tiny live trading would answer this, and that needs objection 1 resolved and the owner's money.
4. **A's money conversion is small:** even a significant QLIKE gain maps to a Sharpe improvement (≈ 0.1) below what 14 OOS years can detect. Scoring on forecast loss makes A testable; it does not make A lucrative.
5. **The gate rejects every single-config pre-registration (PBO = NaN)**, and the per-id DSR invites id splitting. Only the owner can change `gate.py`, so D and E cannot pass until F is decided.
6. **No payer has been identified for A's event multiplier or for H19.** "Constrained holders" and "slow attention" are stories, not measured flows.
