# Copyright (c) 2025-2026 Datalayer, Inc.
# Distributed under the terms of the Modified BSD License.

"""An application said over its agent (the user, 29 November 2026).

What an application and its agent both say under the same name is cumulative:
a list is the agent's entries and then the application's, each once, the
application's replacing the agent's for the same one in its place; a mapping
merged by the same rule; a scalar the application's, the agent's when it says
nothing. One function, `merge_app_onto_agent`; `effective_app` applies it to
an Appspec.
"""

from __future__ import annotations

from typing import Any, Dict

from agentspecs.apps import (
    effective_app,
    get_app,
    load_apps,
    parse_app,
    resolved_agent_of,
)
from agentspecs.compose import merge_app_onto_agent, merge_onto, merge_spec, resolve_spec


def _plugins(spec: Dict[str, Any]) -> list:
    return [choice["plugin"] for choice in spec["ui"]]


def test_ui_plugins_are_summed_agents_first() -> None:
    agent = {"ui": [{"plugin": "books-header"}, {"plugin": "page-sheet", "placement": "right"}]}
    app = {"ui": [{"plugin": "chat"}, {"plugin": "a2ui-surface", "renderer": "a2ui"}]}
    merged = merge_app_onto_agent(agent, app)
    assert merged["ui"] == [
        {"plugin": "books-header"},
        {"plugin": "page-sheet", "placement": "right"},
        {"plugin": "chat"},
        {"plugin": "a2ui-surface", "renderer": "a2ui"},
    ]


def test_a_same_plugin_is_the_applications_in_place() -> None:
    agent = {"ui": [{"plugin": "books-header"}, {"plugin": "page-sheet", "placement": "right", "tab": "Sheet"}, {"plugin": "notices"}]}
    app = {"ui": [{"plugin": "chat"}, {"plugin": "page-sheet", "placement": "left"}]}
    merged = merge_app_onto_agent(agent, app)
    # Replaced whole, where the agent's stood: the agent's `tab` is not carried.
    assert merged["ui"] == [
        {"plugin": "books-header"},
        {"plugin": "page-sheet", "placement": "left"},
        {"plugin": "notices"},
        {"plugin": "chat"},
    ]


def test_references_are_summed_and_known_without_their_version() -> None:
    agent = {
        "skills": ["crawl:0.0.1", "pdf:0.0.1"],
        "backend_tools": ["runtime-echo:0.0.1"],
        "frontend_tools": ["decks:0.0.1"],
        "mcp_servers": ["github:0.0.1"],
        "tags": ["decks", "reactor"],
    }
    app = {
        "skills": ["pdf:0.0.2", "events:0.0.1"],
        "backend_tools": ["runtime-echo:0.0.1", "show-basket:0.0.1"],
        "frontend_tools": ["decks:0.0.1", "sheets:0.0.1"],
        "mcp_servers": ["slack:0.0.1"],
        "tags": ["example", "decks"],
    }
    merged = merge_app_onto_agent(agent, app)
    assert merged["skills"] == ["crawl:0.0.1", "pdf:0.0.2", "events:0.0.1"]
    assert merged["backend_tools"] == ["runtime-echo:0.0.1", "show-basket:0.0.1"]
    assert merged["frontend_tools"] == ["decks:0.0.1", "sheets:0.0.1"]
    assert merged["mcp_servers"] == ["github:0.0.1", "slack:0.0.1"]
    assert merged["tags"] == ["decks", "reactor", "example"]


def test_suggestions_are_summed_each_once() -> None:
    agent = {"suggestions": [{"text": "Draft a deck"}, {"text": "Present it"}]}
    app = {"suggestions": [{"text": "Present it"}, {"text": "Print it"}]}
    merged = merge_app_onto_agent(agent, app)
    # No identity key: the same object is the same suggestion.
    assert merged["suggestions"] == [{"text": "Draft a deck"}, {"text": "Present it"}, {"text": "Print it"}]


def test_objects_are_known_by_id_then_name() -> None:
    agent = {"subagents": [{"id": "a", "model": "x"}, {"name": "b", "model": "y"}]}
    app = {"subagents": [{"name": "b", "model": "z"}, {"id": "c"}]}
    assert merge_app_onto_agent(agent, app)["subagents"] == [
        {"id": "a", "model": "x"},
        {"name": "b", "model": "z"},
        {"id": "c"},
    ]


def test_mappings_merge_by_the_same_rule() -> None:
    agent = {"policy": {"shield": {"egress": ["api.example.com"], "mode": "strict"}, "kept": True}}
    app = {"policy": {"shield": {"egress": ["*.example.org"], "mode": "audit"}}}
    assert merge_app_onto_agent(agent, app)["policy"] == {
        "shield": {"egress": ["api.example.com", "*.example.org"], "mode": "audit"},
        "kept": True,
    }


