// frontend/components/Replayer.tsx
import React, { useEffect, useState } from "react";
import type { ReplayActionEvent } from "../lib/evaluationTypes";

type Props = {
  events?: ReplayActionEvent[];
  title?: string;
};

export default function Replayer({ events: providedEvents, title = "Hand Replay" }: Props) {
  const [fallbackEvents, setFallbackEvents] = useState<ReplayActionEvent[]>([]);
  const events = providedEvents ?? fallbackEvents;
  const [pos, setPos] = useState(0);

  useEffect(() => {
    if (providedEvents) return;
    fetch("/data/demo-hand.json")
      .then((response) => response.json())
      .then((payload) => setFallbackEvents(payload.events || []))
      .catch(() => setFallbackEvents([]));
  }, [providedEvents]);

  useEffect(() => {
    setPos(0);
  }, [providedEvents]);

  const current = events[Math.max(0, pos - 1)];
  const next = () => setPos((p) => Math.min(events.length, p + 1));
  const prev = () => setPos((p) => Math.max(0, p - 1));
  const restart = () => setPos(0);

  return (
    <div className="rounded-2xl border border-white/10 bg-gray-950 p-4">
      <div className="mb-4 flex flex-col gap-3 md:flex-row md:items-center">
        <div>
          <h3 className="text-lg font-black text-white">{title}</h3>
          <p className="text-xs text-slate-400">Event {pos}/{events.length}</p>
        </div>
        <div className="flex gap-2 md:ml-auto">
          <button onClick={restart} className="rounded bg-gray-800 px-3 py-1 text-sm">Restart</button>
          <button onClick={prev} className="rounded bg-gray-800 px-3 py-1 text-sm">Prev</button>
          <button onClick={next} className="rounded bg-emerald-700 px-3 py-1 text-sm">Next</button>
        </div>
      </div>

      <div className="grid gap-4 lg:grid-cols-[280px,1fr]">
        <div className="rounded-2xl border border-emerald-300/20 bg-[radial-gradient(circle_at_center,_rgba(34,197,94,.22),_rgba(6,78,59,.35))] p-5">
          <div className="mb-8 flex items-center justify-between text-sm text-slate-300">
            <span>Pot before</span>
            <strong className="text-xl text-yellow-200">{current?.pot_before ?? 0}</strong>
          </div>
          <div className="mx-auto flex h-32 w-52 items-center justify-center rounded-[50%] border-8 border-emerald-950 bg-emerald-900/80 text-center shadow-inner">
            <div>
              <div className="text-xs uppercase tracking-widest text-emerald-100">Street</div>
              <div className="text-2xl font-black capitalize text-white">{current?.street ?? "start"}</div>
            </div>
          </div>
          <div className="mt-8 grid grid-cols-2 gap-3 text-xs">
            <PlayerBox label="Actor stack" value={current?.player_stack_before} />
            <PlayerBox label="Villain stack" value={current?.opponent_stack_before} />
          </div>
        </div>

        <div className="space-y-3">
          {events.length === 0 ? (
            <div className="rounded-xl bg-white/5 p-4 text-sm text-slate-300">No replay events available.</div>
          ) : (
            events.slice(0, Math.max(pos, 1)).map((event, index) => {
              const active = index === pos - 1;
              return (
                <div
                  key={`${event.hand_num}-${index}-${event.player}`}
                  className={`rounded-xl border p-3 text-sm ${active ? "border-yellow-300/50 bg-yellow-300/10" : "border-white/10 bg-white/[0.03]"}`}
                >
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-black text-white">{event.player ?? event.actor_role ?? "actor"}</span>
                    <span className="rounded-full bg-white/10 px-2 py-0.5 text-xs uppercase text-slate-300">{event.street ?? "preflop"}</span>
                    <span className="rounded-full bg-emerald-400/15 px-2 py-0.5 text-xs font-bold uppercase text-emerald-200">
                      {event.action ?? "action"} {event.amount ? event.amount : ""}
                    </span>
                    {event.is_three_bet ? <span className="rounded-full bg-amber-400/15 px-2 py-0.5 text-xs text-amber-200">3-bet</span> : null}
                    {event.facing_raise ? <span className="rounded-full bg-rose-400/15 px-2 py-0.5 text-xs text-rose-200">facing raise</span> : null}
                  </div>
                  <div className="mt-2 grid grid-cols-2 gap-2 text-xs text-slate-400 md:grid-cols-4">
                    <span>to call: {event.to_call ?? 0}</span>
                    <span>pot: {event.pot_before ?? 0}</span>
                    <span>bet: {event.current_bet_before ?? 0}</span>
                    <span>seat: {event.seat ?? "n/a"}{event.on_button ? " / button" : ""}</span>
                  </div>
                </div>
              );
            })
          )}
        </div>
      </div>
    </div>
  );
}

function PlayerBox({ label, value }: { label: string; value?: number }) {
  return (
    <div className="rounded-xl bg-black/25 p-3">
      <div className="text-slate-400">{label}</div>
      <div className="mt-1 text-lg font-black text-white">{value ?? 0}</div>
    </div>
  );
}
