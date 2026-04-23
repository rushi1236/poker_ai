// frontend/hooks/useGameSocket.ts
import { useEffect, useRef, useState } from "react";
import { io, Socket } from "socket.io-client";

export type TableState = any;

export function useGameSocket(serverUrl: string) {
  const socketRef = useRef<Socket | null>(null);
  const [connected, setConnected] = useState(false);
  const [tableState, setTableState] = useState<TableState | null>(null);
  const [privateHand, setPrivateHand] = useState<any | null>(null);
  const [updates, setUpdates] = useState<any[]>([]);

  useEffect(() => {
    if (!serverUrl) return;
    const s = io(serverUrl, { transports: ["websocket", "polling"] });
    socketRef.current = s;
    s.on("connect", () => setConnected(true));
    s.on("disconnect", () => setConnected(false));
    s.on("table_created", (d: any) => setTableState((prev) => ({ ...prev, created: true, table_id: d.table_id })));
    s.on("table_state", (state: any) => setTableState(state));
    s.on("hole_cards", (payload: any) => setPrivateHand(payload));
    s.on("game_update", (u: any) => setUpdates((prev) => [u, ...prev].slice(0, 300)));
    s.on("error", (e: any) => console.error("socket error", e));
    return () => {
      s.disconnect();
    };
  }, [serverUrl]);

  const createTable = (player_names = ["You", "Bot"], options?: any) => {
    socketRef.current?.emit("create_table", { player_names, ...options });
  };
  const joinTable = (table_id: string, seat: number | null = 0, spectate = false, name?: string) => {
    socketRef.current?.emit("join_table", { table_id, seat, spectate, name });
  };
  const action = (table_id: string, seat: number, actionName: string, amount = 0) => {
    socketRef.current?.emit("action", { table_id, seat, action: actionName, amount });
  };

  return { connected, tableState, privateHand, updates, createTable, joinTable, action, socket: socketRef.current };
}
