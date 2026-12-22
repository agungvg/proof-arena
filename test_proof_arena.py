from proof_arena import Duel, commit, resolve, verify
def test_resolve():
    assert resolve("strike", "surge") == "a"
    assert resolve("guard", "guard") == "draw"
    assert resolve("guard", "surge") == "b"
def test_commit_reveal():
    c = commit("guard", "s1")
    assert verify("guard", "s1", c) and not verify("strike", "s1", c)
def test_duel_proof():
    d = Duel("a", "b")
    d.play_commit("a", commit("strike", "x")); d.play_commit("b", commit("surge", "y"))
    d.reveal("a", "strike", "x"); d.reveal("b", "surge", "y")
    r = d.result(); assert r["winner"] == "a" and len(r["proof"]) == 64
