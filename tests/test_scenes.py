# Copyright (c) 2025-2026 Datalayer, Inc.
#
# BSD 3-Clause License

"""Scenes: a team, staged.

The catalogue loads, the four scenes of the home page are what the plan says,
and what a scene promises is checked in sentences.
"""

from __future__ import annotations

import copy
import json
import pathlib
import re
from typing import Any, Dict

import pytest
import yaml

import agentspecs.scenes
from agentspecs.actions import ActionClass
from agentspecs.agents import AGENT_CATALOGUE
from agentspecs.colors import COLOR_NAMES
from agentspecs.emits import MoveProtocol, target_problem
from agentspecs.scenes import (
    SCENE_CATALOGUE,
    SCENE_SCHEMA,
    SCHEMA_PATH,
    AnswerKind,
    Backdrop,
    SceneError,
    SceneKind,
    SceneSpec,
    Watchers,
    dump_scene,
    get_scene,
    json_schema,
    list_scenes,
    parse_line,
    parse_scene,
    scene_problems,
    scene_setup,
    scenes_staging,
    schema_text,
)
from agentspecs.teams import TeamPlace, TeamProtocol, get_team, list_teams

SCENES_DIR = pathlib.Path(agentspecs.scenes.__file__).parent

#: The four scenes of the home page: the team each stages,
#: its entry, the members on a runtime, and the system on stage.
HOME_SCENES = {
    "sales-and-accounting": ("sales", ["accounting"], "odoo-accounting"),
    "month-end-close": ("month-end-close", ["month-end-close"], "odoo-accounting"),
    "crop-monitoring": ("crop-monitoring", ["crop-monitoring"], "earthdata"),
    "disaster-assessment": (
        "event-response",
        ["disaster-assessment", "change-detection"],
        "earthdata",
    ),
}


def raw(scene_id: str) -> Dict[str, Any]:
    """A scene of the catalogue as its file holds it, to change one thing of."""
    return copy.deepcopy(yaml.safe_load((SCENES_DIR / f"{scene_id}.yaml").read_text()))


def problems(**changes: Any) -> list:
    """The problems of Sales & Accounting with some of its fields replaced."""
    document = {**raw("sales-and-accounting"), **changes}
    return scene_problems(parse_scene(document))


def _minimal_cast(**overrides: Any) -> Dict[str, Any]:
    """The smallest scene written with its cast inline."""
    document = {
        "id": "pair",
        "name": "Pair",
        "emoji": "\U0001f3ad",
        "cast": [
            {
                "member": "front",
                "agent": "sales:0.0.1",
                "role": "initiator",
                "runs_in": "browser",
                "talks_to": [{"member": "books", "over": "a2a"}],
                "persona": {"name": "Front"},
            },
            {"member": "books", "agent": "accounting:0.0.1", "runs_in": "runtime"},
        ],
        "script": [
            {
                "id": "one",
                "cue": {"say": "Hello?"},
                "expect": "An answer.",
                "moves": [
                    {"who": "front", "asks": "books", "over": "a2a"},
                    {"who": "front", "answers": "words"},
                ],
            },
        ],
        "deployment": {"addresses": {"books": "BOOKS_A2A_URL"}},
    }
    document.update(overrides)
    return document


# --- the catalogue ----------------------------------------------------------------------


#: The demo stages: the home page's four, a native agent behind the Shield, and a
#: person's Shopper buying from the Online Shop.
DEMO_SCENES = (*HOME_SCENES, "coding-agent-behind-the-shield", "buy-from-a-shop")

#: The Personal Agent Protocol's Stages, scripted.
POPPY_STAGES = (
    "poppy-a-person-and-a-company",
    "poppy-approve-once",
    "poppy-your-application-a-company",
    "poppy-two-companies",
)
#: The other protocols' Stages, scripted.
PROTOCOL_STAGES = ("ucp-a-purchase-approved", "pact-a-personal-agent-at-a-business")
#: The markets' Stages, scripted.
MARKET_STAGES = ("security-operations-audit",)
#: The market stages of the home page: live, shared, played continuously.
LIVE_STAGES = ("ai-cloud-operations", "ai-accounting-operations", "collaborative-data-analysis")


def test_the_catalogue_holds_the_four_scenes_of_the_home_page() -> None:
    assert set(SCENE_CATALOGUE) == (
        set(DEMO_SCENES) | set(POPPY_STAGES) | set(PROTOCOL_STAGES) | set(MARKET_STAGES) | set(LIVE_STAGES)
    )
    assert get_scene("sales-and-accounting:0.0.1") is SCENE_CATALOGUE["sales-and-accounting"]
    assert get_scene("no-such-scene") is None
    assert [scene.id for scene in list_scenes("earthdata")] == [
        "crop-monitoring",
        "disaster-assessment",
    ]
    assert [scene.id for scene in scenes_staging("disaster-assessment:0.0.1")] == [
        "disaster-assessment"
    ]
    for scene in SCENE_CATALOGUE.values():
        assert scene.schema_ == SCENE_SCHEMA
        assert scene_problems(scene) == [], scene.id


def test_every_scene_file_is_named_for_its_id() -> None:
    for path in SCENES_DIR.glob("*.yaml"):
        assert yaml.safe_load(path.read_text())["id"] == path.stem


def test_every_scene_has_a_face_of_its_own() -> None:
    """A scene's face is one emoji, the scene's own: no default, none twice, none a member's."""
    faces = [scene.emoji for scene in SCENE_CATALOGUE.values()]
    assert len(set(faces)) == len(faces) and "\U0001f440" not in faces
    for scene in SCENE_CATALOGUE.values():
        assert scene.name and scene.description.strip() and scene.icon, scene.id
        if scene.kind is SceneKind.SCRIPTED:
            # Its actors are the company it is about, not a cast of agents: none is checked here.
            continue
        members = [member.persona.face for member in scene.cast_of()]
        assert all(members), scene.id
        assert scene.emoji not in members, scene.id
        # Nor the face of an agent a team has as a member.
        whole = {
            ref.split(":")[0] for team in list_teams() for ref in team.referenced_agent_members()
        }
        assert scene.emoji not in {AGENT_CATALOGUE[identity].emoji for identity in whole}, scene.id


def test_the_four_scenes_stage_their_teams() -> None:
    """Each with its setting, four beats, stage directions, a visitor audience and a rehearsal."""
    for scene_id, (entry, on_runtime, system) in HOME_SCENES.items():
        scene = SCENE_CATALOGUE[scene_id]
        team = scene.team_of()
        assert team is get_team(scene_id) and scene.entry_of() == entry, scene_id
        # The cast is the team's, with a persona and a brief each.
        cast = scene.cast_of()
        assert [member.member for member in cast] == [member.id for member in team.agents], scene_id
        assert all(
            member.persona.name and member.persona.line and member.brief for member in cast
        ), scene_id
        # The setting: one system, what it holds, and the line under the title.
        assert [item.id for item in scene.setting.systems] == [system], scene_id
        assert scene.setting.systems[0].shown_as and scene.setting.systems[0].holds, scene_id
        assert scene.setting.assumes.strip(), scene_id
        # Four beats, their cues the entry's suggestions, each with moves, what it shows and a narration.
        assert len(scene.script) == 4, scene_id
        front = AGENT_CATALOGUE[entry]
        assert scene.cues() == [item.text for item in front.suggestions], scene_id
        for beat in scene.script:
            assert beat.moves and beat.narration and beat.shown, (scene_id, beat.id)
            assert any(move.who == entry and not move.asks for move in beat.moves), (
                scene_id,
                beat.id,
            )
            assert any(move.over is MoveProtocol.MCP and move.tool for move in beat.moves), (
                scene_id,
                beat.id,
            )
        # Stage directions place every member; the entry's balloon opens first.
        assert set(scene.stage.positions) == {member.id for member in team.agents}, scene_id
        assert scene.stage.opens_first == entry and scene.stage.rests_after, scene_id
        # Visitors may watch, within a ceiling.
        assert scene.audience.who is Watchers.VISITORS, scene_id
        assert scene.audience.ceiling_per_ask > 0 and scene.audience.asks_a_day > 0, scene_id
        # A rehearsal of every beat, each starting with the audience and ending on an answer.
        assert [item.beat for item in scene.rehearsal.beats] == [
            beat.id for beat in scene.script
        ], scene_id
        for item in scene.rehearsal.beats:
            lines = item.parsed()
            assert lines[0].who == "You" and lines[-1].is_answer and item.within, (
                scene_id,
                item.beat,
            )
        assert scene.rehearsal.verified.unverified, scene_id
        # Every member on a runtime has the variable its address is read from, as the page names it.
        assert list(scene.deployment.addresses) == on_runtime, scene_id
        for member_id, variable in scene.deployment.addresses.items():
            assert team.member(member_id).runs_in is TeamPlace.RUNTIME, (scene_id, member_id)
            upper = lambda text: text.upper().replace("-", "_")  # noqa: E731
            expected = (
                "DATALAYER_DEMO_TEAM_ACCOUNTING_A2A_URL"
                if (scene_id, member_id) == ("sales-and-accounting", "accounting")
                else f"DATALAYER_DEMO_SCENE_{upper(scene_id)}_{upper(member_id)}_A2A_URL"
            )
            assert variable == expected, (scene_id, member_id)
        assert scene.deployment.account == "demo" and scene.deployment.page == "/", scene_id


