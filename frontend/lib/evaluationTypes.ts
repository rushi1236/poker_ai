export type MatchupSummaryRow = {
  matchup_key: string;
  matchup: string;
  winner: string;
  loser: string;
  winner_side: "bot_a" | "bot_b" | string;
  win_rate_mean: number;
  win_rate_std: number;
  bb100_mean: number;
  bb100_std: number;
  ci_low: number;
  ci_high: number;
  ci_95: string;
  p_value: number;
  effect_size: number;
  significant: boolean;
  verdict: string;
  showdown_rate: number;
  avg_pot: number;
  avg_actions: number;
  avg_three_bet_frequency: number;
  timeout_rate: number;
  crash_rate: number;
  illegal_action_rate: number;
  winner_raise_pct: number;
  winner_pfr: number;
  winner_three_bet_pct: number;
};

export type BehaviorProfile = {
  decision_count?: number;
  fold_pct_decision?: number;
  check_pct_decision?: number;
  call_pct_decision?: number;
  raise_pct_decision?: number;
  aggression_pct?: number;
  aggression_factor?: number;
  vpip?: number;
  pfr?: number;
  three_bet_pct?: number;
  fold_to_raise_pct?: number;
};

export type PerSeedMetrics = Record<string, number | string | boolean>;

export type MatchupPayload = {
  per_seed: Record<string, PerSeedMetrics>;
  aggregated: Record<string, number>;
  overall: Record<string, number | string | boolean>;
  summary: MatchupSummaryRow;
};

export type EvaluationReport = {
  generated_at: string;
  n_hands_per_matchup: number;
  seeds: number[];
  matchups: Record<string, MatchupPayload>;
  summary_table: MatchupSummaryRow[];
  behavior_summary: Record<string, BehaviorProfile>;
  hierarchy_validation: {
    winner_order_ok: boolean;
    significance_ok: boolean;
    hard_vs_medium_target_ok: boolean;
    behavior_order_ok: boolean;
    confirmed: boolean;
  };
  checkpoint_metadata: {
    model_status: {
      medium_loaded: boolean;
      hard_loaded: boolean;
      medium_path: string;
      hard_path: string;
      warning?: string;
    };
    checkpoint_paths: Record<string, string>;
  };
};

export type ReplayActionEvent = {
  hand_num?: number;
  seed?: number;
  player?: string;
  actor_role?: string;
  difficulty?: string;
  seat?: number;
  on_button?: boolean;
  street?: string;
  action?: string;
  amount?: number;
  pot_before?: number;
  current_bet_before?: number;
  player_current_bet_before?: number;
  player_stack_before?: number;
  opponent_stack_before?: number;
  to_call?: number;
  facing_bet?: boolean;
  facing_raise?: boolean;
  preflop_raise_count_before?: number;
  is_three_bet?: boolean;
  legal_actions?: string[];
};

export type RepresentativeHand = {
  id: string;
  matchup_key: string;
  seed: number;
  hand_num: number;
  winner: string;
  pot: number;
  bot_a_profit: number;
  bot_b_profit: number;
  n_actions: number;
  went_to_showdown: boolean;
  action_log: ReplayActionEvent[];
};

export type RepresentativeHandsBundle = {
  generated_at: string;
  source: string;
  hands: RepresentativeHand[];
};
