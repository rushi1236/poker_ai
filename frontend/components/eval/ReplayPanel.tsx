import React, { useMemo, useState } from "react";
import type { RepresentativeHand } from "../../lib/evaluationTypes";
import Replayer from "../Replayer";

type Props = {
  hands: RepresentativeHand[];
};

export default function ReplayPanel({ hands }: Props) {
  const [selectedId, setSelectedId] = useState(hands[0]?.id ?? "");
  const selected = useMemo(
    () => hands.find((hand) => hand.id === selectedId) ?? hands[0],
    [hands, selectedId]
  );

  if (!hands.length) {
    return (
      <section className="rounded-3xl border border-amber-300/20 bg-amber-400/10 p-5">
        <h2 className="text-2xl font-black text-white">Representative Replays</h2>
        <p className="mt-2 text-sm text-amber-100">
          No replay bundle found. Run `python backend/tools/export_eval_bundle.py`, then `cd frontend && node scripts/sync_eval_assets.mjs`.
        </p>
      </section>
    );
  }

  return (
    <section className="rounded-3xl border border-white/10 bg-slate-950/70 p-5 shadow-xl">
      <div className="mb-4 flex flex-col gap-3 md:flex-row md:items-end md:justify-between">
        <div>
          <h2 className="text-2xl font-black text-white">Representative Replays</h2>
          <p className="text-sm text-slate-400">Step through real evaluation action logs.</p>
        </div>
        <select
          value={selected?.id ?? ""}
          onChange={(event) => setSelectedId(event.target.value)}
          className="rounded-xl border border-white/10 bg-slate-900 px-4 py-2 text-sm text-white"
        >
          {hands.map((hand) => (
            <option key={hand.id} value={hand.id}>
              {hand.matchup_key} / seed {hand.seed} / hand {hand.hand_num}
            </option>
          ))}
        </select>
      </div>
      <Replayer events={selected?.action_log ?? []} title={selected ? `${selected.matchup_key} - winner ${selected.winner}` : "Replay"} />
    </section>
  );
}