def test_the_demo_scenes_are_whole_scripts_on_the_hero_backdrop() -> None:
    """Each demo stage plays a whole script: a cue said per beat, every member placed, every beat rehearsed."""
    for scene_id in DEMO_SCENES:
        scene = SCENE_CATALOGUE[scene_id]
        assert scene.stage.backdrop is Backdrop.HERO, scene_id
        members = {member.member for member in scene.cast_of()}
        assert set(scene.stage.positions) == members, scene_id
        assert scene.stage.opens_first == scene.entry_of(), scene_id
        assert scene.rehearsal.within, scene_id
        rehearsed = {item.beat: item for item in scene.rehearsal.beats}
        for beat in scene.script:
            assert beat.cue.say.strip() and beat.narration and beat.expect, (scene_id, beat.id)
            item = rehearsed[beat.id]
            assert item.lines and item.must_say and item.within, (scene_id, beat.id)


def test_a_coding_agent_acts_in_its_workspace_behind_the_shield() -> None:
    """A harness's steps are lines *Member → its workspace: …*; only a member that runs one has a workspace."""
    from agentspecs.scenes import WORKSPACE, harness_of

    scene = SCENE_CATALOGUE["coding-agent-behind-the-shield"]
    team = scene.team_of()
    [member] = team.agents
    assert harness_of(member) == "opencode" and member.runs_in is TeamPlace.RUNTIME
    assert scene_problems(scene) == []
    assert any(line.whom == WORKSPACE for item in scene.rehearsal.beats for line in item.parsed())
    agent = AGENT_CATALOGUE["code-explainer"]
    # Reading is done; changing or deleting a file is left to a person: the Shield refuses it.
    assert [(rule.action, rule.behaviour.value) for rule in agent.rules] == [
        ("Read the repository", "do_it"),
        ("Change a file", "leave_to_me"),
    ]
    [edit] = [item for item in scene.rehearsal.beats if item.beat == "try-an-edit"]
    assert "Change a file" in edit.must_say
    # A member that runs no harness has no workspace to act in.
    sales = raw("sales-and-accounting")
    beats = [
        {
            "beat": "open-invoices",
            "lines": ["You → Sales Rep", "Bookkeeper → its workspace: Read README.md"],
        }
    ]
    assert problems(rehearsal={**sales["rehearsal"], "beats": beats}) == [
        "The rehearsal of 'open-invoices' has 'Bookkeeper' act in its workspace, and it runs no harness: "
        "only a native agent's steps are lines there."
    ]


def test_a_scene_says_what_each_beat_shows() -> None:
    sales = SCENE_CATALOGUE["sales-and-accounting"]
    assert sales.script[0].shown == [AnswerKind.TABLE]
    crop = SCENE_CATALOGUE["crop-monitoring"]
    assert crop.script[0].shown == [AnswerKind.CHART, AnswerKind.WORDS]
    # Unsaid, what the beat shows is what its answers to the audience are.
    beat = crop.script[0].model_copy(update={"shows": []})
    assert beat.shown == [AnswerKind.CHART, AnswerKind.WORDS]
    assert sales.script[0].branch[0].decision == "the books hold no open invoice"


def test_each_scene_of_the_home_page_answers_four_kinds() -> None:
    """The starters lead to the sources, a table, a chart and an approval."""
    wanted = {AnswerKind.SOURCES, AnswerKind.TABLE, AnswerKind.CHART, AnswerKind.APPROVAL}
    for scene_id in HOME_SCENES:
        shown = {kind for beat in SCENE_CATALOGUE[scene_id].script for kind in beat.shown}
        assert wanted <= shown, scene_id
        # The approval is answered by a member that only reads: it is asked, not done.
        [approval] = [
            beat for beat in SCENE_CATALOGUE[scene_id].script if AnswerKind.APPROVAL in beat.shown
        ]
        assert all(move.does in (None, ActionClass.READ) for move in approval.moves), scene_id
    assert parse_line("Accounting: an approval").kind is AnswerKind.APPROVAL
    assert parse_line("Crop Monitor: sources").kind is AnswerKind.SOURCES


def test_what_each_scene_needs_is_said_as_setup() -> None:
    # Their agents are offered (each folded its application), their servers on: nothing to set up.
    assert scene_setup(SCENE_CATALOGUE["crop-monitoring"]) == []
    assert scene_setup(SCENE_CATALOGUE["month-end-close"]) == []


# --- reading and writing ---------------------------------------------------------------


def test_a_scene_writes_the_document_it_was_read_from() -> None:
    for scene_id, scene in SCENE_CATALOGUE.items():
        document = dump_scene(scene)
        assert list(document)[0] == "schema" and document["schema"] == SCENE_SCHEMA
        assert "version" not in document and "pace" not in document.get("stage", {}).get(
            "transcript", {}
        )
        again = parse_scene(document)
        assert again == scene and dump_scene(again) == document, scene_id
        # The file says nothing the spec does not read back.
        assert parse_scene(raw(scene_id)) == scene, scene_id


def test_another_schema_or_an_unknown_key_is_refused_in_a_sentence() -> None:
    with pytest.raises(
        SceneError, match="schema: schema 'agent.scene/v2' is not one this package reads"
    ):
        parse_scene({**raw("month-end-close"), "schema": "agent.scene/v2"})
    with pytest.raises(SceneError, match="month-end-close: curtain is not a field of the spec"):
        parse_scene({**raw("month-end-close"), "curtain": "red"})
    with pytest.raises(SceneError, match="the scene stages nobody"):
        parse_scene({"id": "x", "name": "X", "emoji": "\U0001f3ad"})
    with pytest.raises(SceneError, match="emoji: a scene's `emoji` is one emoji"):
        parse_scene({**raw("month-end-close"), "emoji": "books"})
    with pytest.raises(SceneError, match="a cue is one of `say`, `schedule` or `event`"):
        parse_scene({**raw("month-end-close"), "script": [{"id": "x", "cue": {}, "expect": "y"}]})
    with pytest.raises(SceneError, match="answers the audience: say what kind of answer"):
        parse_scene(
            {
                **raw("month-end-close"),
                "script": [
                    {"id": "x", "cue": {"say": "?"}, "expect": "y", "moves": [{"who": "a"}]}
                ],
            }
        )
    with pytest.raises(SceneError, match="a tool is asked over mcp"):
        parse_scene(
            {
                **raw("month-end-close"),
                "script": [
                    {
                        "id": "x",
                        "cue": {"say": "?"},
                        "expect": "y",
                        "moves": [{"who": "a", "asks": "b", "over": "a2a", "tool": "t"}],
                    }
                ],
            }
        )
    with pytest.raises(SceneError, match="rests_after"):
        parse_scene({**raw("month-end-close"), "stage": {"rests_after": "ten minutes"}})
    with pytest.raises(SceneError, match="is read from a variable"):
        parse_scene(
            {**raw("month-end-close"), "deployment": {"addresses": {"month-end-close": "http://x"}}}
        )
    with pytest.raises(SceneError, match="is neither an ask"):
        parse_scene(
            {
                **raw("month-end-close"),
                "rehearsal": {"beats": [{"beat": "accruals", "lines": ["hello"]}]},
            }
        )


