# PokerForge — Head-to-Head Bot Evaluation
**Date:** 2026-04-18
**Evaluation method:** PPO policy rollout in PokerEnv, 200 hands per matchup
**Model verification:** Both PPO models confirmed loaded (not heuristic fallback)
- Medium PPO: 1,001,472 timesteps trained
- Hard PPO:   3,150,000 timesteps trained

## Results

| Matchup | Winner | Win Rate | 95% CI | p-value | Significant |
|---------|--------|----------|--------|---------|-------------|
| Hard vs Medium | Medium | 46.5% | [39.6%–53.4%] | 0.9174 | ⚠️ |
| Hard vs Easy | Not run | N/A | N/A | N/A | ⚠️ |
| Medium vs Easy | Not run | N/A | N/A | N/A | ⚠️ |

## Difficulty Ordering
**Hard > Medium > Easy:** ⚠️ NOT CONFIRMED

## Charts
![Win Rates](../training/results/winrate_bar.png)
![Profit Distribution](../training/results/profit_distribution.png)
![Cumulative Win Rate](../training/results/cumulative_winrate.png)
