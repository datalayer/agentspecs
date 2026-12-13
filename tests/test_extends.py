# Copyright (c) 2025-2026 Datalayer, Inc.
# Distributed under the terms of the Modified BSD License.

"""An agent said over the agent it extends.

What a child and its parent both say under the same name is cumulative: a list
is the parent's entries and then the child's, each once, the child's replacing
the parent's for the same one in its place; a mapping merged by the same rule;
a scalar the child's, the parent's when it says nothing. One function,
`merge_onto`; `merge_spec` and `resolve_spec` apply it to a spec and its chain,
and `resolve_agent` to an Agentspec.
"""

from __future__ import annotations

from typing import Any, Dict

import pytest

from agentspecs.agents import (
    AgentError,
    current_agent_ref,
    dump_agent,
    get_agent,
    load_agents,
    parent_of,
    parse_agent,
    resolve_agent,
)
from agentspecs.compose import merge_onto, merge_spec, resolve_spec


def merge_app_onto_agent(agent: Dict[str, Any], app: Dict[str, Any]) -> Dict[str, Any]:
    """A child said over its parent, as plain data."""
    merged = merge_onto(dict(agent), dict(app))
    assert isinstance(merged, dict)
    return merged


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


def test_a_same_plugin_is_the_childs_in_place() -> None:
    agent = {
        "ui": [
            {"plugin": "books-header"},
            {"plugin": "page-sheet", "placement": "right", "tab": "Sheet"},
            {"plugin": "notices"},
        ]
    }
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
    assert merged["suggestions"] == [
        {"text": "Draft a deck"},
        {"text": "Present it"},
        {"text": "Print it"},
    ]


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


def test_scalars_are_the_childs_unless_it_says_nothing() -> None:
    agent = {
        "id": "deck-writer",
        "name": "Deck Writer",
        "model": "bedrock:a",
        "goal": "Decks",
        "enabled": False,
    }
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


def test_shapes_that_differ_are_the_childs() -> None:
    assert merge_onto({"email": "a@b.c"}, ["slack"]) == ["slack"]


def test_nothing_written_is_changed() -> None:
    agent = {"ui": [{"plugin": "books-header"}], "tags": ["a"]}
    app = {"ui": [{"plugin": "chat"}], "tags": ["b"]}
    merge_app_onto_agent(agent, app)
    assert agent == {"ui": [{"plugin": "books-header"}], "tags": ["a"]}
    assert app == {"ui": [{"plugin": "chat"}], "tags": ["b"]}


def test_deck_maker_over_the_deck_writer() -> None:
    written = get_agent("deck-maker")
    assert written is not None and written.extends == "deck-writer:0.0.1"
    parent = parent_of(written)
    assert parent is not None and parent["id"] == "deck-writer"
    flat = resolve_agent(written)
    # The Deck Writer lists no UI plugin: Deck Maker is drawn with its own.
    assert [choice.plugin for choice in flat.ui] == ["chat"]
    assert flat.tags == [
        "personal-assistant",
        "agent-worker",
        "decks",
        "presentations",
        "reactor",
        "example",
        "battle",
    ]
    assert flat.model == parent["model"]
    assert flat.id == "deck-maker" and flat.name == "Deck Maker"
    assert flat.emoji == written.emoji
    # Offered, though the agent it extends is not.
    assert parent["enabled"] is False and flat.enabled is True
    # Its system prompt is its parent's, then what it says over it.
    assert flat.system_prompt.startswith(str(parent["system_prompt"]).strip()[:40])
    assert flat.system_prompt.rstrip().endswith(written.system_prompt_append.strip()[-40:])
    assert flat.system_prompt_append == "" and flat.extends == ""
    # As written, unchanged.
    assert written.tags == ["example", "decks", "battle"] and written.model == ""