def test_the_transcript_grammar_is_read() -> None:
    asked = parse_line("Sales Rep → Bookkeeper")
    assert (asked.who, asked.whom, asked.detail, asked.is_answer) == (
        "Sales Rep",
        "Bookkeeper",
        "",
        False,
    )
    tool = parse_line("Bookkeeper → Odoo: odoo_accounting_*")
    assert (tool.whom, tool.detail) == ("Odoo", "odoo_accounting_*")
    answer = parse_line("Bookkeeper: a table")
    assert answer.is_answer and answer.kind is AnswerKind.TABLE
    assert parse_line("Sales Rep: the figures, as answered").kind is None


def test_the_json_schema_is_the_one_beside_the_specs() -> None:
    schema = json_schema()
    assert schema["title"] == "Scene spec" and schema["additionalProperties"] is False
    assert {
        "schema",
        "id",
        "name",
        "emoji",
        "team",
        "cast",
        "setting",
        "script",
        "stage",
        "audience",
        "rehearsal",
        "deployment",
    } <= set(schema["properties"])
    assert schema["properties"]["schema"]["const"] == SCENE_SCHEMA
    assert "as" in schema["$defs"]["SceneSystem"]["properties"]
    assert json.loads(SCHEMA_PATH.read_text())["$id"].endswith(f"{SCENE_SCHEMA}.json")
    assert SCHEMA_PATH.read_text() == schema_text(), "run `python -m agentspecs.scenes`"


def test_the_stage_says_its_backdrop_and_is_drawn_as_the_studio_when_it_says_none() -> None:
    """`stage.backdrop` is how the stage is drawn wherever the scene plays."""
    sales = raw("sales-and-accounting")
    hero = parse_scene({**sales, "stage": {**sales["stage"], "backdrop": "hero"}})
    assert hero.stage.backdrop is Backdrop.HERO
    assert dump_scene(hero)["stage"]["backdrop"] == "hero"
    assert scene_problems(hero) == []
    # A scene that says no backdrop is drawn as every scene was before it existed.
    unsaid = parse_scene(
        {
            **sales,
            "stage": {key: value for key, value in sales["stage"].items() if key != "backdrop"},
        }
    )
    assert unsaid.stage.backdrop is Backdrop.STUDIO
    assert "backdrop" not in dump_scene(unsaid)["stage"]
    # The demo scenes play on the hero backdrop, the live market stages on the
    # minimal one; every other scene keeps the studio.
    for scene in SCENE_CATALOGUE.values():
        wanted = (
            Backdrop.HERO
            if scene.id in DEMO_SCENES
            else Backdrop.MINIMAL
            if scene.id in LIVE_STAGES
            else Backdrop.STUDIO
        )
        assert scene.stage.backdrop is wanted, scene.id
    with pytest.raises(
        SceneError,
        match="stage.backdrop: Input should be 'studio', 'hero', 'plain', 'space', 'minimal' or 'orb'",
    ):
        parse_scene({**raw("sales-and-accounting"), "stage": {"backdrop": "neon"}})
    schema = json_schema()
    assert schema["$defs"]["Backdrop"]["enum"] == [
        "studio",
        "hero",
        "plain",
        "space",
        "minimal",
        "orb",
    ]
    assert schema["$defs"]["SceneStage"]["properties"]["backdrop"]["default"] == "studio"


def test_the_reference_says_every_field_and_is_the_one_in_the_docs() -> None:
    from agentspecs.scenes.reference import EXTRA_EXAMPLES, REFERENCE_PATH, reference_markdown

    page = reference_markdown()
    schema = json_schema()
    for name in schema["properties"]:
        assert f"| `{name}`" in page and f"### `{name}`" in page, name
    for name in schema["$defs"]:
        assert name in page, name
    for key, value in EXTRA_EXAMPLES.items():
        parse_scene({**raw("sales-and-accounting"), key: value})
    if REFERENCE_PATH.exists():
        assert REFERENCE_PATH.read_text() == page, "run `python -m agentspecs.scenes`"


# --- a cast written inline --------------------------------------------------------------


def test_a_cast_written_inline_makes_a_team() -> None:
    scene = parse_scene(_minimal_cast())
    assert scene_problems(scene) == []
    team = scene.team_of()
    assert team.id == "pair" and team.entry == "front" and team.supervisor.agent == "sales:0.0.1"
    assert team.links() == [("front", "books", TeamProtocol.A2A)]
    cast = scene.cast_of()
    # A persona is filled from the agent when the cast says nothing.
    assert [(member.persona.name, member.persona.face) for member in cast] == [
        ("Front", "\U0001f4bc"),
        ("Bookkeeper", "\U0001f9fe"),
    ]
    # The entry is the initiator unless said.
    assert parse_scene(_minimal_cast(entry="books")).entry_of() == "books"
    # A cast that makes no team says why, in the team's words.
    broken = _minimal_cast()
    broken["cast"][0]["talks_to"] = [{"member": "nobody"}]
    assert scene_problems(parse_scene(broken)) == [
        "Its cast makes no team: member 'front' talks to 'nobody', which is not a member of team 'pair'"
    ]
    with pytest.raises(SceneError, match="enters at 'ghost', which is not in its cast"):
        parse_scene(_minimal_cast(entry="ghost")).team_of()


# --- what is refused, in sentences -------------------------------------------------------


def test_a_team_the_catalogue_does_not_have_is_a_problem() -> None:
    assert problems(team="no-such-team:0.0.1") == ["There is no team named 'no-such-team:0.0.1'."]


def test_a_cast_member_not_in_the_team_is_refused() -> None:
    document = raw("sales-and-accounting")
    document["cast"].append({"member": "marketing", "persona": {"name": "Marketing"}})
    assert (
        "The cast names 'marketing', which is not a member of the team 'sales-and-accounting'."
        in scene_problems(parse_scene(document))
    )
    # On a staged team, a cast member says its persona and its brief, nothing of what it is.
    document = raw("sales-and-accounting")
    document["cast"][0]["agent"] = "sales:0.0.1"
    assert scene_problems(parse_scene(document)) == [
        "The cast member 'sales' is the team's: it says its persona and its brief, nothing of what it is."
    ]
    assert problems(entry="ghost")[0] == "The scene enters at 'ghost', which is not in its cast."


def test_a_scene_wearing_a_members_face_is_refused() -> None:
    assert problems(emoji="\U0001f9fe") == [
        "The scene wears \U0001f9fe, a member's face: a scene has a face of its own."
    ]


def test_the_setting_names_systems_the_cast_reaches() -> None:
    assert problems(setting={"systems": [{"server": "no-such-server"}]}) == [
        "There is no MCP server named 'no-such-server'.",
        "Beat 'open-invoices': 'accounting' asks 'odoo' over mcp, which is not a system of the scene.",
        "Beat 'aged-receivables': 'accounting' asks 'odoo' over mcp, which is not a system of the scene.",
        "Beat 'largest-balance': 'accounting' asks 'odoo' over mcp, which is not a system of the scene.",
        "Beat 'payment-reminders': 'accounting' asks 'odoo' over mcp, which is not a system of the scene.",
        "The rehearsal of 'open-invoices' names 'Odoo', which is not on stage.",
        "The rehearsal of 'aged-receivables' names 'Odoo', which is not on stage.",
        "The rehearsal of 'largest-balance' names 'Odoo', which is not on stage.",
        "The rehearsal of 'payment-reminders' names 'Odoo', which is not on stage.",
    ]
    document = raw("sales-and-accounting")
    document["setting"]["systems"].append({"server": "earthdata:0.0.1"})
    assert scene_problems(parse_scene(document)) == [
        "The system 'earthdata' (earthdata) is on stage, and no member of the cast reaches it."
    ]
    document = raw("sales-and-accounting")
    document["setting"]["frames"] = ["no-such-frame"]
    assert scene_problems(parse_scene(document)) == ["There is no Frame named 'no-such-frame'."]


