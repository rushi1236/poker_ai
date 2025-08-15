
---

## **2️⃣ final_report.md**

```markdown
# 🃏 Poker Bot Project — Final Report

## 1️⃣ Objective
Develop a modular Python Poker Bot combining:
- Rule-based decision making
- Monte Carlo simulation for hand equity
- ML-based action prediction
- Counterfactual Regret Minimization (CFR) strategy learning

---

## 2️⃣ Implementation Details

### Deck & Engine
- Unicode-based 52-card deck
- Standard Texas Hold'em rules
- Shuffle, deal, and manage community cards

### Hand Evaluator
- Evaluates all poker hands
- Returns hand rank & tiebreaker for comparisons

### RuleBot
- Bets if hand is One Pair or better
- Folds if only High Card

### Monte Carlo Simulation
- Simulates random hands to estimate win probability
- Used for decision evaluation and equity calculation

### Data Collection & ML
- `DataCollector` generates datasets from simulated games
- `Trainer` trains ML models on encoded features
- `MLBot` predicts actions using the trained model

### Counterfactual Regret Minimization (CFR)
- Computes optimal strategies in simplified poker environments
- Produces strategy tables for learning

---

## 3️⃣ Testing & Validation
- Full **pytest** coverage
- Unit tests for deck, engine, evaluators, bots, and simulation modules
- Jupyter notebooks validate individual components

---

## 4️⃣ Key Learnings
- Modular design enables isolated testing and faster debugging
- Integration of simulation, rule-based logic, and ML for robust decision-making
- Notebooks are ideal for stepwise development and validation

---

## 5️⃣ Future Work
- Extend MLBot with reinforcement learning
- Add GUI for interactive play
- Optimize CFR module for full Texas Hold'em
