"""Motor serializável. O transporte aplica cada comando em uma cópia isolada."""

from secrets import SystemRandom
from time import time

rng = SystemRandom()
roles = ["Duque", "Assassino", "Capitão", "Embaixador", "Condessa"]
claims = dict(zip(["Imposto", "Assassinato", "Roubo", "Troca"], roles))
aid = "Ajuda externa"
blocks = {aid: [roles[0]], "Roubo": roles[2:4], "Assassinato": [roles[4]]}
cost = {"Golpe": 7, "Assassinato": 3}
targeted = ["Golpe", "Assassinato", "Roubo"]
actions = ["Renda", aid, "Golpe", *claims]


def check(ok):
    if not ok:
        raise ValueError("Jogada indisponível. Confira a mesa.")


def start(names):
    n = len(names)
    check(2 <= n <= 6)
    deck = roles * 3
    rng.shuffle(deck)
    t = rng.randrange(n)
    players = [
        dict(
            name=name,
            hand=[deck.pop(), deck.pop()],
            lost=[],
            gold=1 if n == 2 and i == t else 2,
        )
        for i, name in enumerate(names)
    ]
    return dict(
        p=players,
        deck=deck,
        turn=t,
        round=1,
        phase="turn",
        wait=[t],
        log=[names[t] + " começa."],
        out=[],
        stats=[0, 0, 0],
        began=int(time()),
        pending={},
        draw=[],
    )


def public(g, i):
    return {
        **{
            k: g[k]
            for k in (
                "turn",
                "round",
                "phase",
                "wait",
                "log",
                "pending",
                "stats",
                "out",
                "began",
            )
        },
        "deck": len(g["deck"]),
        "draw": g["draw"] if i == g["turn"] else [],
        "p": [
            dict(x, hand=x["hand"] if i == j else [None] * len(x["hand"]))
            for j, x in enumerate(g["p"])
        ],
    }


