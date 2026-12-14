import asyncio, os, secrets, hashlib, re, logging
from copy import deepcopy
from contextlib import asynccontextmanager
from time import time
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Request, Response
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import IntegrityError
import db, game
from game import check

uid = lambda: secrets.token_hex(16)
rooms = {}
clients = {}
lock = asyncio.Lock()
grace = int(os.getenv("GRACE_SECONDS", "90"))


def seat(r, k):
    return next((i for i, x in enumerate(r["seats"]) if x["key"] == k), -1)


def online(r, x):
    return x["bot"] or (r["code"], x["key"]) in clients


def clean(s, n):
    check(type(s) == str and 0 < len(s.strip()) <= n)
    s = re.sub(r"[<>\x00-\x1f\u202a-\u202e\u2066-\u2069]", "", s).strip()
    check(s)
    return s


def note(r, msg, name="Sistema", sender=""):
    r["chat"] = (r["chat"] + [dict(id=uid(), name=name, msg=msg, sender=sender)])[-80:]


def clock(r):
    r["step"] += 1
    r["due"] = time() + r["timer"] if r["timer"] else 0
    r["think"] = time() + 1.4


def start(r):
    r.update(game=game.start([x["name"] for x in r["seats"]]), match=uid(), logged=0)
    note(r, "A disputa começou.")
    clock(r)


def play(r, i, cmd, arg):
    g = r["game"]
    old = g["phase"]
    game.move(g, i, cmd, arg)
    if old != g["phase"] or cmd != "pass":
        clock(r)
    if g["phase"] == "over":
        r["due"] = 0
        note(r, g["p"][g["ranking"][0]]["name"] + " venceu!")


def view(r, k):
    i = seat(r, k)
    if i < 0:
        return dict(exit=True)
    g = r["game"]
    v = game.public(g, i) if g else None
    if g and g["phase"] == "over":
        v.update(ranking=g["ranking"], duration=g["duration"])
    return dict(
        code=r["code"],
        me=i,
        host=r["host"],
        rev=r["rev"],
        step=r["step"],
        timer=r["timer"],
        due=r["due"],
        now=time(),
        grace=grace,
        chat=r["chat"],
        game=v,
        seats=[
            dict(
                name=x["name"],
                avatar=x["avatar"],
                id=x["id"],
                ready=x["ready"],
                online=online(r, x),
                bot=x["bot"],
                auto=x["auto"],
            )
            for x in r["seats"]
        ],
    )


async def send(w, data):
    try:
        await asyncio.wait_for(w.send_json(data), 2)
    except Exception:
        try:
            await w.close()
        except Exception:
            pass


async def commit(r, event, kind):
    r["rev"] += 1
    try:
        await asyncio.to_thread(db.save, r, event, kind)
    except IntegrityError:
        raise ValueError("Evento já registrado.") from None
    rooms[r["code"]] = r
    await asyncio.gather(
        *(send(w, view(r, k)) for (c, k), w in list(clients.items()) if c == r["code"])
    )


