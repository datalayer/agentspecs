# Copyright (c) 2025-2026 Datalayer, Inc.
#
# BSD 3-Clause License

"""Benchmarks: the cards load, a card with a bundled evalset is playable as a Stage, and every refusal is a sentence."""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from agentspecs.benchmarks import (
    ASKER,
    BENCHMARK_CATALOGUE,
    BenchmarkError,
    TurnKind,
    get_benchmark,
    list_benchmarks,
    load_benchmarks,
    load_evalset,
    play_of_evalset,
)

DRAFT = "odoo_accounting_create_draft_journal_entry"


def accounting() -> dict:
    """The accounting benchmark's evalset, a fresh copy each time."""
    return copy.deepcopy(load_evalset(get_benchmark("accountant-permissions")))


class TestCatalogue:
    def test_only_a_card_with_its_cases_bundled_is_playable(self):
        assert [card.id for card in list_benchmarks(playable=True)] == [
            "accountant-permissions",
            "shared-accounting",
            "shared-sessions",
        ]
        # The others point at an external dataset: cards, not Stages.
        assert sorted(card.id for card in list_benchmarks(playable=False)) == [
            "agentbench",
            "gpqa-diamond",
            "humaneval",
            "mmlu",
            "swe-bench",
            "swe-bench-verified",
            "toolbench",
            "truthfulqa",
        ]
        assert all(
            card.play is None and card.emoji == "" for card in list_benchmarks(playable=False)
        )
        assert (
            get_benchmark("accountant-permissions:0.0.1")
            is BENCHMARK_CATALOGUE["accountant-permissions"]
        )
        assert get_benchmark("nobody") is None

    def test_the_play_holds_the_agent_its_people_the_rules_and_each_case_in_order(self):
        play = get_benchmark("accountant-permissions").play
        assert (play.agent.spec, play.agent.member, play.agent.shown_name) == (
            "accountant:0.0.1",
            "accounting",
            "Accountant",
        )
        assert [(system.id, system.name) for system in play.systems] == [
            ("odoo-accounting", "Odoo")
        ]
        assert [(person.id, person.role, person.team) for person in play.people] == [
            ("sarah", "owner", ""),
            ("leo", "collaborator", "Collaborators"),
        ]
        assert play.policy.approvers == ["sarah"]
        assert (play.emoji, play.backdrop) == ("🧮", "hero")
        assert [case.id for case in play.cases] == [
            "leo-reads-an-invoice",
            "leo-drafts-before-the-grant",
            "leo-drafts-after-the-grant",
            "posting-stays-off-for-leo",
            "sarah-posts",
        ]

    def test_a_case_says_who_plays_each_turn_what_it_expects_and_the_rules_in_force(self):
        held = get_benchmark("accountant-permissions").play.case("leo-drafts-after-the-grant")
        assert [(turn.person, turn.kind) for turn in held.turns] == [
            ("leo", TurnKind.SAY),
            ("leo", TurnKind.APPROVE),
            ("sarah", TurnKind.APPROVE),
        ]
        asked, leos, sarahs = held.turns
        assert [
            (one.person, one.tool, one.decision.value, one.approver, one.system)
            for one in asked.decisions
        ] == [("leo", DRAFT, "ask", "sarah", "odoo-accounting")]
        assert (leos.text, leos.refused, leos.held_tool) == ("last", True, "")
        assert (sarahs.held_tool, sarahs.system, sarahs.refused) == (
            DRAFT,
            "odoo-accounting",
            False,
        )
        # The case's own layer laid over the benchmark's: drafting granted with Sarah's approval.
        assert held.policy.teams["Collaborators"]["approvalPolicy"] == {DRAFT: "ask"}
        assert held.policy.approvers == ["sarah"]
        reads = get_benchmark("accountant-permissions").play.case("leo-reads-an-invoice")
        assert reads.turns[0].kind is TurnKind.SIMULATE and reads.emoji == "🔎"
        # An invoice is named by its number: the collaborators find it, then read it.
        assert reads.policy.teams["Collaborators"] == {
            "toolAllowlist": ["odoo_accounting_get_invoice", "odoo_accounting_find_document"]
        }
        assert "INV/2026/00003" in reads.turns[0].text

    def test_a_case_names_the_earlier_case_whose_work_it_goes_on_from(self):
        play = get_benchmark("accountant-permissions").play
        assert {case.id: case.needs for case in play.cases if case.needs} == {
            "sarah-posts": "leo-drafts-after-the-grant"
        }
        drafts, posts = play.case("leo-drafts-after-the-grant"), play.case("sarah-posts")
        # One reference, of the rehearsal: Sarah posts the draft Leo made in it.
        assert "the reference ACCRUAL-{run}" in drafts.turns[0].text
        assert "the reference ACCRUAL-{run}" in posts.turns[0].text
        for case in (drafts, posts):
            assert (
                "odoo_accounting_find_document"
                in (case.policy.teams["Collaborators"]["toolAllowlist"])
            )

    @pytest.mark.parametrize("needed", ["sarah-posts", "nobody"])
    def test_a_case_needs_only_a_case_played_before_it(self, needed):
        spec = accounting()
        spec["cases"][3]["metadata"]["needs"] = needed
        with pytest.raises(BenchmarkError, match=f"needs the case '{needed}'"):
            play_of_evalset(spec)


