// frontend/pages/play.tsx
// Production-ready poker game page - UPDATED FOR BOT COMPATIBILITY
// Compatible with Easy/Medium/Hard bot architecture
import React, { useEffect, useState } from "react";
import Head from "next/head";
import Link from "next/link";
import useGameSocket from "../hooks/useGameSocket";
import GameSelector from "../components/GameSelector";
import Card from "../components/Card";
import { motion, AnimatePresence } from "framer-motion";

// CRITICAL: Define proper types matching backend Player dataclass
interface Player {
  name: string;
  chips: number;
  seat: number;
  current_bet: number;
  folded: boolean;
  all_in: boolean;  // ✅ Using consistent all_in property
  is_bot: boolean;
}

export default function PlayPage() {
  const {
    createTable,
    sendAction,
    status,
    gameState,
    holeCards,
    error,
    isConnected,
  } = useGameSocket();

  const [showSelector, setShowSelector] = useState(true);
  const [isStarting, setIsStarting] = useState(false);
  const [connectionReady, setConnectionReady] = useState(false);
  const [winner, setWinner] = useState<string | null>(null);  // NEW: Track winner
  const [showWinnerModal, setShowWinnerModal] = useState(false);  // NEW: Show modal
  const isSocketReady = connectionReady || isConnected || status === "connected";

  useEffect(() => {
    if (status === "connected") {
      const timer = setTimeout(() => {
        setConnectionReady(true);
      }, 500);
      return () => clearTimeout(timer);
    } else {
      setConnectionReady(false);
    }
  }, [status]);

  const handleStartGame = (config: any) => {
    if (!isSocketReady) {
      console.warn("⚠️ Connection not ready yet, please wait...");
      return;
    }
    console.log("🎮 Starting game with config:", config);
    setIsStarting(true);
    createTable(config);
    setTimeout(() => {
      setShowSelector(false);
      setIsStarting(false);
    }, 1000);
  };

  const handleRestart = () => {
    console.log("🔄 Restarting game...");
    setShowSelector(true);
    setConnectionReady(status === "connected" || isConnected);
    setWinner(null);
    setShowWinnerModal(false);
  };

  // CRITICAL FIX: Extract all values BEFORE using them in useEffect
  const players: Player[] = gameState?.players || [];
  const humanPlayer = players.find(p => p.name === "You");
  const chips = humanPlayer?.chips || 1000;

  const pot = gameState?.pot || 0;
  const community = gameState?.community || gameState?.community_cards || [];
  const currentBet = gameState?.current_bet || 0;
  const phase = gameState?.phase || "waiting";
  const bettingRound = gameState?.betting_round || "";
  const currentActor = gameState?.current_player || gameState?.current_actor;
  const isYourTurn = currentActor === "You" && phase === "betting";

  // Calculate button states
  const callAmount = Math.max(0, currentBet);
  const minRaise = currentBet > 0 ? currentBet * 2 : 20;
  const canCheck = currentBet === 0;
  const canCall = currentBet > 0;

  // Get opponents
  const allOpponents = players.filter(p => p.name !== "You");
  const numBots = allOpponents.length;

  // NOW we can use phase and players in useEffect (they're declared above)
  useEffect(() => {
    if (!gameState || phase !== "end") return;

    // Find winner by checking who has chips after showdown
    const nonFolded = players.filter(p => !p.folded);
    
    if (nonFolded.length === 1) {
      setWinner(nonFolded[0].name);
      setShowWinnerModal(true);
    } else if (bettingRound === "showdown") {
      const winnerPlayer = players.find(p => p.chips > 1000);
      if (winnerPlayer) {
        setWinner(winnerPlayer.name);
        setShowWinnerModal(true);
      }
    }
  }, [gameState, phase, bettingRound, players]);

  // Bot positioning that doesn't overlap with player
  const getBotPosition = (botIndex: number) => {
    const positions = {
      1: [
        "top-8 left-1/2 -translate-x-1/2" // 1 bot: top center
      ],
      2: [
        "top-8 left-1/4 -translate-x-1/2",  // Bot1: top left
        "top-8 right-1/4 translate-x-1/2"   // Bot2: top right
      ],
      3: [
        "top-8 left-1/4 -translate-x-1/2",   // Bot1: top left
        "top-8 right-1/4 translate-x-1/2",   // Bot2: top right
        "top-1/3 left-4"                     // Bot3: left side
      ],
      4: [
        "top-8 left-1/4 -translate-x-1/2",   // Bot1: top left
        "top-8 right-1/4 translate-x-1/2",   // Bot2: top right
        "top-1/3 left-4",                    // Bot3: left side
        "top-1/3 right-4"                    // Bot4: right side
      ],
      5: [
        "top-8 left-[15%] -translate-x-1/2", // Bot1: top-left
        "top-8 right-[15%] translate-x-1/2", // Bot2: top-right
        "top-1/3 left-4",                    // Bot3: middle-left
        "top-1/3 right-4",                   // Bot4: middle-right
        "top-[55%] left-4"                   // Bot5: lower-left
      ]
    };

    return positions[numBots as keyof typeof positions]?.[botIndex] || "top-8 left-1/2 -translate-x-1/2";
  };

  return (
    <>
      <Head>
        <title>PokerForge — Live Table</title>
      </Head>

      <main className="min-h-screen bg-gradient-to-b from-gray-900 via-gray-800 to-black text-white p-6">
        {/* Header */}
        <div className="flex items-center justify-between mb-6">
          <h1 className="text-3xl font-bold bg-gradient-to-r from-green-400 to-blue-500 bg-clip-text text-transparent">
            PokerForge — Live Table
          </h1>
          <div className="flex items-center gap-4">
            <div className={`px-4 py-2 rounded-lg text-sm font-semibold transition-all ${
              status === "connected" ? "bg-green-600 text-white" : 
              status === "connecting" ? "bg-yellow-600 text-black animate-pulse" : 
              status === "error" ? "bg-red-600 text-white" :
              "bg-gray-700 text-gray-300"
            }`}>
              <div className="flex items-center gap-2">
                <div className={`w-2 h-2 rounded-full ${
                  status === "connected" ? "bg-white" : "bg-gray-400"
                }`} />
                {status === "connected" ? "Connected" :
                 status === "connecting" ? "Connecting..." :
                 status === "error" ? "Connection Error" :
                 "Disconnected"}
              </div>
            </div>
            {!showSelector && (
              <button
                onClick={handleRestart}
                className="px-4 py-2 bg-gray-700 hover:bg-gray-600 rounded-lg transition font-semibold"
              >
                New Game
              </button>
            )}
            <Link
              href="/eval"
              className="px-4 py-2 bg-yellow-500 text-black rounded-lg transition font-semibold"
            >
              Evaluation
            </Link>
          </div>
        </div>

        {/* Error Display */}
        {error && (
          <motion.div
            initial={{ opacity: 0, y: -20 }}
            animate={{ opacity: 1, y: 0 }}
            className="mb-4 p-4 bg-red-900/50 border-2 border-red-500 rounded-lg"
          >
            <div className="flex items-start gap-3">
              <span className="text-2xl">⚠️</span>
              <div>
                <p className="font-bold">Connection Error</p>
                <p className="text-sm mt-1">{error}</p>
                <p className="text-xs mt-2 text-gray-300">
                  Make sure the backend server is running on port 8000
                </p>
              </div>
            </div>
          </motion.div>
        )}

        {/* Game Selector */}
        <AnimatePresence mode="wait">
          {showSelector && (
            <motion.div
              key="selector"
              initial={{ opacity: 1, height: "auto" }}
              exit={{ opacity: 0, height: 0, transition: { duration: 0.3 } }}
              className="mb-6"
            >
              {isSocketReady ? (
                <GameSelector onStart={handleStartGame} isStarting={isStarting} />
              ) : (
                <div className="bg-gray-800 p-8 rounded-lg text-center">
                  <div className="animate-spin rounded-full h-16 w-16 border-b-4 border-yellow-400 mx-auto mb-4"></div>
                  <p className="text-yellow-400 text-lg font-semibold">⏳ Connecting to server...</p>
                  <p className="text-gray-400 text-sm mt-2">Please wait while we establish connection</p>
                </div>
              )}
            </motion.div>
          )}
        </AnimatePresence>

        {/* Game Table */}
        {!showSelector && gameState && (
          <motion.div
            key="table"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ duration: 0.5 }}
            className="space-y-6"
          >
            {/* Stats Panel */}
            <div className="bg-gray-800/70 backdrop-blur rounded-xl p-6 shadow-2xl border border-gray-700">
              <div className="grid grid-cols-3 gap-6 text-center">
                <div>
                  <div className="text-sm text-gray-400 mb-1">Your Chips</div>
                  <div className="text-3xl font-bold text-green-400">${chips}</div>
                </div>
                <div>
                  <div className="text-sm text-gray-400 mb-1">Pot</div>
                  <div className="text-3xl font-bold text-yellow-400">${pot}</div>
                </div>
                <div>
                  <div className="text-sm text-gray-400 mb-1">Phase</div>
                  <div className="text-xl font-semibold capitalize text-blue-400">
                    {bettingRound || phase}
                  </div>
                </div>
              </div>
            </div>

            {/* Poker Table */}
            <div className="relative bg-gradient-to-br from-green-800 via-green-900 to-green-950 rounded-[50px] p-10 shadow-2xl border-[12px] border-green-950 h-[750px]">
              
              {/* Opponent Bots */}
              {allOpponents.map((opponent: Player, idx: number) => (
                <div
                  key={opponent.name}
                  className={`absolute z-20 ${getBotPosition(idx)}`}
                >
                  <div className="bg-gray-900/95 backdrop-blur-sm px-6 py-3 rounded-xl shadow-2xl border border-gray-700">
                    <div className="text-center mb-2">
                      <div className="text-sm font-semibold text-gray-300">{opponent.name}</div>
                      <div className="text-xs text-green-400 font-mono">${opponent.chips}</div>
                      {currentActor === opponent.name && (
                        <div className="text-xs text-yellow-400 mt-1 animate-pulse font-bold">● ACTING</div>
                      )}
                      {opponent.folded && (
                        <div className="text-xs text-red-400 mt-1 font-bold">FOLDED</div>
                      )}
                      {opponent.all_in && (
                        <div className="text-xs text-orange-400 mt-1 font-bold">ALL-IN</div>
                      )}
                    </div>
                    <div className="flex gap-2">
                      <div className="w-14 h-20 bg-gradient-to-br from-blue-900 to-blue-950 rounded-lg border-2 border-blue-700 shadow-lg" />
                      <div className="w-14 h-20 bg-gradient-to-br from-blue-900 to-blue-950 rounded-lg border-2 border-blue-700 shadow-lg" />
                    </div>
                  </div>
                </div>
              ))}

              {/* Community Cards - CENTER */}
              <div className="absolute top-1/2 left-1/2 transform -translate-x-1/2 -translate-y-1/2 z-10">
                <div className="flex gap-3 items-center justify-center">
                  {community.length === 0 ? (
                    <div className="flex gap-3">
                      {phase === "betting" && bettingRound === "preflop" ? (
                        <>
                          {[1, 2, 3, 4, 5].map((i) => (
                            <div key={i} className="w-16 h-24 bg-gray-700/50 rounded-lg border-2 border-gray-600 border-dashed flex items-center justify-center text-gray-500 text-xs">?</div>
                          ))}
                        </>
                      ) : (
                        <div className="text-gray-400 text-lg font-medium">
                          {phase === "waiting" ? "Starting hand..." : "Waiting for flop..."}
                        </div>
                      )}
                    </div>
                  ) : (
                    community.map((card: string, i: number) => (
                      <motion.div
                        key={`${card}-${i}`}
                        initial={{ rotateY: 90, opacity: 0, scale: 0.8 }}
                        animate={{ rotateY: 0, opacity: 1, scale: 1 }}
                        transition={{ delay: i * 0.15, duration: 0.3 }}
                      >
                        <Card code={card} />
                      </motion.div>
                    ))
                  )}
                </div>
                
                {/* Pot Display */}
                {pot > 0 && (
                  <motion.div
                    initial={{ scale: 0 }}
                    animate={{ scale: 1 }}
                    className="mt-4 text-center"
                  >
                    <div className="inline-block bg-yellow-500/20 border-2 border-yellow-500 px-6 py-2 rounded-full">
                      <div className="text-xs text-yellow-300 font-semibold">POT</div>
                      <div className="text-2xl font-bold text-yellow-400">${pot}</div>
                    </div>
                  </motion.div>
                )}
              </div>

              {/* Your Cards - Bottom */}
              <div className="absolute bottom-12 left-1/2 transform -translate-x-1/2 z-20">
                <div className="bg-gray-900/95 backdrop-blur-sm px-8 py-4 rounded-xl shadow-2xl border border-gray-700">
                  <div className="text-center mb-3">
                    <div className="text-sm font-semibold text-gray-300">You</div>
                    <div className="text-xs text-green-400 font-mono">${chips}</div>
                    {isYourTurn && (
                      <div className="text-xs text-yellow-400 mt-1 font-bold animate-pulse">● YOUR TURN</div>
                    )}
                  </div>
                  <div className="flex gap-3">
                    {holeCards.length === 0 ? (
                      <>
                        <div className="w-16 h-24 bg-gray-800 rounded-lg animate-pulse" />
                        <div className="w-16 h-24 bg-gray-800 rounded-lg animate-pulse" />
                      </>
                    ) : (
                      holeCards.map((card, i) => (
                        <motion.div
                          key={`${card}-${i}`}
                          initial={{ y: 50, opacity: 0, scale: 0.8 }}
                          animate={{ y: 0, opacity: 1, scale: 1 }}
                          transition={{ delay: i * 0.2, type: "spring", stiffness: 200 }}
                        >
                          <Card code={card} />
                        </motion.div>
                      ))
                    )}
                  </div>
                </div>
              </div>

              {/* Turn Indicator */}
              <AnimatePresence>
                {isYourTurn && (
                  <motion.div
                    initial={{ scale: 0, opacity: 0 }}
                    animate={{ scale: 1, opacity: 1 }}
                    exit={{ scale: 0, opacity: 0 }}
                    className="absolute top-20 right-10 bg-yellow-500 text-black px-6 py-3 rounded-full font-bold text-lg shadow-2xl border-4 border-yellow-300 animate-pulse z-30"
                  >
                    YOUR TURN
                  </motion.div>
                )}
              </AnimatePresence>
            </div>

            {/* Action Buttons */}
            <div className="bg-gray-800/70 backdrop-blur rounded-xl p-6 shadow-2xl border border-gray-700">
              <h3 className="text-xl font-bold mb-4 text-gray-200">Table Controls</h3>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                <button
                  onClick={() => sendAction("fold")}
                  disabled={!isYourTurn}
                  className="px-6 py-4 bg-red-600 hover:bg-red-700 disabled:bg-gray-700 disabled:cursor-not-allowed rounded-xl font-bold text-lg transition-all transform hover:scale-105 active:scale-95 shadow-lg hover:shadow-red-500/50"
                >
                  Fold
                </button>
                
                <button
                  onClick={() => sendAction("check")}
                  disabled={!isYourTurn || !canCheck}
                  className="px-6 py-4 bg-gray-600 hover:bg-gray-700 disabled:bg-gray-700 disabled:cursor-not-allowed rounded-xl font-bold text-lg transition-all transform hover:scale-105 active:scale-95 shadow-lg"
                >
                  Check
                </button>
                
                <button
                  onClick={() => sendAction("call", callAmount)}
                  disabled={!isYourTurn || !canCall}
                  className="px-6 py-4 bg-green-600 hover:bg-green-700 disabled:bg-gray-700 disabled:cursor-not-allowed rounded-xl font-bold text-lg transition-all transform hover:scale-105 active:scale-95 shadow-lg hover:shadow-green-500/50"
                >
                  Call ${callAmount}
                </button>
                
                <button
                  onClick={() => sendAction("raise", minRaise)}
                  disabled={!isYourTurn}
                  className="px-6 py-4 bg-blue-600 hover:bg-blue-700 disabled:bg-gray-700 disabled:cursor-not-allowed rounded-xl font-bold text-lg transition-all transform hover:scale-105 active:scale-95 shadow-lg hover:shadow-blue-500/50"
                >
                  Raise ${minRaise}
                </button>
              </div>
              
              {!isYourTurn && phase === "betting" && (
                <p className="text-center text-gray-400 mt-4 text-sm">
                  Waiting for {currentActor || "opponent"} to act...
                </p>
              )}
            </div>

            {/* Debug Panel - Remove in production */}
            <details className="bg-gray-900/50 p-4 rounded-lg border border-gray-700">
              <summary className="cursor-pointer text-sm text-gray-400 font-mono">Debug: Game State</summary>
              <pre className="text-xs mt-2 overflow-auto max-h-64">
                {JSON.stringify(gameState, null, 2)}
              </pre>
            </details>
          </motion.div>
        )}

        {/* Winner Modal */}
        <AnimatePresence>
          {showWinnerModal && winner && (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="fixed inset-0 bg-black/80 backdrop-blur-sm z-50 flex items-center justify-center p-4"
              onClick={() => setShowWinnerModal(false)}
            >
              <motion.div
                initial={{ scale: 0.8, y: 50 }}
                animate={{ scale: 1, y: 0 }}
                exit={{ scale: 0.8, y: 50 }}
                className="bg-gradient-to-br from-gray-800 to-gray-900 p-8 rounded-2xl shadow-2xl border-2 max-w-md w-full"
                style={{
                  borderColor: winner === "You" ? "#10b981" : "#ef4444"
                }}
                onClick={(e) => e.stopPropagation()}
              >
                <div className="text-center">
                  <div className="text-6xl mb-4">
                    {winner === "You" ? "🏆" : "💀"}
                  </div>
                  <h2 className="text-3xl font-bold mb-2" style={{
                    color: winner === "You" ? "#10b981" : "#ef4444"
                  }}>
                    {winner === "You" ? "You Win!" : "Bot Wins!"}
                  </h2>
                  <p className="text-gray-400 mb-6">
                    {winner === "You" 
                      ? "Congratulations! You won this hand!" 
                      : "Better luck next time!"}
                  </p>
                  
                  <div className="space-y-3">
                    <button
                      onClick={() => {
                        setShowWinnerModal(false);
                        setWinner(null);
                      }}
                      className="w-full py-3 bg-blue-600 hover:bg-blue-700 text-white font-bold rounded-xl transition"
                    >
                      Continue Playing
                    </button>
                    
                    <button
                      onClick={handleRestart}
                      className="w-full py-3 bg-gray-700 hover:bg-gray-600 text-white font-bold rounded-xl transition"
                    >
                      New Game
                    </button>
                  </div>
                </div>
              </motion.div>
            </motion.div>
          )}
        </AnimatePresence>
      </main>
    </>
  );
}
