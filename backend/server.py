"""
Production-ready ASGI server for PokerForge backend (UPDATED)
- Moves heavy model loading off the event loop (background thread)
- Adds a cheap /_ping endpoint for fast diagnostics
- Uses run_in_executor for any blocking bot inference calls
- Adds optional timing middleware to surface slow endpoints
- Keeps backwards compatibility with existing core.game TableManager API
"""
import asyncio
import importlib
import logging
from typing import Any, Dict

import socketio
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, PlainTextResponse

try:
    from backend.core.logging_config import setup_logging
except ImportError:
    from core.logging_config import setup_logging

logger = setup_logging("backend.server", level=logging.DEBUG)

# ============================================================================
# Import TableManager (try backend.core.game first, then core.game)
# This import should be cheap; heavy work (models) will be scheduled in startup
# ============================================================================
TableManager = None
try:
    mod = importlib.import_module("backend.core.game")
    TableManager = getattr(mod, "TableManager")
    logger.info("✅ Imported TableManager from backend.core.game")
except Exception as e1:
    logger.warning(f"Could not import from backend.core.game: {e1}")
    try:
        mod = importlib.import_module("core.game")
        TableManager = getattr(mod, "TableManager")
        logger.info("✅ Imported TableManager from core.game")
    except Exception as e2:
        logger.error(f"❌ Could not import TableManager: {e2}")
        raise RuntimeError("TableManager not found")

# ============================================================================
# Socket.IO server
# ============================================================================
sio = socketio.AsyncServer(
    async_mode="asgi",
    cors_allowed_origins="*",
    logger=False,
    engineio_logger=False,
    ping_timeout=60,
    ping_interval=25,
    max_http_buffer_size=1000000,
    allow_upgrades=True,
    http_compression=True,
    compression_threshold=1024,
    async_handlers=True,
)

# ============================================================================
# FastAPI app + middleware
# ============================================================================
app = FastAPI(title="PokerForge API", version="1.0.0", description="Texas Hold'em Poker")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Simple timing middleware to identify slow handlers (optional, helpful)
@app.middleware("http")
async def timing_middleware(request: Request, call_next):
    import time

    start = time.time()
    response = await call_next(request)
    elapsed = (time.time() - start) * 1000
    if elapsed > 500:
        logger.warning(f"Slow request {request.method} {request.url.path} took {elapsed:.0f}ms")
    return response


# Wrap with Socket.IO
asgi_app = socketio.ASGIApp(sio, other_asgi_app=app, socketio_path="socket.io")

# Global manager and mapping of clients -> tables
table_manager = TableManager()
client_tables: Dict[str, str] = {}

# ============================================================================
# STARTUP: schedule heavy model preloading in background threadpool
# ============================================================================
@app.on_event("startup")
async def startup_event():
    """
    Schedule heavy model loading (if available) in a background thread.
    This avoids blocking the main event loop during startup and keeps
    health/socket connections responsive.
    """
    logger.info("🔄 Scheduling bot model preload on startup (background)")
    try:
        # Import function reference without triggering heavy work here.
        _load_fn = None
        try:
            # prefer top-level bots package (backend/ working directory)
            mod_bots = importlib.import_module("bots.bots")
            _load_fn = getattr(mod_bots, "_load_global_models", None)
        except Exception:
            try:
                mod_bots = importlib.import_module("backend.bots.bots")
                _load_fn = getattr(mod_bots, "_load_global_models", None)
            except Exception as ie:
                logger.warning(f"Could not import bots module for preload: {ie}")
                _load_fn = None

        if _load_fn:
            loop = asyncio.get_event_loop()
            # run blocking model loads in default executor (threadpool)
            loop.run_in_executor(None, _load_fn)
            logger.info("✅ Bot model preload scheduled (background)")
        else:
            logger.info("ℹ️ No _load_global_models found; models will load on-demand.")
    except Exception as e:
        logger.exception(f"Error scheduling model preload: {e}")


# ============================================================================
# REST API
# ============================================================================
@app.get("/")
async def root():
    return JSONResponse(
        {
            "service": "PokerForge Backend",
            "version": "1.0.0",
            "status": "running",
            "active_tables": len(table_manager.tables),
        }
    )


@app.get("/health")
async def health():
    """Health endpoint — keep this lightweight"""
    return JSONResponse(
        {
            "status": "healthy",
            "active_tables": len(table_manager.tables),
            "active_clients": len(client_tables),
        }
    )


@app.get("/_ping")
async def cheap_ping():
    """Ultra-light ping used for diagnostics (should respond immediately)."""
    return PlainTextResponse("pong", status_code=200)


