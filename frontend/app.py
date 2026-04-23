# frontend/app.py
import sys, os, time
from pathlib import Path
import streamlit as st
from PIL import Image, UnidentifiedImageError
import base64

# make repo root importable
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.engine import Engine
from src.rule_bot import RuleBot
from src.rl_bot import RLBot
from src.ml_bot import MLBot
from src.hand_evaluator import HandEvaluator
from src.card_util import find_card_path

st.set_page_config(page_title="Felt Poker", page_icon="🃏", layout="wide")

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "frontend" / "assets"
CARDS_DIR = ASSETS / "Playing Cards" / "Playing Cards" / "PNG-cards-1.3"
MODELS = ROOT / "models"

# Helper: robust rerun across streamlit versions
def safe_rerun():
    r = getattr(st, "experimental_rerun", None)
    if callable(r):
        try:
            r()
            return
        except Exception:
            pass
    try:
        st.rerun()
    except Exception:
        st.stop()

# Embed background as base64 so CSS always loads
def set_background_from_asset(image_path: Path):
    if not image_path.exists():
        return
    try:
        data = image_path.read_bytes()
        b64 = base64.b64encode(data).decode()
        mime = "jpeg" if image_path.suffix.lower() in [".jpg", ".jpeg"] else "png"
        css = f"""
        <style>
        .felt-table {{
          background-image: url("data:image/{mime};base64,{b64}");
          background-size: cover;
          background-position: center;
          padding: 20px;
          border-radius: 12px;
          color: white;
        }}
        </style>
        """
        st.markdown(css, unsafe_allow_html=True)
    except Exception:
        pass

set_background_from_asset(ASSETS / "felt_bg.jpg")

# Safe image loader (repair fallback)
def safe_image(path: Path, width: int = 100, caption: str = None):
    if not path.exists():
        if caption:
            st.write(caption)
        return
    try:
        st.image(str(path), width=width, caption=caption)
    except UnidentifiedImageError:
        try:
            im = Image.open(path)
            im = im.convert("RGB")
            tmp = path.with_suffix(".jpg")
            im.save(tmp, "JPEG", quality=85)
            st.image(str(tmp), width=width, caption=caption)
        except Exception:
            if caption:
                st.write(caption)

# Bot factory (lazy load)
def get_bot_instance(name: str):
    if "bots" not in st.session_state:
        st.session_state["bots"] = {}
    if name in st.session_state["bots"]:
        return st.session_state["bots"][name]

    ml_path = MODELS / "ml_bot.pkl"
    rl_path = MODELS / "rl_qtable.pkl"

    if name == "Poker Puppy":
        bot = RuleBot("PokerPuppy")
    elif name == "Tricky Fox":
        try:
            if rl_path.exists():
                bot = RLBot.load(str(rl_path))
                bot.name = "TrickyFox"
            else:
                bot = RLBot("TrickyFox")
        except Exception:
            bot = RLBot("TrickyFox")
    else:  # Shadow Shark
        if ml_path.exists():
            try:
                bot = MLBot("ShadowShark", model_path=str(ml_path))
            except Exception:
                bot = RuleBot("ShadowShark")
        else:
            bot = RuleBot("ShadowShark")

    st.session_state["bots"][name] = bot
    return bot

# Initialize or reset game state
def init_game_state():
    st.session_state.engine = Engine(["You", "Bot"])
    st.session_state.engine.reset_for_hand()
    st.session_state.engine.deal_hole_cards()
    st.session_state.sounds_enabled = st.session_state.get("sounds_enabled", False)
    st.session_state.last_event = None
    st.session_state.hand_animation = False

if "engine" not in st.session_state:
    init_game_state()

engine: Engine = st.session_state.engine

# UX controls to enable sounds (user gesture)
st.title("🃏 Felt Poker — Human vs Bot (Auto-play streets)")
if "sounds_enabled" not in st.session_state:
    st.session_state.sounds_enabled = False

def enable_sounds_js():
    """Create a hidden HTML audio element and play a short silent sound to unlock autoplay."""
    # Embed an audio element and play it via JS. This is executed after a user click enabling autoplay.
    silent = ASSETS / "coin_drop.mp3"
    if not silent.exists():
        return
    html = f"""
    <audio id="__felt_audio__" src="{silent.as_posix()}" preload="auto"></audio>
    <script>
      const a = document.getElementById("__felt_audio__");
      a.volume = 0.01;
      a.play().then(()=>console.log("audio primed")).catch(e=>console.log("audio priming failed",e));
    </script>
    """
    st.components.v1.html(html, height=0)

