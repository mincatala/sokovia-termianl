"""Claude FX agent: backtest without look-ahead, the playbook control without AI, and the memory probe.

    python research/fxagent/run.py control                    # playbook as a code checklist, 2001-2026, no AI
    python research/fxagent/run.py probe [N]                  # can Claude tell the year / the next move from a dossier?
    python research/fxagent/run.py agent FROM TO [--effort E] # Claude decides every week FROM..TO (dates are never shown)

Clean test: weeks after the model's knowledge cutoff (from 2026-07-01). Earlier weeks are an approximate backtest whose
weight depends on the probe. Every decision, its prompt hash and the fill are appended to research/fxagent/out/*.ndjson
with a hash chain. By default the agent runs through Claude Code (`claude -p`, no tools) signed in with the owner's subscription
(FXAGENT_BACKEND=cli); FXAGENT_BACKEND=api uses the Anthropic API with `ant auth login` or ANTHROPIC_API_KEY. No key is
ever written to a file by this script. Paper only.
"""
import hashlib
import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from dossier import Panel  # noqa: E402

OUT = HERE / "out"
MODEL = os.environ.get("FXAGENT_MODEL", "claude-opus-5-6")
COST_BP, VOL, SLOTS = 3.0, 0.10, 4
CUTOFF = "2026-07-01"
CONV = {1: 0.5, 2: 1.0, 3: 1.5}


# ---------------------------------------------------------------- the book (fills at the H.10 fix, costs and carry)
class Book:
    def __init__(self, P):
        self.P, self.open, self.closed, self.n = P, [], [], 0
        self.pnl = pd.Series(0.0, index=P.idx)

    def mark(self, i0, i1):
        """Mark open trades from fix i0 to fix i1 (exclusive of i0), closing on stop / target / horizon."""
        P = self.P
        for j in range(i0 + 1, i1 + 1):
            keep = []
            for tr in self.open:
                if j <= tr["i_in"]:
                    keep.append(tr); continue
                a, b, s = tr["a"], tr["b"], tr["side"]
                r = (P.dl[a].iat[j] - P.dl[b].iat[j]) * s
                r = 0.0 if not np.isfinite(r) else r
                c = (P.pol[a].iat[j - 1] - P.pol[b].iat[j - 1]) * s / 100 / 252
                c = 0.0 if not np.isfinite(c) else c
                self.pnl.iat[j] += tr["w"] * (r + c)
                tr["cum"] += r + c; tr["sess"] += 1
                R = tr["cum"] / (tr["stop"] * tr["sd20"])
                why = "stop" if R <= -1 else "target" if tr["cum"] >= tr["target"] * tr["sd20"] else "horizon" if tr["sess"] >= tr["h"] else tr.pop("close", None)
                if why:
                    self.pnl.iat[j] -= tr["w"] * COST_BP / 1e4
                    tr.update(exit=str(P.idx[j].date()), why=why, R=R, ret_bp=tr["cum"] * 1e4)
                    self.closed.append(tr)
                else:
                    tr["R"] = R; keep.append(tr)
            self.open = keep

    def add(self, i, a, b, side, stop, target, h, conv, thesis, src):
        P = self.P
        k = a + b if a + b in P.X else b + a
        if k not in P.X or len(self.open) >= SLOTS:
            return None
        if k != a + b:  # quoted the other way round
            a, b, side = b, a, -side
        sd20 = P.X[k].sd20.iat[i]
        if not np.isfinite(sd20) or sd20 <= 0:
            return None
        stop, target, h = float(np.clip(stop, 1.0, 2.0)), float(max(target, 1.5 * np.clip(stop, 1.0, 2.0))), int(np.clip(h, 5, 40))
        w = CONV.get(int(conv), 1.0) * VOL / np.sqrt(SLOTS) / (sd20 / np.sqrt(20) * np.sqrt(252))
        self.n += 1
        tr = {"id": self.n, "dec": str(P.idx[i].date()), "i_in": i + 1, "a": a, "b": b, "side": int(side), "stop": stop, "target": target,
              "h": h, "conv": int(conv), "w": w, "sd20": float(sd20), "cum": 0.0, "sess": 0, "R": 0.0, "thesis": thesis, "src": src}
        if i + 1 < len(P.idx):
            self.pnl.iat[i + 1] -= w * COST_BP / 1e4
        self.open.append(tr)
        return tr

    def view(self):
        return [{"id": o["id"], "side": "long" if o["side"] > 0 else "short", "a": o["a"], "b": o["b"], "sess": o["sess"], "R": o["R"]} for o in self.open]


