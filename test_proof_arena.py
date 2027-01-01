import json

import pytest

from proof_arena import (Duel, Match, Season, commit, demo, main, resolve,
                         verify, verify_proof)


def test_resolve_all_pairs():
    assert resolve("strike", "surge") == "a"
    assert resolve("surge", "guard") == "a"
    assert resolve("guard", "strike") == "a"
    assert resolve("surge", "strike") == "b"
    assert resolve("guard", "guard") == "draw"
    with pytest.raises(ValueError):
        resolve("kick", "guard")


def test_commit_reveal_roundtrip():
    c = commit("guard", "s1")
    assert verify("guard", "s1", c)
    assert not verify("strike", "s1", c)
    assert not verify("guard", "wrong-salt", c)
    with pytest.raises(ValueError):
        commit("kick", "s1")
    with pytest.raises(ValueError):
        commit("guard", "")


def test_reveal_before_both_commits_rejected():
    d = Duel("a", "b")
    d.play_commit("a", commit("strike", "x"))
    with pytest.raises(ValueError):
        d.reveal("a", "strike", "x")


def test_cheating_reveal_rejected():
    d = Duel("a", "b")
    d.play_commit("a", commit("strike", "x"))
    d.play_commit("b", commit("surge", "y"))
    with pytest.raises(ValueError):
        d.reveal("a", "guard", "x")  # committed strike, tries guard


def test_double_commit_and_unknown_player_rejected():
    d = Duel("a", "b")
    d.play_commit("a", commit("strike", "x"))
    with pytest.raises(ValueError):
        d.play_commit("a", commit("guard", "x"))
    with pytest.raises(ValueError):
        d.play_commit("mallory", commit("guard", "x"))


def test_duel_proof_verifies_and_tamper_fails():
    d = Duel("a", "b")
    d.play_commit("a", commit("strike", "x"))
    d.play_commit("b", commit("surge", "y"))
    d.reveal("a", "strike", "x")
    d.reveal("b", "surge", "y")
    record = d.result()
    assert record["winner"] == "a" and len(record["proof"]) == 64
    assert verify_proof(record)
    forged = dict(record, winner="b")
    assert not verify_proof(forged)
    forged_moves = json.loads(json.dumps(record))
    forged_moves["moves"]["b"] = "guard"
    assert not verify_proof(forged_moves)


def test_match_best_of_three_and_draws_replay():
    m = Match("alice", "bob", best_of=3)
    m.play_round("strike", "strike")   # draw, no score
    m.play_round("strike", "surge")    # alice
    assert m.champion is None
    m.play_round("surge", "guard")     # alice takes it 2-0
    assert m.champion == "alice"
    assert m.score == {"alice": 2, "bob": 0}
    with pytest.raises(ValueError):
        m.play_round("guard", "guard")
    assert all(verify_proof(r) for r in m.rounds)


def test_match_rejects_even_best_of():
    with pytest.raises(ValueError):
        Match("a", "b", best_of=4)


def test_season_standings_points_and_order():
    season = Season()
    m1 = Match("alice", "bob")
    m1.play_round("strike", "surge"); m1.play_round("surge", "guard")
    season.record_match(m1.summary())
    m2 = Match("bob", "carol")
    m2.play_round("guard", "strike"); m2.play_round("strike", "surge")
    season.record_match(m2.summary())
    rows = season.standings()
    assert [r["player"] for r in rows] == ["alice", "bob", "carol"]
    assert rows[0]["points"] == 3 and rows[1]["points"] == 3
    assert rows[1]["played"] == 2 and rows[2]["points"] == 0


def test_demo_shape():
    out = demo()
    assert out["match"]["champion"] == "alice"
    assert out["standings"][0]["player"] == "alice"


def test_cli_verify_commitment(capsys):
    c = commit("surge", "pepper")
    assert main(["verify", "--commitment", "surge", "pepper", c]) == 0
    assert "VALID" in capsys.readouterr().out
    assert main(["verify", "--commitment", "guard", "pepper", c]) == 1


def test_house_move_difficulty():
    import random
    from proof_arena import house_move, predicted_move
    assert predicted_move([]) is None
    assert predicted_move(["strike", "guard", "strike"]) == "strike"
    # Ruthless with a rigged rng (random() -> 0.0 < 0.85) counters the habit.
    class Rigged:
        def random(self): return 0.0
        def choice(self, seq): return seq[0]
    assert house_move(["strike", "strike", "guard"], "ruthless", Rigged()) == "guard"
    # Casual never counters on purpose; too little history also plays random.
    assert house_move(["strike"] * 9, "casual", Rigged()) == "strike"  # choice[0]
    assert house_move(["strike"], "ruthless", Rigged()) == "strike"
    rng = random.Random(7)
    assert all(house_move(["guard", "guard"], "sharp", rng) in
               ("strike", "guard", "surge") for _ in range(50))
    with pytest.raises(ValueError):
        house_move([], "impossible")


