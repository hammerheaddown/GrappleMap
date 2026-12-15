# Wrestling Studio (wrestle/)

A plain JavaScript + three.js wrestling move library built on the GrappleMap data (public domain).

- `index.html` — open it in a browser (double-click). Needs internet for three.js.
- `moves.js` — all moves, built from `../GrappleMap.txt`.
- `tools/build_moves.py` — rebuilds `moves.js` (`python tools/build_moves.py`).

Tabs: 1. Find a move (library + search), 2. Fix a move (drag any joint at any moment, lengths stay locked; undo, flip sides, swap wrestlers, save/open .json moves), 3. Make a video (TV cameras + record to .webm).
