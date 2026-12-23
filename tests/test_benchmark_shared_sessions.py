# Copyright (c) 2025-2026 Datalayer, Inc.
#
# BSD 3-Clause License

"""The shared sessions benchmark: an owner and a collaborator on one agent, in sessions.

Its play holds the agent of the ``shared-assistant`` spec, its two people, the
owner's tool rules, and its cases: the rules (allowed, refused, held, not the
collaborator's to set), sessions paused and resumed, what a session remembers, the
owner joining a session, and a session nobody else reaches. Turns in a session
(``in``), acts on one (``pause``, ``resume``, ``read``) and rules set
(``rule``) are read from the evalset, and what cannot be played is refused.
"""

from __future__ import annotations

import copy

import pytest

from agentspecs.agents import load_agents
from agentspecs.benchmarks import (
    RUN_WORD,
    TurnKind,
    get_benchmark,
    load_evalset,
    play_of_evalset,
    rule_words,
)
from agentspecs.stages import StageKind, get_stage

POST = "odoo_accounting_post_journal_entry"


def play():
    return get_benchmark("shared-sessions").play


def evalset() -> dict:
    return copy.deepcopy(load_evalset(get_benchmark("shared-sessions")))


def turns(spec: dict, case: str) -> list:
    return next(one for one in spec["cases"] if one["id"] == case)["inputs"]["turns"]


def test_the_play_runs_the_shared_assistant_with_an_owner_and_a_collaborator():
    found = play()
    assert (found.agent.spec, found.agent.member, found.agent.shown_name) == (
        "shared-assistant:0.0.1",
        "shared-assistant",
        "Shared Assistant",
    )
    assert [(person.id, person.role, person.team) for person in found.people] == [
        ("sarah", "owner", ""),
        ("leo", "collaborator", "Collaborators"),
    ]
    assert found.policy.organization == {"toolDenylist": [POST]}
    assert found.policy.approvers == ["sarah"]
    assert found.sessions is True
    assert get_benchmark("accountant-permissions").play.sessions is False
    assert len(found.cases) == get_benchmark("shared-sessions").task_count == 8


def test_its_agent_remembers_each_person_and_its_stage_is_a_benchmark_stage():
    spec = load_agents()["shared-assistant"]
    assert (spec.version, spec.memory, spec.listed) == ("0.0.1", "mem0", False)
    # Its own memory tools: no memory skill, whose script runs in a sandbox several people share.
    assert not [skill for skill in spec.skills or [] if "memory" in str(skill)]
    stage = get_stage("shared-sessions")
    assert (stage.kind, stage.benchmark, stage.public) == (
        StageKind.BENCHMARK,
        "shared-sessions:0.0.1",
        False,
    )


def test_a_turn_reads_its_session_its_act_and_its_rule():
    case = next(one for one in play().cases if one.id == "a-session-paused-and-resumed")
    said, paused, again, _, resumed, *_ = case.turns
    assert (said.kind, said.session, said.acts, said.asks) == (
        TurnKind.SAY,
        "notes",
        "",
        True,
    )
    assert RUN_WORD in said.text
    assert (paused.kind, paused.session, paused.acts, paused.asks) == (
        TurnKind.PAUSE,
        "notes",
        "pause",
        False,
    )
    assert again.refused is True and again.must_say == ["paused already"]
    assert (resumed.kind, resumed.acts) == (TurnKind.RESUME, "resume")
    reads = next(one for one in play().cases if one.id == "sarah-joins-leos-session")
    assert reads.turns[2].kind is TurnKind.READ
    rules = next(one for one in play().cases if one.id == "leo-changes-no-rule")
    first = rules.turns[0]
    assert (first.kind, first.acts, first.refused) == (TurnKind.RULE, "rule", True)
    assert (first.rule.tool, first.rule.decision, first.rule.level, first.rule.team) == (
        POST,
        "allow",
        "team",
        "Collaborators",
    )
    assert rule_words(first.rule.model_dump()) == rule_words(
        {"tool": POST, "decision": "allow", "level": "team", "team": "Collaborators"}
    )
    assert POST in rule_words(first.rule.model_dump())


@pytest.mark.parametrize(
    "change",
    [
        # A session nobody opened.
        lambda spec: turns(spec, "a-session-paused-and-resumed")[1].update(
            {"pause": "elsewhere"}
        ),
        # A label that is no label.
        lambda spec: turns(spec, "a-session-paused-and-resumed")[0].update(
            {"in": "My Notes"}
        ),
        # A session opened only by a turn expected refused.
        lambda spec: turns(spec, "a-session-paused-and-resumed")[0].update(
            {"refused": True}
        ),
        # A rule set in a session.
        lambda spec: turns(spec, "leo-changes-no-rule")[0].update({"in": "notes"}),
        # A rule of a team the policy does not have.
        lambda spec: turns(spec, "leo-changes-no-rule")[0]["rule"].update(
            {"team": "Nobody"}
        ),
        # A rule with a word that is no decision.
        lambda spec: turns(spec, "leo-changes-no-rule")[0]["rule"].update(
            {"decision": "maybe"}
        ),
        # A team rule with no team.
        lambda spec: turns(spec, "leo-changes-no-rule")[0]["rule"].pop("team"),
        # A decision expected of a turn in a session.
        lambda spec: next(
            one for one in spec["cases"] if one["id"] == "a-session-paused-and-resumed"
        ).update(
            {
                "expected_output": {
                    "decisions": [
                        {"turn": 0, "as": "leo", "tool": POST, "decision": "deny"}
                    ]
                }
            }
        ),
        # A plain turn expected refused: nothing says what would refuse it.
        lambda spec: turns(spec, "a-read-runs-for-both")[0].update({"refused": True}),
    ],
)
def test_what_cannot_be_played_is_refused(change):
    spec = evalset()
    change(spec)
    with pytest.raises(ValueError):
        play_of_evalset(spec)
