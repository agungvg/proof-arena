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
