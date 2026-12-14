import { useRef, useState, useEffect } from "react";
import { accepted, id } from "./ui.ts";
export function useRoom() {
  const [r, set] = useState<any>(null),
    [status, state] = useState(""),
    [error, warn] = useState("");
  const socket = useRef<WebSocket | null>(null),
    seq = useRef(0);
  function stop() {
    seq.current++;
    socket.current?.close();
    socket.current = null;
    set(null);
    state("");
    history.replaceState(null, "", "/");
  }
  function open(params: any) {
    const ticket = ++seq.current;
    socket.current?.close();
    state(params.resume ? "Reconectando…" : "Entrando…");
    const retry = () => {
      if (ticket === seq.current) {
        state("Reconectando…");
        setTimeout(() => {
          if (ticket === seq.current) open(params);
        }, 1600);
      }
    };
    fetch("/session", { method: "POST" })
      .then((res) => {
        if (ticket !== seq.current) return;
        if (!res.ok) return retry();
        const ws = new WebSocket(
          (location.protocol === "https:" ? "wss://" : "ws://") +
            location.host +
            "/ws",
        );
        socket.current = ws;
        ws.onopen = () => ws.send(JSON.stringify(params));
        ws.onclose = retry;
        ws.onmessage = (e) => {
          if (ticket !== seq.current) return;
          const v = JSON.parse(e.data);
          if (v.exit || v.fatal) {
            stop();
            warn(v.fatal || "Você saiu da sala.");
            return;
          }
          if (v.error) {
            warn(v.error);
            return;
          }
          state("");
          params = { code: v.code, resume: true };
          history.replaceState(null, "", "/?sala=" + v.code + "#mesa");
          set((old: any) =>
            accepted(old, v)
              ? { ...v, offset: Date.now() / 1000 - v.now }
              : old,
          );
        };
      })
      .catch(retry);
  }
  useEffect(() => {
    if (location.hash === "#mesa")
      open({
        code: new URLSearchParams(location.search).get("sala"),
        resume: true,
      });
    return () => {
      seq.current++;
      socket.current?.close();
    };
  }, []);
  useEffect(() => {
    const t = setTimeout(() => warn(""), 3500);
    return () => clearTimeout(t);
  }, [error]);
  function send(cmd: string, arg?: unknown) {
    if (socket.current?.readyState === 1)
      socket.current.send(JSON.stringify({ id: id(), step: r.step, cmd, arg }));
  }
  return { r, open, send, stop, status, error, warn };
}
