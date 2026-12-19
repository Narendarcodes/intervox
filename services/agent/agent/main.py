"""LiveKit Agents worker entrypoint. Run: python -m agent.main start"""

from livekit import agents

from agent.config import load


async def entrypoint(ctx: agents.JobContext) -> None:
    # iv-4b wires the runner, Gnani STT/TTS and the planner.
    await ctx.connect()


def main() -> None:
    cfg = load()  # fails fast, names only, before the worker registers
    agents.cli.run_app(agents.WorkerOptions(entrypoint_fnc=entrypoint, agent_name=cfg.agent_name))


if __name__ == "__main__":
    main()