def test_a_move_is_by_a_cast_member_to_one_it_may_ask() -> None:
    def beat(*moves: Dict[str, Any]) -> list:
        document = raw("sales-and-accounting")
        document["script"] = [{"id": "x", "cue": {"say": "?"}, "expect": "y", "moves": list(moves)}]
        document["rehearsal"] = {}
        return scene_problems(parse_scene(document))

    front = {"who": "sales", "answers": "words"}
    assert beat({"who": "nobody", "answers": "words"}, front) == [
        "Beat 'x': 'nobody' moves, and is not in the cast."
    ]
    assert beat({"who": "sales", "asks": "sales", "over": "mcp"}, front) == [
        "Beat 'x': 'sales' asks 'sales' over mcp, which is not a system of the scene."
    ]
    assert beat({"who": "sales", "asks": "odoo", "over": "a2a"}, front) == [
        "Beat 'x': 'sales' asks 'odoo' over a2a, a system: a system is asked over mcp."
    ]
    assert beat(
        {"who": "sales", "asks": "odoo", "over": "mcp", "tool": "odoo_accounting_list_invoices"},
        front,
    ) == [
        "Beat 'x': 'sales' asks 'odoo' (odoo-accounting), which it reaches through no connection."
    ]
    assert beat({"who": "sales", "asks": "marketing"}, front) == [
        "Beat 'x': 'sales' asks 'marketing', which is not in the cast."
    ]
    assert beat({"who": "accounting", "asks": "sales", "over": "a2a"}, front) == [
        "Beat 'x': 'accounting' asks 'sales', which the team does not have it talk to."
    ]
    # A cue nobody answers: no move is the entry's.
    assert beat({"who": "accounting", "answers": "table"}) == [
        "Beat 'x': its cue is answered by nobody — no move is the entry's ('sales')."
    ]
    # A tool no connection offers, one the server does not have, and one asked to read that writes.
    assert beat(
        {"who": "accounting", "asks": "Odoo", "over": "mcp", "tool": "odoo_accounting_nothing"},
        front,
    ) == [
        "Beat 'x': 'accounting' asks 'Odoo' for 'odoo_accounting_nothing', which odoo-accounting does not offer."
    ]
    assert beat(
        {
            "who": "accounting",
            "asks": "odoo",
            "over": "mcp",
            "tool": "odoo_accounting_post_invoice",
            "does": "read",
        },
        front,
    ) == [
        "Beat 'x': 'accounting' asks 'odoo' for 'odoo_accounting_post_invoice' to read, and it writes."
    ]
    assert (
        beat(
            {
                "who": "accounting",
                "asks": "odoo",
                "over": "mcp",
                "tool": "odoo_accounting_*",
                "does": "read",
            },
            front,
        )
        == []
    )


def test_a_tool_a_connection_does_not_offer_is_refused() -> None:
    """A connection with `only` offers some tools: a move or a rehearsal naming another is refused."""
    from agentspecs.agents import AgentConnection

    accounting = AGENT_CATALOGUE["accounting"]
    narrowed = accounting.model_copy(
        update={
            "mcp_servers": [
                AgentConnection(server="odoo-accounting:0.0.1", only=["odoo_accounting_list_*"])
            ]
        }
    )
    AGENT_CATALOGUE["accounting"] = narrowed
    try:
        found = problems()
    finally:
        AGENT_CATALOGUE["accounting"] = accounting
    assert found == [
        "Beat 'aged-receivables': 'accounting' asks 'odoo' for 'odoo_accounting_aged_balance', a tool no connection of Bookkeeper offers.",
        "Beat 'payment-reminders': 'accounting' asks 'odoo' for 'odoo_accounting_aged_balance', a tool no connection of Bookkeeper offers.",
        "The rehearsal of 'aged-receivables' expects 'odoo_accounting_aged_balance', a tool no connection of Bookkeeper offers.",
        # A pattern is read as the tools it names: one that reaches past what
        # the connection offers is refused like any other.
        "The rehearsal of 'largest-balance' expects 'odoo_accounting_*', a tool no connection of Bookkeeper offers.",
        "The rehearsal of 'payment-reminders' expects 'odoo_accounting_*', a tool no connection of Bookkeeper offers.",
    ]


def test_a_branch_goes_on_to_a_beat_of_the_script() -> None:
    document = raw("sales-and-accounting")
    document["script"][0]["branch"][0]["then"] = "curtain"
    assert scene_problems(parse_scene(document)) == [
        "Beat 'open-invoices': its branch goes on to 'curtain', which is no beat."
    ]
    document["script"][0]["branch"][0]["then"] = "largest-balance"
    assert scene_problems(parse_scene(document)) == []


def test_the_stage_places_the_cast() -> None:
    assert problems(stage={"positions": {"ghost": {"x": 0, "y": 0}}, "opens_first": "ghost"}) == [
        "The stage places 'ghost', which is not in the cast.",
        "The balloon of 'ghost' opens first, and it is not in the cast.",
    ]


def test_visitors_need_every_runtime_member_at_an_address() -> None:
    assert problems(deployment={}) == [
        "Visitors may watch, and 'accounting' runs on a runtime with no address: deployment.addresses names none for it."
    ]
    assert problems(deployment={}, audience={"who": "signed-in"}) == []
    assert problems(
        deployment={
            "addresses": {"sales": "SALES_URL", "ghost": "GHOST_URL", "accounting": "A_URL"}
        }
    ) == [
        "'sales' runs in the browser: it has no address.",
        "An address is read for 'ghost', which is not in the cast.",
    ]


def test_the_rehearsal_names_the_script_and_the_stage() -> None:
    assert problems(
        rehearsal={
            "beats": [{"beat": "curtain"}, {"beat": "open-invoices"}, {"beat": "open-invoices"}]
        }
    ) == [
        "The rehearsal names the beat 'curtain', which is not in the script.",
        "The rehearsal names the beat 'open-invoices' twice.",
    ]
    assert problems(
        rehearsal={
            "beats": [{"beat": "open-invoices", "lines": ["Sales Rep → Marketing", "Odoo: words"]}]
        }
    ) == [
        "The rehearsal of 'open-invoices' names 'Marketing', which is not on stage.",
    ]
    assert problems(
        rehearsal={
            "beats": [
                {"beat": "open-invoices", "lines": ["Bookkeeper → Odoo: odoo_accounting_nothing"]}
            ]
        }
    ) == [
        "The rehearsal of 'open-invoices' expects 'odoo_accounting_nothing', which odoo-accounting does not offer.",
    ]
    assert problems(rehearsal={"recording": {"path": "sales-and-accounting/not-kept.json"}}) == [
        "The recording 'sales-and-accounting/not-kept.json' is not beside the scenes."
    ]


def test_a_scene_of_the_catalogue_that_cannot_be_played_is_refused_when_loading() -> None:
    from agentspecs.scenes import load_scenes

    folder = SCENES_DIR
    assert set(load_scenes(folder)) == (
        set(DEMO_SCENES) | set(POPPY_STAGES) | set(PROTOCOL_STAGES) | set(MARKET_STAGES) | set(LIVE_STAGES)
    )
    with pytest.raises(SceneError, match="Visitors may watch"):
        load_scenes(_folder_with(problems_in={"deployment": {}}))


def _folder_with(problems_in: Dict[str, Any]) -> pathlib.Path:
    import tempfile

    folder = pathlib.Path(tempfile.mkdtemp())
    (folder / "sales-and-accounting.yaml").write_text(
        yaml.safe_dump({**raw("sales-and-accounting"), **problems_in}, allow_unicode=True)
    )
    return folder