colA, colB = st.columns([3,1])
with colA:
    st.markdown("Click **Enable Sounds & Start Session** once to enable automatic sounds in this page (required by browser autoplay policy).")
with colB:
    if st.button("Enable Sounds & Start Session"):
        st.session_state.sounds_enabled = True
        enable_sounds_js()
        st.success("Sounds enabled for this session ✅")

# Select opponent
difficulty = st.selectbox("Opponent:", ["Poker Puppy", "Tricky Fox", "Shadow Shark"], index=0)
bot = get_bot_instance(difficulty)
bot_name = difficulty.split()[1]

# TABLE UI
st.markdown('<div class="felt-table">', unsafe_allow_html=True)
col1, col2, col3 = st.columns([1,1,1])
with col1:
    st.markdown(f"**You** — Chips: ${engine.players[0].stack}")
    # show player's cards as images if available
    user_imgs = []
    for c in engine.players[0].hand:
        p = find_card_path(CARDS_DIR, c)
        if p.exists():
            user_imgs.append(str(p))
    if user_imgs:
        st.image(user_imgs, width=90)
    else:
        st.write(" ".join(engine.players[0].hand))
with col2:
    st.markdown(f"**Pot:** ${engine.pot}")
    if engine.community_cards:
        imgs = []
        for c in engine.community_cards:
            p = find_card_path(CARDS_DIR, c)
            if p.exists():
                imgs.append(str(p))
        if imgs:
            st.image(imgs, width=80)
        else:
            st.write(" ".join(engine.community_cards))
    else:
        st.write("Community: —")
with col3:
    avatar_file = {"Poker Puppy":"puppy.jpg","Tricky Fox":"fox.jpg","Shadow Shark":"cute-shark.jpg"}[difficulty]
    safe_image(ASSETS/avatar_file, width=90, caption=bot_name)
    st.markdown(f"**{bot_name}** — Chips: ${engine.players[1].stack}")
st.markdown("</div>", unsafe_allow_html=True)

# Utility: play sound if enabled
def play_sound(filename: Path):
    if not st.session_state.get("sounds_enabled", False):
        return
    if filename.exists():
        try:
            st.audio(str(filename), format="audio/mpeg")
        except Exception:
            # last resort: inject html audio (may succeed because initial gesture was made)
            html = f"""<audio autoplay src="{filename.as_posix()}"></audio>"""
            st.components.v1.html(html, height=0)

# Small deal animation helper
def show_deal_animation():
    gif = ASSETS / "demo_cards.gif"
    if gif.exists():
        st.image(str(gif))
        time.sleep(0.5)

# --- Core automatic progression logic ---
def betting_settled(e: Engine) -> bool:
    """
    Betting is settled when for all active players:
      player.current_bet == e.current_bet
    OR if only one player left.
    """
    active = e.get_active_players()
    if len(active) <= 1:
        return True
    for idx in active:
        if e.players[idx].current_bet != e.current_bet:
            return False
    return True

