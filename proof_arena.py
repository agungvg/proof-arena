"""Proof Arena: commit-reveal duels with verifiable outcomes for Parano1d."""
import hashlib, json, secrets

MOVES = ("strike", "guard", "surge")
BEATS = {"strike": "surge", "surge": "guard", "guard": "strike"}

def commit(move: str, salt: str) -> str:
    assert move in MOVES
    return hashlib.sha256(f"{move}:{salt}".encode()).hexdigest()

def verify(move: str, salt: str, commitment: str) -> bool:
    return secrets.compare_digest(commit(move, salt), commitment)

def resolve(a: str, b: str) -> str:
    if a == b: return "draw"
    return "a" if BEATS[a] == b else "b"

class Duel:
    def __init__(self, a: str, b: str):
        self.a, self.b = a, b
        self.commits, self.reveals = {}, {}
    def play_commit(self, player: str, commitment: str):
        assert player in (self.a, self.b) and player not in self.commits
        self.commits[player] = commitment
    def reveal(self, player: str, move: str, salt: str):
        assert verify(move, salt, self.commits[player]), "reveal does not match commitment"
        self.reveals[player] = move
    def result(self) -> dict:
        assert len(self.reveals) == 2, "both players must reveal"
        winner = resolve(self.reveals[self.a], self.reveals[self.b])
        proof = hashlib.sha256(json.dumps(
            {"a": self.a, "b": self.b, "moves": self.reveals,
             "commits": self.commits, "winner": winner},
            sort_keys=True).encode()).hexdigest()
        return {"winner": winner, "moves": dict(self.reveals), "proof": proof}

if __name__ == "__main__":
    d = Duel("alice", "bob")
    sa, sb = secrets.token_hex(8), secrets.token_hex(8)
    d.play_commit("alice", commit("strike", sa))
    d.play_commit("bob", commit("surge", sb))
    d.reveal("alice", "strike", sa); d.reveal("bob", "surge", sb)
    print(json.dumps(d.result(), indent=2))
