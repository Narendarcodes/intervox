"""AC-4.8: keys from env only, clear failure on a missing one, no key in repr or errors."""

import pytest

from agent.config import ConfigError, load

FULL = {
    "LIVEKIT_URL": "ws://127.0.0.1:7880",
    "LIVEKIT_API_KEY": "lk-key-SECRET1",
    "LIVEKIT_API_SECRET": "lk-secret-SECRET2",  # gitleaks:allow (fake test value)
    "GNANI_API_KEY": "gn-SECRET3",
    "LLM_PROVIDER": "mistral",
    "LLM_API_KEY": "ms-SECRET4",
    "DATABASE_URL": "postgresql://u:SECRET5@127.0.0.1:55432/iv",
}
SECRETS = ["SECRET1", "SECRET2", "SECRET3", "SECRET4", "SECRET5"]


def test_loads_full_env_with_defaults():
    cfg = load(FULL)
    assert cfg.agent_name == "intervox"
    assert cfg.llm_model == "mistral-small-latest"
    assert cfg.gnani_api_key == "gn-SECRET3"


def test_agent_name_and_model_override():
    cfg = load({**FULL, "AGENT_NAME": "iv-test", "LLM_MODEL": "mistral-large-latest"})
    assert (cfg.agent_name, cfg.llm_model) == ("iv-test", "mistral-large-latest")


@pytest.mark.parametrize("name", ["GNANI_API_KEY", "LLM_API_KEY", "LIVEKIT_API_SECRET"])
def test_missing_key_fails_clearly(name):
    env = {k: v for k, v in FULL.items() if k != name}
    with pytest.raises(ConfigError) as e:
        load(env)
    assert name in str(e.value)


def test_blank_key_counts_as_missing():
    with pytest.raises(ConfigError, match="GNANI_API_KEY"):
        load({**FULL, "GNANI_API_KEY": "  "})


def test_unknown_provider_fails():
    with pytest.raises(ConfigError, match="LLM_PROVIDER"):
        load({**FULL, "LLM_PROVIDER": "openai"})


def test_groq_provider_sets_its_url():
    cfg = load({**FULL, "LLM_PROVIDER": "groq"})
    assert cfg.llm_url == "https://api.groq.com/openai/v1/chat/completions"


def test_llm_url_overrides_the_provider_default():
    cfg = load(
        {**FULL, "LLM_PROVIDER": "groq", "LLM_URL": "https://llm.example/v1/chat/completions"}
    )
    assert cfg.llm_url == "https://llm.example/v1/chat/completions"
    assert load(FULL).llm_url == "https://api.mistral.ai/v1/chat/completions"


def test_repr_and_errors_never_show_values():
    text = repr(load(FULL)) + str(load(FULL))
    try:
        load({**FULL, "LLM_PROVIDER": "x", "GNANI_API_KEY": ""})
    except ConfigError as e:
        text += str(e)
    for s in SECRETS:
        assert s not in text