def test_scalars_are_the_applications_unless_it_says_nothing() -> None:
    agent = {"id": "deck-writer", "name": "Deck Writer", "model": "bedrock:a", "goal": "Decks", "enabled": False}
    app = {"id": "deck-maker", "name": "Deck Maker", "model": "", "goal": "  ", "enabled": True}
    merged = merge_app_onto_agent(agent, app)
    assert merged["id"] == "deck-maker"
    assert merged["name"] == "Deck Maker"
    assert merged["model"] == "bedrock:a"
    assert merged["goal"] == "Decks"
    # A boolean always says something.
    assert merged["enabled"] is True
    assert merge_app_onto_agent({"enabled": True}, {"enabled": False})["enabled"] is False


def test_what_only_one_says_is_kept() -> None:
    merged = merge_app_onto_agent({"frontend_tools": ["decks:0.0.1"]}, {"kind": "chat"})
    assert merged == {"frontend_tools": ["decks:0.0.1"], "kind": "chat"}


def test_shapes_that_differ_are_the_applications() -> None:
    # An agent's notifications are a mapping of channels, an application's a list of names.
    assert merge_onto({"email": "a@b.c"}, ["slack"]) == ["slack"]


def test_nothing_written_is_changed() -> None:
    agent = {"ui": [{"plugin": "books-header"}], "tags": ["a"]}
    app = {"ui": [{"plugin": "chat"}], "tags": ["b"]}
    merge_app_onto_agent(agent, app)
    assert agent == {"ui": [{"plugin": "books-header"}], "tags": ["a"]}
    assert app == {"ui": [{"plugin": "chat"}], "tags": ["b"]}


def test_deck_maker_over_the_deck_writer() -> None:
    app = get_app("deck-maker")
    assert app is not None
    agent = resolved_agent_of(app)
    assert agent is not None and agent["id"] == "deck-writer"
    effective = effective_app(app)
    # The Deck Writer lists no UI plugin: Deck Maker is drawn with its own.
    assert [choice.plugin for choice in effective.ui] == ["chat"]
    assert effective.tags == ["personal-assistant", "agent-worker", "decks", "presentations", "reactor", "example", "battle"]
    assert effective.model == agent["model"]
    assert effective.id == "deck-maker" and effective.name == "Deck Maker"
    assert effective.emoji == app.emoji
    # Offered, though its agent is not listed on its own.
    assert agent["enabled"] is False and effective.enabled is True
    # As written, unchanged.
    assert app.tags == ["example", "decks", "battle"] and app.model == ""


def test_deck_maker_with_its_agents_ui() -> None:
    app = get_app("deck-maker")
    assert app is not None
    agent = dict(resolved_agent_of(app) or {})
    agent["ui"] = [{"plugin": "page-deck"}, {"plugin": "chat", "placement": "message"}]
    effective = effective_app(app, agent)
    assert [choice.plugin for choice in effective.ui] == ["page-deck", "chat"]
    # Deck Maker's `chat` replaced the agent's, where the agent's stood.
    assert effective.ui[1].placement is None


def test_an_applications_ui_adds_to_its_agents() -> None:
    app = get_app("accounting")
    agent = resolved_agent_of(app)
    assert app is not None and agent is not None
    effective = effective_app(app)
    agents = [choice["plugin"] for choice in agent["ui"]]
    assert [choice.plugin for choice in effective.ui] == agents + [
        choice.plugin for choice in app.ui if choice.plugin not in agents
    ]
    assert effective.skills[: len(agent["skills"])] == agent["skills"]


def test_a_cog_is_resolved_before_the_application_is_said_over_it() -> None:
    app = get_app("bookkeeping-desk")
    assert app is not None
    agent = resolved_agent_of(app)
    assert agent is not None and agent["id"] == "cog-crawler"
    # What the Cog takes from the agent it extends.
    assert agent.get("skills")
    assert effective_app(app).skills[: len(agent["skills"])] == agent["skills"]


def test_an_application_run_by_a_team_is_as_written() -> None:
    app = parse_app({"id": "t", "name": "T", "kind": "chat", "team": "some-team:0.0.1"})
    assert resolved_agent_of(app) is None
    assert effective_app(app) is app


def test_every_application_of_the_catalogue_is_said_over_its_agent() -> None:
    for identity, app in load_apps().items():
        effective = effective_app(app)
        agent = resolved_agent_of(app)
        if agent is None:
            continue
        plugins = [choice.plugin for choice in effective.ui]
        assert len(plugins) == len(set(plugins)), identity
        assert plugins[: len(agent.get("ui") or [])] == [choice["plugin"] for choice in agent.get("ui") or []], identity
        assert effective.id == app.id and effective.kind == app.kind, identity


def test_the_same_object_is_known_whatever_the_order_of_its_keys() -> None:
    agent = {"suggestions": [{"text": "Present it", "emoji": "🎬"}]}
    app = {"suggestions": [{"emoji": "🎬", "text": "Present it"}]}
    assert merge_app_onto_agent(agent, app)["suggestions"] == [{"emoji": "🎬", "text": "Present it"}]


