<p align="center">
  <img src="docs/logo.png" alt="Proof Arena — colosseum arch locked by a proof keystone" width="560">
</p>

# Proof Arena — duels nobody can rig

Commit-reveal duels for the Parano1d BEYONDQUANTUM hackathon (Gaming & NFTs track).
Both players publish `SHA-256(move:salt)` **before** either move is revealed, so
neither side can change its pick after seeing the opponent's. Every round produces
a proof hash that anyone can recompute — no server has to be trusted for the result.

**Play it:** https://agungvg.github.io/proof-arena/

The mark: a colosseum arch — cream outer arch, amber inner arch — locked
by a red proof keystone, the hash that holds the arena honest —
`assets/logo.svg`, `favicon.svg`, `assets/og.png`.

![Proof Arena](docs/screenshot.png)

![Proof Arena on mobile](docs/screenshot-mobile.png)

## What's live

- **Best-of-3 duels** in the browser: the House commitment hash is on screen
  before you move; reveal shows both moves, both salts, hash checks, and the
  round proof. Three difficulties (Casual / Sharp / Ruthless) change how the
  House guesses from your *past* revealed moves — it still commits before you
  move, so the proof holds at every level.
- **Proof verifier tab** — paste a move, salt, and commitment, or a full
  proof JSON; the page recomputes everything locally. A proof copied from the
  page verifies in the Python core unchanged (canonical JSON, pinned by test).
- **Match history** — every finished match stored locally with its round
  proofs; copy proof JSON or share the result text from any entry.
- **Standings + streaks** — local season table, win rate, current/best
  streaks for you and the House, and a by-difficulty record (localStorage in
  the browser, `Season` / `streaks()` in Python): 3 points per match win.
- **Mobile-first layout** — thumb-reach bottom navigation, 44px+ touch
  targets, the whole duel on one 390px screen, animations that respect
  `prefers-reduced-motion`.
- **Python core** (`proof_arena.py`, stdlib only): `Duel`, `Match` (best-of
  series, draws replay), `Season` standings, `verify_proof()` for published
  records, and a CLI.

## Run it

```bash
python3 proof_arena.py            # scripted best-of-3, prints commitments + proofs
python3 proof_arena.py verify --commitment strike <salt> <commitment-hex>
echo '<round-record-json>' | python3 proof_arena.py verify
python3 -m pytest -q              # 14 tests
```

Tests cover the attacks that matter: revealing a different move than committed,
revealing before both sides commit, double-committing, forged winners, and
tampered move records — all rejected.

## How a round stays honest

1. **Commit** — each side hashes `move:salt` and publishes only the hash.
2. **Play** — moves are chosen without seeing the opponent's pick.
3. **Reveal** — moves and salts come out; recomputing the hash proves the
   move was locked in from the start.
4. **Proof** — players, moves, commitments, and winner are hashed into one
   value. Change any field and verification fails.

Moves: Strike beats Surge, Surge beats Guard, Guard beats Strike.

## Honest status & roadmap

The first prototype was built in December 2026 (commit-reveal core + tests);
this January 2027 build adds the full game, verifier, standings, and season
logic for the Jan 1–14 hackathon window.

**Not live yet** (roadmap, not features): NFT rewards for champions,
Parano1d on-chain settlement of match proofs, and shared on-chain season
standings. The House opponent and local standings are browser-local today.

## Demo

Silent 70s walkthrough: [docs/demo.mp4](docs/demo.mp4)
