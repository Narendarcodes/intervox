"""AC-4.4: every harness scenario runs twice, once on the bare engine, once through Runner."""

import harness
import pytest


@pytest.fixture(params=["engine", "runner"])
def harness_mode(request):
    harness.MODE = request.param
    yield request.param
    harness.MODE = "engine"
