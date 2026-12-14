from game import *
import pytest
from collections import Counter


def duel():
    g = start(["A", "B"])
    g.update(turn=0, wait=[0])
    g["p"][0].update(hand=["Duque", "Assassino"], gold=7)
    g["p"][1].update(hand=["Condessa", "Capitão"], gold=2)
    return g


@pytest.mark.parametrize(
    "act,amount", [("Renda", 8), (aid, 9), ("Imposto", 10), ("Roubo", 9)]
)
def test_income(act, amount):
    g = duel()
    move(g, 0, act, 1)
    while g["phase"] != "turn":
        move(g, 1, "pass")
    assert g["p"][0]["gold"] == amount
    assert g["p"][1]["gold"] == (0 if act == "Roubo" else 2)


def test_mandatory():
    g = duel()
    g["p"][0]["gold"] = 10
    for args in [(0, "Imposto"), (1, "Renda"), (0, "Golpe", 0), (0, "gold", 900)]:
        with pytest.raises(ValueError):
            move(g, *args)
    move(g, 0, "Golpe", 1)
    move(g, 1, "reveal", 0)
    assert g["p"][0]["gold"] == 3 and g["p"][1]["lost"] == ["Condessa"]


@pytest.mark.parametrize("act,r", [(a, b) for a in blocks for b in blocks[a]])
@pytest.mark.parametrize("truth", [True, False, None])
def test_defense(act, r, truth):
    g = duel()
    g["p"][1]["hand"] = [r if truth else "Assassino", "Assassino"]
    move(g, 0, act, 1)
    if act != aid:
        move(g, 1, "pass")
    move(g, 1, "block", r)
    if truth == None:
        move(g, 0, "pass")
    else:
        move(g, 0, "challenge")
        assert g["wait"] == [0 if truth else 1]
        while g["phase"] == "lose":
            move(g, g["wait"][0], "reveal", 0)
    assert g["p"][0]["gold"] == (
        4 if act == "Assassinato" else 9 if truth == False else 7
    )
    if act == "Assassinato" and truth == False:
        assert g["ranking"] == [0, 1]


@pytest.mark.parametrize("truth", [True, False])
def test_attack(truth):
    g = duel()
    if not truth:
        g["p"][0]["hand"] = ["Duque"] * 2
    move(g, 0, "Assassinato", 1)
    move(g, 1, "challenge")
    move(g, int(truth), "reveal", 0)
    assert g["p"][0]["gold"] == (4 if truth else 7)
    if truth:
        move(g, 1, "pass")
        move(g, 1, "reveal", 0)
        assert g["ranking"] == [0, 1]


def test_exchange():
    g = duel()
    move(g, 0, "Troca")
    move(g, 1, "pass")
    assert not public(g, 1)["draw"]
    with pytest.raises(ValueError):
        move(g, 0, "return", [1, 1])
    new = g["draw"][:]
    move(g, 0, "return", [0, 1])
    assert g["p"][0]["hand"] == new


@pytest.mark.parametrize("n", range(2, 7))
def test_simulation(n):
    for _ in range(100):
        g = start(list("ABCDEF")[:n])
        assert len(g["deck"]) == 15 - 2 * n and all(
            len(x["hand"]) == 2 and x["gold"] == (1 if n == 2 and j == g["turn"] else 2)
            for j, x in enumerate(g["p"])
        )
        for k in range(2000):
            assert Counter(
                g["deck"] + g["draw"] + sum([x["hand"] + x["lost"] for x in g["p"]], [])
            ) == Counter(roles * 3)
            if g["phase"] == "over":
                break
            i = rng.choice(g["wait"])
            v = public(g, i)
            assert all(j == i or not any(x["hand"]) for j, x in enumerate(v["p"]))
            move(g, i, *bot(v, i, i % 2))
        assert len(set(g["ranking"])) == n
