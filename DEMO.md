# Demo script (under 3 minutes)

1. Open https://agungvg.github.io/proof-arena/ — game-first hero: Proof Arena Kart
   cover, big Play button, NFT collection, live chain chip. Nav: Play / NFT / Duel / Verify / Guide.
2. Pick a move: your commitment appears next to the House's.
3. Reveal: both moves, both salts, both hash checks pass, round proof shown.
4. Copy the House move + salt + commitment into the Verify tab → VALID.
   Change one character of the salt → INVALID.
5. Finish the best-of-3: copy the proof JSON, share the result text, then
   show match history + standings updating in the Duel tab sidebar.
   Switch to Sharp/Ruthless and note the House still commits first.
6. Play → Play now (or NFT tab → pick a kart): NFT kart collection (rarity + real
   stats), House loadout hash already locked, pick your loadout item + kart,
   race the full 4v4 game, finish → loadout reveal + sealed race proof, win
   → NFT reward card. (Pre-existing Dec 2026 RUN game, modified Jan 2027.)
7. Terminal: `python3 proof_arena.py` (same loop, scripted match),
   `python3 proof_arena.py kart-demo`, and `python3 -m pytest -q`
   (18 tests, incl. cheating-reveal and tampered race-proof rejection).
8. Close honestly: in-game NFT cards live; on-chain mint + Parano1d settlement are roadmap.