def move(g, i, cmd, arg=None):
    p = g["p"]
    t = g["turn"]
    a = p[t]
    q = g["pending"]
    phase = g["phase"]
    log = g["log"].append
    check(i in g["wait"])

    def alive():
        return [j for j, x in enumerate(p) if x["hand"]]

    def stage(s, w):
        g.update(phase=s, wait=w)

    def finish():
        live = alive()
        for j in g["out"]:
            p[j]["gold"] = 0
        if len(live) == 1:
            g.update(duration=int(time() - g["began"]), ranking=live + g["out"][::-1])
            stage("over", [])
            return
        nxt = min(live, key=lambda j: (j - t - 1) % len(p))
        g.update(turn=nxt, round=g["round"] + 1, pending={})
        stage("turn", [nxt])

    def lose(j, after):
        g["after"] = after
        stage("lose", [j])

    def advance(step):
        act = q["act"]
        target = q.get("target")
        if step == "end":
            return finish()
        if step == "block" and act in blocks:
            w = [j for j in alive() if j != t and (act == aid or target == j)]
            if w:
                return stage("block", w)
        if act in ("Golpe", "Assassinato") and p[target]["hand"]:
            return lose(target, "end")
        if act == "Troca":
            g["draw"] = [g["deck"].pop(), g["deck"].pop()]
            return stage("exchange", [t])
        gain = {"Renda": 1, aid: 2, "Imposto": 3}.get(act, 0)
        if act == "Roubo":
            gain = min(2, p[target]["gold"])
            p[target]["gold"] -= gain
        if gain:
            a["gold"] += gain
            log(f"{a['name']} recebeu {gain} em moedas.")
        finish()

    name = p[i]["name"]
    if phase == "turn":
        check(
            cmd in actions
            and a["gold"] >= cost.get(cmd, 0)
            and (a["gold"] < 10 or cmd == "Golpe")
        )
        if cmd in targeted:
            check(type(arg) == int and arg != i and arg in alive())
            q["target"] = arg
        a["gold"] -= cost.get(cmd, 0)
        q.update(act=cmd, role=claims.get(cmd))
        log(
            name
            + " · "
            + cmd
            + (" (" + q["role"] + ")" if q["role"] else "")
            + (" → " + p[arg]["name"] if cmd in targeted else "")
        )
        if q["role"]:
            return stage("challenge", [j for j in alive() if j != i])
        return advance("block")
    if phase == "lose":
        check(cmd == "reveal" and type(arg) == int and 0 <= arg < len(p[i]["hand"]))
        card = p[i]["hand"].pop(arg)
        p[i]["lost"].append(card)
        log(name + " revelou " + card + ".")
        if not p[i]["hand"]:
            g["out"].append(i)
            log(name + " saiu da disputa.")
        return advance(g.pop("after"))
    if phase == "exchange":
        cards = a["hand"] + g["draw"]
        check(
            cmd == "return"
            and type(arg) == list
            and len(arg) == 2
            and all(type(k) == int and 0 <= k < len(cards) for k in arg)
            and arg[0] != arg[1]
        )
        for k in sorted(arg, reverse=True):
            g["deck"].append(cards.pop(k))
        rng.shuffle(g["deck"])
        a["hand"] = cards
        g["draw"] = []
        log(name + " concluiu a troca.")
        return finish()
    if cmd == "pass":
        g["wait"].remove(i)
        if not g["wait"]:
            advance({"challenge": "block", "block": "apply", "counter": "end"}[phase])
        return
    if phase == "block":
        check(cmd == "block" and arg in blocks[q["act"]])
        q.update(blocker=i, defense=arg)
        g["stats"][2] += 1
        log(name + " bloqueou com " + arg + ".")
        return stage("counter", [j for j in alive() if j != i])
    check(cmd == "challenge" and phase in ("challenge", "counter"))
    counter = phase == "counter"
    j = q["blocker"] if counter else t
    role = q["defense"] if counter else q["role"]
    h = p[j]["hand"]
    g["stats"][0] += 1
    log(name + " desafiou " + p[j]["name"] + ".")
    if role in h:
        log(p[j]["name"] + " comprovou " + role + " e recebeu outra carta.")
        h.remove(role)
        g["deck"].append(role)
        rng.shuffle(g["deck"])
        h.append(g["deck"].pop())
        return lose(i, "end" if counter else "block")
    log(p[j]["name"] + " blefou sobre " + role + ".")
    g["stats"][1] += 1
    if not counter:
        a["gold"] += cost.get(q["act"], 0)
    return lose(j, "apply" if counter else "end")


def bot(v, i, hard=False):
    """Recebe exclusivamente a visão filtrada deste assento."""
    p = v["p"]
    h = p[i]["hand"]
    gold = p[i]["gold"]
    phase = v["phase"]
    q = v["pending"]
    if phase == "lose":
        return "reveal", rng.randrange(len(h))
    if phase == "exchange":
        cards = h + v["draw"]
        if hard:
            keep = sorted(
                range(len(cards)),
                key=lambda k: (cards[k] in cards[:k], roles.index(cards[k])),
            )[: len(h)]
            return "return", [k for k in range(len(cards)) if k not in keep]
        return "return", rng.sample(range(len(cards)), 2)
    if phase == "turn":
        targets = [j for j, x in enumerate(p) if j != i and x["hand"]]
        j = (
            max(targets, key=lambda k: (len(p[k]["hand"]), p[k]["gold"]))
            if hard
            else rng.choice(targets)
        )
        if gold >= 7:
            return "Golpe", j
        choices = ["Renda", aid]
        for act, r in claims.items():
            if gold >= cost.get(act, 0) and (r in h or rng.random() < 0.23):
                choices.extend(
                    [act] * (4 if hard and act in ["Imposto", "Assassinato"] else 2)
                )
        act = rng.choice(choices)
        return act, j if act in targeted else None
    if phase == "block":
        options = blocks[q["act"]]
        for r in options:
            if r in h:
                return "block", r
        if rng.random() < 0.24:
            return "block", rng.choice(options)
    else:
        role = q.get("defense", q["role"])
        known = h.count(role) + sum(x["lost"].count(role) for x in p)
        if rng.random() < ([0.09, 0.2, 0.52, 1][known] if hard else 0.18):
            return "challenge", None
    return "pass", None
