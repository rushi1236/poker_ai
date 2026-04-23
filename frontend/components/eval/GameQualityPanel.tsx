import React from "react";
import type { MatchupSummaryRow } from "../../lib/evaluationTypes";
import { pct } from "../../lib/loadEvaluation";

type Props = {
  rows: MatchupSummaryRow[];
};

export default function GameQualityPanel({ rows }: Props) {
  return (
    <section className="rounded-3xl border border-white/10 bg-slate-950/70 p-5 shadow-xl">
      <h2 className="text-2xl font-black text-white">Game Quality</h2>
      <p className="mt-1 text-sm text-slate-400">Showdown rate, pot size, hand length, and 3-bet pressure.</p>
      <div className="mt-5 grid gap-4 lg:grid-cols-3">
        {rows.map((row) => {
          const healthyShowdown = row.showdown_rate >= 0.45 && row.showdown_rate <= 0.75;
          return (
            <article key={row.matchup_key} className="rounded-2xl border border-white/10 bg-white/[0.03] p-4">
              <h3 className="font-black text-white">{row.matchup}</h3>
              <div className="mt-4 grid grid-cols-2 gap-3 text-sm">
                <Quality label="Showdown" value={pct(row.showdown_rate)} tone={healthyShowdown ? "good" : "warn"} />
                <Quality label="Avg pot" value={row.avg_pot.toFixed(0)} />
                <Quality label="Actions" value={row.avg_actions.toFixed(2)} />
                <Quality label="3-bet" value={pct(row.avg_three_bet_frequency)} />
              </div>
            </article>
          );
        })}
      </div>
    </section>
  );
}

function Quality({ label, value, tone = "neutral" }: { label: string; value: string; tone?: "good" | "warn" | "neutral" }) {
  const color = tone === "good" ? "text-emerald-300" : tone === "warn" ? "text-amber-300" : "text-white";
  return (
    <div className="rounded-xl bg-black/25 p-3">
      <div className="text-xs uppercase tracking-widest text-slate-500">{label}</div>
      <div className={`mt-1 text-lg font-black ${color}`}>{value}</div>
    </div>
  );
}