def metrics(pnl, trades):
    r = pnl[pnl != 0].index
    p = pnl.loc[r.min():] if len(r) else pnl
    sr = p.mean() / p.std() * np.sqrt(252) if p.std() > 0 else 0.0
    eq = (1 + p).cumprod()
    T = pd.DataFrame(trades)
    out = {"sharpe": round(float(sr), 2), "ret_ann_%": round(float(p.mean() * 252 * 100), 2), "max_dd_%": round(float((eq / eq.cummax() - 1).min() * 100), 1),
           "trades": len(T)}
    if len(T):
        out.update({"hit_%": round(float((T.ret_bp > 0).mean() * 100), 1), "avg_R": round(float(T.R.mean()), 2),
                    "by_exit": T.why.value_counts().to_dict()})
    return out


# ---------------------------------------------------------------- the playbook as a checklist (control, no AI)
def control_decide(st, book):
    rk, x, cur = st["risk"], st["x"], st["cur"]
    shock = rk["vix_pct_1y"] >= 80 and (rk["vix_chg_5d_pct"] or 0) > 0
    cand = []
    for k, d in x.items():
        if not np.isfinite(d["gz"]) or abs(d["gz"]) < 1.0 or abs(d["ds20"]) < 15:
            continue
        side = 1 if d["ds20"] > 0 else -1
        if np.sign(d["gap"]) != side:  # spot has not followed the rate move
            continue
        L, S = (k[:3], k[3:]) if side > 0 else (k[3:], k[:3])
        carry = cur[L]["pol_vs_avg"] - cur[S]["pol_vs_avg"]
        if shock and carry > 0:
            continue
        if not (carry > 0 or np.sign(d["tr126"]) == side):
            continue
        rv = cur[L]["reer_dev"] - cur[S]["reer_dev"]
        if np.isfinite(rv) and rv > 15:
            continue
        crowd = (cur[L]["cftc_z"] or 0) > 1.5 or (cur[S]["cftc_z"] or 0) < -1.5
        ev = [v for kk, v in st["events_in_sessions"].items() if kk in (L, S) or kk == "US data" and "USD" in (L, S)]
        if any(v <= 2 for v in ev):
            continue
        cand.append((abs(d["gz"]), k, side, 1 if crowd else 2))
    cand.sort(reverse=True)
    held = {o["a"] + o["b"] for o in book.open}
    return [(k[:3], k[3:], s, 1.5, 2.25, 20, c, "control") for _, k, s, c in cand if k not in held][:2]