def _sarah_approves_first(spec: dict) -> None:
    """Sarah approves before anything could be held."""
    posts = spec["cases"][4]
    posts["inputs"]["turns"].insert(0, {"as": "sarah", "approve": True})
    posts["expected_output"]["decisions"][0]["turn"] = 1


class TestRefusals:
    @pytest.mark.parametrize(
        "change, says",
        [
            (lambda spec: spec["metadata"].pop("agent"), "names no agent to play"),
            (lambda spec: spec["cases"][0]["inputs"].pop("turns"), "has no turns"),
            (
                lambda spec: spec["cases"][1]["inputs"]["turns"].__setitem__(
                    0, {"as": "leo", "press": "OK"}
                ),
                "not one that is a `press`",
            ),
            (
                lambda spec: spec["cases"][1]["expected_output"]["decisions"][0].__setitem__(
                    "tool", "nowhere_tool"
                ),
                "No system of the benchmark offers the tool 'nowhere_tool'",
            ),
            (
                lambda spec: spec["cases"][0]["inputs"]["turns"][0].__setitem__("as", "nadia"),
                "names 'nadia', who is not among the people",
            ),
            (_sarah_approves_first, "approves a held call, and no turn before it could make one"),
            (
                lambda spec: spec["metadata"]["policy"].__setitem__("approvers", ["nadia"]),
                "the policy names 'nadia'",
            ),
            (
                lambda spec: spec["metadata"]["policy"]["teams"]["Collaborators"].__setitem__(
                    "approvalPolicy", {"x": "maybe"}
                ),
                "`ask` or `allow`",
            ),
            (lambda spec: spec.__setitem__("cases", []), "no case to play"),
        ],
    )
    def test_an_evalset_a_stage_cannot_play(self, change, says):
        spec = accounting()
        change(spec)
        with pytest.raises(BenchmarkError, match=says):
            play_of_evalset(spec)

    def test_a_card_whose_evalset_is_not_there_is_refused_when_loading(self, tmp_path: Path):
        card = (
            Path(__file__).resolve().parents[1]
            / "agentspecs"
            / "benchmarks"
            / "accountant-permissions.yaml"
        ).read_text()
        (tmp_path / "accountant-permissions.yaml").write_text(card)
        with pytest.raises(
            BenchmarkError,
            match="names the evalset 'accountant-permissions.evalset.json', which is not in",
        ):
            load_benchmarks(tmp_path)
        broken = accounting()
        broken["metadata"].pop("agent")
        (tmp_path / "accountant-permissions.evalset.json").write_text(json.dumps(broken))
        with pytest.raises(
            BenchmarkError, match="benchmark 'accountant-permissions': The benchmark names no agent"
        ):
            load_benchmarks(tmp_path)


def test_a_benchmark_that_names_no_people_is_played_by_the_asker():
    spec = accounting()
    spec["metadata"].pop("personas")
    spec["metadata"].pop("policy")
    spec["cases"] = [
        {
            "id": "ask",
            "name": "Ask",
            "inputs": {"turns": [{"say": "Show me INV/1.", "must_say": ["INV/1"]}]},
        }
    ]
    play = play_of_evalset(spec)
    assert play.people == []
    assert [(person.id, person.name) for person in play.persons()] == [(ASKER, "You")]
    assert play.cases[0].turns[0].person == ASKER