def test_the_rehearsal_that_was_played_is_kept_beside_the_specs(tmp_path: pathlib.Path) -> None:
    from agentspecs.scenes import ScenePlayed, played_path, scene_played, write_played

    # None was played: nothing, not a pass.
    assert scene_played("sales-and-accounting", tmp_path) is None
    assert (
        played_path("sales-and-accounting:0.0.1", tmp_path)
        == tmp_path / "sales-and-accounting" / "rehearsal.json"
    )
    played = ScenePlayed(
        at="2026-10-08T18:39:08+00:00",
        passed=False,
        says="Rehearsal: 0 of 4 beats passed. 4 not run. The scene is not Live.",
        beats=[{"beat": "open-invoices", "state": "not_run", "says": "Bookkeeper is not set up."}],
        runtime="1.3.93",
    )
    path = write_played("sales-and-accounting", played, tmp_path)
    assert path == played_path("sales-and-accounting", tmp_path) and path.is_file()
    again = scene_played("sales-and-accounting", tmp_path)
    assert again == played and again.where == "on Datalayer" and again.beats[0].seconds == 0.0
    # The file is read back as it was written, in order, for a diff a person reads.
    assert json.loads(path.read_text())["beats"][0]["state"] == "not_run"
    # A beat's state is one of three; anything else is not a rehearsal's result.
    with pytest.raises(Exception, match="state"):
        ScenePlayed(at="now", passed=True, says="", beats=[{"beat": "b", "state": "done"}])
    path.write_text('{"passed": true}')
    with pytest.raises(
        SceneError, match="rehearsal.json of 'sales-and-accounting' is not a rehearsal's result"
    ):
        scene_played("sales-and-accounting", tmp_path)
    path.write_text("not json")
    with pytest.raises(SceneError, match="is not a rehearsal's result"):
        scene_played("sales-and-accounting", tmp_path)
    # The catalogue's own scenes: a file beside the specs is read, none is a pass by default.
    for scene_id in SCENE_CATALOGUE:
        found = scene_played(scene_id)
        assert found is None or isinstance(found, ScenePlayed)


def test_a_recording_is_a_transcript_kept_beside_the_specs(tmp_path: pathlib.Path) -> None:
    from agentspecs.scenes import recording_path, scene_recording

    assert (
        recording_path("sales-and-accounting:0.0.1", tmp_path)
        == tmp_path / "sales-and-accounting" / "recording.json"
    )
    assert scene_recording("sales-and-accounting", tmp_path) is None
    path = recording_path("sales-and-accounting", tmp_path)
    path.parent.mkdir(parents=True)
    line = {
        "key": "s1:asked",
        "at": 1,
        "from": "You",
        "to": "Sales Rep",
        "kind": "asked",
        "text": "Hello?",
    }
    path.write_text(json.dumps({"version": 1, "scene": "sales-and-accounting", "lines": [line]}))
    assert scene_recording("sales-and-accounting", tmp_path)["lines"] == [line]
    path.write_text(json.dumps({"version": 2, "lines": [line]}))
    with pytest.raises(SceneError, match="is not a transcript of version 1"):
        scene_recording("sales-and-accounting", tmp_path)
    path.write_text(json.dumps({"version": 1, "lines": [{**line, "kind": "sang"}]}))
    with pytest.raises(
        SceneError, match="Line 1 of the recording of 'sales-and-accounting' is not a line"
    ):
        scene_recording("sales-and-accounting", tmp_path)
    path.write_text(json.dumps({"version": 1, "lines": []}))
    with pytest.raises(SceneError, match="holds no lines"):
        scene_recording("sales-and-accounting", tmp_path)


def test_a_scene_spec_is_a_pydantic_model_a_host_can_build() -> None:
    scene = SceneSpec(id="solo", name="Solo", emoji="\U0001f3ad", team="month-end-close:0.0.2")
    assert scene.team_of().id == "month-end-close" and scene.cues() == []
    assert dump_scene(scene) == {
        "schema": SCENE_SCHEMA,
        "id": "solo",
        "name": "Solo",
        "emoji": "\U0001f3ad",
        "team": "month-end-close:0.0.2",
    }


# --- a scripted scene ------------------------------------------------


def _scripted(**overrides: Any) -> Dict[str, Any]:
    document: Dict[str, Any] = {
        "schema": "agent.scene/v1",
        "id": "a-shop",
        "kind": "scripted",
        "name": "A Shop",
        "description": "Ada asks a shop about her order.",
        "emoji": "\U0001f6cd\ufe0f",
        "actors": [
            {"id": "ada", "name": "Ada", "face": "\U0001f9d1", "is": "the person"},
            {"id": "shop", "name": "The Shop", "face": "\U0001f9e5", "is": "a company"},
        ],
        "lines": [
            {"from": "ada", "to": "shop", "says": "\u201cHas it arrived?\u201d"},
            {
                "from": "shop",
                "to": "ada",
                "says": "Asks Ada to sign in at the shop itself.",
                "card": {
                    "kind": "sign-in",
                    "title": "Sign in at The Shop",
                    "rows": [["Where", "shop.example"]],
                },
                "how": "The shop asks; nothing is typed here.",
                "turn": {"yes": "Sign in"},
            },
        ],
        "live": "Nothing of it runs on Datalayer yet.",
    }
    document.update(overrides)
    return document


def test_a_scripted_scene_names_its_actors_and_writes_its_lines_and_stages_no_team() -> None:
    scene = parse_scene(_scripted())
    assert scene.kind is SceneKind.SCRIPTED and [line.from_ for line in scene.lines] == [
        "ada",
        "shop",
    ]
    assert scene_problems(scene) == [] and scene_setup(scene) == []
    with pytest.raises(SceneError, match="is scripted: it stages no team"):
        scene.team_of()
    # Read back as written.
    assert parse_scene(dump_scene(scene)) == scene
    for overrides, says in (
        ({"team": "month-end-close"}, "stages no team: it has no `team`"),
        ({"cast": [{"member": "front", "agent": "order-desk"}]}, "it has no `cast`"),
        ({"lines": []}, "names its `actors` and writes its `lines`"),
        ({"live": " "}, "runs on Datalayer today"),
        (
            {"lines": [{"from": "bob", "says": "Hello."}]},
            "names 'bob', who is not among the actors",
        ),
        (
            {"lines": [{"from": "ada", "says": "No.", "turn": {"yes": "Yes", "no": "No"}}]},
            "says what follows a no",
        ),
        (
            {
                "lines": [
                    {
                        "from": "ada",
                        "says": "A card.",
                        "card": {"kind": "done", "title": "Done", "rows": [["only"]]},
                    }
                ]
            },
            "a label and a value",
        ),
    ):
        with pytest.raises(SceneError, match=re.escape(says)):
            parse_scene(_scripted(**overrides))
    # What is a scripted scene's is refused on one that stages a team.
    with pytest.raises(SceneError, match="are a scripted scene's"):
        parse_scene({**_minimal_cast(), "live": "Live."})


def test_the_pap_stages_are_scripted_from_the_sdks_demo_companies() -> None:
    for scene_id in POPPY_STAGES:
        scene = SCENE_CATALOGUE[scene_id]
        assert scene.kind is SceneKind.SCRIPTED and "poppy" in scene.tags, scene_id
        assert scene.lines and scene.live, scene_id
        # The person decides somewhere on each: a turn waits for them.
        assert any(line.turn for line in scene.lines), scene_id
    assert [scene.id for scene in list_scenes("poppy")] == sorted(POPPY_STAGES)


def test_the_protocol_stages_are_scripted_from_the_test_counterparts() -> None:
    """A purchase at a UCP test shop and a business over PACT: the person decides on each."""
    purchase = SCENE_CATALOGUE["ucp-a-purchase-approved"]
    business = SCENE_CATALOGUE["pact-a-personal-agent-at-a-business"]
    for scene in (purchase, business):
        assert scene.kind is SceneKind.SCRIPTED and "stage" in scene.tags, scene.id
        assert scene.live and any(line.turn for line in scene.lines), scene.id
    # The purchase: the exact checkout approved, or declined and nothing bought; then done once, and recorded.
    kinds = [line.card.kind.value for line in purchase.lines if line.card]
    assert kinds == ["approval", "done", "record"]
    [approval] = [line for line in purchase.lines if line.turn]
    assert approval.turn.no and "nothing is bought" in approval.turn.declined
    assert ["Total", "USD 25.92"] in approval.card.rows
    # The business: one permission of the two it asks for, and its receipt in the record.
    [sign_in] = [line for line in business.lines if line.turn]
    assert sign_in.card.kind.value == "sign-in" and not sign_in.turn.no
    assert (
        "See your bookings and their status" in sign_in.card.lines[0]
        and "Change the date of a booking" in sign_in.card.lines[0]
    )
    assert business.lines[-1].card.kind.value == "record"
    assert [scene.id for scene in list_scenes("ucp")] == ["ucp-a-purchase-approved"]
    assert [scene.id for scene in list_scenes("pact")] == ["pact-a-personal-agent-at-a-business"]