def process(r, i, m):
    cmd = m["cmd"]
    arg = m.get("arg")
    s = r["seats"]
    x = s[i]
    g = r["game"]
    if cmd == "chat":
        check(time() - x.get("said", 0) > 0.85)
        x["said"] = time()
        note(r, clean(arg, 240), x["name"], x["id"])
        return
    check(m.get("step") == r["step"])
    if g and g["phase"] != "over":
        return play(r, i, cmd, arg)
    host = i == r["host"]
    if g:
        check(cmd in ("rematch", "lobby"))
        r.update(game=None, due=0)
        for y in s:
            y["ready"] = y["bot"]
        x["ready"] = cmd == "rematch"
        note(r, "Mesa reaberta. Confirme presença para jogar.")
    elif cmd in ("ready", "rematch", "lobby"):
        if cmd == "ready":
            check(type(arg) == bool)
        x["ready"] = arg if cmd == "ready" else cmd == "rematch"
    elif cmd == "start":
        check(host and len(s) >= 2 and all(y["ready"] and online(r, y) for y in s))
        return start(r)
    elif cmd in ("kick", "leave"):
        if cmd == "leave":
            arg = i
        else:
            check(host and type(arg) == int and 0 <= arg < len(s) and arg != i)
        leader = s[r["host"]]
        note(r, s.pop(arg)["name"] + " deixou a sala.")
        r["host"] = (
            s.index(leader)
            if leader in s
            else next((j for j, y in enumerate(s) if not y["bot"]), 0)
        )
    elif cmd == "host":
        check(
            host
            and type(arg) == int
            and 0 <= arg < len(s)
            and online(r, s[arg])
            and not s[arg]["bot"]
        )
        r["host"] = arg
    elif cmd == "timer":
        check(host and arg in [0, 15, 30, 60])
        r["timer"] = arg
    else:
        check(False)
    if cmd != "ready":
        r["step"] += 1


async def tick():
    while True:
        await asyncio.sleep(0.35)
        for c in list(rooms):
            try:
                async with lock:
                    old = rooms[c]
                    if not any(code == c for code, k in clients):
                        continue
                    r = deepcopy(old)
                    s = r["seats"]
                    g = r["game"]
                    changed = False
                    for j, x in enumerate(s):
                        if not online(r, x) and time() - x["away"] >= grace:
                            if not x["auto"]:
                                x["auto"] = True
                                changed = True
                                note(
                                    r,
                                    x["name"]
                                    + " está ausente. O bot assume durante a partida.",
                                )
                            if j == r["host"]:
                                new = next(
                                    (
                                        n
                                        for n, y in enumerate(s)
                                        if online(r, y) and not y["bot"]
                                    ),
                                    j,
                                )
                                if new != j:
                                    r["host"] = new
                                    changed = True
                    if g and g["wait"]:
                        for i in g["wait"]:
                            if not online(r, s[i]) and not s[i]["auto"]:
                                continue
                            if (s[i]["bot"] or s[i]["auto"]) and time() > r["think"]:
                                play(r, i, *game.bot(game.public(g, i), i, r["hard"]))
                            elif r["due"] and time() > r["due"]:
                                cmd, arg = {
                                    "turn": (
                                        (
                                            "Golpe",
                                            next(
                                                (
                                                    j
                                                    for j, y in enumerate(g["p"])
                                                    if j != i and y["hand"]
                                                ),
                                                None,
                                            ),
                                        )
                                        if g["p"][i]["gold"] >= 10
                                        else ("Renda", None)
                                    ),
                                    "lose": ("reveal", 0),
                                    "exchange": ("return", [-2, -1]),
                                }.get(g["phase"], ("pass", None))
                                if cmd == "return":
                                    arg = [len(g["p"][i]["hand"]) + j for j in range(2)]
                                play(r, i, cmd, arg)
                            else:
                                continue
                            changed = True
                            break
                    if changed:
                        await commit(r, uid(), "auto")
            except Exception:
                logging.error("Falha ao atualizar sala")


@asynccontextmanager
async def lifespan(app):
    rooms.clear()
    rooms.update(await asyncio.to_thread(db.restore))
    for r in rooms.values():
        for x in r["seats"]:
            x.update(away=time(), auto=False)
        if r["game"] and r["game"]["wait"]:
            clock(r)
    task = asyncio.create_task(tick())
    yield
    task.cancel()


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)


@app.post("/session")
def session(req: Request, res: Response):
    if not re.fullmatch("[0-9a-f]{64}", req.cookies.get("sid", "")):
        res.set_cookie(
            "sid",
            secrets.token_hex(32),
            httponly=True,
            samesite="lax",
            secure=req.url.scheme == "https" or bool(os.getenv("RENDER")),
            max_age=2592000,
        )
    return True


