"""Proof Arena: commit-reveal duels with verifiable outcomes for Parano1d.

Core rule: both players publish SHA-256(move:salt) before either reveals.
After reveal, anyone can recompute the commitments and the match proof.
No server has to be trusted for the result.
"""
import argparse
import hashlib
import json
import secrets
import sys

MOVES = ("strike", "guard", "surge")
BEATS = {"strike": "surge", "surge": "guard", "guard": "strike"}
POINTS = {"win": 3, "draw": 1, "loss": 0}
COUNTER = {"strike": "guard", "guard": "surge", "surge": "strike"}
# How often the House counters its prediction of your next move.
# It commits before you move and only learns from revealed rounds,
# so difficulty never breaks the commit-reveal guarantee.
DIFFICULTIES = {"casual": 0.0, "sharp": 0.6, "ruthless": 0.85}


def commit_token(token: str, salt: str, allowed: tuple) -> str:
    if token not in allowed:
        raise ValueError(f"unknown token: {token!r} (choose from {allowed})")
    if not salt:
        raise ValueError("salt must not be empty")
    return hashlib.sha256(f"{token}:{salt}".encode()).hexdigest()


def commit(move: str, salt: str) -> str:
    return commit_token(move, salt, MOVES)


def verify(move: str, salt: str, commitment: str) -> bool:
    try:
        return secrets.compare_digest(commit(move, salt), commitment)
    except ValueError:
        return False


def resolve(a: str, b: str) -> str:
    """Return 'a', 'b', or 'draw' for one round."""
    if a not in MOVES or b not in MOVES:
        raise ValueError(f"unknown move in {a!r} vs {b!r}")
    if a == b:
        return "draw"
    return "a" if BEATS[a] == b else "b"


def proof_hash(record: dict) -> str:
    body = {k: record[k] for k in ("a", "b", "moves", "commits", "winner")}
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()


def verify_proof(record: dict) -> bool:
    """Recompute winner and proof from a published match record."""
    try:
        moves, commits = record["moves"], record["commits"]
        a, b = record["a"], record["b"]
        if set(moves) != {a, b} or set(commits) != {a, b}:
            return False
        if resolve(moves[a], moves[b]) != record["winner"]:
            return False
        return secrets.compare_digest(proof_hash(record), record["proof"])
    except (KeyError, TypeError, ValueError):
        return False


def predicted_move(history: list[str]) -> str | None:
    """The move a player plays most often (ties: first in MOVES order)."""
    if not history:
        return None
    counts = {m: history.count(m) for m in MOVES}
    return max(MOVES, key=lambda m: counts[m])


def house_move(history: list[str], difficulty: str = "casual", rng=None) -> str:
    """Pick the House move. `history` is the opponent's past revealed moves.

    Casual is uniform random; sharp/ruthless counter the predicted move
    with probability DIFFICULTIES[difficulty] (needs >= 2 past moves).
    The pick is still committed before the opponent moves.
    """
    if difficulty not in DIFFICULTIES:
        raise ValueError(f"unknown difficulty: {difficulty!r}")
    rng = rng or secrets.SystemRandom()
    rate = DIFFICULTIES[difficulty]
    guess = predicted_move(history)
    if rate and guess is not None and len(history) >= 2 and rng.random() < rate:
        return COUNTER[guess]
    return rng.choice(MOVES)


def streaks(results: list[str]) -> dict:
    """Current and best win streaks from match winners, oldest first.

    `results` holds the winning side per match ("a" or "b").
    """
    out = {"current": None, "current_len": 0, "best": {"a": 0, "b": 0}}
    run, who = 0, None
    for r in results:
        run = run + 1 if r == who else 1
        who = r
        out["best"][r] = max(out["best"][r], run)
    if results:
        out["current"], out["current_len"] = who, run
    return out