# ============================================================================
# SOCKET.IO Events
# ============================================================================
@sio.event
async def connect(sid: str, environ: Dict):
    origin = environ.get("HTTP_ORIGIN", "unknown")
    logger.info(f"✅ Client connected: {sid} from {origin}")

    try:
        await sio.emit(
            "welcome",
            {"msg": "🎮 Welcome to PokerForge!", "sid": sid, "server_version": "1.0.0"},
            to=sid,
        )
        logger.info(f"📤 Sent welcome to {sid}")
    except Exception as e:
        logger.error(f"❌ Error sending welcome: {e}")


@sio.event
async def disconnect(sid: str):
    logger.info(f"❌ Client disconnected: {sid}")
    if sid in client_tables:
        table_id = client_tables[sid]
        logger.info(f"🧹 Cleaning up table {table_id} for {sid}")
        del client_tables[sid]


@sio.event
async def ping(sid: str):
    await sio.emit("pong", {}, to=sid)


@sio.event
async def create_table(sid: str, data: Dict):
    """
    Create table and auto-start game with bot triggering.
    This handler tries to be non-blocking — heavy model loads are backgrounded.
    """
    table_id = data.get("table_id")
    player_names = data.get("player_names", ["You", "Bot1"])
    options = data.get("options", {})

    if not table_id:
        logger.warning(f"❌ Missing table_id from {sid}")
        await sio.emit("error", {"msg": "Missing table_id"}, to=sid)
        return

    try:
        logger.info(f"📋 Creating table {table_id}")
        logger.info(f"   Players: {player_names}, Options: {options}")

        # Create table (fast)
        table = table_manager.create_table(table_id=table_id, players=player_names, options=options)

        # Join room
        await sio.enter_room(sid, table_id)
        client_tables[sid] = table_id
        logger.info(f"✅ Client {sid} joined room {table_id}")

        # Join player (compat shim)
        table_manager.join_table(table_id, "You")

        # Get initial state BEFORE starting hand
        initial_state = table_manager.get_table_state(table_id)

        # Send initial state (players seated, no cards yet)
        await sio.emit("table_update", {"table_id": table_id, "state": initial_state}, to=sid)

        logger.info(f"✅ Table {table_id} created, waiting before dealing...")

        # Give frontend a short moment to render (non-blocking sleep)
        await asyncio.sleep(1.0)

        # Now start the hand (fast)
        if len(player_names) >= 2:
            logger.info(f"🎲 Now starting hand on {table_id}")
            table.start_hand()

            # Broadcast updated state after dealing
            game_state = table_manager.get_table_state(table_id)
            await sio.emit("table_update", {"table_id": table_id, "state": game_state}, room=table_id)

            # Send hole cards to human player
            if "You" in table.hands and len(table.hands["You"]) > 0:
                await sio.emit("hole_cards", {"hand": table.hands["You"]}, to=sid)
                logger.info(f"🃏 Sent hole cards to {sid}")

            logger.info(f"✅ Hand started on {table_id}")

            # If bot acts first, trigger processing in background
            if table.phase == "betting" and table.players:
                current_idx = table.current_actor_index
                if 0 <= current_idx < len(table.players):
                    current_player = table.players[current_idx]
                    if getattr(current_player, "is_bot", False):
                        logger.info(f"🤖 Bot acts first, triggering chain")
                        # create background task (non-blocking)
                        asyncio.create_task(_process_bot_actions(table_id, table))

    except Exception as e:
        logger.exception(f"❌ Error creating table: {e}")
        await sio.emit("error", {"msg": f"Failed: {str(e)}"}, to=sid)


@sio.event
async def action(sid: str, data: Dict):
    """Process player action and trigger bot responses"""
    table_id = data.get("table_id")
    player_id = data.get("player_id")
    action_type = data.get("action")
    amount = data.get("amount", 0)

    if not all([table_id, player_id, action_type]):
        await sio.emit("error", {"msg": "Missing fields"}, to=sid)
        return

    action_str = f"{action_type} {amount}" if amount > 0 else action_type

    try:
        logger.info(f"🎯 Action: {player_id} -> {action_str}")

        # Process (this should be quick)
        result = table_manager.player_action(table_id, player_id, action_str)

        if not result.get("ok"):
            logger.warning(f"❌ Rejected: {result.get('msg')}")
            await sio.emit("error", {"msg": result.get("msg")}, to=sid)
            return

        # Get state
        updated_state = table_manager.get_table_state(table_id)

        # Broadcast
        await sio.emit("table_update", {"table_id": table_id, "state": updated_state}, room=table_id)

        logger.info(f"✅ Action processed")

        # Trigger bot if next
        table = table_manager.get_table(table_id)
        if table and table.phase == "betting" and table.players:
            current_idx = table.current_actor_index
            if 0 <= current_idx < len(table.players):
                current_player = table.players[current_idx]
                if getattr(current_player, "is_bot", False):
                    logger.info(f"🤖 Next is bot, triggering")
                    asyncio.create_task(_process_bot_actions(table_id, table))

    except Exception as e:
        logger.exception(f"❌ Action error: {e}")
        await sio.emit("error", {"msg": str(e)}, to=sid)


