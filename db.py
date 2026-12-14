import os
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine, text, JSON, String
from sqlalchemy.orm import DeclarativeBase, Session, mapped_column
import json

load_dotenv()
url = os.environ["DATABASE_URL"]
if not url.startswith("mysql+pymysql://"):
    raise RuntimeError("Configure o MySQL")
engine = create_engine(
    url,
    pool_pre_ping=True,
    pool_size=3,
    max_overflow=1,
    hide_parameters=True,
    pool_recycle=280,
    connect_args={
        "charset": "utf8mb4",
        "connect_timeout": 8,
        **(
            {
                "ssl_ca": os.environ["MYSQL_CA"],
                "ssl_verify_cert": True,
                "ssl_verify_identity": True,
            }
            if os.getenv("MYSQL_CA")
            else {}
        ),
    },
)


class Base(DeclarativeBase):
    pass


class Room(Base):
    __tablename__ = "rooms"
    code = mapped_column(String(8), primary_key=True)
    snapshot = mapped_column(JSON)


def restore():
    with engine.begin() as c:
        c.execute(
            text(
                "CREATE TABLE IF NOT EXISTS migrations(version VARCHAR(50) PRIMARY KEY)"
            )
        )
        for f in sorted(Path("migrations").glob("*.sql")):
            if c.execute(
                text("SELECT version FROM migrations WHERE version=:v"), dict(v=f.name)
            ).first():
                continue
            for sql in f.read_text(encoding="utf8").split(";"):
                if sql.strip():
                    c.execute(text(sql))
            c.execute(text("INSERT INTO migrations VALUES (:v)"), dict(v=f.name))
    with Session(engine) as s:
        return {r.code: r.snapshot for r in s.query(Room)}


def save(r, event, kind):
    code = r["code"]
    g = r["game"]
    with Session(engine) as s, s.begin():

        def run(sql, **kw):
            s.execute(text(sql), dict(room=code, **kw))

        run(
            "INSERT INTO events VALUES (:room,:v,:e,:d)",
            v=r["rev"],
            e=event,
            d=json.dumps(
                dict(type=kind, entries=g["log"][r.get("logged", 0) :] if g else [])
            ),
        )
        r["logged"] = len(g["log"]) if g else 0
        s.merge(Room(code=code, snapshot=r))
        if not g or kind in ("start", "join", "training"):
            run("DELETE FROM participants WHERE room=:room")
            for j, x in enumerate(r["seats"]):
                run("INSERT INTO participants VALUES (:room,:j,:n)", j=j, n=x["name"])
                if x["key"]:
                    run(
                        "INSERT INTO sessions(digest) VALUES (:k) ON DUPLICATE KEY UPDATE seen=CURRENT_TIMESTAMP",
                        k=x["key"],
                    )
        if g:
            run(
                "INSERT IGNORE INTO matches VALUES (:id,:room,:b)",
                id=r["match"],
                b=g["began"],
            )
            if g["phase"] == "over":
                run(
                    "INSERT IGNORE INTO statistics VALUES (:id,:s)",
                    id=r["match"],
                    s=json.dumps(
                        {k: g[k] for k in ["ranking", "stats", "round", "duration"]}
                    ),
                )
