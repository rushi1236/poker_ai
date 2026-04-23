//frontend/components/GameSelector.tsx
// Simplified 1v1 only - Human vs Bot
import { useState } from 'react';
import { AnimatePresence, motion } from 'framer-motion';

export default function GameSelector({ onStart, isStarting = false }: { onStart: (config: any) => void; isStarting?: boolean }) {
  const [difficulty, setDifficulty] = useState('medium');
  const [variant, setVariant] = useState('no-limit');

  const handleSubmit = () => {
    const table_id = `table_${Math.random().toString(36).substr(2, 9)}`;
    
    // Always 1v1: You vs Bot1
    const players = ["You", "Bot1"];
    
    const options = {
      variant,
      difficulty,
      small_blind: 10,
      big_blind: 20,
      buy_in: 1000
    };
    
    onStart({ 
      table_id, 
      player_names: players,
      options 
    });
  };

  return (
    <AnimatePresence mode="wait">
      <motion.div
        initial={{ opacity: 1, y: 0 }}
        exit={{ opacity: 0, y: -20, transition: { duration: 0.3 } }}
        className="bg-gradient-to-br from-gray-800 to-gray-900 p-8 rounded-2xl shadow-2xl border border-gray-700 max-w-2xl mx-auto"
      >
        <h2 className="text-3xl font-bold mb-6 text-center bg-gradient-to-r from-green-400 to-blue-500 bg-clip-text text-transparent">
          🎮 1v1 Poker Setup
        </h2>
        
        <div className="space-y-6">
          {/* Step 1: Difficulty Level */}
          <div>
            <label className="block text-sm font-semibold text-gray-300 mb-3">
              1. Choose Bot Difficulty
            </label>
            <div className="grid grid-cols-3 gap-4">
              <button
                onClick={() => setDifficulty('easy')}
                disabled={isStarting}
                className={`p-6 rounded-xl font-bold transition-all transform hover:scale-105 ${
                  difficulty === 'easy'
                    ? 'bg-green-500 text-white shadow-lg shadow-green-400/50 scale-105'
                    : 'bg-gray-700 text-gray-300 hover:bg-gray-600'
                } disabled:opacity-50 disabled:cursor-not-allowed`}
              >
                <div className="text-3xl mb-2">😊</div>
                <div className="text-lg">Easy</div>
                <div className="text-xs mt-2 opacity-75">Rule-Based</div>
              </button>
              
              <button
                onClick={() => setDifficulty('medium')}
                disabled={isStarting}
                className={`p-6 rounded-xl font-bold transition-all transform hover:scale-105 ${
                  difficulty === 'medium'
                    ? 'bg-yellow-500 text-white shadow-lg shadow-yellow-400/50 scale-105'
                    : 'bg-gray-700 text-gray-300 hover:bg-gray-600'
                } disabled:opacity-50 disabled:cursor-not-allowed`}
              >
                <div className="text-3xl mb-2">😐</div>
                <div className="text-lg">Medium</div>
                <div className="text-xs mt-2 opacity-75">1M PPO</div>
              </button>
              
              <button
                onClick={() => setDifficulty('hard')}
                disabled={isStarting}
                className={`p-6 rounded-xl font-bold transition-all transform hover:scale-105 ${
                  difficulty === 'hard'
                    ? 'bg-red-500 text-white shadow-lg shadow-red-400/50 scale-105'
                    : 'bg-gray-700 text-gray-300 hover:bg-gray-600'
                } disabled:opacity-50 disabled:cursor-not-allowed`}
              >
                <div className="text-3xl mb-2">😈</div>
                <div className="text-lg">Hard</div>
                <div className="text-xs mt-2 opacity-75">5M PPO</div>
              </button>
            </div>
          </div>

          {/* Step 2: Poker Variant */}
          <div>
            <label className="block text-sm font-semibold text-gray-300 mb-3">
              2. Choose Poker Variant
            </label>
            <div className="grid grid-cols-2 gap-4">
              <button
                onClick={() => setVariant('no-limit')}
                disabled={isStarting}
                className={`p-6 rounded-xl font-bold transition-all transform hover:scale-105 ${
                  variant === 'no-limit'
                    ? 'bg-purple-600 text-white shadow-lg shadow-purple-500/50 scale-105'
                    : 'bg-gray-700 text-gray-300 hover:bg-gray-600'
                } disabled:opacity-50 disabled:cursor-not-allowed`}
              >
                <div className="text-xl mb-1">No-Limit</div>
                <div className="text-sm opacity-75">Texas Hold'em</div>
              </button>
              
              <button
                onClick={() => setVariant('limit')}
                disabled={isStarting}
                className={`p-6 rounded-xl font-bold transition-all transform hover:scale-105 ${
                  variant === 'limit'
                    ? 'bg-purple-600 text-white shadow-lg shadow-purple-500/50 scale-105'
                    : 'bg-gray-700 text-gray-300 hover:bg-gray-600'
                } disabled:opacity-50 disabled:cursor-not-allowed`}
              >
                <div className="text-xl mb-1">Limit</div>
                <div className="text-sm opacity-75">Texas Hold'em</div>
              </button>
            </div>
          </div>

          {/* Start Button */}
          <motion.button
            onClick={handleSubmit}
            disabled={isStarting}
            whileHover={{ scale: 1.02 }}
            whileTap={{ scale: 0.98 }}
            className="w-full py-5 bg-gradient-to-r from-green-500 to-blue-500 hover:from-green-600 hover:to-blue-600 
                     text-white font-bold text-2xl rounded-xl shadow-2xl
                     disabled:opacity-50 disabled:cursor-not-allowed disabled:from-gray-600 disabled:to-gray-700
                     transition-all"
          >
            {isStarting ? (
              <span className="flex items-center justify-center gap-3">
                <div className="w-6 h-6 border-3 border-white border-t-transparent rounded-full animate-spin" />
                Starting Game...
              </span>
            ) : (
              '🚀 Start 1v1 Match!'
            )}
          </motion.button>

          {/* Summary */}
          <div className="bg-gray-900/50 p-5 rounded-xl border border-gray-700">
            <div className="text-center">
              <div className="text-sm text-gray-400 mb-2">
                <span className="font-semibold text-white text-lg">Game Preview</span>
              </div>
              <div className="flex items-center justify-center gap-3 text-lg">
                <span className="text-green-400 font-bold">👤 You</span>
                <span className="text-gray-500">vs</span>
                <span className="text-blue-400 font-bold">🤖 Bot</span>
              </div>
              <div className="text-sm text-gray-400 mt-3">
                <span className="capitalize text-yellow-400">{difficulty}</span> difficulty · 
                <span className="capitalize text-purple-400"> {variant.replace('-', ' ')}</span>
              </div>
            </div>
          </div>

          {/* Info Note */}
          <div className="bg-blue-900/20 border border-blue-700/50 rounded-lg p-4 text-center">
            <div className="text-xs text-blue-300">
              💡 <span className="font-semibold">Tip:</span> Hard mode uses a 5M-step trained AI bot!
            </div>
          </div>
        </div>
      </motion.div>
    </AnimatePresence>
  );
}