def test_streaks():
    from proof_arena import streaks
    assert streaks([]) == {"current": None, "current_len": 0,
                           "best": {"a": 0, "b": 0}}
    s = streaks(["a", "a", "b", "a", "a", "a"])
    assert s["current"] == "a" and s["current_len"] == 3
    assert s["best"] == {"a": 3, "b": 1}
    s = streaks(["b", "b", "a"])
    assert s["current"] == "a" and s["current_len"] == 1 and s["best"]["b"] == 2


def test_proof_canonical_form_matches_browser():
    # The browser builds this exact string (sorted keys, ", " / ": "
    # separators) before hashing; pin it so web and Python proofs agree.
    import hashlib
    record = {"a": "you", "b": "house",
              "moves": {"you": "strike", "house": "surge"},
              "commits": {"you": "aa" * 32, "house": "bb" * 32},
              "winner": "a"}
    canonical = ('{"a": "you", "b": "house", "commits": {"house": "'
                 + "bb" * 32 + '", "you": "' + "aa" * 32 + '"}, '
                 '"moves": {"house": "surge", "you": "strike"}, "winner": "a"}')
    from proof_arena import proof_hash
    assert proof_hash(record) == hashlib.sha256(canonical.encode()).hexdigest()

def test_audit_match_valid_and_tampered():
    from proof_arena import audit_match, demo
    rec = demo()
    rounds = rec["match"]["rounds"]
    a = audit_match(rounds)
    assert a["valid"] and a["rounds"] == len(rounds)
    bad = [dict(r) for r in rounds]; bad[0] = dict(bad[0], winner="a" if bad[0].get("winner")!="a" else "b")
    assert not audit_match(bad)["valid"]

def test_kart_loadout_cycle_and_commit():
    from proof_arena import kart_commit, resolve_kart
    assert resolve_kart("turbo", "shield") == "a"
    assert resolve_kart("shield", "snowball") == "a"
    assert resolve_kart("snowball", "turbo") == "a"
    assert resolve_kart("turbo", "turbo") == "draw"
    assert len(kart_commit("turbo", "s")) == 64
    with pytest.raises(ValueError):
        kart_commit("strike", "s")  # duel move is not a kart loadout
    with pytest.raises(ValueError):
        resolve_kart("turbo", "banana")


def test_kart_proof_verifies_and_tamper_fails():
    from proof_arena import play_kart_duel, verify_kart_proof
    rec = play_kart_duel("snowball", "turbo",
                         {"track": "aurora-snow-kart",
                          "positions": {"you": 1, "house": 3}},
                         salt_a="aa", salt_b="bb")
    assert rec["winner"] == "a" and verify_kart_proof(rec)
    # Altered race result, loadout, winner, or salt all break the proof.
    import copy
    for mutate in (
        lambda r: r["race"]["positions"].update(you=2),
        lambda r: r["loadouts"].update(you="shield"),
        lambda r: r.update(winner="b"),
        lambda r: r["salts"].update(you="zz"),
        lambda r: r.update(kind="duel"),
    ):
        bad = copy.deepcopy(rec); mutate(bad)
        assert not verify_kart_proof(bad)


def test_kart_proof_canonical_form_matches_browser():
    # Browser canonical() must hash the identical string (sorted keys).
    import hashlib
    from proof_arena import kart_proof_hash
    record = {"kind": "kart", "a": "you", "b": "house",
              "loadouts": {"you": "turbo", "house": "shield"},
              "commits": {"you": "aa" * 32, "house": "bb" * 32},
              "winner": "a",
              "race": {"positions": {"house": 2, "you": 1},
                       "track": "aurora-snow-kart"}}
    canonical = ('{"a": "you", "b": "house", "commits": {"house": "'
                 + "bb" * 32 + '", "you": "' + "aa" * 32 + '"}, '
                 '"kind": "kart", "loadouts": {"house": "shield", '
                 '"you": "turbo"}, "race": {"positions": {"house": 2, '
                 '"you": 1}, "track": "aurora-snow-kart"}, "winner": "a"}')
    assert kart_proof_hash(record) == hashlib.sha256(canonical.encode()).hexdigest()