@app.get("/health")
def health():
    return {"ok": True}


@app.websocket("/ws")
async def ws(w: WebSocket):
    sid = w.cookies.get("sid", "")
    origin = w.headers.get("origin", "")
    if not re.fullmatch("[0-9a-f]{64}", sid) or origin not in [
        scheme + "://" + w.headers["host"] for scheme in ["http", "https"]
    ]:
        return await w.close()
    k = hashlib.sha256(sid.encode()).hexdigest()
    await w.accept()
    pair = None
    try:
        m = await asyncio.wait_for(w.receive_json(), 10)
        check(type(m) == dict)
        c = m.get("code")
        async with lock:
            if not c and not m.get("resume"):
                check(m.get("timer", 0) in [0, 15, 30, 60])
                c = secrets.token_hex(4).upper()
                while c in rooms:
                    c = secrets.token_hex(4).upper()
                r = dict(
                    code=c,
                    seats=[],
                    game=None,
                    chat=[],
                    host=0,
                    rev=0,
                    step=0,
                    due=0,
                    timer=m.get("timer", 0),
                    hard=m.get("level") == "Difícil",
                    private=bool(m.get("level")),
                )
            else:
                if type(c) != str or c not in rooms:
                    raise ValueError("Sala não encontrada.")
                r = deepcopy(rooms[c])
            s = r["seats"]
            i = seat(r, k)
            if i < 0:
                if m.get("resume"):
                    raise ValueError("Entre novamente com seu apelido.")
                if r["game"] or len(s) >= 6 or (s and r["private"]):
                    raise ValueError("Sala cheia, em treino ou em partida.")
                name = clean(m.get("name"), 18)
                if any(y["name"].casefold() == name.casefold() for y in s):
                    raise ValueError("Apelido em uso.")
                avatar = m.get("avatar", 0)
                check(type(avatar) == int and avatar in range(6))
                i = len(s)
                s.append(
                    dict(
                        key=k,
                        id=uid(),
                        name=name,
                        avatar=avatar,
                        bot=False,
                        ready=False,
                    )
                )
                note(r, name + " entrou.")
                r["step"] += 1
                if r["private"]:
                    s.append(
                        dict(
                            key="",
                            id=uid(),
                            name="Oráculo · " + ("Difícil" if r["hard"] else "Fácil"),
                            avatar=(avatar + 1) % 6,
                            bot=True,
                            ready=True,
                            auto=False,
                            away=0,
                        )
                    )
                    start(r)
            s[i].update(away=0, auto=False)
            pair = (c, k)
            if pair in clients:
                await send(clients[pair], dict(exit=True))
            clients[pair] = w
            await commit(r, uid(), "join")
        recent = []
        while True:
            m = await w.receive_json()
            recent = [v for v in recent if time() - v < 3] + [time()]
            check(len(recent) <= 20)
            check(
                type(m) == dict
                and type(m.get("cmd")) == str
                and type(m.get("id")) == str
                and re.fullmatch("[a-f0-9]{32}", m["id"])
            )
            async with lock:
                r = deepcopy(rooms[c])
                i = seat(r, k)
                if clients.get(pair) != w or i < 0:
                    break
                try:
                    process(r, i, m)
                    await commit(r, k + m["id"], m["cmd"])
                except ValueError as e:
                    await send(w, dict(error=str(e)))
    except ValueError as e:
        await send(w, dict(fatal=str(e)))
    except (WebSocketDisconnect, TimeoutError, RuntimeError):
        pass
    finally:
        async with lock:
            if pair and clients.get(pair) == w:
                del clients[pair]
                if c in rooms:
                    r = deepcopy(rooms[c])
                    i = seat(r, k)
                    if i >= 0:
                        r["seats"][i].update(away=time())
                        await commit(r, uid(), "disconnect")


app.mount("/", StaticFiles(directory="dist", html=True))
