// frontend/components/Table.tsx
import React from "react";

export type TableProps = {
  gameState?: any; // loose typing for now; replace with stronger types later
  onAction?: (action: any) => void;
};

export default function Table({ gameState, onAction }: TableProps) {
  // Safety: don't render objects directly. If we don't know how to display something,
  // render a JSON preview.
  if (!gameState) {
    return (
      <div className="p-4 bg-white/5 rounded">
        <h2 className="text-lg font-semibold">Table</h2>
        <p className="text-sm mt-2">Waiting for game state...</p>
      </div>
    );
  }

  const players = Array.isArray(gameState.players) ? gameState.players : [];
  const community = Array.isArray(gameState.community) ? gameState.community : [];
  const pot = gameState.pot ?? 0;
  const dealerSeat = gameState.dealerSeat ?? null;

  return (
    <div className="p-4 bg-white/5 rounded space-y-4">
      <header className="flex items-center justify-between">
        <h2 className="text-xl font-semibold">Table</h2>
        <div>
          <span className="mr-2">Pot:</span>
          <strong>{String(pot)}</strong>
        </div>
      </header>

      <section>
        <div className="mb-2">Community cards:</div>
        <div className="flex gap-2">
          {community.length === 0 ? (
            <div className="text-sm text-gray-400">No community cards</div>
          ) : (
            community.map((c: any, i: number) => (
              <div
                key={i}
                className="px-3 py-2 rounded border bg-white/3"
                title={typeof c === "object" ? JSON.stringify(c) : String(c)}
              >
                {typeof c === "string" ? c : JSON.stringify(c)}
              </div>
            ))
          )}
        </div>
      </section>

      <section>
        <div className="mb-2">Players:</div>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {players.length === 0 ? (
            <div className="text-sm text-gray-400">No players</div>
          ) : (
            players.map((p: any, idx: number) => {
              const seatStr = p?.seat ?? idx;
              const name = p?.name ?? `Seat ${seatStr}`;
              const chips = p?.chips ?? 0;
              const isDealer = dealerSeat !== null && dealerSeat === seatStr;
              return (
                <div
                  key={seatStr}
                  className="p-3 rounded border flex items-center justify-between"
                >
                  <div>
                    <div className="font-medium">
                      {name} {isDealer ? " (D)" : ""}
                    </div>
                    <div className="text-sm text-gray-400">Chips: {String(chips)}</div>
                    {p?.hole && Array.isArray(p.hole) ? (
                      <div className="text-sm mt-1">
                        Hole: {p.hole.map((c: any) => (typeof c === "string" ? c : JSON.stringify(c))).join(", ")}
                      </div>
                    ) : null}
                  </div>

                  <div className="flex gap-2">
                    <button
                      className="px-3 py-1 rounded bg-felt/80 text-white text-sm"
                      onClick={() => onAction?.({ type: "fold", seat: seatStr })}
                    >
                      Fold
                    </button>
                    <button
                      className="px-3 py-1 rounded bg-green-600 text-white text-sm"
                      onClick={() => onAction?.({ type: "check", seat: seatStr })}
                    >
                      Check
                    </button>
                    <button
                      className="px-3 py-1 rounded bg-blue-600 text-white text-sm"
                      onClick={() => onAction?.({ type: "bet", amount: 10, seat: seatStr })}
                    >
                      Bet 10
                    </button>
                  </div>
                </div>
              );
            })
          )}
        </div>
      </section>

      <section>
        <div className="mt-2">
          <div className="text-xs text-gray-400">Raw game state (debug)</div>
          <pre className="max-h-44 overflow-auto text-xs bg-black/5 p-2 rounded">
            {JSON.stringify(gameState, null, 2)}
          </pre>
        </div>
      </section>
    </div>
  );
}
