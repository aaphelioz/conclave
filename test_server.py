from server import *
import pytest


def sample():
    r = dict(
        seats=[
            dict(
                key=str(j),
                name=str(j),
                avatar=0,
                ready=True,
                id=str(j),
                bot=False,
                auto=False,
            )
            for j in range(3)
        ],
        step=0,
        rev=0,
        chat=[],
        timer=0,
        code=uid()[:8],
        host=0,
    )
    start(r)
    return r


def test_race():
    r = sample()
    g = r["game"]
    i = g["turn"]
    play(r, i, "Imposto", None)
    j, k = g["wait"]
    m = dict(cmd="challenge", step=r["step"])
    process(r, j, m)
    with pytest.raises(ValueError):
        process(r, k, m)
    assert g["stats"][0] == 1
    assert not any(view(r, str(j))["game"]["p"][i]["hand"])
    assert all("key" not in x for x in view(r, str(j))["seats"])


def test_chat():
    r = sample()
    m = dict(cmd="chat", arg="<b>oi</b>")
    process(r, 0, m)
    assert "<" not in r["chat"][-1]["msg"]
    with pytest.raises(ValueError):
        process(r, 0, m)


def test_db_replay():
    db.restore()
    r = sample()
    event = uid()
    db.save(r, event, "start")
    r["rev"] += 1
    with pytest.raises(IntegrityError):
        db.save(r, event, "start")
    recovered = db.restore()[r["code"]]
    assert recovered["game"] == r["game"] and recovered["rev"] == 0


def test_six_sessions():
    from fastapi.testclient import TestClient
    from contextlib import ExitStack

    def connect(stack, c, sid, hello):
        w = stack.enter_context(
            c.websocket_connect(
                "/ws", headers={"origin": "http://testserver", "cookie": "sid=" + sid}
            )
        )
        w.send_json(hello)
        return w

    def sync():
        return [w.receive_json() for w in sockets]

    def sendcmd(i, cmd, arg=None):
        sockets[i].send_json(dict(id=uid(), step=states[i]["step"], cmd=cmd, arg=arg))

    with TestClient(app) as c, ExitStack() as stack:
        sockets = []
        code = ""
        keys = [secrets.token_hex(32) for _ in range(7)]
        for i in range(6):
            sockets.append(
                connect(stack, c, keys[i], dict(code=code, name="Player" + str(i)))
            )
            states = sync()
            code = states[0]["code"]
        for i in range(6):
            sendcmd(i, "ready", True)
            states = sync()
        sendcmd(0, "start")
        states = sync()
        late = connect(stack, c, keys[6], dict(code=code, name="Visitante"))
        assert "fatal" in late.receive_json()
        for i, v in enumerate(states):
            assert v["game"]["deck"] == 3
            for j, x in enumerate(v["game"]["p"]):
                assert (
                    all(role in game.roles for role in x["hand"])
                    if i == j
                    else x["hand"] == [None, None]
                )
        t = states[0]["game"]["turn"]
        bad = (t + 1) % 6
        sendcmd(bad, "Renda")
        assert "error" in sockets[bad].receive_json()
        sendcmd(t, "Imposto")
        states = sync()
        sendcmd(bad, "challenge")
        sendcmd((bad + 1) % 6, "challenge")
        states = sync()
        assert states[0]["game"]["stats"][0] == 1
        assert "error" in sockets[(bad + 1) % 6].receive_json()
