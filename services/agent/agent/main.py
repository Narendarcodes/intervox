"""LiveKit Agents worker entrypoint. Run: python -m agent.main start"""

from livekit import agents


async def entrypoint(ctx: agents.JobContext) -> None:
    # iv-4 wires Gnani STT/TTS + LLM; iv-5 adds the InterviewEngine.
    await ctx.connect()


def main() -> None:
    agents.cli.run_app(agents.WorkerOptions(entrypoint_fnc=entrypoint))


if __name__ == "__main__":
    main()
