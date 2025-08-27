- **Project:** Poker Bot – RL & ML from CFR  

- **Description:**  
  Implements a No-Limit Hold'em poker bot combining:  
  - Counterfactual Regret Minimization (CFR)  
  - Reinforcement Learning (RL)  
  - Monte Carlo simulations  
  - Rule-based logic  
  - Machine Learning for action prediction  

- **Features:**  
  1. Deck & Engine – full simulation of poker deck and gameplay  
  2. Hand Evaluation – accurate assessment of hand strength  
  3. Rule-Based Bot – baseline strategy  
  4. Monte Carlo Simulation – estimates equity for decision-making  
  5. RL from CFR – trains an RL agent from CFR strategies  
  6. ML Model – predicts optimal actions from game data  
  7. Logging & Unit Tests – ensures reproducibility and reliability  

- **Project Structure:**  
  - `data/` – datasets, saved models, module flow images  
  - `notebooks/` – step-by-step exploration and training  
  - `src/` – source code for all components  
  - `tests/` – unit tests  
  - `requirements.txt` – dependencies  
  - `README.md` & `final_report.md`  

- **Installation:**  
  1. Clone the repo: `git clone <repo-url>`  
  2. Create a virtual environment: `python -m venv venv`  
  3. Activate the environment:  
     - Linux/Mac: `source venv/bin/activate`  
     - Windows: `venv\Scripts\activate`  
  4. Install dependencies: `pip install -r requirements.txt`  

- **Usage:**  
  - Run simulations: `python src/run_simulation.py`  
  - Train ML bot: `python src/train_model.py`  
  - Test modules: `pytest tests/`  

- **Visual Flow:**  
  - Full module flow: `data/full_module_flow.png`  
  - RL learning snapshots: `data/rl_learning_smoke.png`, `data/rl_learning_full.png`  

- **License:** MIT