def test_an_agents_ui_adds_to_its_parents() -> None:
    written = get_agent("accounting")
    parent = parent_of(written)
    assert written is not None and parent is not None
    flat = resolve_agent(written)
    parents = [choice["plugin"] for choice in parent["ui"]]
    assert [choice.plugin for choice in flat.ui] == parents + [
        choice.plugin for choice in written.ui if choice.plugin not in parents
    ]
    assert flat.skills[: len(parent["skills"])] == parent["skills"]


def test_a_server_written_over_its_ref_replaces_it() -> None:
    written = get_agent("accounting")
    flat = resolve_agent(written)
    servers = [connection.server for connection in flat.mcp_servers]
    assert len(servers) == len(set(servers))
    odoo = flat.connection("odoo-accounting")
    assert odoo is not None and odoo.access.value == "read"


def test_its_own_suggestions_replace_its_parents() -> None:
    written = get_agent("accounting")
    assert written is not None and written.directives["suggestions"] == ["!replace"]
    flat = resolve_agent(written)
    assert [item.text for item in flat.suggestions] == [item.text for item in written.suggestions]
    # Written back first in its list.
    assert dump_agent(written)["suggestions"][0] == "!replace"


def test_an_agent_extends_another_under_its_own_frames() -> None:
    written = get_agent("bookkeeping-desk")
    assert written is not None and written.extends == "crawler:0.0.1"
    assert "web-research:0.0.1" in written.context
    parent = parent_of(written)
    assert parent is not None and parent["id"] == "crawler"
    assert resolve_agent(written).skills[: len(parent["skills"])] == parent["skills"]


def test_an_agent_that_extends_nothing_is_itself() -> None:
    agent = parse_agent({"id": "t", "name": "T", "system_prompt": "Hello"})
    assert parent_of(agent) is None
    assert resolve_agent(agent) is agent


def test_every_agent_of_the_catalogue_is_said_over_its_parent() -> None:
    for identity, written in load_agents().items():
        parent = parent_of(written)
        if parent is None:
            continue
        flat = resolve_agent(written)
        plugins = [choice.plugin for choice in flat.ui]
        assert len(plugins) == len(set(plugins)), identity
        if "!replace" in written.directives.get("ui", []):
            # Replaced, said so: its own UI alone.
            assert plugins == [choice.plugin for choice in written.ui], identity
        else:
            assert plugins[: len(parent.get("ui") or [])] == [
                choice["plugin"] for choice in parent.get("ui") or []
            ], identity
        assert flat.id == written.id and flat.kind == written.kind, identity


def test_the_same_object_is_known_whatever_the_order_of_its_keys() -> None:
    agent = {"suggestions": [{"text": "Present it", "emoji": "🎬"}]}
    app = {"suggestions": [{"emoji": "🎬", "text": "Present it"}]}
    assert merge_app_onto_agent(agent, app)["suggestions"] == [
        {"emoji": "🎬", "text": "Present it"}
    ]


def test_null_resets_what_the_agent_says() -> None:
    agent = {
        "memory": "mem0",
        "ui": [{"plugin": "books-header"}],
        "policy": {"shield": {"egress": ["*"]}, "kept": True},
    }
    app = {"memory": None, "ui": None, "policy": {"shield": None}}
    assert merge_app_onto_agent(agent, app) == {"policy": {"kept": True}}


def test_an_empty_list_adds_nothing() -> None:
    agent = {"ui": [{"plugin": "books-header"}], "skills": ["crawl:0.0.1"]}
    app = {"ui": [], "skills": []}
    assert merge_app_onto_agent(agent, app) == agent


def test_an_agent_keeps_null_apart_from_unsaid() -> None:
    agent = parse_agent(
        {"id": "m", "name": "M", "extends": "marketer:0.0.1", "memory": None, "ui": None}
    )
    assert agent.resets == ["memory", "ui"]
    assert agent.memory == "" and agent.ui == []
    # Written back as it was said.
    assert dump_agent(agent)["memory"] is None and dump_agent(agent)["ui"] is None
    assert parse_agent(dump_agent(agent)).resets == ["memory", "ui"]
    flat = resolve_agent(agent)
    assert flat.memory == "" and flat.ui == []
    unsaid = resolve_agent(parse_agent({"id": "m", "name": "M", "extends": "marketer:0.0.1"}))
    assert unsaid.memory == "mem0" and unsaid.ui


