from pathlib import Path

import pytest

HEADER_LINES = 3
API_COPY = Path(__file__).resolve().parents[1] / "app" / "eval" / "metrics_math.py"
AGENT_SRC = Path(__file__).resolve().parents[2] / "agent" / "agent" / "metrics_math.py"


@pytest.mark.skipif(not AGENT_SRC.exists(), reason="agent source not in this checkout")
def test_metrics_math_copy_matches_agent():
    copy = API_COPY.read_text().splitlines(keepends=True)[HEADER_LINES:]
    assert "".join(copy) == AGENT_SRC.read_text()
