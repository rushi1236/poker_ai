import React from "react";
import type { BehaviorProfile } from "../../lib/evaluationTypes";
import { pct } from "../../lib/loadEvaluation";
import SvgBarChart from "./SvgBarChart";

type Props = {
  behavior: Record<string, BehaviorProfile>;
};

const order = ["easy", "medium", "hard"];

export default function BehaviorPanel({ behavior }: Props) {
  return (
    <section className="rounded-3xl border border-white/10 bg-slate-950/70 p-5 shadow-xl">
      <h2 className="text-2xl font-black text-white">Behavioral Analysis</h2>
      <p className="mt-1 text-sm text-slate-400">Action mix and poker-specific pressure metrics.</p>
      <div className="mt-6 grid gap-5 lg:grid-cols-3">
        {order.map((difficulty) => {
          const metrics = behavior[difficulty] ?? {};
          return (
            <article key={difficulty} className="rounded-2xl border border-white/10 bg-white/[0.03] p-4">
              <div className="mb-4 flex items-center justify-between">
                <h3 className="text-xl font-black capitalize text-white">{difficulty}</h3>
                <span className="rounded-full bg-white/10 px-3 py-1 text-xs text-slate-300">
                  {Math.round(metrics.decision_count ?? 0).toLocaleString()} decisions
                </span>
              </div>
              <SvgBarChart
                max={1}
                valueFormatter={(value) => pct(value)}
                data={[
                  { label: "Fold", value: metrics.fold_pct_decision ?? 0, color: "#fb7185" },
                  { label: "Check", value: metrics.check_pct_decision ?? 0, color: "#94a3b8" },
                  { label: "Call", value: metrics.call_pct_decision ?? 0, color: "#38bdf8" },
                  { label: "Raise", value: metrics.raise_pct_decision ?? 0, color: "#facc15" },
                ]}
              />
              <div className="mt-5 grid grid-cols-2 gap-3 text-sm">
                <Metric label="Agg%" value={pct(metrics.aggression_pct)} />
                <Metric label="VPIP" value={pct(metrics.vpip)} />
                <Metric label="PFR" value={pct(metrics.pfr)} />
                <Metric label="3-bet" value={pct(metrics.three_bet_pct)} />
              </div>
            </article>
          );
        })}
      </div>
    </section>
  );
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-xl bg-black/25 p-3">
      <div className="text-xs uppercase tracking-widest text-slate-500">{label}</div>
      <div className="mt-1 text-lg font-black text-white">{value}</div>
    </div>
  );
}