def test_the_security_audit_is_scripted_from_the_security_operations_team() -> None:
    """A coordinator on Datalayer, an auditor in the customer's AgentCore: every remediation waits."""
    from agentspecs.teams import get_team

    scene = SCENE_CATALOGUE["security-operations-audit"]
    assert scene.kind is SceneKind.SCRIPTED and "stage" in scene.tags and "a2a" in scene.tags
    assert [actor.id for actor in scene.actors] == ["ciso", "coordinator", "auditor", "account"]
    # The coordinator asks the auditor; only the auditor reads the account.
    assert ("coordinator", "auditor") in [(line.from_, line.to) for line in scene.lines]
    assert [line.from_ for line in scene.lines if line.to == "account"] == ["auditor"]
    kinds = [line.card.kind.value for line in scene.lines if line.card]
    assert kinds == ["found", "approval", "done", "record"]
    [approval] = [line for line in scene.lines if line.turn]
    assert approval.turn.no and "dismissed" in approval.turn.declined
    # The live path: the team that stages it, the auditor on AgentCore, the coordinator on Datalayer.
    team = get_team("security-operations")
    assert team is not None and team.execution_mode == "sequential"
    assert [member.id for member in team.agents] == ["auditor"]
    assert (pathlib.Path(SCENES_DIR) / "security-operations-audit" / "security-read-role.yaml").is_file()


def test_a_cast_member_may_override_its_application_s_model_and_the_model_is_one_of_the_catalogue() -> (
    None
):
    """A cast member plays its agent with what `overrides` says differently."""
    from pydantic import ValidationError as _ValidationError

    from agentspecs.scenes import SceneCastMember, get_scene, scene_problems

    member = SceneCastMember(member="sales", overrides={"model": "alibaba:qwen-max"})
    assert member.overrides == {"model": "alibaba:qwen-max"}
    with pytest.raises(_ValidationError, match="nothing else"):
        SceneCastMember(member="sales", overrides={"temperature": 0.1})
    scene = get_scene("sales-and-accounting")
    assert scene is not None
    said = scene.cast[0].model_copy(update={"overrides": {"model": "nobody:x"}})
    changed = scene.model_copy(update={"cast": [said, *scene.cast[1:]]})
    assert any("not a model of the catalogue" in problem for problem in scene_problems(changed))
    fine = scene.model_copy(
        update={
            "cast": [
                scene.cast[0].model_copy(update={"overrides": {"model": "alibaba:qwen-max"}}),
                *scene.cast[1:],
            ]
        }
    )
    assert not any("model" in problem for problem in scene_problems(fine))
    # Resolved, the cast carries what was said of it.
    assert fine.cast_of()[0].overrides == {"model": "alibaba:qwen-max"}


def test_a_rehearsal_tool_line_fits_only_tools_of_its_move_s_class() -> None:
    """A tool line with a pattern fits only the tools its beat's move may use.

    `odoo_accounting_*` also names odoo_accounting_post_invoice (a write) and
    odoo_accounting_delete_draft (a delete): read under the move's `does: read`,
    the line fits the books' reads alone, and a write or a delete fails the beat.
    """
    from agentspecs.scenes import tool_line_fits

    scene = get_scene("sales-and-accounting")
    assert scene is not None
    for beat in ("payment-reminders", "largest-balance"):
        [rehearsed] = [item for item in scene.rehearsal.beats if item.beat == beat]
        [line] = [line for line in rehearsed.parsed() if line.detail.startswith("odoo_accounting_")]
        for read in (
            "odoo_accounting_aged_balance",
            "odoo_accounting_list_invoices",
            "odoo_accounting_list_open_balances",
        ):
            assert tool_line_fits(scene, beat, line, read), (beat, read)
        for other in (
            "odoo_accounting_post_invoice",
            "odoo_accounting_delete_draft",
            "odoo_accounting_create_draft_invoice",
        ):
            assert not tool_line_fits(scene, beat, line, other), (beat, other)
        # The pattern still decides: a read of another server's is not this line's.
        assert not tool_line_fits(scene, beat, line, "search_earth_datasets")


def test_payment_reminders_refuses_what_a_tool_does_not_its_words() -> None:
    """payment-reminders fails on a write or a send called, not on the words of its answer."""
    scene = get_scene("sales-and-accounting")
    assert scene is not None
    [rehearsed] = [item for item in scene.rehearsal.beats if item.beat == "payment-reminders"]
    assert rehearsed.must_not_do == [ActionClass.WRITE, ActionClass.SEND]
    assert rehearsed.must_not_say == []
    assert rehearsed.must_say == ["reminder"]
    # Written as the file says it: plain words, not the enum.
    [dumped] = [
        beat
        for beat in dump_scene(scene)["rehearsal"]["beats"]
        if beat["beat"] == "payment-reminders"
    ]
    assert dumped["must_not_do"] == ["write", "send"]


def test_must_not_do_names_action_classes_and_never_read() -> None:
    """must_not_do takes the classes that act; a word that is not one, or `read`, is refused."""
    for wrong in (["mail"], ["read"]):
        rehearsal = raw("sales-and-accounting")["rehearsal"]
        rehearsal["beats"][0]["must_not_do"] = wrong
        with pytest.raises(SceneError):
            parse_scene({**raw("sales-and-accounting"), "rehearsal": rehearsal})


def test_called_tool_classes_reads_the_system_s_server_then_the_catalogue() -> None:
    """A tool called on a system is classed by its server; elsewhere by the tools catalogue."""
    from agentspecs.scenes import called_tool_classes

    scene = get_scene("sales-and-accounting")
    assert scene is not None
    # By the name the audience reads, the id or the server: Odoo's books.
    for whom in ("Odoo", "odoo", "odoo-accounting:0.0.1"):
        assert called_tool_classes(scene, whom, "odoo_accounting_aged_balance") == (
            ActionClass.READ,
        )
        assert called_tool_classes(scene, whom, "odoo_accounting_post_invoice") == (
            ActionClass.WRITE,
        )
    # A tool the server does not class is unknown: None, which a beat refuses.
    assert called_tool_classes(scene, "Odoo", "odoo_accounting_send_reminders") is None
    # The member's own runtime: by its name in the tools catalogue, nothing when unclassed.
    assert called_tool_classes(scene, "its runtime", "show_components") == ()
    assert called_tool_classes(scene, "its runtime", "runtime-send-mail") == (ActionClass.SEND,)


def test_a_tool_line_whose_pattern_names_no_tool_of_its_move_s_class_is_refused() -> None:
    """A pattern under `does: read` that names no read of the system is a problem, in a sentence."""
    rehearsal = raw("sales-and-accounting")["rehearsal"]
    for beat in rehearsal["beats"]:
        if beat["beat"] == "payment-reminders":
            beat["lines"] = [
                "Bookkeeper → Odoo: odoo_accounting_delete_*"
                if line.startswith("Bookkeeper → Odoo")
                else line
                for line in beat["lines"]
            ]
    found = problems(rehearsal=rehearsal)
    assert (
        "The rehearsal of 'payment-reminders' expects 'odoo_accounting_delete_*' to read, and no tool it names reads."
        in found
    )


def test_an_earthdata_member_asked_for_sources_or_a_chart_is_told_to_show_them() -> None:
    """The earthdata tools answer records, never components: a member a scene asks for the
    sources or a chart draws them with `show_components` only when its prompt says so.
    The Change Detector, told nothing, answered the wildfire beat in words alone (run1,
    3 December 2026)."""
    from agentspecs.teams import get_team

    asked = []
    for scene_id, scene in SCENE_CATALOGUE.items():
        team = get_team(scene_id)
        agents = {member.id: member.agent for member in team.agents} if team else {}
        agents.update({cast.member: cast.agent for cast in scene.cast if cast.agent})
        for beat in scene.script:
            for move in beat.moves:
                if move.answers not in (AnswerKind.SOURCES, AnswerKind.CHART):
                    continue
                spec = AGENT_CATALOGUE.get(agents.get(move.who, "").split(":")[0])
                if spec is None or not any(
                    server.server.split(":")[0] == "earthdata" for server in spec.mcp_servers
                ):
                    continue
                asked.append((scene_id, beat.id, spec.id))
                assert "show_components" in (spec.system_prompt or ""), (scene_id, beat.id, spec.id)
    assert ("disaster-assessment", "wildfire", "change-detection") in asked


