
"""
Production-ready ASGI server for PokerForge backend.
FINAL VERSION - Compatible with corrected bot architecture
- Easy: Rule-based
- Medium: 1M PPO (ppo_medium_v2.zip)
- Hard: 5M PPO (ppo_5M_run/ppo_checkpoint_5000000_steps.zip)

UPDATED: Consistent all_in property usage, bot loop improvements
"""
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import socketio
import importlib
import logging
import asyncio
from typing import Any, Dict

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("backend.server")

# Import TableManager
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

# Create Socket.IO server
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

# Create FastAPI app
app = FastAPI(
    title="PokerForge API",
    version="1.0.0",
    description="Texas Hold'em Poker - Production Ready"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Wrap with Socket.IO
asgi_app = socketio.ASGIApp(sio, other_asgi_app=app, socketio_path="socket.io")

# Initialize
table_manager = TableManager()
client_tables: Dict[str, str] = {}

# ============================================================================
# OPTIMIZATION: Preload bot models at server startup (not on first use)
# This eliminates the 8-second delay when creating first bot
# ============================================================================
logger.info("🔄 Preloading bot models at server startup...")
try:
    # FIXED: Import path works from backend/ directory
    try:
        from core.bots import _load_global_models
    except ImportError:
        try:
            from backend.core.bots import _load_global_models
        except ImportError as e:
            logger.error(f"Could not import _load_global_models: {e}")
            raise
    
    _load_global_models()
    logger.info("✅ Bot models preloaded and ready!")
except Exception as e:
    logger.warning(f"⚠️ Could not preload bot models: {e}")
    logger.warning("   Models will load on first bot creation instead")

# ============================================================================
# REST API
# ============================================================================

@app.get("/")
async def root():
    return JSONResponse({
        "service": "PokerForge Backend",
        "version": "1.0.0",
        "status": "running",
        "active_tables": len(table_manager.tables)
    })

@app.get("/health")
async def health():
    return JSONResponse({
        "status": "healthy",
        "active_tables": len(table_manager.tables),
        "active_clients": len(client_tables)
    })

# ============================================================================
# SOCKET.IO EVENTS
# ============================================================================

@sio.event
async def connect(sid: str, environ: Dict):
    origin = environ.get('HTTP_ORIGIN', 'unknown')
    logger.info(f"✅ Client connected: {sid} from {origin}")
    
    try:
        await sio.emit("welcome", {
            "msg": "🎮 Welcome to PokerForge!",
            "sid": sid,
            "server_version": "1.0.0"
        }, to=sid)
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
    await sio.emit('pong', {}, to=sid)

@sio.event
async def create_table(sid: str, data: Dict):
    """Create table and auto-start game with bot triggering"""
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
        
        # Create table
        table = table_manager.create_table(
            table_id=table_id,
            players=player_names,
            options=options
        )
        
        # Join room
        await sio.enter_room(sid, table_id)
        client_tables[sid] = table_id
        logger.info(f"✅ Client {sid} joined room {table_id}")
        
        # Join player
        table_manager.join_table(table_id, "You")
        
        # Get initial state BEFORE starting hand
        initial_state = table_manager.get_table_state(table_id)
        
        # Send initial state (players seated, no cards yet)
        await sio.emit("table_update", {
            "table_id": table_id,
            "state": initial_state
        }, to=sid)
        
        logger.info(f"✅ Table {table_id} created, waiting before dealing...")
        
        # CRITICAL: Add delay before starting hand
        # This gives frontend time to render the table
        await asyncio.sleep(1.5)
        
        # Now start the hand
        if len(player_names) >= 2:
            logger.info(f"🎲 Now starting hand on {table_id}")
            table.start_hand()
            
            # Get game state after dealing
            game_state = table_manager.get_table_state(table_id)
            
            # Broadcast updated state
            await sio.emit("table_update", {
                "table_id": table_id,
                "state": game_state
            }, room=table_id)
            
            # Send hole cards to human player
            if "You" in table.hands and len(table.hands["You"]) > 0:
                await sio.emit("hole_cards", {
                    "hand": table.hands["You"]
                }, to=sid)
                logger.info(f"🃏 Sent hole cards to {sid}")
            
            logger.info(f"✅ Hand started on {table_id}")
            
            # Trigger bot if they act first
            if table.phase == "betting" and table.players:
                current_idx = table.current_actor_index
                if 0 <= current_idx < len(table.players):
                    current_player = table.players[current_idx]
                    if current_player.is_bot:
                        logger.info(f"🤖 Bot acts first, triggering chain")
                        asyncio.create_task(_process_bot_actions(table_id, table))
        
    except Exception as e:
        logger.error(f"❌ Error creating table: {e}", exc_info=True)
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
        
        # Process
        result = table_manager.player_action(table_id, player_id, action_str)
        
        if not result.get("ok"):
            logger.warning(f"❌ Rejected: {result.get('msg')}")
            await sio.emit("error", {"msg": result.get("msg")}, to=sid)
            return
        
        # Get state
        updated_state = table_manager.get_table_state(table_id)
        
        # Broadcast
        await sio.emit("table_update", {
            "table_id": table_id,
            "state": updated_state
        }, room=table_id)
        
        logger.info(f"✅ Action processed")
        
        # Trigger bot if next
        table = table_manager.get_table(table_id)
        if table.phase == "betting" and table.players:
            current_idx = table.current_actor_index
            if 0 <= current_idx < len(table.players):
                current_player = table.players[current_idx]
                if current_player.is_bot:
                    logger.info(f"🤖 Next is bot, triggering")
                    asyncio.create_task(_process_bot_actions(table_id, table))
        
    except Exception as e:
        logger.error(f"❌ Action error: {e}", exc_info=True)
        await sio.emit("error", {"msg": str(e)}, to=sid)

async def _process_bot_actions(table_id: str, table):
    """
    Process bot actions with delays until human player's turn
    UPDATED: Uses corrected bot architecture (Easy/Medium/Hard PPO)
    FIXED: Consistent all_in property usage
    """
    try:
        max_iterations = 10
        iteration = 0
        
        while table.phase == "betting" and iteration < max_iterations:
            iteration += 1
            
            if not table.players or table.current_actor_index < 0:
                logger.warning(f"Invalid state in bot loop")
                break
            
            current_player = table.players[table.current_actor_index]
            
            # UPDATED: Skip inactive players using consistent all_in property
            if len(current_player.hand) == 0 or current_player.all_in:
                logger.info(f"⏭️ Skipping inactive {current_player.id}, advancing actor")
                table.current_actor_index = table._get_next_actor_index()
                if table.current_actor_index < 0:
                    logger.warning("No more active players, ending round")
                    # Force broadcast after skip/advance
                    updated_state = table.get_state()
                    await sio.emit("table_update", {
                        "table_id": table_id,
                        "state": updated_state
                    }, room=table_id)
                    break
                current_player = table.players[table.current_actor_index]  # Update ref
                continue  # Loop again with new actor
            
            # Stop if human
            if not current_player.is_bot:
                logger.info(f"✋ Human turn, stopping bot chain")
                break
            
            # Think delay (0.8-1.5 seconds for realism)
            await asyncio.sleep(0.8 + (asyncio.get_event_loop().time() % 0.7))
            
            # Get bot
            bot = table.bots.get(current_player.seat)
            if not bot:
                logger.error(f"❌ No bot for seat {current_player.seat}")
                break
            
            # UPDATED: Call corrected bot.decide_action (Easy/Medium/Hard)
            game_state = table.get_state()
            decision = bot.decide_action(game_state, current_player.id)
            
            logger.info(f"🤖 Bot {current_player.id} ({bot.difficulty}) decided: {decision}")
            
            # Emit bot action
            await sio.emit("bot_action", {
                "table_id": table_id,
                "player_id": current_player.id,
                "action": decision["action"],
                "amount": decision.get("amount", 0)
            }, room=table_id)
            
            # Convert bot dict to string format game expects
            action_type = decision["action"]
            amount = decision.get("amount", 0)
            
            # Build action string based on action type
            if action_type in ["fold", "check"]:
                action_str = action_type
            elif action_type == "call":
                action_str = "call"
            elif action_type in ["bet", "raise"]:
                action_str = f"{action_type} {amount}"
            else:
                action_str = action_type
            
            logger.info(f"🔄 Converted to action string: '{action_str}'")
            
            # Process with string format
            result = table.player_action(current_player.id, action_str)
            
            if not result.get("ok"):
                logger.error(f"❌ Bot action failed: {result.get('msg')}")
                break
            
            # Broadcast (ensures phase advances are visible immediately)
            updated_state = table.get_state()
            await sio.emit("table_update", {
                "table_id": table_id,
                "state": updated_state
            }, room=table_id)
            
            logger.info(f"✅ Bot action processed")
        
        if iteration >= max_iterations:
            logger.warning(f"⚠️ Bot loop hit max iterations")
            
    except Exception as e:
        logger.error(f"❌ Bot error: {e}", exc_info=True)

# ============================================================================
# STARTUP
# ============================================================================

if __name__ == "__main__":
    import uvicorn
    logger.info("🚀 Starting PokerForge...")
    uvicorn.run(
        "server:asgi_app",
        host="127.0.0.1",
        port=8000,
        reload=True,
        log_level="info"
    )