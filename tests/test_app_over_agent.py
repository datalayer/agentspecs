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
from agentspecs.compose import merge_app_onto_agent, merge_onto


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
    app = {"id": "deck-maker", "name": "Deck Maker", "model": "", "goal": None, "enabled": True}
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