def test_memory_tags_protocols_and_empty_texts_are_inherited() -> None:
    written = get_agent("order-desk")
    parent = parent_of(written)
    assert written is not None and parent is not None
    flat = resolve_agent(written)
    assert written.memory == "" and flat.memory == parent["memory"] == "mem0"
    assert set(written.tags) <= set(flat.tags) and set(parent["tags"]) <= set(flat.tags)
    demo = get_agent("shopper-demo")
    shopper = parent_of(demo)
    assert demo is not None and shopper is not None
    assert resolve_agent(demo).protocols[: len(shopper["protocols"])] == shopper["protocols"]
    deck = get_agent("deck-maker")
    assert deck is not None and deck.presentation == ""
    writer = parent_of(deck)
    assert writer is not None
    assert resolve_agent(deck).presentation == (writer.get("presentation") or "").strip()


def test_a_public_demo_resets_its_parents_memory() -> None:
    for identity in (
        "marketer-demo",
        "shopper-demo",
        "terra-demo",
        "traveller-demo",
        "web-investigator-demo",
    ):
        written = get_agent(identity)
        assert written is not None and "memory" in written.resets, identity
        assert resolve_agent(written).memory == "", identity


def test_a_decision_is_said_over_its_parent_too() -> None:
    written = get_agent("data-quality")
    parent = parent_of(written)
    assert written is not None and parent is not None and written.kind.value == "decision"
    assert [c.plugin for c in resolve_agent(written).ui] == [c["plugin"] for c in parent["ui"]] + [
        "app-page"
    ]


def test_a_childs_lists_add_up_ui_included() -> None:
    parent = {
        "id": "p",
        "ui": [{"plugin": "books-header"}, {"plugin": "page-sheet", "tab": "Sheet"}],
        "skills": ["crawl:0.0.1"],
    }
    child = {
        "id": "c",
        "extends": "p",
        "ui": [{"plugin": "page-sheet", "placement": "left"}, {"plugin": "notices"}],
        "skills": ["pdf:0.0.1"],
    }
    resolved = resolve_spec(child, {"p": parent, "c": child}, {})
    assert resolved["ui"] == [
        {"plugin": "books-header"},
        {"plugin": "page-sheet", "placement": "left"},
        {"plugin": "notices"},
    ]
    assert resolved["skills"] == ["crawl:0.0.1", "pdf:0.0.1"]


def test_a_childs_markers_still_replace_and_remove() -> None:
    parent = {"ui": [{"plugin": "books-header"}, {"plugin": "notices"}], "tags": ["a", "b"]}
    assert merge_spec(parent, {"ui": ["!remove notices"]})["ui"] == [{"plugin": "books-header"}]
    assert merge_spec(parent, {"ui": ["!replace", {"plugin": "chat"}]})["ui"] == [
        {"plugin": "chat"}
    ]
    assert merge_spec(parent, {"tags": ["!remove a", "c"]})["tags"] == ["b", "c"]


def test_a_child_resets_with_null_and_merges_mappings() -> None:
    parent = {
        "memory": "mem0",
        "ui": [{"plugin": "x"}],
        "policy": {"shield": {"egress": ["a.com"]}, "kept": True},
        "description": "Parent",
    }
    merged = merge_spec(
        parent,
        {
            "memory": None,
            "ui": None,
            "policy": {"shield": {"egress": ["b.com"]}},
            "description": "",
        },
    )
    assert "memory" not in merged and "ui" not in merged
    assert merged["policy"] == {"shield": {"egress": ["a.com", "b.com"]}, "kept": True}
    assert merged["description"] == "Parent"


