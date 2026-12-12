from __future__ import annotations

import pytest

from voice_agent.config import ConfigError, load_config, mask_secret


def test_defaults_only_need_openai_key(base_env):
    cfg = load_config(base_env)
    cfg.validate()
    assert cfg.required_providers() == {"openai"}
    assert cfg.language == "vi"
    assert cfg.model_for("llm") == "gpt-4.1-mini"


def test_missing_key_for_selected_provider_is_reported(base_env):
    env = {**base_env, "LLM_PROVIDER": "anthropic"}
    with pytest.raises(ConfigError, match="ANTHROPIC_API_KEY"):
        load_config(env).validate()


def test_placeholder_key_counts_as_missing(base_env):
    env = {**base_env, "OPENAI_API_KEY": "sk-replace_me"}
    with pytest.raises(ConfigError, match="OPENAI_API_KEY"):
        load_config(env).validate()


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("LLM_TEMPERATURE", "5"),
        ("TTS_SPEED", "0"),
        ("VAD_STOP_SECS", "10"),
        ("VAD_CONFIDENCE", "1.5"),
        ("LLM_PROVIDER", "unknown"),
        ("STT_PROVIDER", "whisper-local"),
    ],
)
def test_out_of_range_or_unknown_values_rejected(base_env, name, value):
    with pytest.raises(ConfigError, match=name):
        load_config({**base_env, name: value}).validate()


def test_non_numeric_value_is_a_config_error(base_env):
    with pytest.raises(ConfigError, match="LLM_MAX_TOKENS"):
        load_config({**base_env, "LLM_MAX_TOKENS": "nhiều"})


def test_all_errors_reported_together(base_env):
    env = {**base_env, "LLM_TEMPERATURE": "9", "TTS_SPEED": "9"}
    with pytest.raises(ConfigError) as exc:
        load_config(env).validate()
    assert "LLM_TEMPERATURE" in str(exc.value) and "TTS_SPEED" in str(exc.value)


def test_cartesia_requires_uuid_voice(base_env):
    env = {
        **base_env,
        "TTS_PROVIDER": "cartesia",
        "CARTESIA_API_KEY": "ck-xyz",
        "TTS_VOICE": "coral",
    }
    with pytest.raises(ConfigError, match="UUID"):
        load_config(env).validate()


@pytest.mark.parametrize(("raw", "expected"), [("false", False), ("0", False), ("true", True)])
def test_interruptions_flag(base_env, raw, expected):
    assert load_config({**base_env, "ALLOW_INTERRUPTIONS": raw}).allow_interruptions is expected


def test_summary_never_leaks_api_key(base_env):
    cfg = load_config(base_env)
    rendered = repr(cfg) + str(cfg.summary())
    assert base_env["OPENAI_API_KEY"] not in rendered
    assert mask_secret("sk-replace_me") == "<chưa đặt>"


# ---- LLM_API_KEY: key riêng cho LLM (vd Qwen/DashScope), STT Deepgram, TTS Cartesia ----
QWEN_DEEPGRAM_CARTESIA = {
    "OPENAI_API_KEY": "",
    "LLM_API_KEY": "sk-dashscope-test-key",
    "LLM_BASE_URL": "https://dashscope-intl.aliyuncs.com/compatible-mode/v1",
    "LLM_MODEL": "qwen-plus",
    "STT_PROVIDER": "deepgram",
    "STT_MODEL": "nova-2",
    "DEEPGRAM_API_KEY": "dg-test",
    "TTS_PROVIDER": "cartesia",
    "TTS_MODEL": "",
    "TTS_VOICE": "71a7ad14-091c-4e8e-a314-022ece01c121",
    "CARTESIA_API_KEY": "ck-test",
}


def test_llm_api_key_replaces_openai_key(base_env):
    cfg = load_config({**base_env, **QWEN_DEEPGRAM_CARTESIA})
    cfg.validate()  # không cần OPENAI_API_KEY thật
    assert cfg.llm_key() == "sk-dashscope-test-key"
    assert [env for env, _, _ in cfg.key_requirements()] == [
        "LLM_API_KEY",
        "DEEPGRAM_API_KEY",
        "CARTESIA_API_KEY",
    ]
    rendered = str(cfg.summary())
    assert "sk-dashscope-test-key" not in rendered and "LLM_API_KEY" in rendered


def test_llm_api_key_still_requires_openai_key_for_openai_stt(base_env):
    env = {**base_env, "LLM_API_KEY": "sk-dashscope-test-key", "OPENAI_API_KEY": ""}
    with pytest.raises(ConfigError, match="OPENAI_API_KEY"):
        load_config(env).validate()


def test_without_llm_api_key_llm_uses_provider_key(base_env):
    cfg = load_config(base_env)
    assert cfg.llm_key() == base_env["OPENAI_API_KEY"]
    assert [env for env, _, _ in cfg.key_requirements()] == ["OPENAI_API_KEY"]