def advance_round_if_needed(e: Engine):
    """
    Advance to next street automatically when betting settled.
    """
    # if only one left -> award pot
    if e.is_only_one_left():
        remaining = e.get_active_players()[0]
        e.players[remaining].stack += e.pot
        e.pot = 0
        st.session_state.last_event = f"Player {remaining} wins (opponent folded)"
        return

    if not betting_settled(e):
        return

    # Betting settled -> progress
    if e.round_name == "Preflop":
        # show animation, then deal flop
        st.session_state.hand_animation = True
        show_deal_animation()
        e.deal_flop()
        st.session_state.hand_animation = False
        st.session_state.last_event = "Flop dealt"
        play_sound(ASSETS / "poker-chip-dropping.mp3")
        return
    elif e.round_name == "Flop":
        st.session_state.hand_animation = True
        show_deal_animation()
        e.deal_turn()
        st.session_state.hand_animation = False
        st.session_state.last_event = "Turn dealt"
        play_sound(ASSETS / "poker-chip-dropping.mp3")
        return
    elif e.round_name == "Turn":
        st.session_state.hand_animation = True
        show_deal_animation()
        e.deal_river()
        st.session_state.hand_animation = False
        st.session_state.last_event = "River dealt"
        play_sound(ASSETS / "poker-chip-dropping.mp3")
        return
    elif e.round_name == "River":
        # ready for showdown; do nothing (user may click showdown) — or auto-showdown:
        # Let's auto-showdown after a short delay
        show_deal_animation()
        user_full = e.players[0].hand + e.community_cards
        bot_full = e.players[1].hand + e.community_cards
        ur, ut = HandEvaluator.evaluate_hand(user_full)
        br, bt = HandEvaluator.evaluate_hand(bot_full)
        if ur > br or (ur == br and ut > bt):
            e.players[0].stack += e.pot
            st.session_state.last_event = "You win showdown"
        elif br > ur or (br == ur and bt > ut):
            e.players[1].stack += e.pot
            st.session_state.last_event = "Bot wins showdown"
        else:
            split = e.pot // 2
            e.players[0].stack += split
            e.players[1].stack += e.pot - split
            st.session_state.last_event = "Tie - pot split"
        e.pot = 0
        play_sound(ASSETS / "celebration-19390.gif")  # harmless fallback if not audio
        return

# Start/Deal button
if st.button("Start / Deal New Hand"):
    engine.reset_for_hand()
    engine.deal_hole_cards()
    st.session_state.last_event = "Hand started"
    # small animation + sound
    show_deal_animation()
    play_sound(ASSETS / "poker-chip-dropping.mp3")
    safe_rerun()

# If it's player's turn: show action controls
if engine.to_act_idx == 0 and not engine.is_only_one_left():
    # compute to_call
    to_call = max(0, engine.current_bet - engine.players[0].current_bet)
    call_label = ("Check" if to_call == 0 else f"Call ${to_call}")
    bet_amount = st.slider("Raise amount:", min_value=5, max_value=engine.players[0].stack if engine.players[0].stack>0 else 5, value=10, step=5)
    user_action = st.selectbox("Action:", ["Fold", call_label, "Raise"])
    if st.button("Submit Action"):
        # play immediate user-click sound (user-gesture allows playback)
        play_sound(ASSETS / "coin_drop.mp3")
        if user_action == "Fold":
            engine.apply_action(0, "fold")
            st.session_state.last_event = "User folded"
        elif user_action == call_label:
            engine.apply_action(0, "call")
            st.session_state.last_event = "User called"
        else:
            # raise: compute target total contributions (player.current_bet + raise)
            target = engine.players[0].current_bet + max(bet_amount, engine.current_bet + 5)
            engine.apply_action(0, "raise", amount=target)
            st.session_state.last_event = "User raised"
        # after user action: try to let bot respond automatically and then auto-advance if settled
        safe_rerun()

# If bot's turn: auto-act
if engine.to_act_idx == 1 and not engine.is_only_one_left():
    st.info("Opponent is thinking...")
    time.sleep(0.45)  # short delay for UX
    try:
        decision = bot.decide_action(engine, player_index=1, current_bet=engine.current_bet, opponent_bet=engine.players[0].current_bet)
        if isinstance(decision, dict):
            action = decision.get("action", "call")
            amount = int(decision.get("amount", 0))
        else:
            action = decision
            amount = 0
    except Exception:
        action = "call"
        amount = 0

    # Map actions and apply
    if action.lower() in ("fold",):
        engine.apply_action(1, "fold")
        st.session_state.last_event = "Bot folded"
        play_sound(ASSETS / "coin_drop.mp3")
        safe_rerun()
    elif action.lower() in ("check","call"):
        engine.apply_action(1, "call")
        st.session_state.last_event = "Bot called"
        play_sound(ASSETS / "coin_drop.mp3")
        safe_rerun()
    else:  # raise / bet
        # ensure amount
        if amount <= 0:
            amount = engine.players[1].current_bet + max(engine.current_bet + 10, 10)
        engine.apply_action(1, "raise", amount=amount)
        st.session_state.last_event = "Bot raised"
        play_sound(ASSETS / "poker-chip-dropping.mp3")
        safe_rerun()

# After any action we should automatically advance round if betting settled
advance_round_if_needed(engine)

# Final debug/last event
st.write("### Last event")
st.write(st.session_state.get("last_event", "—"))
