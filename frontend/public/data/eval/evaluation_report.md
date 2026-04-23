# POKER BOT EVALUATION REPORT

============================

## HIERARCHY VALIDATION

hard > medium > easy: NOT CONFIRMED

## WIN RATE SUMMARY

matchup          win_rate   bb/100    CI_95           p_value   significant
medium vs easy    71.2%       +12.6     [69.6, 72.8]    0.0000    YES
hard vs easy      71.3%       +26.6     [69.7, 72.9]    0.0000    YES
hard vs medium    51.1%      +106.1     [49.3, 52.9]    0.2212    NO

## BEHAVIORAL ANALYSIS

bot       fold%   call%   raise%   aggression   VPIP    PFR    3-bet%
easy      12.0%    56.5%    15.5%     0.22        70.9%     7.6%    11.6%
medium     0.0%    19.4%    76.9%     0.80        99.9%    80.5%    72.2%
hard       0.0%     6.0%    94.0%     0.94       100.0%    95.4%    93.1%

## GAME QUALITY

matchup          showdown%   avg_pot   avg_actions   avg_3bet%
medium vs easy     51.0%        775.1         7.14      52.8%
hard vs easy       51.5%        948.6         6.69      55.8%
hard vs medium     99.8%       1660.9         7.77      82.1%

## STATISTICAL VALIDATION

total hands evaluated: 9000
seeds used: [42, 123, 999]
win_rate std across seeds: easy_vs_medium=1.0%, easy_vs_hard=1.7%, medium_vs_hard=0.9%
all CIs exclude 50%: NO
illegal actions: 0
timeouts: 0
crashes: 0

## CHECKPOINT METADATA

medium loaded: True
hard loaded: True
medium path: /home/rushi/poker/backend/data/models/medium/ppo_medium_final.zip
hard path: /home/rushi/poker/backend/data/models/hard/ppo_hard_final.zip

## PER-SEED BREAKDOWN

### easy_vs_medium
- seed_42: easy 29.8% (-67.5 bb/100) | medium 70.2% (+67.5 bb/100)
- seed_123: easy 29.2% (+56.9 bb/100) | medium 70.8% (-56.9 bb/100)
- seed_999: easy 27.4% (-27.2 bb/100) | medium 72.7% (+27.2 bb/100)

### easy_vs_hard
- seed_42: easy 30.2% (+22.5 bb/100) | hard 69.8% (-22.5 bb/100)
- seed_123: easy 29.5% (+72.7 bb/100) | hard 70.5% (-72.7 bb/100)
- seed_999: easy 26.4% (-175.2 bb/100) | hard 73.7% (+175.2 bb/100)

### medium_vs_hard
- seed_42: medium 48.7% (-126.4 bb/100) | hard 51.3% (+126.4 bb/100)
- seed_123: medium 50.0% (+10.2 bb/100) | hard 50.0% (-10.2 bb/100)
- seed_999: medium 47.9% (-202.2 bb/100) | hard 52.1% (+202.2 bb/100)

## INTERPRETATION

hard shows a marginal edge over medium at 51.1% hand win rate. This is statistically weak because p=0.2212 and the 95% CI is [49.3%, 52.9%]. I attribute this mainly to the limited 3-action policy space creating a ceiling on behavioral differentiation; both PPO bots now play very aggressive, similar strategies.
