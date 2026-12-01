# Copyright (c) 2025-2026 Datalayer, Inc.
#
# BSD 3-Clause License

"""Decisions: a kind of the catalogue, and a capability an agent's spec names."""

from pathlib import Path

import pytest
import yaml

from agentspecs.decisions import (
    DECIDE_TOOL,
    DECISIONS_CATALOGUE,
    DecisionsError,
    DecisionsSpec,
    agent_decisions,
    check_decisions,
    get_decisions,
    id_of,
    list_decisions,
)
from agentspecs.models import get_model

ROOT = Path(__file__).resolve().parent.parent / "agentspecs"


def _specs(folder: str):
    for path in sorted((ROOT / folder).glob("*.yaml")):
        yield path.name, yaml.safe_load(path.read_text()) or {}


def test_jev_is_the_shipped_decisions_spec():
    jev = get_decisions("jev:0.0.1")
    assert jev is not None and jev is get_decisions("jev")
    assert jev.enabled
    assert jev.model == "cloudflare:wrk/typesafe/jev"
    assert jev.questions == ["noul", "choice", "score"]
    assert jev.max_questions == 10 and jev.max_text_length == 20000
    assert [spec.id for spec in list_decisions()] == sorted(DECISIONS_CATALOGUE)


def test_every_decisions_spec_asks_a_typed_decision_model_of_the_catalogue():
    for spec in list_decisions():
        model = get_model(spec.model)
        assert model is not None and model.id == spec.model, spec.id
        assert "decisions" in model.capabilities, spec.id


def test_a_model_that_is_unknown_or_answers_no_decisions_is_refused():
    base = {"id": "other", "name": "Other"}
    with pytest.raises(DecisionsError, match="not in the models catalogue"):
        check_decisions(DecisionsSpec(**base, model="nowhere:nothing"))
    with pytest.raises(DecisionsError, match="answers no typed decisions"):
        check_decisions(DecisionsSpec(**base, model="alibaba:qwen-max"))


def test_a_spec_answers_at_least_one_known_question_type_once():
    base = {"id": "other", "name": "Other", "model": "cloudflare:wrk/typesafe/jev"}
    with pytest.raises(ValueError):
        DecisionsSpec(**base, questions=[])
    with pytest.raises(ValueError):
        DecisionsSpec(**base, questions=["noul", "noul"])
    with pytest.raises(ValueError):
        DecisionsSpec(**base, questions=["essay"])
    with pytest.raises(ValueError):
        DecisionsSpec(**base, max_questions=0)


def test_an_agent_decides_only_when_its_spec_names_one():
    assert agent_decisions({"id": "plain", "backend_tools": ["runtime-echo:0.0.1"]}) is None
    named = agent_decisions({"id": "decider", "decider": "jev:0.0.1"})
    assert named is not None and named.id == "jev"


def test_decide_without_decisions_is_refused_in_a_sentence_naming_the_agent():
    with pytest.raises(DecisionsError) as refused:
        agent_decisions({"id": "sneaky", "backend_tools": ["decide:0.0.1"]})
    assert "'sneaky'" in str(refused.value)
    assert "names no decider" in str(refused.value)
    assert "decider: jev:0.0.1" in str(refused.value)


def test_an_unknown_a_mis_versioned_or_a_disabled_spec_is_refused():
    with pytest.raises(DecisionsError, match="does not have"):
        agent_decisions({"id": "a", "decider": "oracle:0.0.1"})
    with pytest.raises(DecisionsError, match="the catalogue has jev:0.0.1"):
        agent_decisions({"id": "a", "decider": "jev:9.9.9"})
    off = {"jev": DECISIONS_CATALOGUE["jev"].model_copy(update={"enabled": False})}
    with pytest.raises(DecisionsError, match="not enabled"):
        agent_decisions({"id": "a", "decider": "jev:0.0.1"}, off)


def test_every_shipped_agent_keeps_the_rule():
    """No agent lists `decide` by hand; those that decide name a `decider`, or extend one that does."""
    from agentspecs.agents import AGENT_CATALOGUE, resolve_agent

    deciders = []
    for name, agent in _specs("agents"):
        tools = [id_of(tool) for tool in agent.get("backend_tools") or []]
        assert DECIDE_TOOL not in tools, f"{name}: a decider brings `decide`"
        flat = resolve_agent(AGENT_CATALOGUE[agent["id"]]).model_dump(mode="json")
        if agent_decisions(flat) is not None:
            deciders.append(agent["id"])
    assert "chat-agent" in deciders and "decide" in deciders


def test_a_decisions_field_is_refused_with_its_name_now():
    from agentspecs.agents import AgentError, parse_agent

    with pytest.raises(AgentError, match="`decisions` is `decider` now"):
        parse_agent({"id": "a", "name": "A", "decisions": "jev:0.0.1"})