def test_null_resets_what_the_agent_says() -> None:
    agent = {"memory": "mem0", "ui": [{"plugin": "books-header"}], "policy": {"shield": {"egress": ["*"]}, "kept": True}}
    app = {"memory": None, "ui": None, "policy": {"shield": None}}
    assert merge_app_onto_agent(agent, app) == {"policy": {"kept": True}}


def test_an_empty_list_adds_nothing() -> None:
    agent = {"ui": [{"plugin": "books-header"}], "skills": ["crawl:0.0.1"]}
    app = {"ui": [], "skills": []}
    assert merge_app_onto_agent(agent, app) == agent


def test_an_appspec_keeps_null_apart_from_unsaid() -> None:
    app = parse_app({"id": "m", "name": "M", "kind": "chat", "agent": "marketer:0.0.1", "memory": None, "ui": None})
    assert app.resets == ["memory", "ui"]
    assert app.memory == "" and app.ui == []
    # Written back as it was said.
    from agentspecs.apps import dump_app

    assert dump_app(app)["memory"] is None and dump_app(app)["ui"] is None
    assert parse_app(dump_app(app)).resets == ["memory", "ui"]
    effective = effective_app(app)
    assert effective.memory == "" and effective.ui == []
    unsaid = effective_app(parse_app({"id": "m", "name": "M", "kind": "chat", "agent": "marketer:0.0.1"}))
    assert unsaid.memory == "mem0" and unsaid.ui


def test_memory_tags_protocols_and_empty_texts_are_inherited() -> None:
    app = get_app("shopper")
    agent = resolved_agent_of(app)
    assert app is not None and agent is not None
    effective = effective_app(app)
    assert app.memory == "" and effective.memory == agent["memory"] == "mem0"
    assert effective.protocols[: len(agent["protocols"])] == agent["protocols"]
    assert set(app.tags) <= set(effective.tags) and set(agent["tags"]) <= set(effective.tags)
    deck = get_app("deck-maker")
    assert deck is not None and deck.presentation == ""
    writer = resolved_agent_of(deck)
    assert writer is not None
    assert effective_app(deck).presentation == (writer.get("presentation") or "").strip()


def test_a_public_demo_resets_its_agents_memory() -> None:
    for identity in ("marketer-anonymous-shared", "shopper-anonymous-shared", "terra-anonymous-shared", "traveller-anonymous-shared"):
        app = get_app(identity)
        assert app is not None and "memory" in app.resets, identity
        assert effective_app(app).memory == "", identity


def test_a_decision_is_said_over_its_agent_too() -> None:
    app = get_app("data-quality")
    agent = resolved_agent_of(app)
    assert app is not None and agent is not None and app.kind.value == "decision"
    assert [c.plugin for c in effective_app(app).ui] == [c["plugin"] for c in agent["ui"]] + ["app-page"]


def test_a_childs_lists_add_up_ui_included() -> None:
    parent = {"id": "p", "ui": [{"plugin": "books-header"}, {"plugin": "page-sheet", "tab": "Sheet"}], "skills": ["crawl:0.0.1"]}
    child = {"id": "c", "extends": "p", "ui": [{"plugin": "page-sheet", "placement": "left"}, {"plugin": "notices"}], "skills": ["pdf:0.0.1"]}
    resolved = resolve_spec(child, {"p": parent, "c": child}, {})
    assert resolved["ui"] == [{"plugin": "books-header"}, {"plugin": "page-sheet", "placement": "left"}, {"plugin": "notices"}]
    assert resolved["skills"] == ["crawl:0.0.1", "pdf:0.0.1"]


def test_a_childs_markers_still_replace_and_remove() -> None:
    parent = {"ui": [{"plugin": "books-header"}, {"plugin": "notices"}], "tags": ["a", "b"]}
    assert merge_spec(parent, {"ui": ["!remove notices"]})["ui"] == [{"plugin": "books-header"}]
    assert merge_spec(parent, {"ui": ["!replace", {"plugin": "chat"}]})["ui"] == [{"plugin": "chat"}]
    assert merge_spec(parent, {"tags": ["!remove a", "c"]})["tags"] == ["b", "c"]


def test_a_child_resets_with_null_and_merges_mappings() -> None:
    parent = {"memory": "mem0", "ui": [{"plugin": "x"}], "policy": {"shield": {"egress": ["a.com"]}, "kept": True}, "description": "Parent"}
    merged = merge_spec(parent, {"memory": None, "ui": None, "policy": {"shield": {"egress": ["b.com"]}}, "description": ""})
    assert "memory" not in merged and "ui" not in merged
    assert merged["policy"] == {"shield": {"egress": ["a.com", "b.com"]}, "kept": True}
    assert merged["description"] == "Parent"


def test_a_cog_adds_its_ui_to_its_agents() -> None:
    from agentspecs.cogs import get_resolved_cog

    cog = get_resolved_cog("cog-customer-interviewer")
    assert cog is not None
    plugins = [choice["plugin"] for choice in cog.get("ui") or []]
    assert len(plugins) == len(set(plugins))