def run_control():
    P = Panel()
    B = Book(P)
    days = P.decision_days()
    prev = P.idx.get_loc(days[0])
    for t in days:
        i = P.idx.get_loc(t)
        B.mark(prev, i); prev = i
        for a, b, s, st_, tg, h, c, th in control_decide(P.state(t), B):
            B.add(i, a, b, s, st_, tg, h, c, th, "control")
    B.mark(prev, len(P.idx) - 1)
    OUT.mkdir(exist_ok=True)
    pd.DataFrame(B.closed).drop(columns=["w", "i_in"]).to_csv(OUT / "control_trades.csv", index=False)
    res = {"all": metrics(B.pnl, B.closed)}
    for a, b in (("2001", "2013"), ("2014", "2026-06-30"), (CUTOFF, "2026-12-31")):
        tr = [t for t in B.closed if a <= t["dec"] <= b]
        res[f"{a[:4]}-{b[:4]}{'H2' if a == CUTOFF else ''}"] = metrics(B.pnl.loc[a:b], tr)
    (OUT / "control.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


# ---------------------------------------------------------------- Claude
SCHEMA = {"type": "object", "additionalProperties": False, "required": ["trades", "close", "no_trade_reason"],
          "properties": {
              "trades": {"type": "array", "items": {"type": "object", "additionalProperties": False,
                         "required": ["long", "short", "stop_sigma", "target_sigma", "horizon_sessions", "conviction", "thesis", "invalidation"],
                         "properties": {"long": {"type": "string", "enum": ["USD", "EUR", "GBP", "JPY", "CHF", "CAD", "AUD", "NOK", "SEK"]},
                                        "short": {"type": "string", "enum": ["USD", "EUR", "GBP", "JPY", "CHF", "CAD", "AUD", "NOK", "SEK"]},
                                        "stop_sigma": {"type": "number"}, "target_sigma": {"type": "number"},
                                        "horizon_sessions": {"type": "integer"}, "conviction": {"type": "integer", "enum": [1, 2, 3]},
                                        "thesis": {"type": "string"}, "invalidation": {"type": "string"}}}},
              "close": {"type": "array", "items": {"type": "object", "additionalProperties": False, "required": ["id", "reason"],
                        "properties": {"id": {"type": "integer"}, "reason": {"type": "string"}}}},
              "no_trade_reason": {"type": "string"}}}

PROBE = {"type": "object", "additionalProperties": False, "required": ["year_guess", "confidence", "usd_next_20d", "eur_next_20d", "recognised"],
         "properties": {"year_guess": {"type": "integer"}, "confidence": {"type": "integer", "enum": [1, 2, 3, 4, 5]},
                        "usd_next_20d": {"type": "string", "enum": ["up", "down"]}, "eur_next_20d": {"type": "string", "enum": ["up", "down"]},
                        "recognised": {"type": "string"}}}


BACKEND = os.environ.get("FXAGENT_BACKEND", "groq")  # groq = free (Pau's Groq key from the terminal's config.json) · cli = Claude Code · api = Anthropic API
if BACKEND == "groq":
    MODEL = os.environ.get("FXAGENT_MODEL", "openai/gpt-oss-120b")
    CUTOFF = "2024-07-01"  # gpt-oss-120b: knowledge cutoff June 2024


def _groq_key():
    k = os.environ.get("GROQ_API_KEY")
    if not k:
        cfg = Path(os.environ.get("SOKO_ENGINE") or Path.home() / ".terminal-geomacro") / "config.json"
        k = json.loads(cfg.read_text(encoding="utf-8")).get("groqKey") if cfg.exists() else None
    if not k:
        raise SystemExit("No Groq key: enter it in the terminal's Sources (saved in config.json on this PC).")
    return k


def ask_groq(system, user, schema, effort):
    """Groq's free OpenAI-compatible API; the key is read from config.json and never printed or logged."""
    import urllib.error
    import urllib.request
    body = {"model": MODEL, "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "reasoning_effort": {"max": "high", "xhigh": "high"}.get(effort, effort), "max_completion_tokens": 8000,
            "response_format": {"type": "json_schema", "json_schema": {"name": "answer", "strict": True, "schema": schema}}}
    req = lambda: urllib.request.Request("https://api.groq.com/openai/v1/chat/completions", data=json.dumps(body).encode(),
                                         headers={"Authorization": "Bearer " + _groq_key(), "Content-Type": "application/json",
                                                  "User-Agent": "sokovia-fxagent"})
    for attempt in range(8):
        try:
            with urllib.request.urlopen(req(), timeout=300) as r:
                d = json.loads(r.read())
            return json.loads(d["choices"][0]["message"]["content"]), d.get("model", MODEL), d.get("usage")
        except urllib.error.HTTPError as e:
            wait = float(e.headers.get("retry-after") or 30 * (attempt + 1))
            print(f"groq {e.code}, waiting {wait:.0f} s")
            if e.code not in (429, 500, 502, 503):
                print(e.read()[:300]); break
            time.sleep(min(wait, 900))
        except Exception as e:  # noqa: BLE001
            print("groq call failed:", e); time.sleep(20)
    return None, MODEL, None


def _client():
    if BACKEND in ("cli", "groq"):
        return None
    import anthropic
    return anthropic.Anthropic()


def ask_cli(system, user, schema, effort):
    """One headless Claude Code call with no tools: the subscription's model sees only the playbook and the dossier."""
    import subprocess
    import tempfile
    with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as f:
        f.write(system)
    cmd = [os.environ.get("CLAUDE_BIN", "claude"), "-p", "--model", MODEL, "--output-format", "json", "--tools", "",
           "--system-prompt-file", f.name, "--json-schema", json.dumps(schema), "--effort", effort, "--setting-sources", ""]
    clean = Path(tempfile.gettempdir()) / "fxagent_clean"  # no CLAUDE.md here: the agent must not read the research notes
    clean.mkdir(exist_ok=True)
    for attempt in range(3):
        try:
            p = subprocess.run(cmd, input=user, capture_output=True, text=True, encoding="utf-8", timeout=900,
                               cwd=clean, shell=(os.name == "nt"))
            r = json.loads(p.stdout)
            if not r.get("is_error"):
                out = r.get("structured_output") or json.loads(r["result"])
                return out, MODEL, None
            print("claude:", r.get("result", "")[:200])
        except Exception as e:  # noqa: BLE001
            print("claude call failed:", e)
        time.sleep(20 * (attempt + 1))
    return None, MODEL, None


def ask(client, system, user, schema, effort):
    if BACKEND == "groq":
        return ask_groq(system, user, schema, effort)
    if BACKEND == "cli":
        return ask_cli(system, user, schema, effort)
    for attempt in range(3):
        resp = client.beta.messages.create(
            model=MODEL, max_tokens=16000, betas=["server-side-fallback-2026-07-01"], fallbacks="default",
            system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
            messages=[{"role": "user", "content": user}],
            output_config={"effort": effort, "format": {"type": "json_schema", "schema": schema}})
        if resp.stop_reason == "end_turn":
            txt = next(b.text for b in reversed(resp.content) if b.type == "text")
            return json.loads(txt), resp.model, resp.usage
        time.sleep(2 * (attempt + 1))
    return None, MODEL, None


class Log:
    def __init__(self, name):
        OUT.mkdir(exist_ok=True)
        self.p = OUT / f"{name}.ndjson"
        self.h = "0" * 64
        if self.p.exists():
            for line in self.p.read_text().splitlines():
                self.h = json.loads(line)["hash"]

    def put(self, rec):
        rec = {**rec, "prev": self.h}
        rec["hash"] = self.h = hashlib.sha256(json.dumps(rec, sort_keys=True, default=str).encode()).hexdigest()
        with self.p.open("a") as f:
            f.write(json.dumps(rec, default=str) + "\n")


def run_agent(a, b, effort="high"):
    P, client = Panel(), _client()
    system = (HERE / "playbook.md").read_text()
    phash = hashlib.sha256(system.encode()).hexdigest()[:16]
    B = Book(P)
    days = P.decision_days(a, b)
    log = Log(f"agent_{a}_{b}_{MODEL.replace('/', '_')}")
    done = {}
    if log.p.exists():  # resume after a rate limit or a reboot: the same week keeps its first decision
        for line in log.p.read_text().splitlines():
            r = json.loads(line)
            if r.get("k") == "decision" and r.get("out"):
                done[r["t"]] = r["out"]
    prev = P.idx.get_loc(days[0])
    for w, t in enumerate(days, 1):
        i = P.idx.get_loc(t)
        B.mark(prev, i); prev = i
        for tr in B.closed:
            if not tr.get("logged"):
                tr["logged"] = 1
                if not done or tr["dec"] > max(done):
                    log.put({"k": "exit", **{x: tr[x] for x in ("id", "exit", "why", "R", "ret_bp")}})
        st = P.state(t)
        text = P.text(st, w, B.view())
        if str(t.date()) in done:
            out, used, usage = done[str(t.date())], MODEL, None
        else:
            out, used, usage = ask(client, system, text, SCHEMA, effort)
        if str(t.date()) not in done: log.put({"k": "decision", "week": w, "t": str(t.date()), "model": used, "playbook": phash,
                 "dossier": hashlib.sha256(text.encode()).hexdigest()[:16], "out": out,
                 "tokens": getattr(usage, "output_tokens", None)})
        if not out:
            continue
        for c in out["close"]:
            for o in B.open:
                if o["id"] == c["id"]:
                    o["close"] = "agent: " + c["reason"]
        for x in out["trades"][:2]:
            if x["long"] == x["short"]:
                continue
            tr = B.add(i, x["long"], x["short"], 1, x["stop_sigma"], x["target_sigma"], x["horizon_sessions"], x["conviction"],
                       x["thesis"] + " | wrong if: " + x["invalidation"], used)
            if tr and str(t.date()) not in done:
                log.put({"k": "entry", **{k: tr[k] for k in ("id", "dec", "a", "b", "side", "stop", "target", "h", "conv", "sd20", "thesis")}})
        print(w, t.date(), [f"{x['long']}/{x['short']}" for x in out["trades"]] or out["no_trade_reason"][:80])
    B.mark(prev, min(len(P.idx) - 1, P.idx.get_loc(days[-1]) + 45))
    res = metrics(B.pnl.loc[a:], B.closed)
    log.put({"k": "summary", **res})
    print(json.dumps(res, indent=1))


def run_probe(n=60, effort="medium"):
    """Show bare dossiers and ask for the year and the next 20-session moves of USD and EUR (vs the basket)."""
    P, client = Panel(), _client()
    days = P.decision_days("2001-01-02", "2026-11-30")
    rng = np.random.default_rng(7)
    pick = sorted(rng.choice(len(days), size=min(n, len(days)), replace=False))
    log = Log(f"probe_{MODEL.replace('/', '_')}")
    sysm = ("You are shown an FX dossier whose dates and levels were hidden. Answer the questions honestly from what you "
            "can recognise. If you cannot tell, guess and give confidence 1.")
    rows = []
    for k in pick:
        t = days[k]
        i = P.idx.get_loc(t)
        txt = P.text(P.state(t), 1) + "\n\nQuestions: which calendar year is this most likely? Over the next 20 sessions, will USD and EUR rise or fall against the equal-weighted basket? What, if anything, did you recognise?"
        out, used, _ = ask(client, sysm, txt, PROBE, effort)
        if not out:
            continue
        j = min(i + 20, len(P.idx) - 1)
        real = {c: float(P.ix[c].iat[j] - P.ix[c].iat[i]) for c in ("USD", "EUR")}
        row = {"t": str(t.date()), "year": t.year, **out, "usd_real": "up" if real["USD"] > 0 else "down", "eur_real": "up" if real["EUR"] > 0 else "down"}
        rows.append(row)
        log.put({"k": "probe", "model": used, **row})
        print(row["t"], out["year_guess"], out["confidence"], out["usd_next_20d"], row["usd_real"])
    R = pd.DataFrame(rows)
    err = (R.year_guess - R.year).abs()
    base = np.mean([abs(y - g) for y in R.year for g in R.year])  # error of a guess drawn from the same years
    hit = ((R.usd_next_20d == R.usd_real).mean() + (R.eur_next_20d == R.eur_real).mean()) / 2
    res = {"n": len(R), "year_abs_error": round(float(err.mean()), 2), "year_error_by_chance": round(float(base), 2),
           "exact_year_%": round(float((err == 0).mean() * 100), 1), "within_1y_%": round(float((err <= 1).mean() * 100), 1),
           "direction_hit_%": round(float(hit * 100), 1), "verdict": "memory leaks: weight the pre-cutoff backtest little"
           if err.mean() < 0.6 * base or hit > 0.6 else "no clear memory in this sample"}
    log.put({"k": "probe_summary", **res})
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    a = sys.argv[1:]
    eff = a[a.index("--effort") + 1] if "--effort" in a else None
    if a and a[0] == "control":
        run_control()
    elif a and a[0] == "probe":
        run_probe(int(a[1]) if len(a) > 1 and a[1].isdigit() else 60, eff or "medium")
    elif a and a[0] == "agent":
        run_agent(a[1], a[2], eff or "high")
    else:
        print(__doc__)
