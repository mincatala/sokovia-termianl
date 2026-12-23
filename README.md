# Sokovia Partners · Terminal macro

Bloomberg-style macro terminal. The page (`index.html`) runs as a Claude artifact and can be installed as a desktop app; the Node engine (`collector.mjs`) runs on the owner's PC and feeds live data.

- Live artifact: https://claude.ai/artifact/VsNQjxLVjnzMwb3sjV3fNR
- Context, rules and checks for Claude Code: see [CLAUDE.md](CLAUDE.md).

## Local preview
```
python -m http.server 8765
# open http://localhost:8765/index.html
```
Without the engine or the Claude database the page loads `snapshot.json` (public copy of the data).

## After changing the engine
```
python tools/stamp.py      # writes collector.mjs SHA into index.html
node --check collector.mjs
```

Not investment advice.
