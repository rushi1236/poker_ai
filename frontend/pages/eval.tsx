import Head from "next/head";
import Link from "next/link";
import React, { useEffect, useState } from "react";
import BehaviorPanel from "../components/eval/BehaviorPanel";
import CheckpointMeta from "../components/eval/CheckpointMeta";
import EvalHero from "../components/eval/EvalHero";
import GameQualityPanel from "../components/eval/GameQualityPanel";
import ReplayPanel from "../components/eval/ReplayPanel";
import RobustnessPanel from "../components/eval/RobustnessPanel";
import SeedStabilityTable from "../components/eval/SeedStabilityTable";
import SummaryTable from "../components/eval/SummaryTable";
import type { EvaluationReport, RepresentativeHand } from "../lib/evaluationTypes";
import { loadEvaluationReport, loadRepresentativeHands } from "../lib/loadEvaluation";

export default function EvalPage() {
  const [report, setReport] = useState<EvaluationReport | null>(null);
  const [hands, setHands] = useState<RepresentativeHand[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      try {
        const [reportPayload, handsPayload] = await Promise.all([
          loadEvaluationReport(),
          loadRepresentativeHands().catch(() => ({ hands: [] })),
        ]);
        if (!cancelled) {
          setReport(reportPayload);
          setHands(handsPayload.hands ?? []);
        }
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "Unable to load evaluation assets.");
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    load();
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <>
      <Head>
        <title>PokerForge - Evaluation</title>
      </Head>
      <main className="min-h-screen bg-[linear-gradient(140deg,#020617,#082f49_45%,#111827)] px-4 py-6 text-white md:px-8">
        <nav className="mx-auto mb-6 flex max-w-7xl items-center justify-between">
          <Link href="/" className="text-sm font-black uppercase tracking-[0.25em] text-emerald-200">
            PokerForge
          </Link>
          <div className="flex gap-3 text-sm">
            <Link href="/play" className="rounded-full border border-white/10 px-4 py-2 text-slate-200 hover:bg-white/10">
              Live table
            </Link>
            <Link href="/blog" className="rounded-full border border-white/10 px-4 py-2 text-slate-200 hover:bg-white/10">
              Learn
            </Link>
          </div>
        </nav>

        <div className="mx-auto max-w-7xl space-y-6">
          {loading ? (
            <div className="rounded-3xl border border-white/10 bg-slate-950/70 p-8 text-center">
              <div className="spinner mx-auto mb-4" />
              <p className="text-slate-300">Loading evaluation report...</p>
            </div>
          ) : error || !report ? (
            <MissingData error={error} />
          ) : (
            <>
              <EvalHero report={report} />
              <RobustnessPanel report={report} />
              <SummaryTable rows={report.summary_table} />
              <BehaviorPanel behavior={report.behavior_summary} />
              <GameQualityPanel rows={report.summary_table} />
              <SeedStabilityTable report={report} />
              <CheckpointMeta report={report} />
              <ReplayPanel hands={hands} />
            </>
          )}
        </div>
      </main>
    </>
  );
}

function MissingData({ error }: { error: string | null }) {
  return (
    <section className="rounded-3xl border border-amber-300/30 bg-amber-400/10 p-8">
      <h1 className="text-3xl font-black text-white">Evaluation assets are missing</h1>
      <p className="mt-3 max-w-2xl text-amber-100">
        {error ?? "The static JSON bundle has not been synced into frontend/public/data/eval yet."}
      </p>
      <div className="mt-5 rounded-2xl bg-black/35 p-4 text-sm text-slate-200">
        <p className="font-bold">Run these from the repo root:</p>
        <pre className="mt-3 overflow-auto text-xs text-slate-300">
{`python backend/tools/export_eval_bundle.py
cd frontend && node scripts/sync_eval_assets.mjs`}
        </pre>
      </div>
    </section>
  );
}
