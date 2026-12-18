import inspect

from agent.main import entrypoint


def test_entrypoint_is_async() -> None:
    assert inspect.iscoroutinefunction(entrypoint)
