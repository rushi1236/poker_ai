
# 🃏 Python Poker Bot

[![Python](https://img.shields.io/badge/python-3.11-blue.svg)](https://www.python.org/)
[![Pytest](https://img.shields.io/badge/tests-passing-brightgreen.svg)](https://docs.pytest.org/)

A modular Python-based Poker Bot project featuring rule-based and ML-driven decision making, Monte Carlo simulations, and Counterfactual Regret Minimization (CFR).  
Designed for learning, research, and poker strategy simulation.

---

## 🚀 Features

- **Deck & Engine**
  - Full 52-card deck with Unicode suits.
  - Game engine supporting multiple players and Texas Hold'em rounds.

- **Hand Evaluation**
  - Evaluates 7-card hands.
  - Supports all standard poker hands.

- **Bots**
  - **RuleBot**: Simple rule-based actions.
  - **MLBot**: Machine learning-based action predictor.

- **Data & ML**
  - DataCollector generates datasets from simulated games.
  - Trainer trains ML models on game data.
  - Encoder converts card states to ML features.

- **Monte Carlo Simulation**
  - Hand equity estimation.
  - Integration with RuleBot for simulation-based strategies.

- **Counterfactual Regret Minimization**
  - Computes optimal strategies in a simplified environment.

- **Visualization**
  - Optional Graphviz diagram for module flow.

---

## 🏗️ Project Structure

