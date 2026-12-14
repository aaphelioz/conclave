import React, { useState as use, useEffect } from "react";
import { createRoot } from "react-dom/client";
import { useRoom } from "./useRoom";
import { actions, roles, powers, targets, defense, reason } from "./ui.ts";
import { tone } from "./sound";
import "@fontsource/cinzel/latin-600.css";
import "@fontsource/manrope/latin-500.css";
import "@fontsource/manrope/latin-700.css";
import "./style.css";
const avatars = ["♛", "♞", "⚜", "✧", "☾", "♜"];
const invitation = new URLSearchParams(location.search).get("sala") || "";
function Card({ role, lost = false }: { role?: string; lost?: boolean }) {
  const i = roles.indexOf(role || "");
  return (
    <span
      title={role ? role + " · " + powers[i] : "Influência oculta"}
      className={"card " + (role ? "" : "back ") + (lost ? "lost" : "")}
      style={role ? { backgroundPositionX: i * 25 + "%" } : {}}
    >
      {role ? <b>{role}</b> : "◈"}
    </span>
  );
}
function Clock({ r }: any) {
  const [now, set] = use(Date.now());
  useEffect(() => {
    const t = setInterval(() => set(Date.now()), 300);
    return () => clearInterval(t);
  }, []);
  return r.due ? (
    <strong>
      {" "}
      · {Math.max(0, Math.ceil(r.due + r.offset - now / 1000))} s
    </strong>
  ) : null;
}
function Timer({ value, on }: { value: number; on: (v: number) => void }) {
  return (
    <label>
      Tempo por decisão
      <select value={value} onChange={(e) => on(+e.target.value)}>
        {[0, 15, 30, 60].map((n) => (
          <option key={n} value={n}>
            {n ? n + " segundos" : "Sem limite"}
          </option>
        ))}
      </select>
    </label>
  );
}
const lessons = [
  [
    "Renda é segura. Você tem uma moeda e quer terminar o turno com duas.",
    "Renda",
    "Imposto",
    "Imposto dá três moedas e pode ser desafiado.",
  ],
  [
    "Você tem Capitão e Condessa. Quer declarar Imposto como Duque. Pode?",
    "Não",
    "Sim, posso blefar",
    "Você pode alegar qualquer papel, mesmo sem a carta.",
  ],
  [
    "Três Duques já foram revelados. Alguém declara Imposto.",
    "Desafiar",
    "Aceitar",
    "Só existem três cópias. A declaração é um blefe.",
  ],
  [
    "Tentaram roubar suas moedas. Qual papel bloqueia sem blefar se você tem Embaixador e Duque?",
    "Duque",
    "Embaixador",
    "Embaixador e Capitão bloqueiam roubo.",
  ],
  [
    "Seu desafio falhou. O que você faz agora?",
    "Revelo uma carta",
    "Pago uma moeda",
    "Quem perde um desafio escolhe uma influência para revelar.",
  ],
  [
    "Você começa com dez moedas. Qual é a única ação possível?",
    "Troca",
    "Golpe",
    "O golpe custa sete e vira obrigatório a partir de dez.",
  ],
];
function Guide({ train, playing }: any) {
  const [n, next] = use(0),
    [hint, tell] = use("");
  return (
    <>
      <p>
        Seja a última pessoa com influência. Cada um começa com duas cartas
        ocultas e duas moedas. No duelo, quem abre recebe uma moeda. Cada papel
        aparece três vezes.
      </p>
      {roles.map((r, i) => (
        <div className="line" key={r}>
          <Card role={r} />
          <span>
            <strong>{r}</strong>
            <br />
            {powers[i]}
          </span>
        </div>
      ))}
      <p>
        Renda dá 1 moeda. Ajuda externa dá 2 e qualquer rival pode bloquear como
        Duque. Golpe custa 7, tira uma influência sem defesa e é obrigatório com
        10 ou mais.
      </p>
      <p>
        Você pode blefar. Primeiro, todos os rivais podem desafiar o papel
        alegado. Depois, cabe o bloqueio, que também pode ser desafiado. Só o
        alvo bloqueia roubo ou assassinato.
      </p>
      <p>
        Quem prova o papel troca a carta por outra aleatória. Quem perde o
        desafio revela uma influência. Desmascarar o Assassino devolve o custo.
        Bloquear mantém o gasto. Cuidado, um desafio perdido seguido de
        assassinato pode custar duas cartas!
      </p>
      <h3>Tutorial · {Math.min(n + 1, 6)} / 6</h3>
      {n < 6 ? (
        <>
          <p>{lessons[n][0]}</p>
          {[1, 2].map((j) => (
            <button
              key={j}
              onClick={() => {
                if (j === 1 + (n % 2)) {
                  next(n + 1);
                  tell("Acertou!");
                } else tell(lessons[n][3]);
              }}
            >
              {lessons[n][j]}
            </button>
          ))}
          <p aria-live="polite">{hint}</p>
        </>
      ) : (
        <button className="gold" onClick={train}>
          {playing ? "Voltar à mesa" : "Praticar contra o bot"}
        </button>
      )}
    </>
  );
}
function Lobby({ r, send, warn }: any) {
  const me = r.seats[r.me],
    host = r.host === r.me,
    ok = r.seats.length > 1 && r.seats.every((x: any) => x.online && x.ready);
  const link = location.origin + "/?sala=" + r.code;
  return (
    <section className="lobby">
      <small>Sala privada · {r.seats.length}/6</small>
      <h2>{r.code}</h2>
      {!r.seats.some((x: any) => x.bot) && (
        <button
          onClick={async () => {
            try {
              await navigator.clipboard.writeText(link);
              warn("Convite copiado!");
            } catch {
              prompt("Copie o convite", link);
            }
          }}
        >
          Copiar convite
        </button>
      )}
      {r.seats.map((x: any, j: number) => (
        <div className="line" key={x.id}>
          <em>{avatars[x.avatar]}</em>
          <span>
            {x.name} {j === r.me && "· você"}
            <br />
            <small>
              {j === r.host && "Anfitrião · "}
              {x.online ? (x.ready ? "Pronto" : "Na sala") : "Offline"}
            </small>
          </span>
          {host && j !== r.me && !x.bot && (
            <div>
              <button disabled={!x.online} onClick={() => send("host", j)}>
                Delegar
              </button>
              <button onClick={() => send("kick", j)}>Remover</button>
            </div>
          )}
        </div>
      ))}
      {host ? (
        <Timer value={r.timer} on={(v) => send("timer", v)} />
      ) : (
        <p>{r.timer ? r.timer + " s por decisão" : "Sem cronômetro"}</p>
      )}
      <p>
        Após {r.grace} s offline, um bot assume até você voltar e a liderança
        pode mudar.{" "}
        {r.timer
          ? "No limite, a mesa aceita, recebe renda ou aplica golpe obrigatório, mantém a mão na troca e revela a primeira carta se necessário."
          : ""}
      </p>
      <div className="row">
        <button onClick={() => send("ready", !me.ready)}>
          {me.ready ? "Cancelar pronto" : "Estou pronto"}
        </button>
        {host && (
          <button className="gold" disabled={!ok} onClick={() => send("start")}>
            Iniciar partida
          </button>
        )}
      </div>
      {!ok && (
        <p>
          São necessários pelo menos dois jogadores e todos precisam estar
          prontos.
        </p>
      )}
    </section>
  );
}
function Board({ r, send, pref, zoom }: any) {
  const g = r.game,
    t = g.turn,
    i = r.me,
    p = g.p,
    me = p[i],
    q = g.pending,
    phase = g.phase,
    can = g.wait.includes(i);
  const [pick, set] = use(-1),
    [back, choose] = use<number[]>([]);
  const targeted = targets.includes(pick);
  function act(cmd: string, arg?: unknown) {
    if (
      !pref.confirm ||
      confirm(
        "Confirmar " +
          (actions.includes(cmd)
            ? cmd + (typeof arg === "number" ? " contra " + p[arg].name : "")
            : "decisão") +
          "?",
      )
    ) {
      send(cmd, arg);
      set(-1);
    }
  }
  function seat(j: number) {
    const x = p[j],
      s = r.seats[j],
      possible = can && targeted && j !== i && !!x.hand.length;
    return (
      <div key={j} className={"player " + (t === j ? "current" : "")}>
        <span>
          {t === j ? "▸ " : ""}
          {avatars[s.avatar]} {x.name} <strong>◉ {x.gold}</strong>
        </span>
        <small>
          {s.auto
            ? "Bot substituto"
            : !s.online
              ? "Offline"
              : !x.hand.length
                ? "Eliminado"
                : t === j
                  ? "Em turno"
                  : j === i
                    ? "Você"
                    : "Online"}
        </small>
        {j !== i && (
          <button
            disabled={!possible}
            className={"hand " + (possible ? "target" : "")}
            onClick={() => act(actions[pick], j)}
          >
            {x.hand.map((_: unknown, k: number) => (
              <Card key={k} />
            ))}
            {x.lost.map((a: string, k: number) => (
              <Card role={a} lost key={"l" + k} />
            ))}
            {possible && <b>Escolher {x.name}</b>}
          </button>
        )}
      </div>
    );
  }
  if (phase === "over")
    return (
      <section className="lobby">
        <small>Fim da disputa</small>
        <h2>{p[g.ranking[0]].name} venceu</h2>
        {g.ranking.map((j: number, k: number) => (
          <div key={j} className="line">
            {k + 1}º · {p[j].name}
          </div>
        ))}
        <p>
          {g.duration} s · {g.round} turnos · {g.stats[0]} desafios (
          {g.stats[1]} bem-sucedidos) · {g.stats[2]} bloqueios
        </p>
        <button className="gold" onClick={() => send("rematch")}>
          Revanche
        </button>
        <button onClick={() => send("lobby")}>Voltar à sala</button>
      </section>
    );
  return (
    <section className="board">
      <div className="row rivals">
        {p.map((_: unknown, j: number) => j !== i && seat(j))}
      </div>
      <div className="center">
        <small>
          ▤ {g.deck} na corte　·　◉ Banco{" "}
          {Math.max(0, 50 - p.reduce((sum: number, x: any) => sum + x.gold, 0))}
          　·　Turno {g.round}
          <Clock r={r} />
        </small>
        <h3 aria-live="polite">
          {phase === "turn"
            ? can
              ? targeted
                ? "Escolha um adversário"
                : "Sua vez"
              : p[t].name + " está pensando"
            : p[t].name +
              " · " +
              q.act +
              (q.role ? " (" + q.role + ")" : "") +
              (q.target != null ? " → " + p[q.target].name : "")}
        </h3>
        {q.defense && (
          <div>
            {p[q.blocker].name} bloqueou como {q.defense}
          </div>
        )}
        {phase !== "turn" && (
          <p>
            {
              {
                challenge: "Desafiar a ação?",
                counter: "Desafiar o bloqueio?",
                block: "Bloquear a ação?",
                lose: "Revelar uma influência",
                exchange: "Selecione duas para devolver",
              }[String(phase)]
            }{" "}
            · {g.wait.map((j: number) => p[j].name).join(", ")}
          </p>
        )}
        {!can && (
          <p>
            {me.hand.length
              ? "Aguardando a mesa…"
              : "Você está acompanhando a partida."}
          </p>
        )}
        {can && targeted && (
          <button onClick={() => set(-1)}>Cancelar {actions[pick]}</button>
        )}
        {can && ["counter", "challenge", "block"].includes(phase) && (
          <div className="row">
            <button onClick={() => send("pass")}>Aceitar</button>
            {phase === "block" ? (
              defense[q.act].map((a) => (
                <button key={a} onClick={() => act("block", a)}>
                  Bloquear · {a}
                </button>
              ))
            ) : (
              <button className="red" onClick={() => act("challenge")}>
                Desafiar
              </button>
            )}
          </div>
        )}
      </div>
      <div>
        {seat(i)}
        <div className="row mine">
          {[...me.hand, ...g.draw].map((a: string, k: number) => (
            <button
              key={k}
              className={back.includes(k) ? "marked" : ""}
              onClick={() =>
                can && phase === "lose"
                  ? act("reveal", k)
                  : can && phase === "exchange"
                    ? choose(
                        back.includes(k)
                          ? back.filter((v) => v !== k)
                          : [...back.slice(-1), k],
                      )
                    : zoom(a)
              }
            >
              <Card role={a} />
            </button>
          ))}
          {me.lost.map((a: string, k: number) => (
            <Card lost role={a} key={"l" + k} />
          ))}
        </div>
        {can && phase === "exchange" && (
          <button
            disabled={back.length !== 2}
            onClick={() => act("return", back)}
          >
            Devolver duas
          </button>
        )}
        {can && phase === "turn" && !targeted && (
          <div className="actions">
            {actions.map((a, k) => (
              <button
                key={a}
                disabled={!!reason(k, me.gold)}
                onClick={() => (targets.includes(k) ? set(k) : act(a))}
              >
                {a}
                <span>
                  {reason(k, me.gold) ||
                    [
                      "+1",
                      "+2",
                      "−7",
                      "Duque · +3",
                      "Assassino · −3",
                      "Capitão · até 2",
                      "Embaixador",
                    ][k]}
                </span>
              </button>
            ))}
          </div>
        )}
      </div>
    </section>
  );
}
function Feed({ r, send, pref }: any) {
  const [chat, show] = use(false),
    [msg, write] = use(""),
    [muted, mute] = use<string[]>([]),
    [last, seen] = use("");
  const active = chat && pref.chat,
    latest = r.chat.at(-1)?.id;
  useEffect(() => {
    if (active) seen(latest);
  }, [active, latest]);
  return (
    <aside>
      <div className="row">
        <button className={!active ? "on" : ""} onClick={() => show(false)}>
          Histórico
        </button>
        {pref.chat && (
          <button className={active ? "on" : ""} onClick={() => show(true)}>
            Chat {last !== latest && "•"}
          </button>
        )}
      </div>
      <div className="scroll">
        {active
          ? r.chat
              .slice()
              .reverse()
              .filter((x: any) => !muted.includes(x.sender))
              .map((x: any) => (
                <p key={x.id}>
                  <strong>{x.name} </strong>
                  {x.msg}
                </p>
              ))
          : (r.game?.log || ["As ações aparecerão aqui."])
              .slice()
              .reverse()
              .map((a: string, i: number) => <p key={i}>{a}</p>)}
      </div>
      {active && (
        <>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              if (msg.trim()) send("chat", msg);
              write("");
            }}
          >
            <input
              aria-label="Mensagem"
              maxLength={240}
              placeholder="Mensagem"
              value={msg}
              onChange={(e) => write(e.target.value)}
            />
            <button>Enviar</button>
          </form>
          {r.seats.map(
            (x: any, j: number) =>
              j !== r.me &&
              !x.bot && (
                <button
                  key={x.id}
                  onClick={() =>
                    mute(
                      muted.includes(x.id)
                        ? muted.filter((v) => v !== x.id)
                        : [...muted, x.id],
                    )
                  }
                >
                  {muted.includes(x.id) ? "Ouvir" : "Silenciar"} {x.name}
                </button>
              ),
          )}
        </>
      )}
    </aside>
  );
}
function App() {
  const hub = useRoom(),
    { r, open, send, stop, status, error } = hub;
  const [panel, show] = use(
      invitation && location.hash !== "#mesa" ? "Entrar em sala" : "",
    ),
    [code, enter] = use(invitation),
    [level, change] = use("Fácil");
  const [pref, set] = use<any>(() => ({
    name: "",
    avatar: 0,
    timer: 0,
    volume: 45,
    fx: true,
    music: false,
    contrast: false,
    reduce: false,
    chat: true,
    confirm: true,
    speed: 1,
    ...JSON.parse(localStorage.getItem("pref") || "{}"),
  }));
  function save(key: string, value: unknown) {
    const obj = { ...pref, [key]: value };
    localStorage.setItem("pref", JSON.stringify(obj));
    set(obj);
  }
  useEffect(() => {
    if (r) show("");
  }, [r?.code]);
  useEffect(() => {
    if (!pref.music) return;
    let n = 0;
    const play = () =>
      tone(
        [146.83, 220, 261.63, 174.61, 130.81, 196, 233.08, 164.81][n++ % 8],
        3,
        pref.volume * 0.55,
      );
    play();
    const t = setInterval(play, 1400);
    return () => clearInterval(t);
  }, [pref.music, pref.volume]);
  useEffect(() => {
    if (pref.fx && r?.game)
      tone(r.game.wait.includes(r.me) ? 523 : 220, 0.4, pref.volume);
  }, [r?.step]);
  useEffect(() => {
    if (!panel) return;
    const d = document.querySelector("dialog")!;
    d.showModal();
    d.scrollTop = 0;
    return () => d.close();
  }, [panel]);
  const train = () => show("Treinamento"),
    join = panel === "Entrar em sala",
    bot = panel === "Treinamento";
  return (
    <main
      className={
        (pref.contrast ? "contrast " : "") + (pref.reduce ? "reduce" : "")
      }
      style={{ "--speed": pref.speed + "s" } as React.CSSProperties}
      onClickCapture={() => {
        if (pref.fx) tone(330, 0.13, pref.volume);
      }}
    >
      <header>
        <div className="brand">◈　{r ? "Sala " + r.code : "Conclave"}</div>
        <nav>
          {r && <button onClick={() => show("Como jogar")}>Regras</button>}
          <button
            aria-label="Configurações"
            onClick={() => show("Configurações")}
          >
            ⚙︎ <span>Configurações</span>
          </button>
          {r && (
            <button
              onClick={() => {
                if (!r.game) send("leave");
                else if (confirm("Sair da mesa? Guarde o código para voltar."))
                  stop();
              }}
            >
              Sair
            </button>
          )}
        </nav>
      </header>
      {!r ? (
        <div className="home">
          <div className="fan" aria-hidden>
            {[3, 1, 0, 4, 2].map((j, k) => (
              <div
                key={j}
                style={{
                  transform: "rotate(" + (k - 2) * 14 + "deg)",
                  zIndex: 3 - Math.abs(k - 2),
                }}
              >
                <Card role={roles[j]} />
              </div>
            ))}
          </div>
          <h1>Conclave</h1>
          <small>◆　 Influência &amp; blefe 　◆</small>
          <div className="menu">
            <button className="gold" onClick={() => show("Jogar")}>
              Jogar
            </button>
            <div className="row">
              <button onClick={() => show("Criar sala")}>Criar sala</button>
              <button onClick={() => show("Entrar em sala")}>
                Entrar em sala
              </button>
            </div>
            <button className="plain" onClick={() => show("Como jogar")}>
              Como jogar
            </button>
          </div>
        </div>
      ) : (
        <div className="table">
          {r.game ? (
            <Board key={r.step} {...hub} pref={pref} zoom={show} />
          ) : (
            <Lobby {...hub} />
          )}
          <Feed key={r.code} {...hub} pref={pref} />
        </div>
      )}
      <footer>
        <button onClick={() => show("Créditos")}>Créditos</button>
        <small>{r ? "◈ " + (status || "Conectado") : "2 – 6 jogadores"}</small>
        <small>v1.0.0</small>
      </footer>
      {panel && (
        <dialog
          onCancel={() => {
            if (status && !r) stop();
            show("");
          }}
        >
          <div className="heading">
            <h2>{panel}</h2>
            <button
              aria-label="Fechar"
              onClick={() => {
                if (status && !r) stop();
                show("");
              }}
            >
              ×
            </button>
          </div>
          {panel === "Jogar" ? (
            <div className="stack">
              {["Criar sala", "Entrar em sala", "Treinamento"].map((a) => (
                <button key={a} onClick={() => show(a)}>
                  {a}
                </button>
              ))}
            </div>
          ) : panel === "Como jogar" ? (
            <Guide playing={!!r} train={r ? () => show("") : train} />
          ) : panel === "Créditos" ? (
            <p>
              Conclave · edição independente inspirada nas mecânicas de Rikki
              Tahta. Ilustrações originais geradas com IA. Trilha sintetizada no
              navegador. Tipos Cinzel e Manrope sob licença OFL.
            </p>
          ) : panel === "Configurações" ? (
            <div className="stack">
              <label>
                Volume · {pref.volume}%
                <input
                  type="range"
                  value={pref.volume}
                  onChange={(e) => save("volume", +e.target.value)}
                />
              </label>
              {Object.entries({
                fx: "Efeitos sonoros",
                music: "Música ambiente",
                reduce: "Reduzir movimento",
                contrast: "Alto contraste",
                confirm: "Confirmar decisões",
                chat: "Exibir chat",
              }).map(([k, v]) => (
                <label key={k}>
                  {v}
                  <input
                    type="checkbox"
                    checked={pref[k]}
                    onChange={() => save(k, !pref[k])}
                  />
                </label>
              ))}
              <label>
                Duração das animações
                <select
                  value={pref.speed}
                  onChange={(e) => save("speed", +e.target.value)}
                >
                  {[0.5, 1, 1.5].map((v) => (
                    <option key={v} value={v}>
                      {v}×
                    </option>
                  ))}
                </select>
              </label>
              <Timer value={pref.timer} on={(v) => save("timer", v)} />
            </div>
          ) : roles.includes(panel) ? (
            <div className="zoom">
              <Card role={panel} />
              <p>{powers[roles.indexOf(panel)]}</p>
            </div>
          ) : (
            <form
              className="stack"
              onSubmit={(e) => {
                e.preventDefault();
                open({
                  name: pref.name,
                  avatar: pref.avatar,
                  code: join ? code.trim().toUpperCase() : "",
                  timer: pref.timer,
                  level: bot ? level : "",
                });
              }}
            >
              <label>
                Apelido
                <input
                  required
                  maxLength={18}
                  value={pref.name}
                  onChange={(e) => save("name", e.target.value)}
                  placeholder="Seu nome"
                />
              </label>
              <div className="row">
                {avatars.map((a, j) => (
                  <button
                    type="button"
                    key={a}
                    aria-pressed={pref.avatar === j}
                    className={pref.avatar === j ? "on" : ""}
                    onClick={() => save("avatar", j)}
                  >
                    {a}
                  </button>
                ))}
              </div>
              {join ? (
                <label>
                  Código
                  <input
                    value={code}
                    required
                    maxLength={8}
                    onChange={(e) => enter(e.target.value)}
                  />
                </label>
              ) : (
                <Timer value={pref.timer} on={(v) => save("timer", v)} />
              )}
              {bot && (
                <label>
                  Bot
                  <select
                    value={level}
                    onChange={(e) => change(e.target.value)}
                  >
                    <option>Fácil</option>
                    <option>Difícil</option>
                  </select>
                </label>
              )}
              <button className="gold" disabled={!!status}>
                {status || (join ? "Entrar" : bot ? "Começar treino" : "Criar")}
              </button>
            </form>
          )}
          {error && <p role="alert">{error}</p>}
        </dialog>
      )}
      {!panel && (error || status) && (
        <div role="alert">
          {error || status}
          {status && <button onClick={stop}>Cancelar</button>}
        </div>
      )}
    </main>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
