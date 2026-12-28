# Copyright (c) 2025-2026 Datalayer, Inc.
#
# BSD 3-Clause License

"""Stages: the catalogue loads, each kind reads, what is staged is in the catalogue, and every refusal is a sentence."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from agentspecs.stages import (
    STAGE_CATALOGUE,
    StageError,
    StageKind,
    StageSpec,
    check_stage,
    get_stage,
    list_stages,
    resolve_stage,
)


def _stage(**changes):
    base = {"id": "a-stage", "scene": "sales-and-accounting:0.0.1", "deployments": {"accounting": "accounting-stage"}}
    base.update(changes)
    return base


class TestCatalogue:
    def test_twenty_stages_of_the_four_kinds(self):
        assert sorted(STAGE_CATALOGUE) == [
            "accountant-permissions",
            "accounting",
            "ai-accounting-operations",
            "ai-security-operations",
            "buy-from-a-shop",
            "coding-agent-behind-the-shield",
            "collaborative-data-analysis",
            "crop-monitoring",
            "disaster-assessment",
            "month-end-close",
            "pact-a-personal-agent-at-a-business",
            "pong",
            "poppy-a-person-and-a-company",
            "poppy-approve-once",
            "poppy-two-companies",
            "poppy-your-application-a-company",
            "sales-and-accounting",
            "shared-accounting",
            "shared-sessions",
            "ucp-a-purchase-approved",
        ]
        assert {stage.kind for stage in list_stages()} == set(StageKind)
        assert [stage.id for stage in list_stages(StageKind.AGENT)] == ["accounting"]
        assert [stage.id for stage in list_stages(StageKind.BATTLE)] == ["pong"]
        assert [stage.id for stage in list_stages(StageKind.BENCHMARK)] == [
            "accountant-permissions",
            "shared-accounting",
            "shared-sessions",
        ]

    def test_the_demo_stages_are_public_and_deployed_the_scripted_ones_public_and_not(self):
        demo = [stage for stage in list_stages(StageKind.SCENE) if "demo" in stage.tags]
        assert sorted(stage.id for stage in demo) == [
            "ai-accounting-operations",
            "ai-security-operations",
            "buy-from-a-shop",
            "coding-agent-behind-the-shield",
            "collaborative-data-analysis",
            "crop-monitoring",
            "disaster-assessment",
            "month-end-close",
            "sales-and-accounting",
        ]
        assert all(stage.public and stage.deployments for stage in demo)
        scripted = [stage for stage in list_stages(StageKind.SCENE) if "scripted" in stage.tags]
        assert len(scripted) == 6
        assert all(stage.public and not stage.deployments for stage in scripted)
        # A benchmark's Stage: its people play in their own names, at no deployment of the platform's yet.
        benchmark, shared, sessions = list_stages(StageKind.BENCHMARK)
        assert (benchmark.public, benchmark.deployments, benchmark.emoji) == (False, {}, "🧮")
        assert benchmark.tags == ["example", "demo", "benchmark"]
        assert benchmark.stages == "accountant-permissions:0.0.1"
        # The shared accounting case: one owner and two collaborators, each in their own company.
        assert (shared.public, shared.deployments, shared.emoji) == (False, {}, "📋")
        assert shared.tags == ["benchmark", "accounting", "permissions"]
        assert shared.stages == "shared-accounting:0.0.1"
        # The shared sessions case: an owner and a collaborator on one agent, each in sessions of their own.
        assert (sessions.public, sessions.deployments, sessions.emoji) == (False, {}, "🗂️")
        assert sessions.stages == "shared-sessions:0.0.1"
        assert sorted(stage.id for stage in list_stages(public=False)) == [
            "accountant-permissions",
            "accounting",
            "pong",
            "shared-accounting",
            "shared-sessions",
        ]

    def test_each_stage_wears_what_it_stages(self):
        stage = get_stage("sales-and-accounting")
        assert stage is not None
        assert (stage.name, stage.emoji) == ("Sales & Accounting", "🧮")
        assert stage.description.startswith("A sales desk asks the Bookkeeper")
        assert get_stage("pong").emoji == "🏓"
        assert get_stage("accounting").name == "Bookkeeper, on its own"
        assert get_stage("sales-and-accounting:0.0.1") is stage
        assert get_stage("nobody") is None

    def test_the_disaster_assessment_stage_deploys_both_members_on_runtimes(self):
        assert get_stage("disaster-assessment").deployments == {
            "disaster-assessment": "disaster-assessment-stage",
            "change-detection": "change-detection-stage",
        }


class TestRefusals:
    @pytest.mark.parametrize(
        "changes, says",
        [
            ({"agent": "accounting:0.0.3"}, "one thing on stage"),
            ({"scene": "", "deployments": {}}, "not nothing"),
            ({"scene": "", "battle": "pong:0.0.1"}, "names no deployments"),
            ({"id": "A Stage"}, "a slug"),
            ({"deployments": {"Accounting": "accounting"}}, "a slug"),
            ({"deployments": {"accounting": "Demo Accounting"}}, "accounting-stage"),
            ({"extra": 1}, "extra"),
        ],
    )
    def test_as_it_is_read(self, changes, says):
        with pytest.raises(ValidationError) as caught:
            StageSpec(**_stage(**changes))
        assert says in str(caught.value)

    def test_what_it_names_is_in_the_catalogue(self):
        with pytest.raises(StageError, match="not in the catalogue"):
            check_stage(StageSpec(**_stage(scene="nobody:0.0.1")))
        with pytest.raises(StageError, match="the catalogue has version"):
            check_stage(StageSpec(**_stage(scene="sales-and-accounting:9.9.9")))
        with pytest.raises(StageError, match="not in the catalogue"):
            check_stage(StageSpec(**_stage(scene="", agent="nobody")))
        with pytest.raises(StageError, match="not in the catalogue"):
            check_stage(StageSpec(**_stage(scene="", deployments={}, battle="nobody")))

    def test_its_deployments_are_its_members(self):
        with pytest.raises(StageError, match="who is not on the stage"):
            check_stage(StageSpec(**_stage(deployments={"nobody": "demo-nobody"})))
        with pytest.raises(StageError, match="scripted scene"):
            check_stage(StageSpec(**_stage(scene="poppy-approve-once", deployments={"ada": "demo-ada"})))
        with pytest.raises(StageError, match="the one agent on it"):
            check_stage(StageSpec(**_stage(scene="", agent="accounting", deployments={"sales": "demo-sales"})))

    def test_resolved_from_what_it_stages_unless_it_says(self):
        stage = resolve_stage(StageSpec(**_stage()))
        assert (stage.name, stage.emoji, stage.icon) == ("Sales & Accounting", "🧮", "people")
        own = resolve_stage(StageSpec(**_stage(name="Our books", emoji="📗")))
        assert (own.name, own.emoji) == ("Our books", "📗")
        assert own.description.startswith("A sales desk")


class TestBenchmarkStages:
    def _benchmark(self, **changes):
        base = {"id": "a-stage", "benchmark": "accountant-permissions:0.0.1"}
        base.update(changes)
        return base

    def test_a_benchmark_is_one_of_the_four_things_on_stage(self):
        with pytest.raises(ValidationError, match="a `scene`, an `agent`, a `battle` or a `benchmark`, not scene, benchmark"):
            StageSpec(**self._benchmark(scene="sales-and-accounting:0.0.1"))
        stage = StageSpec(**self._benchmark())
        assert (stage.kind, stage.stages) == (StageKind.BENCHMARK, "accountant-permissions:0.0.1")

    def test_it_names_a_playable_benchmark_of_the_catalogue(self):
        with pytest.raises(StageError, match="names a benchmark 'nobody', which is not in the catalogue"):
            check_stage(StageSpec(**self._benchmark(benchmark="nobody")))
        with pytest.raises(StageError, match="the catalogue has version"):
            check_stage(StageSpec(**self._benchmark(benchmark="accountant-permissions:9.9.9")))
        with pytest.raises(StageError, match="'truthfulqa', which is not playable: its cases are not in the catalogue"):
            check_stage(StageSpec(**self._benchmark(benchmark="truthfulqa")))

    def test_it_deploys_the_agent_the_benchmark_tests_and_nobody_else(self):
        check_stage(StageSpec(**self._benchmark(deployments={"accounting": "accountant-permissions-stage"})))
        with pytest.raises(StageError, match="the agent benchmark 'accountant-permissions' tests is 'accounting'"):
            check_stage(StageSpec(**self._benchmark(deployments={"sales": "sales-stage"})))

    def test_it_wears_the_benchmarks_name_and_face_unless_it_says(self):
        stage = resolve_stage(StageSpec(**self._benchmark()))
        assert (stage.name, stage.emoji) == ("Accounting with Permissions", "🧮")
        assert stage.description.startswith("Two people on one always-on Accountant")