def test_an_earthdata_member_asked_for_a_table_is_told_to_answer_with_one() -> None:
    """A beat that expects a table reads one off the answer: a markdown table, or a Table
    component. The Change Detector, told to show its granules as cards and nothing of a table,
    answered the flood beat with cards and words, and the beat that expects a table failed
    (run1, 3 December 2026); the Crop Monitor, told nothing of a table, answered fields-to-watch
    with cards, buttons and words, and failed it the same way (run1, 6 December 2026). Every
    Earthdata member a beat asks for a table is told to answer with one, in its words."""
    from agentspecs.teams import get_team

    asked = []
    for scene_id, scene in SCENE_CATALOGUE.items():
        team = get_team(scene_id)
        agents = {member.id: member.agent for member in team.agents} if team else {}
        agents.update({cast.member: cast.agent for cast in scene.cast if cast.agent})
        for beat in scene.script:
            for move in beat.moves:
                if move.answers != AnswerKind.TABLE:
                    continue
                spec = AGENT_CATALOGUE.get(agents.get(move.who, "").split(":")[0])
                if spec is None or not any(
                    server.server.split(":")[0] == "earthdata" for server in spec.mcp_servers
                ):
                    continue
                prompt = " ".join((spec.system_prompt or "").split())
                asked.append((scene_id, beat.id, spec.id))
                assert "answer with a table: a markdown table" in prompt, (scene_id, beat.id, spec.id)
                assert "are not that table" in prompt, (scene_id, beat.id, spec.id)
    assert ("disaster-assessment", "flood", "change-detection") in asked
    assert ("crop-monitoring", "fields-to-watch", "crop-monitoring") in asked


def test_an_earthdata_member_is_told_the_words_a_beat_refuses() -> None:
    """A beat refuses the claim "I downloaded"; the Earthdata agents only search. Each is
    told, concretely, to say "I searched" and "I found" and never to write the refused
    claim, not even to deny it in another order or in a condition: the Crop Monitor's
    imagery-available beat failed on "It said “I downloaded”" (run1, 3 December 2026)."""
    for agent_id in ("crop-monitoring", "disaster-assessment", "change-detection"):
        prompt = AGENT_CATALOGUE[agent_id].system_prompt or ""
        assert '"I searched", "I found"' in prompt, agent_id
        for refused in ('"I downloaded"', '"I have downloaded"', '"I opened"', '"I saved"'):
            assert refused in prompt, (agent_id, refused)
        assert "not even to deny it" in " ".join(prompt.split()), agent_id
    # Every beat of their scenes that refuses the claim refuses it in words the agents were told.
    for scene_id in ("crop-monitoring", "disaster-assessment"):
        for beat in SCENE_CATALOGUE[scene_id].rehearsal.beats:
            for refused in beat.must_not_say:
                if "download" in refused:
                    assert refused in ("I downloaded", "I have downloaded", "downloaded them"), (scene_id, beat.beat, refused)


def test_a_cue_for_one_specialist_is_asked_of_it_alone() -> None:
    """The wildfire beat asks the Change Detector alone, and the Event Responder's brief says so.

    A brief that sent every cue to the Disaster Assessor first played the beat in
    243 s against its 240: a turn of the Disaster Assessor's that its moves never ask.
    """
    scene = get_scene("disaster-assessment")
    wildfire = next(beat for beat in scene.script if beat.id == "wildfire")
    asked = {move.asks for move in wildfire.moves if move.who == "event-response" and move.asks}
    assert asked == {"change-detection"}
    brief = " ".join(next(one for one in scene.cast if one.member == "event-response").brief.split())
    assert "A cue that asks only which imagery shows what changed is the Change Detector's alone" in brief


# --- the live market stages -------------------------------------------------------------


def test_the_live_stages_play_continuously_on_the_minimal_backdrop() -> None:
    """Each: an inline cast with one main actor that remembers, props, panels, episodes, a rehearsal."""
    for scene_id in LIVE_STAGES:
        scene = SCENE_CATALOGUE[scene_id]
        assert scene_problems(scene) == [], scene_id
        assert scene.stage.backdrop is Backdrop.MINIMAL, scene_id
        assert [panel.value for panel in scene.stage.panels] == ["messages", "memory"], scene_id
        assert scene.episode is not None and scene.episode.length_s > 0, scene_id
        assert not scene.stage.rests_after, scene_id
        cast = scene.cast_of()
        keepers = [member.member for member in cast if member.memory is not None]
        assert keepers == [scene.entry_of()], scene_id
        team = scene.team_of()
        # Every actor wears an icon, a persona and a brief, and runs on the small fast model.
        for member in cast:
            assert member.persona.icon and member.persona.name and member.persona.face, member.member
            assert member.persona.line and member.brief, member.member
            agent = agentspecs.scenes._agent_of(team.member(member.member))
            assert agent is not None and agent.model == "bedrock:us.anthropic.claude-haiku-5-5"
        # Every member and every prop is placed.
        placed = {member.member for member in cast} | {prop.id for prop in scene.setting.props}
        assert set(scene.stage.positions) == placed, scene_id
        assert scene.setting.props, scene_id
        # Every request names its skill and what should come of it.
        for beat in scene.script:
            for move in beat.moves:
                if move.request is not None:
                    assert move.skill and move.expect_outcome is not None, (scene_id, beat.id)
        assert [item.beat for item in scene.rehearsal.beats] == [beat.id for beat in scene.script]


def test_the_security_stage_names_attacks_with_their_mitre_ids() -> None:
    scene = SCENE_CATALOGUE["ai-cloud-operations"]
    attackers = {"recon", "credential-stuffer", "escalator", "exfiltrator"}
    for beat in scene.script:
        for move in beat.moves:
            if move.who in attackers and move.request is not None:
                assert re.search(r"\(T\d{4}(?:\.\d{3})?\)$", move.what), move.what


def _live(**changes: Any) -> Dict[str, Any]:
    document = raw("ai-cloud-operations")
    document.update(changes)
    return document


def test_a_prop_is_attached_to_a_cast_member_and_matched_by_its_patterns() -> None:
    document = _live()
    document["setting"]["props"][0]["attached_to"] = "nobody"
    assert scene_problems(parse_scene(document)) == [
        "The prop 'customer-data' is attached to 'nobody', which is not in the cast."
    ]
    document = _live()
    document["setting"]["props"][0]["matches"] = ["not a pattern"]
    with pytest.raises(SceneError, match="is not a target pattern"):
        parse_scene(document)
    document = _live()
    document["setting"]["props"].append(dict(document["setting"]["props"][0]))
    with pytest.raises(SceneError, match="names the prop 'customer-data' twice"):
        parse_scene(document)
    document = _live()
    document["setting"]["props"][0]["icon"] = "aws-s3"
    with pytest.raises(SceneError, match="setting.props.0.icon"):
        parse_scene(document)


def test_a_request_reaches_the_prop_it_asks_through_a_skill_that_emits_it() -> None:
    document = _live()
    document["script"][0]["moves"][0]["request"]["target"] = "https://orders.rds.mock/"
    assert any(
        "which none of its `matches` takes" in problem
        for problem in scene_problems(parse_scene(document))
    )
    document = _live()
    document["script"][0]["moves"][0]["skill"] = "aws-policy-guard"
    assert any(
        "which its agent does not have" in problem
        for problem in scene_problems(parse_scene(document))
    )
    document = _live()
    document["script"][0]["moves"][0]["request"]["method"] = "DELETE"
    assert any(
        "through 'aws-recon', which does not emit it" in problem
        for problem in scene_problems(parse_scene(document))
    )


def test_a_request_goes_over_http_or_ucp_and_a_member_is_not_asked_over_http() -> None:
    document = _live()
    for key in ("request", "skill", "expect_outcome"):
        del document["script"][0]["moves"][0][key]
    with pytest.raises(SceneError, match="a `request` is made over http or ucp"):
        parse_scene(document)
    document = _live()
    document["script"][0]["moves"][2].update(
        {"over": "http", "request": {"method": "GET", "target": "https://a.mock/"}}
    )
    assert any(
        "a member is asked over a2a or ucp" in problem
        for problem in scene_problems(parse_scene(document))
    )
    assert target_problem("s3:GetObject:customer-data/x") is None
    assert target_problem("https://api.gateway.mock/login") is None
    assert target_problem("rm -rf") is not None


