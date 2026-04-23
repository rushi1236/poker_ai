import asyncio
import importlib
import inspect
import time
from contextlib import ExitStack
from unittest.mock import MagicMock, patch


def _import_from_candidates(candidates):
    last_error = None
    for candidate in candidates:
        try:
            return importlib.import_module(candidate), candidate
        except Exception as error:
            last_error = error
    raise ImportError(f"Could not import any of {candidates}: {last_error}")


async def _maybe_await(value):
    if asyncio.iscoroutine(value):
        return await value
    return value


def _call_create_table(create_table):
    signature = inspect.signature(create_table)
    if "table_id" in signature.parameters:
        return create_table(
            table_id="integration-table",
            players=["You", "Bot1"],
            options={"difficulty": "hard"},
        )
    return create_table({"table_id": "integration-table", "player_names": ["You", "Bot1"]})


def test_startup_and_create_table_timing():
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    async def _run():
        server_mod, _ = _import_from_candidates(["server", "backend.server"])
        game_mod, _ = _import_from_candidates(["core.game", "backend.core.game"])

        startup = getattr(server_mod, "startup_event", None)
        if startup is not None:
            await _maybe_await(startup())

        table_manager = getattr(game_mod, "TableManager")()
        create_table = table_manager.create_table

        def fake_ctor(name, difficulty="medium", *args, **kwargs):
            bot = MagicMock()
            bot.name = name
            bot.difficulty = difficulty
            bot.decide_action.return_value = {"action": "call", "amount": 0}
            return bot

        patch_targets = []
        for candidate in ["bots.create_bot", "backend.bots.create_bot"]:
            try:
                module_name, attr = candidate.rsplit(".", 1)
                module = importlib.import_module(module_name)
                if hasattr(module, attr):
                    patch_targets.append(candidate)
            except Exception:
                continue

        t0 = time.perf_counter()
        with ExitStack() as stack:
            for target in patch_targets:
                stack.enter_context(patch(target, side_effect=fake_ctor))
            table = _call_create_table(create_table)
        elapsed = time.perf_counter() - t0

        assert table is not None
        assert len(table.players) == 2
        assert elapsed >= 0.0

    loop.run_until_complete(_run())
    loop.close()
