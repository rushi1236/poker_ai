import React from "react";
import type { EvaluationReport } from "../../lib/evaluationTypes";
import { compactPath } from "../../lib/loadEvaluation";

type Props = {
  report: EvaluationReport;
};

export default function CheckpointMeta({ report }: Props) {
  const status = report.checkpoint_metadata.model_status;
  const paths = report.checkpoint_metadata.checkpoint_paths;

  return (
    <section className="rounded-3xl border border-white/10 bg-slate-950/70 p-5 shadow-xl">
      <h2 className="text-2xl font-black text-white">Checkpoint Metadata</h2>
      <p className="mt-1 text-sm text-slate-400">Exactly which model files produced this report.</p>
      <div className="mt-5 grid gap-4 md:grid-cols-2">
        <ModelCard title="Medium PPO" loaded={status.medium_loaded} path={status.medium_path} />
        <ModelCard title="Hard PPO" loaded={status.hard_loaded} path={status.hard_path} />
      </div>
      <details className="mt-5 rounded-2xl border border-white/10 bg-black/20 p-4">
        <summary className="cursor-pointer text-sm font-bold text-slate-200">All checkpoint paths</summary>
        <pre className="mt-3 max-h-56 overflow-auto rounded-xl bg-black/40 p-3 text-xs text-slate-300">
          {JSON.stringify(paths, null, 2)}
        </pre>
      </details>
    </section>
  );
}

function ModelCard({ title, loaded, path }: { title: string; loaded: boolean; path: string }) {
  return (
    <div className="rounded-2xl border border-white/10 bg-white/[0.03] p-4">
      <div className="flex items-center justify-between gap-3">
        <h3 className="font-black text-white">{title}</h3>
        <span className={`rounded-full px-3 py-1 text-xs font-bold ${loaded ? "bg-emerald-400/15 text-emerald-200" : "bg-rose-400/15 text-rose-200"}`}>
          {loaded ? "loaded" : "missing"}
        </span>
      </div>
      <p className="mt-3 break-all text-sm text-slate-300">{compactPath(path)}</p>
    </div>
  );
}
