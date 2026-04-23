import React from "react";
import type { MatchupSummaryRow } from "../../lib/evaluationTypes";
import { pct, signed } from "../../lib/loadEvaluation";

type Props = {
  rows: MatchupSummaryRow[];
};

export default function SummaryTable({ rows }: Props) {
  return (
    <section className="rounded-3xl border border-white/10 bg-slate-950/70 p-5 shadow-xl">
      <div className="mb-4 flex items-end justify-between gap-4">
        <div>
          <h2 className="text-2xl font-black text-white">Win Rate Summary</h2>
          <p className="text-sm text-slate-400">Hand win rate, chip EV, confidence interval, and significance.</p>
        </div>
      </div>
      <div className="overflow-x-auto">
        <table className="min-w-full text-left text-sm">
          <thead className="text-xs uppercase tracking-widest text-slate-400">
            <tr className="border-b border-white/10">
              <th className="py-3 pr-6">Matchup</th>
              <th className="py-3 pr-6">Win Rate</th>
              <th className="py-3 pr-6">bb/100</th>
              <th className="py-3 pr-6">95% CI</th>
              <th className="py-3 pr-6">p-value</th>
              <th className="py-3 pr-6">Verdict</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.matchup_key} className="border-b border-white/5">
                <td className="py-4 pr-6 font-semibold text-white">{row.matchup}</td>
                <td className="py-4 pr-6 text-slate-100">
                  {pct(row.win_rate_mean)} <span className="text-slate-500">+/- {pct(row.win_rate_std)}</span>
                </td>
                <td className={`py-4 pr-6 font-semibold ${row.bb100_mean >= 0 ? "text-emerald-300" : "text-rose-300"}`}>
                  {signed(row.bb100_mean)}
                </td>
                <td className="py-4 pr-6 text-slate-300">{row.ci_95}</td>
                <td className="py-4 pr-6 text-slate-300">{row.p_value.toFixed(4)}</td>
                <td className="py-4 pr-6">
                  <span className={`rounded-full px-3 py-1 text-xs font-bold ${row.significant ? "bg-emerald-400/15 text-emerald-200" : "bg-amber-400/15 text-amber-200"}`}>
                    {row.significant ? row.verdict : row.verdict.replace("?", "needs more proof")}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
