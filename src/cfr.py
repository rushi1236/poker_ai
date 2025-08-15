# src/cfr.py
import random

class CFR:
    """
    Counterfactual Regret Minimization for simple poker strategy.
    """
    def __init__(self, actions=["fold","bet"], iterations=1000):
        self.actions = actions
        self.iterations = iterations
        self.regret_sum = {a:0 for a in actions}
        self.strategy_sum = {a:0 for a in actions}

    def get_strategy(self):
        normalizing_sum = sum([max(r,0) for r in self.regret_sum.values()])
        strategy = {}
        for a in self.actions:
            strategy[a] = max(self.regret_sum[a],0)/normalizing_sum if normalizing_sum>0 else 1/len(self.actions)
        return strategy

    def train(self):
        for _ in range(self.iterations):
            strategy = self.get_strategy()
            # Simplified reward simulation
            action = random.choices(self.actions, weights=strategy.values())[0]
            reward = random.random() - 0.5  # placeholder
            for a in self.actions:
                self.regret_sum[a] += (reward if a==action else -reward)
