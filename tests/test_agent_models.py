# Copyright (c) 2025-2026 Datalayer, Inc.
#
# BSD 3-Clause License

"""An agent's models: its `model` and, optionally, `model_additionals` — the
other models of the catalogue it may be switched to."""

from pathlib import Path

import yaml

from agentspecs.models import get_model

AGENTS_DIR = Path(__file__).resolve().parent.parent / "agentspecs" / "agents"

#: The chat models datalayer-ai-inference serves from the catalogue: the
#: ones its catalogue marks available (`chat_models()`).
AI_INFERENCE_CHAT_MODELS = {
    "bedrock:us.anthropic.claude-sonnet-5-5",
    "bedrock:us.anthropic.claude-sonnet-4-6",
    "bedrock:us.anthropic.claude-haiku-5-5",
    "bedrock:us.amazon.ergo-1.0",
    "alibaba:qwen-max",
}


def _agents():
    """Every agent that extends none: one that extends another inherits what is checked here."""
    for path in sorted(AGENTS_DIR.glob("*.yaml")):
        spec = yaml.safe_load(path.read_text()) or {}
        if not spec.get("extends"):
            yield path.name, spec


def test_an_additional_model_is_a_chat_model_of_the_catalogue():
    """An id the catalogue does not know is refused, and so is a typed-decision
    model (Jev), which answers typed questions and runs no chat."""
    seen = 0
    for name, agent in _agents():
        additionals = agent.get("model_additionals")
        if additionals is None:
            continue
        seen += 1
        assert isinstance(additionals, list), name
        for model_id in additionals:
            model = get_model(model_id)
            assert model is not None, f"{name}: {model_id} is not in the models catalogue"
            assert model.id == model_id, f"{name}: {model_id} is an alias of {model.id}"
            assert "decisions" not in model.capabilities, f"{name}: {model_id}"
        assert agent.get("model") not in additionals, f"{name}: its own model is not additional"
        assert len(set(additionals)) == len(additionals), name
    assert seen > 0


def test_every_enabled_agent_may_switch_to_what_ai_inference_serves():
    enabled = [(name, agent) for name, agent in _agents() if agent.get("enabled") is True]
    assert enabled
    for name, agent in enabled:
        expected = AI_INFERENCE_CHAT_MODELS - {agent.get("model")}
        assert set(agent.get("model_additionals") or []) == expected, name


def test_the_set_is_what_the_catalogue_offers_for_chat():
    """The pinned set follows the catalogue: every available chat model of the
    providers ai-inference serves (Bedrock, Alibaba), and nothing else."""
    from agentspecs.models import AI_MODEL_CATALOGUE

    offered = {
        m.id
        for m in AI_MODEL_CATALOGUE
        if m.available
        and m.provider in ("bedrock", "alibaba")
        and ("chat" in m.capabilities or not m.capabilities)
    }
    assert offered == AI_INFERENCE_CHAT_MODELS
