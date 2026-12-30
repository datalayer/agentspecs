# Copyright (c) 2025-2026 Datalayer, Inc.
#
# BSD 3-Clause License

"""Battles: the catalogue loads, each variant reads, and every refusal is a sentence."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from agentspecs.battles import (
    BATTLE_CATALOGUE,
    EVALS_RAW,
    MIN_CLOCK_SECONDS,
    SCORED_ARENAS,
    BattleArena,
    BattleDecision,
    BattleError,
    BattleSpec,
    BattleVariant,
    check_battle,
    get_battle,
    list_battles,
)


def _battle(**changes):
    base = {
        "id": "a-race",
        "name": "A race",
        "variant": "race",
        "goal": "List the open invoices.",
        "clock_seconds": 60,
        "contestants": [
            {"id": "blue", "scene": "sales-and-accounting:0.0.1"},
            {"id": "red", "scene": "sales-and-accounting:0.0.1"},
        ],
        "referee": {"decides_by": "first_done"},
    }
    base.update(changes)
    return base


class TestCatalogue:
    def test_six_battles_every_variant(self):
        assert sorted(BATTLE_CATALOGUE) == [
            "deck-race",
            "invaders",
            "invoice-race",
            "pong",
            "report-challenge",
            "sheet-race",
        ]
        assert {battle.variant for battle in list_battles()} == set(BattleVariant)

    def test_the_deck_and_sheet_races_are_played_in_an_arena_by_apps_in_the_browser(self):
        for identity, arena in (("deck-race", BattleArena.DECK), ("sheet-race", BattleArena.SHEET)):
            battle = get_battle(identity)
            assert battle.variant is BattleVariant.RACE and battle.arena is arena
            assert [c.agent for c in battle.contestants] == [f"{arena.value}-maker:0.0.1"] * 2
            assert all(c.runs_in == "browser" for c in battle.contestants)

    def test_each_is_decided_as_its_variant(self):
        assert get_battle("invoice-race").decides_by is BattleDecision.FIRST_DONE
        assert get_battle("pong").decides_by is BattleDecision.SCORE
        assert get_battle("pong").arena is BattleArena.PONG
        assert get_battle("report-challenge").decides_by is BattleDecision.MEASURE
        assert get_battle("report-challenge").referee.measure == "report-quality-guard:0.0.1"

    def test_by_id_or_versioned_reference(self):
        assert get_battle("pong:0.0.1") is get_battle("pong")
        assert get_battle("chess") is None
        assert list_battles(BattleVariant.GAME) == [get_battle("invaders"), get_battle("pong")]

    def test_contestants_play_the_catalogue(self):
        for battle in list_battles():
            check_battle(battle)
            assert len(battle.contestants) >= 2
            assert all(contestant.shown_as for contestant in battle.contestants)
            assert battle.rehearsal.expects


class TestRefusals:
    def test_one_contestant(self):
        with pytest.raises(ValidationError, match="at least two contestants"):
            BattleSpec(**_battle(contestants=[{"id": "blue", "scene": "sales-and-accounting"}]))

    def test_two_contestants_one_id(self):
        with pytest.raises(ValidationError, match="its own id"):
            BattleSpec(
                **_battle(
                    contestants=[
                        {"id": "blue", "scene": "sales-and-accounting"},
                        {"id": "blue", "scene": "sales-and-accounting"},
                    ]
                )
            )

    def test_a_scene_and_an_app(self):
        with pytest.raises(ValidationError, match="never both"):
            BattleSpec(
                **_battle(
                    contestants=[
                        {"id": "blue", "scene": "sales-and-accounting", "agent": "accounting"},
                        {"id": "red", "scene": "sales-and-accounting"},
                    ]
                )
            )

    def test_neither_a_scene_nor_an_app(self):
        with pytest.raises(ValidationError, match="never neither"):
            BattleSpec(
                **_battle(
                    contestants=[{"id": "blue"}, {"id": "red", "scene": "sales-and-accounting"}]
                )
            )

    def test_a_game_without_an_arena(self):
        with pytest.raises(ValidationError, match="names its arena"):
            BattleSpec(**_battle(variant="game", referee={"decides_by": "score"}))

    def test_a_game_in_an_arena_that_keeps_no_score(self):
        with pytest.raises(ValidationError, match="keeps none"):
            BattleSpec(**_battle(variant="game", referee={"decides_by": "score"}, arena="deck"))

    def test_a_race_may_be_played_in_a_deck_or_a_sheet(self):
        assert BattleSpec(**_battle(arena="deck")).arena is BattleArena.DECK
        assert BattleSpec(**_battle(arena="sheet")).arena is BattleArena.SHEET
        assert SCORED_ARENAS == {BattleArena.PONG, BattleArena.INVADERS}

    def test_a_race_decided_by_score(self):
        with pytest.raises(ValidationError, match="a race is decided by `first_done`"):
            BattleSpec(**_battle(referee={"decides_by": "score"}))

    def test_a_challenge_without_a_measure(self):
        with pytest.raises(ValidationError, match="names the Guard that measures"):
            BattleSpec(**_battle(variant="challenge", referee={"decides_by": "measure"}))

    def test_a_measure_on_a_race(self):
        with pytest.raises(ValidationError, match="names no measure"):
            BattleSpec(
                **_battle(referee={"decides_by": "first_done", "measure": "report-quality-guard"})
            )

    def test_a_clock_under_ten_seconds(self):
        with pytest.raises(ValidationError, match=f"at least {MIN_CLOCK_SECONDS} seconds"):
            BattleSpec(**_battle(clock_seconds=5))

    def test_an_empty_goal(self):
        with pytest.raises(ValidationError, match="says its goal"):
            BattleSpec(**_battle(goal="  "))

    def test_runs_in_on_a_scene(self):
        with pytest.raises(ValidationError, match="its cast says where it runs"):
            BattleSpec(
                **_battle(
                    contestants=[
                        {"id": "blue", "scene": "sales-and-accounting", "runs_in": "runtime"},
                        {"id": "red", "scene": "sales-and-accounting"},
                    ]
                )
            )

    def test_a_colour_off_the_palette(self):
        with pytest.raises(ValidationError, match="neither a name of the palette"):
            BattleSpec(
                **_battle(
                    contestants=[
                        {"id": "blue", "scene": "sales-and-accounting", "color": "blueish"},
                        {"id": "red", "scene": "sales-and-accounting"},
                    ]
                )
            )

    def test_a_scene_the_catalogue_does_not_hold(self):
        battle = BattleSpec(
            **_battle(
                contestants=[
                    {"id": "blue", "scene": "chess-club"},
                    {"id": "red", "scene": "sales-and-accounting"},
                ]
            )
        )
        with pytest.raises(
            BattleError, match="a scene 'chess-club', which is not in the catalogue"
        ):
            check_battle(battle)

    def test_a_scene_at_another_version(self):
        battle = BattleSpec(
            **_battle(
                contestants=[
                    {"id": "blue", "scene": "sales-and-accounting:9.9.9"},
                    {"id": "red", "scene": "sales-and-accounting"},
                ]
            )
        )
        with pytest.raises(BattleError, match="the catalogue has version 0.0.1"):
            check_battle(battle)

    def test_an_app_the_catalogue_does_not_hold(self):
        battle = BattleSpec(
            **_battle(
                contestants=[
                    {"id": "blue", "agent": "nowhere"},
                    {"id": "red", "scene": "sales-and-accounting"},
                ]
            )
        )
        with pytest.raises(BattleError, match="an agent 'nowhere'"):
            check_battle(battle)

    def test_a_measure_guard_without_a_number_signal(self):
        battle = BattleSpec(
            **_battle(
                variant="challenge",
                referee={"decides_by": "measure", "measure": "outcome-guard"},
            )
        )
        with pytest.raises(BattleError, match="has no number signal"):
            check_battle(battle)

    def test_a_measure_guard_the_catalogue_does_not_hold(self):
        battle = BattleSpec(
            **_battle(
                variant="challenge",
                referee={"decides_by": "measure", "measure": "taste-guard"},
            )
        )
        with pytest.raises(BattleError, match="a Guard 'taste-guard'"):
            check_battle(battle)


class TestReportQualityGuard:
    def test_the_challenges_measure_is_a_cog_judged_outcome_guard(self):
        from agentspecs.guards import get_guard

        guard = get_guard("report-quality-guard")
        assert guard is not None
        assert guard.category.value == "outcome"
        assert guard.method.value == "cog"
        assert [signal.name for signal in guard.signals if signal.type == "number"] == [
            "quality",
            "ungrounded_figures",
        ]


class TestOverrides:
    """A contestant plays its agent as it is, with what `overrides` says differently."""

    def test_the_red_contestants_play_with_alibaba_qwen_max(self):
        for identity in ("deck-race", "sheet-race", "invoice-race", "report-challenge"):
            red = next(c for c in get_battle(identity).contestants if c.id == "red")
            assert red.overrides == {"model": "alibaba:qwen-max"}, identity
            blue = next(c for c in get_battle(identity).contestants if c.id == "blue")
            assert blue.overrides == {}

    def test_what_may_be_overridden(self):
        battle = BattleSpec(
            **_battle(
                contestants=[
                    {"id": "blue", "scene": "sales-and-accounting:0.0.1"},
                    {
                        "id": "red",
                        "scene": "sales-and-accounting:0.0.1",
                        "overrides": {
                            "model": "alibaba:qwen-max",
                            "instructions": "Answer  in one line.",
                            "skills": ["pdf"],
                            "context": ["books"],
                        },
                    },
                ]
            )
        )
        assert battle.contestants[1].overrides == {
            "model": "alibaba:qwen-max",
            "instructions": "Answer in one line.",
            "skills": ["pdf"],
            "context": ["books"],
        }
        assert check_battle(battle) is battle

    @pytest.mark.parametrize(
        "overrides, says",
        [
            ({"temperature": 0.2}, "nothing else"),
            ({"model": ""}, "never empty"),
            ({"skills": "pdf"}, "a list of names"),
            ({"context": [""]}, "a list of names"),
        ],
    )
    def test_refused_as_it_is_read(self, overrides, says):
        with pytest.raises(ValidationError) as caught:
            BattleSpec(
                **_battle(
                    contestants=[
                        {"id": "blue", "scene": "sales-and-accounting:0.0.1"},
                        {
                            "id": "red",
                            "scene": "sales-and-accounting:0.0.1",
                            "overrides": overrides,
                        },
                    ]
                )
            )
        assert says in str(caught.value)

    def test_the_model_is_one_of_the_catalogue(self):
        battle = BattleSpec(
            **_battle(
                contestants=[
                    {"id": "blue", "scene": "sales-and-accounting:0.0.1"},
                    {
                        "id": "red",
                        "scene": "sales-and-accounting:0.0.1",
                        "overrides": {"model": "nobody:x"},
                    },
                ]
            )
        )
        with pytest.raises(BattleError, match="not a model of the catalogue"):
            check_battle(battle)


class TestDecisionModel:
    """A game's contestant played by a decision model: Jev chooses red's moves in Pong and Space Invaders."""

    JEV = "cloudflare:wrk/typesafe/jev"

    def _game(self, red):
        return _battle(
            id="a-game",
            variant="game",
            arena="pong",
            referee={"decides_by": "score"},
            contestants=[
                {"id": "blue", "agent": "player:0.0.1", "runs_in": "browser"},
                {"id": "red", **red},
            ],
        )

    def test_red_is_jev_in_pong_and_invaders(self):
        for identity in ("pong", "invaders"):
            left, right = get_battle(identity).contestants
            assert right.color == "red" and right.decision_model == self.JEV, identity
            assert (
                right.agent == "player:0.0.1"
                and right.runs_in == "browser"
                and right.overrides == {}
            )
            assert left.decision_model == "", identity

    def test_an_application_in_the_browser_of_a_game(self):
        battle = BattleSpec(
            **self._game(
                {"agent": "player:0.0.1", "runs_in": "browser", "decision_model": self.JEV}
            )
        )
        assert check_battle(battle) is battle

    @pytest.mark.parametrize(
        "red, says",
        [
            (
                {"scene": "sales-and-accounting:0.0.1", "decision_model": JEV},
                "an agent that runs in the browser",
            ),
            (
                {"agent": "player:0.0.1", "runs_in": "runtime", "decision_model": JEV},
                "an agent that runs in the browser",
            ),
            ({"agent": "player:0.0.1", "decision_model": JEV}, "an agent that runs in the browser"),
            (
                {
                    "agent": "player:0.0.1",
                    "runs_in": "browser",
                    "decision_model": JEV,
                    "overrides": {"model": "alibaba:qwen-max"},
                },
                "nothing of it is overridden",
            ),
        ],
    )
    def test_refused_as_it_is_read(self, red, says):
        with pytest.raises(ValidationError) as caught:
            BattleSpec(**self._game(red))
        assert says in str(caught.value)

    def test_a_game_alone(self):
        with pytest.raises(ValidationError, match="plays a game's arena alone"):
            BattleSpec(
                **_battle(
                    contestants=[
                        {"id": "blue", "scene": "sales-and-accounting:0.0.1"},
                        {
                            "id": "red",
                            "agent": "player:0.0.1",
                            "runs_in": "browser",
                            "decision_model": self.JEV,
                        },
                    ]
                )
            )

    def test_a_model_of_the_catalogue_that_answers_typed_decisions(self):
        with pytest.raises(BattleError, match="not a model of the catalogue"):
            check_battle(
                BattleSpec(
                    **self._game(
                        {
                            "agent": "player:0.0.1",
                            "runs_in": "browser",
                            "decision_model": "nobody:x",
                        }
                    )
                )
            )
        with pytest.raises(BattleError, match="answers no typed decisions"):
            check_battle(
                BattleSpec(
                    **self._game(
                        {
                            "agent": "player:0.0.1",
                            "runs_in": "browser",
                            "decision_model": "alibaba:qwen-max",
                        }
                    )
                )
            )


class TestEvals:
    """The evals that confirm a result: of the catalogue, runnable, carried as written."""

    def test_every_battle_names_evals_of_the_catalogue(self):
        for battle in list_battles():
            assert battle.evals, battle.id
            assert all(one.eval.split(":")[0] in EVALS_RAW for one in battle.evals), battle.id
            assert any(one.eval.startswith("llm-judge") for one in battle.evals), battle.id

    def test_an_eval_is_of_the_catalogue_and_runnable(self):
        battle = BattleSpec(
            **_battle(
                evals=[
                    {
                        "eval": "contains:0.0.1",
                        "config": {"expected_output": "invoice"},
                        "says": "It  names\nan invoice.",
                    }
                ]
            )
        )
        assert battle.evals[0].says == "It names an invoice."
        assert check_battle(battle) is battle
        with pytest.raises(BattleError, match="not in the catalogue"):
            check_battle(BattleSpec(**_battle(evals=[{"eval": "nobody"}])))
        with pytest.raises(BattleError, match="the catalogue has version"):
            check_battle(BattleSpec(**_battle(evals=[{"eval": "contains:9.9.9"}])))
        with pytest.raises(ValidationError):
            BattleSpec(**_battle(evals=[{"eval": "contains", "extra": 1}]))
        # An eval that needs a trace or a report is not one a Battle runs.
        with pytest.raises(BattleError, match="which a Battle cannot run"):
            check_battle(BattleSpec(**_battle(evals=[{"eval": "has-matching-span"}])))


class TestClock:
    """A Battle's clock leaves its contestants room to do what its goal asks."""

    def test_the_report_challenge_clock_is_above_the_checklist_it_asks(self):
        # A challenge measures a draft given in the clock: with the accruals in
        # its goal and three minutes, neither Month-end Closer answered, and the
        # Battle had no verdict. Its goal is the checklist's work and what is
        # open; its clock is above the checklist beat's bound.
        from agentspecs.scenes import get_scene

        battle = get_battle("report-challenge")
        checklist = next(
            beat for beat in get_scene("month-end-close").rehearsal.beats if beat.beat == "close-checklist"
        )
        assert battle.clock_seconds > int(checklist.within.rstrip("s"))
        assert "what is to book" not in battle.goal
