<p align="center">
  <img src="docs/logo.png" alt="Proof Arena — colosseum arch locked by a proof keystone" width="560">
</p>

# Proof Arena Kart — NFT kart racing nobody can rig

One game-first site for the Parano1d BEYONDQUANTUM hackathon (Gaming & NFTs track):
the playable 4v4 NFT kart game up front, with commit-reveal duels, NFT collection,
proof verifier and guide in the same design system (Play / NFT / Duel / Verify / Guide).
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

- **Live chain strip** — Parano1d tip height, wallets and NOID price from the public Noidium API (read-only, labelled).

- **Best-of-3 duels** in the browser: the House commitment hash is on screen
  before you move; reveal shows both moves, both salts, hash checks, and the
  round proof. Three difficulties (Casual / Sharp / Ruthless) change how the
  House guesses from your *past* revealed moves — it still commits before you
  move, so the proof holds at every level.
- **Proof verifier** — paste a move, salt, and commitment, or a full
  proof JSON; the page recomputes everything locally. A proof copied from the
  page verifies in the Python core unchanged (canonical JSON, pinned by test).
- **Match history** — every finished match stored locally with its round
  proofs; copy proof JSON or share the result text from any entry.
- **Standings + streaks** — local season table, win rate, current/best
  streaks for you and the House, and a by-difficulty record (localStorage in
  the browser, `Season` / `streaks()` in Python): 3 points per match win.
- **Proof Arena Kart** ([kart/](kart/), playable in the browser) — the full
  4v4 snow-kart game (3 laps, drift boost, items, online 4v4 rooms), ported
  and modified for Parano1d: an **NFT kart collection** (6 racers, rarity
  tiers, token IDs, real in-race speed/grip/item-power stats — pick a card,
  race that kart), House loadout hash-locked **before** you pick yours, both
  loadouts granted as real starting items, and the finish result sealed into
  a race proof at the results screen (copyable JSON). Win the team race to
  earn an NFT reward card bound to the proof hash. In-game NFT cards today;
  on-chain mint on Parano1d is roadmap.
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
python3 proof_arena.py kart-demo   # Kart Arena loadout duel + race proof
python3 -m pytest -q              # 18 tests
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

**Pre-existing game disclosure:** Aurora Snow Kart was built and published on
RUN in December 2026 (Winter Jam), before this hackathon. The January 2027
Parano1d modification is Proof Arena Kart in this repo: the game ported and
rebranded, NFT kart collection, commit-reveal loadouts, and race proofs sealed
at the finish. The proof attests the House loadout was locked before the
player picked and the sealed result was not altered after the finish.

**Not live yet** (roadmap, not features): NFT rewards for champions (incl.
kart items), Parano1d on-chain settlement of match/race proofs, attested
on-chain race results, and shared on-chain season standings. The House
opponent and local standings are browser-local today.

## Demo

Silent walkthrough incl. Proof Arena Kart gameplay: [docs/demo.mp4](docs/demo.mp4)
