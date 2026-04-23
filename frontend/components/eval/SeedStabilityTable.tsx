import React from "react";
import type { EvaluationReport } from "../../lib/evaluationTypes";
import { pct, signed } from "../../lib/loadEvaluation";
import SvgLineChart from "./SvgLineChart";

type Props = {
  report: EvaluationReport;
};

export default function SeedStabilityTable({ report }: Props) {
  return (
    <section className="rounded-3xl border border-white/10 bg-slate-950/70 p-5 shadow-xl">
      <h2 className="text-2xl font-black text-white">Seed Stability</h2>
      <p className="mt-1 text-sm text-slate-400">Per-seed results expose variance instead of hiding it behind one aggregate.</p>
      <div className="mt-6 grid gap-5 lg:grid-cols-3">
        {Object.entries(report.matchups).map(([matchupKey, payload]) => {
          const displayA = matchupKey.split("_vs_")[0];
          const displayB = matchupKey.split("_vs_")[1];
          const winnerSide = payload.summary.winner_side;
          const values = Object.values(payload.per_seed).map((metrics) =>
            Number(metrics[`${winnerSide}_win_rate`] ?? 0)
          );
          return (
            <article key={matchupKey} className="rounded-2xl border border-white/10 bg-white/[0.03] p-4">
              <h3 className="font-black text-white">{payload.summary.matchup}</h3>
              <div className="mt-3">
                <SvgLineChart values={values} stroke={payload.summary.significant ? "#22c55e" : "#f59e0b"} />
              </div>
              <div className="mt-4 overflow-x-auto">
                <table className="min-w-full text-left text-xs">
                  <thead className="uppercase tracking-widest text-slate-500">
                    <tr>
                      <th className="py-2 pr-4">Seed</th>
                      <th className="py-2 pr-4">{displayA}</th>
                      <th className="py-2 pr-4">{displayB}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {Object.entries(payload.per_seed).map(([seedKey, metrics]) => (
                      <tr key={seedKey} className="border-t border-white/5">
                        <td className="py-2 pr-4 text-slate-400">{seedKey.replace("seed_", "")}</td>
                        <td className="py-2 pr-4 text-slate-200">
                          {pct(Number(metrics.bot_a_win_rate ?? 0))} / {signed(Number(metrics.bot_a_bb100 ?? 0))}
                        </td>
                        <td className="py-2 pr-4 text-slate-200">
                          {pct(Number(metrics.bot_b_win_rate ?? 0))} / {signed(Number(metrics.bot_b_bb100 ?? 0))}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </article>
          );
        })}
      </div>
    </section>
  );
}
