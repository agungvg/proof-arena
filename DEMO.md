# Demo script (under 3 minutes)

1. Open https://agungvg.github.io/proof-arena/ — point at the House
   commitment hash already locked on screen before any move is picked.
2. Pick a move: your commitment appears next to the House's.
3. Reveal: both moves, both salts, both hash checks pass, round proof shown.
4. Copy the House move + salt + commitment into the Verify tab → VALID.
   Change one character of the salt → INVALID.
5. Finish the best-of-3: copy the proof JSON, share the result text, then
   show History (match + round proofs) and Standings/streaks updating.
   Switch to Sharp/Ruthless and note the House still commits first.
6. Kart tab: Aurora Snow Kart on RUN (pre-existing Dec 2026 game), modified
   for Parano1d — House loadout hash already locked, pick Turbo/Shield/
   Snowball, enter RUN finish positions, reveal + seal race proof. Copy the
   proof into Verify → VALID; change a position → INVALID. Play link opens
   the live RUN game.
7. Terminal: `python3 proof_arena.py` (same loop, scripted match),
   `python3 proof_arena.py kart-demo`, and `python3 -m pytest -q`
   (18 tests, incl. cheating-reveal and tampered race-proof rejection).
8. Close honestly: NFT rewards + Parano1d settlement are roadmap, not live.