def test_a_ref_and_an_object_naming_the_same_server_are_one_entry() -> None:
    parent = {"mcp_servers": ["earthdata:0.0.1", "tavily:0.0.1"]}
    child = {"mcp_servers": [{"server": "earthdata:0.0.1", "access": "write"}]}
    assert merge_spec(parent, child)["mcp_servers"] == [
        {"server": "earthdata:0.0.1", "access": "write"},
        "tavily:0.0.1",
    ]


def test_system_prompt_append_needs_a_parent() -> None:
    with pytest.raises(AgentError, match="said over the agent it extends"):
        parse_agent({"id": "t", "name": "T", "system_prompt_append": "And more."})


def test_a_saved_spec_extends_the_catalogue_spec_of_its_own_id() -> None:
    parent = {"id": "accountant", "name": "Accountant", "system_prompt": "Reconcile."}
    saved = {"id": "accountant", "extends": "accountant", "name": "My accountant"}
    resolved = resolve_spec(saved, {"accountant": parent}, {})
    assert resolved["name"] == "My accountant"
    assert resolved["system_prompt"] == "Reconcile."


def test_a_catalogue_spec_extending_itself_is_a_cycle() -> None:
    looped = {"id": "a", "extends": "b"}
    other = {"id": "b", "extends": "a"}
    with pytest.raises(Exception, match="Circular spec inheritance"):
        resolve_spec(looped, {"a": looped, "b": other}, {})


def test_a_list_inside_a_block_is_still_cumulative() -> None:
    parent = {"evals": {"ready_at": 0.9, "cases": [{"ask": "a"}, {"ask": "b"}]}}
    child = {"evals": {"cases": [{"ask": "c"}]}, "record": {"include": ["outputs"]}}
    merged = merge_spec({**parent, "record": {"include": ["conversations"]}}, child)
    assert merged["evals"] == {"ready_at": 0.9, "cases": [{"ask": "a"}, {"ask": "b"}, {"ask": "c"}]}
    assert merged["record"]["include"] == ["conversations", "outputs"]


def test_a_list_inside_a_block_is_replaced_or_trimmed_by_its_markers() -> None:
    parent = {
        "evals": {"ready_at": 0.9, "cases": [{"ask": "a"}, {"ask": "b"}]},
        "record": {"keep_for": "1_years", "include": ["conversations", "outputs", "approvals"]},
    }
    child = {
        "evals": {"cases": ["!replace", {"ask": "c"}]},
        "record": {"include": ["!remove approvals"]},
    }
    merged = merge_spec(parent, child)
    assert merged["evals"] == {"ready_at": 0.9, "cases": [{"ask": "c"}]}
    assert merged["record"] == {"keep_for": "1_years", "include": ["conversations", "outputs"]}
    # A marker said where the parent says nothing is consumed, not kept.
    assert merge_spec({}, child)["evals"] == {"cases": [{"ask": "c"}]}


def test_an_agent_replaces_its_parents_tests_record_and_ui() -> None:
    agent = parse_agent(
        {
            "id": "d",
            "name": "D",
            "extends": "clouder:0.0.2",
            "ui": ["!replace", {"plugin": "chat"}],
            "evals": {"cases": ["!replace", {"ask": "Hello?", "expect": "It greets."}]},
            "record": {"include": ["!replace", "conversations"]},
        }
    )
    assert agent.directives == {
        "ui": ["!replace"],
        "evals.cases": ["!replace"],
        "record.include": ["!replace"],
    }
    flat = resolve_agent(agent)
    assert [choice.plugin for choice in flat.ui] == ["chat"]
    assert [case.ask for case in flat.evals.cases] == ["Hello?"]
    assert flat.evals.ready_at == 0.9  # the rest of the block inherited
    assert [item.value for item in flat.record.include] == ["conversations"]
    # Written back where it was said, first in its list.
    dumped = dump_agent(agent)
    assert dumped["evals"]["cases"][0] == "!replace"
    assert dumped["record"]["include"] == ["!replace", "conversations"]
    assert parse_agent(dumped).directives == agent.directives