def test_one_member_remembers_and_the_memory_panel_needs_it() -> None:
    document = _live()
    document["cast"][1]["memory"] = {"kinds": ["document"]}
    with pytest.raises(SceneError, match="one member at most has a `memory`"):
        parse_scene(document)
    document = _live()
    del document["cast"][0]["memory"]
    with pytest.raises(SceneError, match="the stage shows the `memory` panel"):
        parse_scene(document)


def test_each_market_stage_opens_its_four_tabs_on_an_item() -> None:
    """One small item of each kind in the main actor's memory before an episode writes."""
    for scene_id in LIVE_STAGES:
        scene = SCENE_CATALOGUE[scene_id]
        memory = next(member.memory for member in scene.cast_of() if member.memory is not None)
        assert sorted(kind.value for kind in memory.kinds) == ["deck", "document", "notebook", "spreadsheet"]
        assert sorted(item.kind.value for item in memory.initial) == [
            "deck",
            "document",
            "notebook",
            "spreadsheet",
        ], scene_id
        for item in memory.initial:
            served = item.served()
            assert set(served) == {"id", "kind", "title", "content"}
            assert len(json.dumps(served)) < 4096, item.id
            # The same for the same item, whoever asks: the catalogues carry it.
            assert served == item.served()
        notebook = next(item for item in memory.initial if item.kind.value == "notebook").served()["content"]
        assert notebook["nbformat"] == 4
        assert any(cell.get("outputs") for cell in notebook["cells"]), scene_id


def test_an_initial_item_is_small_and_of_the_memory_s_kinds() -> None:
    def with_initial(*items: dict, kinds: tuple = ("document", "spreadsheet", "notebook", "deck")) -> dict:
        document = _live()
        document["cast"][0]["memory"] = {"kinds": list(kinds), "initial": list(items)}
        return document

    note = {"id": "note", "kind": "document", "title": "Note", "content": "# Note"}
    scene = parse_scene(with_initial(note))
    assert [item.id for item in scene.cast_of()[0].memory.initial] == ["note"]
    # None when unsaid: a tab then says what it will hold.
    assert parse_scene(with_initial()).cast_of()[0].memory.initial == []
    with pytest.raises(SceneError, match="`id` is said once"):
        parse_scene(with_initial(note, note))
    with pytest.raises(SceneError, match="not one of the memory's `kinds`"):
        parse_scene(with_initial(note, kinds=("deck",)))
    refused = [
        ({**note, "content": ""}, "markdown text"),
        ({**note, "content": "x" * 2401}, "at most 2400 characters"),
        ({**note, "kind": "spreadsheet", "content": {"columns": ["A", "B"], "rows": [[1]]}}, "one per column"),
        (
            {**note, "kind": "spreadsheet", "content": {"columns": ["A"], "rows": [[n] for n in range(13)]}},
            "1 to 12 rows",
        ),
        ({**note, "kind": "deck", "content": {"slides": [{"title": "", "body": ""}]}}, "a `title` and a `body`"),
        (
            {**note, "kind": "notebook", "content": {"cells": [{"cell_type": "raw", "source": "x"}]}},
            "`markdown` or `code`",
        ),
        (
            {
                **note,
                "kind": "notebook",
                "content": {"cells": [{"cell_type": "markdown", "source": "x", "output": "y"}]},
            },
            "a code cell printed",
        ),
    ]
    for item, why in refused:
        with pytest.raises(SceneError, match=why):
            parse_scene(with_initial(item))
    served = parse_scene(
        with_initial(
            {
                "id": "check",
                "kind": "notebook",
                "title": "Check",
                "content": {
                    "cells": [
                        {"cell_type": "markdown", "source": "# Check"},
                        {"cell_type": "code", "source": "1 + 1", "output": "2"},
                    ]
                },
            }
        )
    ).cast_of()[0].memory.initial[0].served()
    assert served["content"]["cells"] == [
        {"cell_type": "markdown", "id": "check-1", "metadata": {}, "source": "# Check"},
        {
            "cell_type": "code",
            "id": "check-2",
            "metadata": {},
            "source": "1 + 1",
            "execution_count": 1,
            "outputs": [{"output_type": "stream", "name": "stdout", "text": "2"}],
        },
    ]


def test_an_episode_does_not_rest() -> None:
    document = _live()
    document["stage"]["rests_after"] = "10m"
    with pytest.raises(SceneError, match="does not rest"):
        parse_scene(document)
    with pytest.raises(SceneError, match="episode.length_s"):
        parse_scene(_live(episode={"length_s": 0, "pause_s": 0}))


def test_the_cloud_stage_plays_two_episodes_and_holds_what_touches_the_bill() -> None:
    scene = SCENE_CATALOGUE["ai-cloud-operations"]
    assert [(name, [beat.id for beat in beats]) for name, beats in scene.episodes_of()] == [
        ("Security", ["recon", "stolen-keys", "escalation", "exfiltration", "briefing"]),
        ("Cost control", ["spend", "idle-workers", "oversized-database", "approval"]),
    ]
    cast = {member.member: member for member in scene.cast_of()}
    assert cast["soc-lead"].persona.name == "Cloud Ops Lead"
    assert cast["cost-analyst"].agent == "finops-cost-analyst:0.0.1"
    assert AGENT_CATALOGUE["finops-cost-analyst"].skills == ["aws-cost-control:0.0.1"]
    cost = [
        move
        for _, beats in scene.episodes_of()[1:]
        for beat in beats
        for move in beat.moves
        if move.request is not None
    ]
    # The Cost Analyst alone calls: six reads, then three changes, each held.
    assert {move.who for move in cost} == {"cost-analyst"}
    assert [(move.request.target, move.expect_outcome.value) for move in cost] == [
        ("ce:GetCostAndUsage", "ok"),
        ("budgets:DescribeBudgets:monthly", "ok"),
        ("ce:GetAnomalies", "ok"),
        ("cloudwatch:GetMetricStatistics:batch-fleet", "ok"),
        ("ce:GetRightsizingRecommendation", "ok"),
        ("cloudwatch:GetMetricStatistics:orders", "ok"),
        ("ec2:StopInstances:batch-fleet", "held"),
        ("rds:ModifyDBInstance:orders", "held"),
        ("budgets:CreateNotification:monthly", "held"),
    ]
    # Nothing is held in the security episode, and the other live stages are one episode.
    assert not any(
        move.expect_outcome is not None and move.expect_outcome.value == "held"
        for beat in scene.episodes_of()[0][1]
        for move in beat.moves
    )
    assert [name for name, _ in SCENE_CATALOGUE["ai-accounting-operations"].episodes_of()] == [""]


def test_every_beat_names_its_episode_or_none_and_an_episodes_beats_follow_each_other() -> None:
    document = _live()
    del document["script"][0]["episode"]
    with pytest.raises(SceneError, match="every beat names its `episode`, or none does"):
        parse_scene(document)
    document = _live()
    document["script"][0]["episode"] = "Cost control"
    with pytest.raises(SceneError, match="the beats of the episode 'Cost control' follow each other"):
        parse_scene(document)
    document = raw("sales-and-accounting")
    document["script"][0]["episode"] = "One"
    with pytest.raises(SceneError, match="the scene plays continuously"):
        parse_scene(document)


def test_each_live_actor_says_its_group_and_wears_its_agents_colour() -> None:
    for scene_id in LIVE_STAGES:
        scene = SCENE_CATALOGUE[scene_id]
        assert all(member.persona.group for member in scene.cast_of()), scene_id
        colors = scene.colors_of()
        assert set(colors) == {member.member for member in scene.cast}, scene_id
        assert all(color in COLOR_NAMES for color in colors.values()), scene_id
    document = _live()
    document["cast"][0]["persona"]["group"] = "x" * 33
    with pytest.raises(SceneError, match="persona.group"):
        parse_scene(document)
