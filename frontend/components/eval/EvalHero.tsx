import React from "react";
import type { EvaluationReport } from "../../lib/evaluationTypes";
import { compactPath } from "../../lib/loadEvaluation";

type Props = {
  report: EvaluationReport;
};

export default function EvalHero({ report }: Props) {
  const confirmed = report.hierarchy_validation.confirmed;
  const generated = new Date(report.generated_at);
  const handsPerPairing = report.n_hands_per_matchup * report.seeds.length;

  return (
    <section className="relative overflow-hidden rounded-[2rem] border border-emerald-300/20 bg-[radial-gradient(circle_at_top_left,_rgba(34,197,94,.30),_transparent_34%),linear-gradient(135deg,_rgba(15,23,42,.98),_rgba(8,47,73,.90))] p-6 shadow-2xl md:p-8">
      <div className="absolute right-6 top-6 hidden h-28 w-28 rounded-full border border-yellow-300/30 bg-yellow-300/10 blur-sm md:block" />
      <div className="relative z-10 max-w-4xl">
        <p className="mb-3 text-sm font-semibold uppercase tracking-[0.3em] text-emerald-200">
          PokerForge evaluation suite
        </p>
        <h1 className="text-4xl font-black tracking-tight text-white md:text-6xl">
          Bot hierarchy under statistical review.
        </h1>
        <p className="mt-4 max-w-3xl text-base leading-7 text-slate-200 md:text-lg">
          This dashboard renders the backend evaluation report directly, including win rates,
          chip EV, behavioral profiles, robustness checks, and checkpoint metadata.
        </p>
      </div>

      <div className="relative z-10 mt-8 grid gap-4 md:grid-cols-3">
        <div className={`rounded-2xl border p-5 ${confirmed ? "border-emerald-300/40 bg-emerald-400/10" : "border-amber-300/40 bg-amber-400/10"}`}>
          <div className="text-sm uppercase tracking-widest text-slate-300">Hierarchy</div>
          <div className="mt-2 text-2xl font-black text-white">
            {confirmed ? "Confirmed" : "Not confirmed"}
          </div>
          <p className="mt-2 text-sm text-slate-300">
            hard &gt; medium &gt; easy requires significance and the hard-vs-medium gate.
          </p>
        </div>
        <div className="rounded-2xl border border-white/10 bg-white/5 p-5">
          <div className="text-sm uppercase tracking-widest text-slate-300">Hands</div>
          <div className="mt-2 text-2xl font-black text-white">
            {handsPerPairing.toLocaleString()} per pairing
          </div>
          <p className="mt-2 text-sm text-slate-300">
            {report.seeds.length} seeds: {report.seeds.join(", ")}
          </p>
        </div>
        <div className="rounded-2xl border border-white/10 bg-white/5 p-5">
          <div className="text-sm uppercase tracking-widest text-slate-300">Generated</div>
          <div className="mt-2 text-2xl font-black text-white">
            {Number.isNaN(generated.getTime()) ? "Unknown" : generated.toLocaleDateString()}
          </div>
          <p className="mt-2 truncate text-sm text-slate-300">
            hard: {compactPath(report.checkpoint_metadata.model_status.hard_path)}
          </p>
        </div>
      </div>
    </section>
  );
}