class Duel:
    """One round: commit both sides, then reveal both sides."""

    def __init__(self, a: str, b: str):
        if a == b:
            raise ValueError("players must differ")
        self.a, self.b = a, b
        self.commits: dict[str, str] = {}
        self.reveals: dict[str, str] = {}

    def play_commit(self, player: str, commitment: str) -> None:
        if player not in (self.a, self.b):
            raise ValueError(f"unknown player: {player!r}")
        if player in self.commits:
            raise ValueError(f"{player} already committed")
        if len(commitment) != 64:
            raise ValueError("commitment must be a SHA-256 hex digest")
        self.commits[player] = commitment

    def reveal(self, player: str, move: str, salt: str) -> None:
        if player not in self.commits:
            raise ValueError(f"{player} has not committed")
        if len(self.commits) < 2:
            raise ValueError("both players must commit before any reveal")
        if not verify(move, salt, self.commits[player]):
            raise ValueError("reveal does not match commitment")
        self.reveals[player] = move

    def result(self) -> dict:
        if len(self.reveals) != 2:
            raise ValueError("both players must reveal")
        record = {
            "a": self.a, "b": self.b,
            "moves": dict(self.reveals),
            "commits": dict(self.commits),
            "winner": resolve(self.reveals[self.a], self.reveals[self.b]),
        }
        record["proof"] = proof_hash(record)
        return record


class Match:
    """Best-of series (default best of 3). Draws replay, they do not score."""

    def __init__(self, a: str, b: str, best_of: int = 3):
        if best_of < 1 or best_of % 2 == 0:
            raise ValueError("best_of must be a positive odd number")
        self.a, self.b, self.best_of = a, b, best_of
        self.need = best_of // 2 + 1
        self.rounds: list[dict] = []

    @property
    def score(self) -> dict[str, int]:
        s = {self.a: 0, self.b: 0}
        for r in self.rounds:
            if r["winner"] in ("a", "b"):
                s[self.a if r["winner"] == "a" else self.b] += 1
        return s

    @property
    def champion(self) -> str | None:
        for player, wins in self.score.items():
            if wins >= self.need:
                return player
        return None

    def play_round(self, move_a: str, move_b: str,
                   salt_a: str | None = None, salt_b: str | None = None) -> dict:
        if self.champion:
            raise ValueError("match already decided")
        salt_a = salt_a or secrets.token_hex(8)
        salt_b = salt_b or secrets.token_hex(8)
        duel = Duel(self.a, self.b)
        duel.play_commit(self.a, commit(move_a, salt_a))
        duel.play_commit(self.b, commit(move_b, salt_b))
        duel.reveal(self.a, move_a, salt_a)
        duel.reveal(self.b, move_b, salt_b)
        record = duel.result()
        record["salts"] = {self.a: salt_a, self.b: salt_b}
        self.rounds.append(record)
        return record

    def summary(self) -> dict:
        return {"a": self.a, "b": self.b, "best_of": self.best_of,
                "score": self.score, "champion": self.champion,
                "rounds": self.rounds}


class Season:
    """Standings across matches: 3 points per match win, 1 per drawn match."""

    def __init__(self):
        self.table: dict[str, dict[str, int]] = {}

    def _row(self, player: str) -> dict[str, int]:
        return self.table.setdefault(
            player, {"played": 0, "won": 0, "drawn": 0, "lost": 0, "points": 0})

    def record_match(self, summary: dict) -> None:
        a, b, champ = summary["a"], summary["b"], summary["champion"]
        ra, rb = self._row(a), self._row(b)
        ra["played"] += 1
        rb["played"] += 1
        if champ is None:
            for row in (ra, rb):
                row["drawn"] += 1
                row["points"] += POINTS["draw"]
        else:
            winner, loser = (ra, rb) if champ == a else (rb, ra)
            winner["won"] += 1
            winner["points"] += POINTS["win"]
            loser["lost"] += 1

    def standings(self) -> list[dict]:
        rows = [{"player": p, **stats} for p, stats in self.table.items()]
        return sorted(rows, key=lambda r: (-r["points"], -r["won"], r["player"]))


def audit_match(rounds: list[dict]) -> dict:
    """Audit a whole match: every round proof verifies, champion consistent."""
    bad = [i for i, r in enumerate(rounds) if not verify_proof(r)]
    wins = {"a": 0, "b": 0}
    for r in rounds:
        if r.get("winner") in wins:
            wins[r["winner"]] += 1
    champion = "a" if wins["a"] >= 2 else "b" if wins["b"] >= 2 else None
    return {"valid": not bad, "rounds": len(rounds), "bad_rounds": bad,
            "wins": wins, "champion": champion}

# --- Kart Arena: Aurora Snow Kart, modified for Parano1d (Jan 2027) ---
# The kart game itself (Aurora Snow Kart on RUN) pre-exists from Dec 2026;
# the Parano1d modification is this verifiable layer: each racer hash-locks a
# loadout item before the race, reveals after, and the race result is bound
# into one proof hash anyone can recompute. The proof attests the loadouts
# were locked pre-race and the reported result was not altered afterwards;
# it does not by itself attest what happened inside the external RUN race
# (on-chain result attestation is roadmap).
KART_ITEMS = ("turbo", "shield", "snowball")
KART_BEATS = {"turbo": "shield", "shield": "snowball", "snowball": "turbo"}


