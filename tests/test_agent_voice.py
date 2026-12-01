# Copyright (c) 2025-2026 Datalayer, Inc.
#
# BSD 3-Clause License

"""An agent's voice: its ``voice:``, one of the catalogue's and speaking its language
(an application said it under ``interface.voice``, before)."""

import pytest

from agentspecs.agents import AGENT_CATALOGUE, AgentError, agent_problems, parse_agent, resolve_agent


def _desk(voice: object) -> object:
    return parse_agent({"id": "desk", "name": "Desk", "voice": voice})


def test_every_agent_that_says_a_voice_says_one_of_the_catalogue():
    for identity, agent in AGENT_CATALOGUE.items():
        flat = resolve_agent(agent)
        if flat.voice.enabled:
            assert agent_problems(agent) == [], identity


def test_a_voice_of_the_catalogue_speaking_its_language_is_taken():
    assert agent_problems(_desk({"enabled": True, "output": "always", "voice": "kokoro-ff-siwis", "language": "fr-FR"})) == []
    # Unsaid, the voice is the language's first: nothing to check.
    assert agent_problems(_desk({"enabled": True})) == []


@pytest.mark.parametrize(
    "block, said",
    [
        ({"enabled": True, "voice": "kokoro-lessac"}, "There is no voice named 'kokoro-lessac'"),
        ({"enabled": True, "voice": "kokoro-ff-siwis", "language": "en-US"}, "does not speak en-US"),
    ],
)
def test_a_voice_the_catalogue_refuses_is_said(block, said):
    problems = agent_problems(_desk(block))
    assert len(problems) == 1
    assert said in problems[0]


@pytest.mark.parametrize(
    "block, said",
    [
        ({"enabled": True, "input": "shout"}, "voice.input:"),
        ({"enabled": True, "colour": "blue"}, "voice.colour is not a field of the spec"),
        ({"enabled": True, "language": "english"}, "voice.language:"),
    ],
)
def test_a_wrong_voice_is_refused_in_a_sentence(block, said):
    with pytest.raises(AgentError, match="^desk: ") as raised:
        _desk(block)
    assert said in str(raised.value)


def test_a_voice_under_interface_is_refused_with_its_name_now():
    with pytest.raises(AgentError, match=r"`interface.voice` is `voice` now"):
        parse_agent({"id": "desk", "name": "Desk", "interface": {"voice": {"enabled": True}}})
