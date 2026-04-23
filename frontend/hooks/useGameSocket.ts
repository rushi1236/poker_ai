// frontend/hooks/useGameSocket.ts
// Production-ready socket connection with CORRECT TYPES
// Compatible with Easy/Medium/Hard bot architecture
import { useCallback, useEffect, useRef, useState } from "react";
import { io, Socket } from "socket.io-client";

type SocketStatus = "disconnected" | "connecting" | "connected" | "error";

// CRITICAL: Match backend's Player dataclass structure exactly
interface Player {
  name: string;
  chips: number;
  seat: number;
  current_bet: number;
  folded: boolean;
  all_in: boolean;  // ✅ Single source of truth (not is_all_in)
  is_bot: boolean;
}

interface GameState {
  table_id?: string;
  id?: string;
  players?: Player[];  // ✅ Array of Player objects, not strings
  chips?: Record<string, number>;
  pot?: number;
  community?: string[];
  community_cards?: string[];
  phase?: string;
  betting_round?: string;
  current_bet?: number;
  current_actor?: string;
  current_player?: string;
  hand_active?: boolean;
  hands?: Record<string, string[]>;
  [key: string]: any;
}

export default function useGameSocket() {
  const socketRef = useRef<Socket | null>(null);
  const [status, setStatus] = useState<SocketStatus>("disconnected");
  const [gameState, setGameState] = useState<GameState | null>(null);
  const [holeCards, setHoleCards] = useState<string[]>([]);
  const [error, setError] = useState<string | null>(null);
  const reconnectAttempts = useRef(0);
  const maxReconnectAttempts = 5;

  const url = (process.env.NEXT_PUBLIC_SERVER_URL || "http://127.0.0.1:8000").replace(/\/$/, "");

  useEffect(() => {
    // Prevent duplicate connections in React StrictMode
    if (socketRef.current?.connected) {
      console.log("🔌 Socket already connected, skipping initialization");
      setStatus("connected");
      return;
    }

    console.log("🔌 Initializing socket connection to:", url);

    const socket = io(url, {
      transports: ["websocket", "polling"],
      reconnection: true,
      reconnectionDelay: 1000,
      reconnectionDelayMax: 5000,
      reconnectionAttempts: maxReconnectAttempts,
      timeout: 20000,
      autoConnect: true,
    });

    socketRef.current = socket;

    // Connection event handlers
    socket.on("connect", () => {
      console.log("✅ Socket connected:", socket.id);
      setStatus("connected");
      setError(null);
      reconnectAttempts.current = 0;
    });

    socket.on("disconnect", (reason) => {
      console.log("❌ Socket disconnected:", reason);
      setStatus("disconnected");
      if (reason === "io server disconnect") {
        socket.connect();
      }
    });

    socket.on("connect_error", (err) => {
      console.error("⚠️ Connection error:", err.message);
      reconnectAttempts.current++;
      setStatus("error");
      
      if (reconnectAttempts.current >= maxReconnectAttempts) {
        setError(`Failed to connect after ${maxReconnectAttempts} attempts. Please check if the server is running.`);
      } else {
        setError(`Connection attempt ${reconnectAttempts.current}/${maxReconnectAttempts}...`);
      }
    });

    // Game event handlers
    socket.on("welcome", (data) => {
      console.log("👋 Welcome message:", data);
    });

    socket.on("table_update", (payload) => {
      console.log("📊 Table update:", payload);
      if (payload.state) {
        // Store the table_id for actions
        const stateWithId = {
          ...payload.state,
          id: payload.table_id || payload.state.table_id
        };
        setGameState(stateWithId);
      }
    });

    socket.on("hole_cards", (payload) => {
      console.log("🃏 Received hole cards:", payload.hand);
      setHoleCards(payload.hand || []);
    });

    socket.on("error", (payload) => {
      console.error("⚠️ Server error:", payload);
      setError(payload.msg || "An error occurred");
    });

    socket.on("bot_action", (payload) => {
      console.log("🤖 Bot action:", payload);
      // Could add visual feedback here if needed
    });

    socket.on("teaching_tip", (payload) => {
      console.log("💡 Teaching tip:", payload);
    });

    socket.on("join_confirmed", (payload) => {
      console.log("✅ Join confirmed:", payload);
    });

    return () => {
      // CRITICAL FIX: Don't cleanup on every re-render (React StrictMode issue)
      // Only cleanup when component truly unmounts (page navigation)
      console.log("🔌 Component cleanup triggered (may be React StrictMode)");
      
      // Don't actually disconnect - let the socket persist
      // This prevents the infinite "Connecting..." loop
      
      // If we really need to cleanup (page unmount), the socket will auto-cleanup
    };
  }, [url]);

  const createTable = useCallback((config: any) => {
    if (!socketRef.current) {
      console.error("❌ Socket not initialized");
      setError("Socket not initialized");
      return;
    }

    if (status !== "connected") {
      console.error("❌ Socket not connected, current status:", status);
      setError("Please wait for connection to establish");
      return;
    }

    console.log("📤 Creating table with config:", config);
    socketRef.current.emit("create_table", config);
  }, [status]);

  const sendAction = useCallback((actionType: string, amount: number = 0) => {
    if (!socketRef.current || status !== "connected") {
      console.error("❌ Cannot send action, socket not connected");
      return;
    }

    if (!gameState?.id && !gameState?.table_id) {
      console.error("❌ No active game table");
      return;
    }

    const payload = {
      table_id: gameState.id || gameState.table_id,
      player_id: "You",
      action: actionType,
      amount: amount,
    };

    console.log("📤 Sending action:", payload);
    socketRef.current.emit("action", payload);
  }, [status, gameState]);

  const connect = useCallback(() => {
    if (socketRef.current && !socketRef.current.connected) {
      console.log("🔄 Manually connecting socket...");
      setStatus("connecting");
      socketRef.current.connect();
    }
  }, []);

  const disconnect = useCallback(() => {
    if (socketRef.current) {
      console.log("🔌 Manually disconnecting socket...");
      socketRef.current.disconnect();
    }
  }, []);

  return {
    connect,
    disconnect,
    createTable,
    sendAction,
    status,
    gameState,
    holeCards,
    error,
    isConnected: status === "connected",
    socket: socketRef.current,
  };
}