def kart_commit(item: str, salt: str) -> str:
    return commit_token(item, salt, KART_ITEMS)


def resolve_kart(a: str, b: str) -> str:
    if a not in KART_ITEMS or b not in KART_ITEMS:
        raise ValueError(f"unknown kart item in {a!r} vs {b!r}")
    if a == b:
        return "draw"
    return "a" if KART_BEATS[a] == b else "b"


def kart_proof_hash(record: dict) -> str:
    body = {k: record[k] for k in
            ("kind", "a", "b", "loadouts", "commits", "winner", "race")}
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()


def play_kart_duel(loadout_a: str, loadout_b: str, race: dict,
                   salt_a: str | None = None, salt_b: str | None = None) -> dict:
    """Commit both loadouts, reveal, bind the reported race result to a proof.

    `race` is the reported result, e.g. {"track": "aurora", "positions":
    {"you": 1, "house": 2}} — whatever fields it carries are hashed in.
    """
    salt_a = salt_a or secrets.token_hex(8)
    salt_b = salt_b or secrets.token_hex(8)
    record = {
        "kind": "kart", "a": "you", "b": "house",
        "loadouts": {"you": loadout_a, "house": loadout_b},
        "commits": {"you": kart_commit(loadout_a, salt_a),
                    "house": kart_commit(loadout_b, salt_b)},
        "winner": resolve_kart(loadout_a, loadout_b),
        "race": race,
        "salts": {"you": salt_a, "house": salt_b},
    }
    record["proof"] = kart_proof_hash(record)
    return record


def verify_kart_proof(record: dict) -> bool:
    """Recompute loadout winner, commitments (if salts present), and proof."""
    try:
        if record.get("kind") != "kart":
            return False
        a, b = record["a"], record["b"]
        loadouts, commits = record["loadouts"], record["commits"]
        if set(loadouts) != {a, b} or set(commits) != {a, b}:
            return False
        if resolve_kart(loadouts[a], loadouts[b]) != record["winner"]:
            return False
        salts = record.get("salts") or {}
        for player in (a, b):
            if player in salts and not secrets.compare_digest(
                    kart_commit(loadouts[player], salts[player]), commits[player]):
                return False
        return secrets.compare_digest(kart_proof_hash(record), record["proof"])
    except (KeyError, TypeError, ValueError):
        return False


def demo() -> dict:
    match = Match("alice", "bob", best_of=3)
    match.play_round("strike", "surge")
    match.play_round("guard", "surge")
    match.play_round("surge", "guard")
    season = Season()
    season.record_match(match.summary())
    return {"match": match.summary(), "standings": season.standings()}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="proof_arena", description=__doc__)
    sub = parser.add_subparsers(dest="cmd")
    sub.add_parser("demo", help="play a scripted best-of-3 and print proofs")
    sub.add_parser("kart-demo", help="scripted Kart Arena loadout duel + race proof")
    p_verify = sub.add_parser("verify", help="verify a match record JSON from stdin")
    p_verify.add_argument("--commitment", action="store_true",
                          help="verify one move:salt against a commitment instead")
    p_verify.add_argument("move", nargs="?")
    p_verify.add_argument("salt", nargs="?")
    p_verify.add_argument("commitment", nargs="?")
    args = parser.parse_args(argv)

    if args.cmd == "verify" and args.commitment:
        ok = bool(args.move and args.salt) and verify(args.move, args.salt, args.commitment)
        print("VALID" if ok else "INVALID")
        return 0 if ok else 1
    if args.cmd == "verify":
        try:
            record = json.load(sys.stdin)
        except json.JSONDecodeError as exc:
            print(f"INVALID (bad JSON: {exc})")
            return 1
        ok = (verify_kart_proof(record) if isinstance(record, dict)
              and record.get("kind") == "kart" else verify_proof(record))
        print("VALID" if ok else "INVALID")
        return 0 if ok else 1
    if args.cmd == "kart-demo":
        record = play_kart_duel(
            "turbo", "shield",
            {"track": "aurora-snow-kart", "positions": {"you": 1, "house": 2}})
        print(json.dumps(record, indent=2))
        return 0
    print(json.dumps(demo(), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
