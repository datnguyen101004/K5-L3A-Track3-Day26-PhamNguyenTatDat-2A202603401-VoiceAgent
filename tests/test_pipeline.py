"""Smoke test phần Pipecat: dựng service và context mà không cần mạng hay mic.

Fail ở đây thường do (1) đổi provider mà chưa cập nhật services.py, hoặc
(2) nâng version Pipecat làm đổi API.
"""

from __future__ import annotations

import pytest

from voice_agent.config import load_config
from voice_agent.prompts import build_system_prompt
from voice_agent.services import build_llm, build_stt, build_tts, build_vad
from voice_agent.tools import SEARCH_KNOWLEDGE, knowledge_tool_schema, make_knowledge_handler


def test_bot_module_imports():
    import voice_agent.bot as bot

    assert callable(bot.bot)


@pytest.mark.parametrize(
    ("overrides", "stt_cls", "llm_cls", "tts_cls"),
    [
        ({}, "OpenAISTTService", "OpenAILLMService", "OpenAIRealtimeTTSService"),
        (
            {
                "LLM_PROVIDER": "anthropic",
                "ANTHROPIC_API_KEY": "sk-ant-test",
                "STT_PROVIDER": "deepgram",
                "DEEPGRAM_API_KEY": "dg-test",
                "STT_MODEL": "",
                "TTS_PROVIDER": "cartesia",
                "CARTESIA_API_KEY": "ck-test",
                "TTS_MODEL": "",
                "TTS_VOICE": "71a7ad14-091c-4e8e-a314-022ece01c121",
            },
            "DeepgramSTTService",
            "AnthropicLLMService",
            "CartesiaTTSService",
        ),
    ],
)
def test_service_factory(base_env, overrides, stt_cls, llm_cls, tts_cls):
    cfg = load_config({**base_env, **overrides})
    cfg.validate()
    assert type(build_stt(cfg)).__name__ == stt_cls
    assert type(build_llm(cfg, build_system_prompt(cfg))).__name__ == llm_cls
    assert type(build_tts(cfg)).__name__ == tts_cls
    assert build_vad(cfg) is not None


def test_openai_compatible_base_url(base_env):
    cfg = load_config({**base_env, "LLM_BASE_URL": "http://localhost:11434/v1"})
    llm = build_llm(cfg, "x")
    assert "localhost:11434" in str(llm._client.base_url)


def test_tool_registers_on_llm(base_env):
    from voice_agent.knowledge import KnowledgeBase

    cfg = load_config(base_env)
    llm = build_llm(cfg, "x")
    kb = KnowledgeBase.from_file(cfg.knowledge_path)
    llm.register_function(SEARCH_KNOWLEDGE, make_knowledge_handler(kb, cfg))
    assert llm.has_function(SEARCH_KNOWLEDGE)
    assert knowledge_tool_schema().name == SEARCH_KNOWLEDGE


async def test_tool_handler_returns_result(base_env):
    from voice_agent.knowledge import KnowledgeBase

    cfg = load_config(base_env)
    kb = KnowledgeBase.from_file(cfg.knowledge_path)
    captured = {}

    class Params:
        arguments = {"query": "câu hỏi"}

        @staticmethod
        async def result_callback(result):
            captured.update(result)

    await make_knowledge_handler(kb, cfg)(Params())
    assert captured["found"] is True


def test_system_prompt_enforces_voice_and_grounding(base_env):
    prompt = build_system_prompt(load_config({**base_env, "AGENT_NAME": "Mai"}))
    assert "Mai" in prompt
    assert SEARCH_KNOWLEDGE in prompt
    assert "markdown" in prompt


def test_qwen_llm_uses_llm_api_key_and_base_url(base_env):
    from .test_config import QWEN_DEEPGRAM_CARTESIA

    cfg = load_config({**base_env, **QWEN_DEEPGRAM_CARTESIA})
    llm = build_llm(cfg, "x")
    assert "dashscope" in str(llm._client.base_url)
    assert llm._client.api_key == "sk-dashscope-test-key"
    assert type(build_stt(cfg)).__name__ == "DeepgramSTTService"
    assert type(build_tts(cfg)).__name__ == "CartesiaTTSService"

@pytest.mark.parametrize(("raw", "expected"), [("", None), ("false", False), ("true", True)])
def test_enable_thinking_goes_to_extra_body(base_env, raw, expected):
    cfg = load_config({**base_env, "LLM_ENABLE_THINKING": raw})
    assert cfg.llm_enable_thinking is expected
    extra = build_llm(cfg, "x")._settings.extra
    if expected is None:
        assert "extra_body" not in (extra or {})
    else:
        assert extra["extra_body"] == {"enable_thinking": expected}


def test_invalid_enable_thinking_is_rejected(base_env):
    from voice_agent.config import ConfigError

    with pytest.raises(ConfigError, match="LLM_ENABLE_THINKING"):
        load_config({**base_env, "LLM_ENABLE_THINKING": "maybe"})


def test_prompt_forbids_inventing_topics_on_not_found(base_env):
    prompt = build_system_prompt(load_config(base_env))
    assert "found=false" in prompt and "Không tự" in prompt