# ============================================================================
# Bot-processing loop — uses run_in_executor for blocking bot.decide_action
# ============================================================================
async def _process_bot_actions(table_id: str, table):
    """
    Process bot actions with delays until human player's turn.
    Important: bot.decide_action may be blocking (TF/PyTorch). Run it in
    run_in_executor so the event loop remains responsive.
    """
    try:
        max_iterations = 50
        iteration = 0
        loop = asyncio.get_event_loop()

        while table.phase == "betting" and iteration < max_iterations:
            iteration += 1

            if not table.players or table.current_actor_index < 0:
                logger.warning("Invalid state in bot loop (no players or invalid index)")
                break

            current_player = table.players[table.current_actor_index]

            # Skip inactive players (folded/all-in/no-hand)
            if len(getattr(current_player, "hand", [])) == 0 or getattr(current_player, "all_in", False):
                logger.info(f"⏭️ Skipping inactive {current_player.id}, advancing actor")
                next_idx = table._get_next_actor_index()
                if next_idx < 0:
                    logger.warning("No more active players, ending round")
                    updated_state = table.get_state()
                    await sio.emit("table_update", {"table_id": table_id, "state": updated_state}, room=table_id)
                    break
                table.current_player_idx = next_idx
                continue

            # Stop if human
            if not getattr(current_player, "is_bot", False):
                logger.info("✋ Human turn, stopping bot chain")
                break

            # Small "thinking" delay (non-blocking)
            await asyncio.sleep(0.6 + (asyncio.get_event_loop().time() % 0.6))

            # Retrieve bot instance for seat if available
            bot = table.bots.get(current_player.seat)
            if not bot:
                logger.error(f"❌ No bot for seat {current_player.seat}")
                break

            # Prepare game_state snapshot (should be cheap)
            try:
                game_state = table.get_state()
            except Exception:
                game_state = table.get_game_state()

            # Run blocking bot.decide_action in executor to avoid blocking the loop
            try:
                decision = await loop.run_in_executor(None, lambda: bot.decide_action(game_state, current_player.id))
            except Exception as e:
                logger.exception(f"Bot decide_action raised error: {e}")
                break

            logger.info(f"🤖 Bot {current_player.id} ({getattr(bot, 'difficulty', 'unknown')}) decided: {decision}")

            # Emit bot action to clients
            try:
                await sio.emit(
                    "bot_action",
                    {
                        "table_id": table_id,
                        "player_id": current_player.id,
                        "action": decision.get("action"),
                        "amount": decision.get("amount", 0),
                    },
                    room=table_id,
                )
            except Exception as e:
                logger.warning(f"Could not emit bot_action: {e}")

            # Convert decision to action string as game expects
            action_type = decision.get("action")
            amount = decision.get("amount", 0) or 0

            if action_type in ["fold", "check"]:
                action_str = action_type
            elif action_type == "call":
                action_str = "call"
            elif action_type in ["bet", "raise"]:
                action_str = f"{action_type} {amount}"
            else:
                action_str = action_type

            # Execute action (sync call into game logic; expected to be fast)
            try:
                result = table.player_action(current_player.id, action_str)
            except Exception as e:
                logger.exception(f"Error executing bot action: {e}")
                break

            if not result.get("ok"):
                logger.error(f"❌ Bot action failed: {result.get('msg')}")
                break

            # Broadcast updated state
            updated_state = table.get_state()
            await sio.emit("table_update", {"table_id": table_id, "state": updated_state}, room=table_id)

            logger.info("✅ Bot action processed")

        if iteration >= max_iterations:
            logger.warning("⚠️ Bot loop hit max iterations")

    except Exception as e:
        logger.exception(f"❌ Bot processing error: {e}")


# ============================================================================
# Run as script (development)
# ============================================================================
if __name__ == "__main__":
    import uvicorn

    logger.info("🚀 Starting PokerForge (dev run)...")
    # Run uvicorn directly; this is suitable for local dev. In production use uvicorn/gunicorn CLI.
    uvicorn.run("server:asgi_app", host="127.0.0.1", port=8000, reload=True, log_level="info")
