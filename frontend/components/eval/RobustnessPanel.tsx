import React from "react";
import type { EvaluationReport } from "../../lib/evaluationTypes";
import { pct } from "../../lib/loadEvaluation";

type Props = {
  report: EvaluationReport;
};

export default function RobustnessPanel({ report }: Props) {
  const rows = report.summary_table;
  const illegal = rows.reduce((total, row) => total + row.illegal_action_rate, 0);
  const timeouts = rows.reduce((total, row) => total + row.timeout_rate, 0);
  const crashes = rows.reduce((total, row) => total + row.crash_rate, 0);
  const hardMedium = rows.find((row) => row.matchup_key === "medium_vs_hard");

  return (
    <section className="grid gap-4 lg:grid-cols-4">
      <Card label="Illegal action rate" value={pct(illegal)} ok={illegal === 0} />
      <Card label="Timeout rate" value={pct(timeouts)} ok={timeouts < 0.01} />
      <Card label="Crash rate" value={pct(crashes)} ok={crashes === 0} />
      <Card
        label="Hard vs medium"
        value={hardMedium ? pct(hardMedium.win_rate_mean) : "n/a"}
        ok={Boolean(hardMedium?.significant)}
        note={hardMedium?.significant ? "significant" : "statistically weak"}
      />
    </section>
  );
}

function Card({ label, value, ok, note }: { label: string; value: string; ok: boolean; note?: string }) {
  return (
    <div className={`rounded-3xl border p-5 shadow-xl ${ok ? "border-emerald-300/20 bg-emerald-400/10" : "border-amber-300/20 bg-amber-400/10"}`}>
      <div className="text-sm uppercase tracking-widest text-slate-300">{label}</div>
      <div className="mt-2 text-3xl font-black text-white">{value}</div>
      <div className="mt-2 text-sm text-slate-300">{note ?? (ok ? "healthy" : "needs attention")}</div>
    </div>
  );
}