def test_the_public_demos_keep_only_their_own_tests_record_and_ui() -> None:
    for identity in ("clouder-demo", "marketer-demo"):
        written = get_agent(identity)
        assert written is not None
        flat = resolve_agent(written)
        assert [case.ask for case in flat.evals.cases] == [
            case.ask for case in written.evals.cases
        ], identity
        assert [item.value for item in flat.record.include] == ["conversations"], identity
        assert [choice.plugin for choice in flat.ui] == [choice.plugin for choice in written.ui], (
            identity
        )
    clouder = resolve_agent(get_agent("clouder-demo"))
    assert not any(case.ask.startswith("Scan the account") for case in clouder.evals.cases)
    assert not {"page-layout", "app-page", "canvas-blocks"} & {c.plugin for c in clouder.ui}


# -- a former id -----------------------------------------------------------------------------


def test_a_former_id_resolves_to_the_agent_it_is_now() -> None:
    assert current_agent_ref("cog-customer-interviewer:0.0.9") == "customer-interviewer:0.0.1"
    # A Cog is the agent it extended.
    assert current_agent_ref("cog-crawler") == "crawler:0.0.1"
    # An agent of the catalogue is itself, as given.
    assert current_agent_ref("clouder:0.0.1") == "clouder:0.0.1"
    found = get_agent("cog-crawler:0.0.9")
    assert found is not None and found.id == "crawler"


def test_a_stored_spec_extending_a_former_id_is_said_over_the_agent_it_is_now() -> None:
    stored = parse_agent({"id": "my-crawler", "name": "Mine", "extends": "cog-crawler:0.0.9"})
    flat = resolve_agent(stored)
    current = resolve_agent(get_agent("crawler"))
    assert flat.runtime_engine == current.runtime_engine
    assert parent_of(stored) is not None and parent_of(stored)["id"] == "crawler"


def test_an_unknown_id_is_refused() -> None:
    with pytest.raises(AgentError, match="no agent 'nobody-ever'.*renamed_from_apps.json"):
        current_agent_ref("nobody-ever:0.0.1")
    stored = parse_agent({"id": "mine", "name": "Mine", "extends": "nobody-ever:0.0.1"})
    with pytest.raises(AgentError, match="mine extends nobody-ever:0.0.1: There is no agent"):
        resolve_agent(stored)
    with pytest.raises(AgentError, match="no agent 'nobody-ever'"):
        parent_of(stored)
    assert get_agent("nobody-ever") is None


def test_the_web_investigator_demo_needs_no_github_token() -> None:
    """The demo account holds no GitHub token: the Web Investigator Demo drops the github skill its
    agent inherits from the crawler, and keeps its agent's one server, Tavily."""
    written = get_agent("web-investigator-demo")
    assert written is not None and written.name == "Web Investigator Demo"
    parent = parent_of(written)
    assert parent is not None and parent["id"] == "web-investigator"
    flat = resolve_agent(written)
    assert not [s for s in flat.skills if str(s).startswith("github")]
    assert "events:0.0.1" in flat.skills
    assert [m.server for m in flat.mcp_servers] == ["tavily:0.0.1"]
    assert flat.memory == ""


def test_a_model_id_is_one_identity_and_a_version_is_not() -> None:
    """Two models of one provider are two entries: only digits and dots after the
    colon are a version, which the dots of a model's id are not."""
    from agentspecs.compose import merge_lists

    sonnet = "bedrock:us.anthropic.claude-sonnet-4-6"
    haiku = "bedrock:us.anthropic.claude-haiku-5-5"
    assert merge_lists([sonnet, "alibaba:qwen-max"], [haiku]) == [sonnet, "alibaba:qwen-max", haiku]
    assert merge_lists(["events:0.0.1"], ["events:0.0.2"]) == ["events:0.0.2"]
    assert merge_lists([sonnet, haiku], [f"!remove {sonnet}"]) == [haiku]
