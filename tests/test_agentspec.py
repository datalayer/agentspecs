# Copyright (c) 2025-2026 Datalayer, Inc.
#
# BSD 3-Clause License

"""Agents and action classes: the catalogue loads, and what each promises is checked.

A rule is written in a person's words and enforced on what a tool does. Every
sentence of that — the classes, the four behaviours, what an unknown tool is
taken for, what an agent reaches — is a check here.
"""

from __future__ import annotations

import json
import pathlib
import re
from pathlib import Path

import pytest
import yaml

import agentspecs.agents
from agentspecs.actions import (
    ACTING,
    MAX_SAFE_INTEGER,
    ActionClass,
    ActionError,
    classes_from,
    classes_of,
    forwards_outside,
    is_comparable,
    is_pattern,
    is_read_only,
    matches,
    server_actions_problems,
    server_specs,
    server_tool_classes,
    server_tool_conditions,
    server_tool_signs,
    split_ref,
    tool_classes,
    tool_specs,
)
from agentspecs.agents import (
    AGENT_CATALOGUE,
    AGENT_SCHEMA,
    ASSISTANT_AVATAR_ID,
    DEFAULT_AVATAR_MODEL_URL,
    DEFAULT_BEHAVIOURS,
    MAX_UPLOAD_MB,
    SCHEMA_PATH,
    Access,
    ActsAs,
    AgentError,
    AgentKind,
    AgentSpec,
    BalloonDisplay,
    Behaviour,
    Layout,
    PapSignIn,
    ThemeMode,
    ThemeVariant,
    agent_problems,
    agent_setup,
    behaviour_for,
    command_prompt,
    dump_agent,
    get_agent,
    json_schema,
    list_agents,
    load_agents,
    parse_agent,
    press_problems,
    resolve_agent,
    schema_text,
    strictest,
    tool_behaviours,
    tool_escalations,
    upload_kind_takes,
)

AGENTS_DIR = pathlib.Path(__file__).parent.parent / "agentspecs" / "agents"

#: The agents that say an interface, with rules and tests: the examples this file holds to account.
APPS = {
    identity: spec
    for identity, spec in AGENT_CATALOGUE.items()
    if "interface" in spec.model_fields_set
}
WITH_INTERFACE = set(APPS)


def agent(**changes: object) -> AgentSpec:
    """A small chat agent, with what a test changes."""
    data: dict = {
        "id": "desk",
        "name": "Desk",
        "kind": "chat",
        "extends": "crawler:0.0.1",
        # What it reaches is what it names, not what the agent it extends reaches.
        "mcp_servers": ["!replace", {"server": "google-workspace:0.0.1", "access": "write"}],
    }
    data.update(changes)
    return parse_agent(data)


# --- action classes ----------------------------------------------------------------------


def test_every_tool_of_the_catalogue_has_a_class() -> None:
    unclassed = [identity for identity, tool in tool_specs().items() if not tool_classes(tool)]
    assert unclassed == []


def test_every_server_says_what_its_tools_do_or_that_nobody_looked() -> None:
    problems = [
        problem for server in server_specs().values() for problem in server_actions_problems(server)
    ]
    assert problems == []
    for identity, server in server_specs().items():
        actions = server["actions"]
        # A server that was not checked classes nothing: it does not guess.
        assert bool(actions.get("checked")) == bool(actions.get("tools")), identity


def test_a_server_that_was_checked_classes_every_tool_it_names() -> None:
    for identity, server in server_specs().items():
        for name in server["actions"].get("tools") or {}:
            assert server_tool_classes(server, name), f"{identity}.{name}"


def test_a_tool_reference_is_a_server_and_a_tool_or_a_tool_alone() -> None:
    assert split_ref("tavily.tavily_search") == ("tavily", "tavily_search")
    assert split_ref("google-workspace:0.0.1.send_gmail_message") == (
        "google-workspace",
        "send_gmail_message",
    )
    assert split_ref("runtime-send-mail") == (None, "runtime-send-mail")
    assert split_ref("runtime-send-mail:0.0.1") == (None, "runtime-send-mail")


def test_classes_are_read_by_reference() -> None:
    assert classes_of("tavily.tavily_search") == (ActionClass.READ,)
    assert classes_of("google-workspace.send_gmail_message") == (ActionClass.SEND,)
    assert classes_of("runtime-send-mail:0.0.1") == (ActionClass.SEND,)
    # A pattern answers for the tools it matches.
    assert classes_of("chart.generate_pie_chart") == (ActionClass.READ,)


def test_a_tool_that_does_several_things_carries_each() -> None:
    # An event is created, and its guests are invited: both, at once.
    assert set(classes_of("google-workspace.manage_event", {"action": "create"})) == {
        ActionClass.WRITE,
        ActionClass.SEND,
    }
    assert set(classes_of("google-workspace.manage_drive_access")) == {
        ActionClass.PUBLISH,
        ActionClass.SEND,
        ActionClass.DELETE,
    }


def test_what_a_tool_does_can_depend_on_what_it_is_asked() -> None:
    label = "google-workspace.modify_gmail_message_labels"
    # Archiving is a write; the same tool trashes when the label is TRASH.
    assert classes_of(label, {"remove_label_ids": ["INBOX"]}) == (ActionClass.WRITE,)
    assert classes_of(label, {"add_label_ids": ["STARRED"]}) == (ActionClass.WRITE,)
    assert classes_of(label, {"add_label_ids": ["STARRED", "trash"]}) == (
        ActionClass.WRITE,
        ActionClass.DELETE,
    )
    # Nobody said what it is asked: everything it can do.
    assert classes_of(label) == (ActionClass.WRITE, ActionClass.DELETE)
    assert classes_of(label, {}) == (ActionClass.WRITE,)
    manage = "google-workspace.manage_gmail_label"
    assert classes_of(manage, {"action": "create"}) == (ActionClass.WRITE,)
    assert classes_of(manage, {"action": "delete"}) == (ActionClass.WRITE, ActionClass.DELETE)
    drive = "google-workspace.update_drive_file"
    assert classes_of(drive, {"trashed": True}) == (ActionClass.WRITE, ActionClass.DELETE)
    assert classes_of(drive, {"trashed": False}) == (ActionClass.WRITE,)
    # True is not 1: an argument is compared as what it is.
    assert classes_of(drive, {"trashed": 1}) == (ActionClass.WRITE,)


def test_a_condition_is_read_or_refused() -> None:
    server = {
        "id": "s",
        "actions": {
            "tools": {
                "manage": {
                    "class": "write",
                    "when": [
                        {"argument": "action", "equals": ["delete", "clear"], "class": "delete"}
                    ],
                }
            }
        },
    }
    assert server_tool_classes(server, "manage", {"action": "clear"}) == (
        ActionClass.WRITE,
        ActionClass.DELETE,
    )
    assert server_tool_classes(server, "manage", {"other": "delete"}) == (ActionClass.WRITE,)
    assert [condition.as_data() for condition in server_tool_conditions(server, "manage")] == [
        {"argument": "action", "classes": ["delete"], "equals": ["delete", "clear"]}
    ]
    for wrong in (
        {"class": "write", "when": [{"argument": "action", "class": "delete"}]},
        {
            "class": "write",
            "when": [{"argument": "action", "equals": "x", "includes": ["x"], "class": "delete"}],
        },
        {"class": "write", "when": [{"equals": "x", "class": "delete"}]},
        {"class": "write", "unless": []},
        # An argument is compared with a word, a number, true or false: not with a list or a mapping.
        {
            "class": "write",
            "when": [{"argument": "mode", "equals": [{"kind": "delete"}], "class": "delete"}],
        },
        {
            "class": "write",
            "when": [{"argument": "ids", "includes": [["TRASH"]], "class": "delete"}],
        },
    ):
        assert server_actions_problems({"id": "s", "actions": {"tools": {"manage": wrong}}}) != []


def test_a_tool_that_sends_says_which_argument_carries_its_words() -> None:
    """What it sends is signed, in the argument its spec names."""
    servers = server_specs()
    assert server_tool_signs(servers["google-workspace"], "send_gmail_message") == "body"
    assert server_tool_signs(servers["google-workspace"], "draft_gmail_message") == "body"
    assert server_tool_signs(servers["google-workspace"], "send_message") == "message_text"
    assert server_tool_signs(servers["slack"], "slack_post_message") == "text"
    assert server_tool_signs(servers["slack"], "slack_reply_to_thread") == "text"
    # What reads, and what says nothing, signs nothing.
    assert server_tool_signs(servers["google-workspace"], "search_gmail_messages") == ""
    assert server_tool_signs(servers["slack"], "slack_add_reaction") == ""
    assert server_tool_signs(servers["slack"], "no_such_tool") == ""
    # Signing does not change what it does.
    assert classes_of("google-workspace.send_gmail_message", {}) == (ActionClass.SEND,)
    server = {"id": "s", "actions": {"tools": {"post_*": {"class": "send", "signs": "text"}}}}
    assert server_tool_signs(server, "post_note") == "text"
    assert server_tool_classes(server, "post_note", {}) == (ActionClass.SEND,)
    assert server_actions_problems(server) == []
    for wrong in (
        {"class": "read", "signs": "text"},
        {"class": "send", "signs": ""},
        {"class": "send", "signs": ["text"]},
        {"class": "send", "signs": "a.b"},
        {"class": "send", "sign": "text"},
    ):
        assert server_actions_problems({"id": "s", "actions": {"tools": {"post": wrong}}}) != []


def test_an_unknown_tool_has_no_class_and_is_never_a_reader() -> None:
    assert classes_of("github.create_issue") == ()
    assert classes_of("google-workspace.a_tool_added_tomorrow") == ()
    assert classes_of("no-such-server.anything") == ()
    assert not is_read_only(())
    assert is_read_only((ActionClass.READ,))
    assert not is_read_only((ActionClass.READ, ActionClass.WRITE))


def test_an_exact_name_wins_over_a_pattern_and_a_default_answers_the_rest() -> None:
    server = {
        "id": "s",
        "actions": {"default": "write", "tools": {"get_*": "read", "get_and_delete": "delete"}},
    }
    assert server_tool_classes(server, "get_thing") == (ActionClass.READ,)
    assert server_tool_classes(server, "get_and_delete") == (ActionClass.DELETE,)
    assert server_tool_classes(server, "other") == (ActionClass.WRITE,)


def test_a_pattern_means_the_same_wherever_it_is_read() -> None:
    assert matches("search_gmail_messages", "*gmail*")
    assert not matches("search_drive_files", "*gmail*")
    assert matches("get_a", "get_?") and not matches("get_ab", "get_?")
    # Nothing but `*` and `?` is special: a dot, a bracket and a brace are themselves.
    assert matches("a.b", "a.b") and not matches("axb", "a.b")
    assert matches("a[1]", "a[1]") and not matches("a1", "a[1]")
    assert matches("a[!b]c", "a[!b]c") and not matches("axc", "a[!b]c")
    assert matches("[", "[") and matches("a{b}", "a{b}")
    # Case counts.
    assert not matches("Search", "search")
    assert is_pattern("generate_*") and is_pattern("get_?")
    assert not is_pattern("a[1]") and not is_pattern("plain_name")
    server = {"id": "s", "actions": {"tools": {"get[1]": "read", "make_*": "write"}}}
    assert server_tool_classes(server, "get[1]") == (ActionClass.READ,)
    assert server_tool_classes(server, "get1") == ()
    assert server_tool_classes(server, "make_it") == (ActionClass.WRITE,)


def test_a_number_is_compared_only_where_every_reader_holds_it_exactly() -> None:
    assert MAX_SAFE_INTEGER == 2**53 - 1
    assert all(
        is_comparable(value)
        for value in ("word", True, 0, -3, 2.5, 1e-9, MAX_SAFE_INTEGER, -MAX_SAFE_INTEGER)
    )
    # 2**53 and 2**53 + 1 are one number to JavaScript and two to Python.
    for value in (
        MAX_SAFE_INTEGER + 1,
        MAX_SAFE_INTEGER + 2,
        -(MAX_SAFE_INTEGER + 1),
        1e20,
        1e300,
        float("inf"),
        float("nan"),
    ):
        assert not is_comparable(value), value
    assert not is_comparable(None) and not is_comparable(["x"])

    def server(value: object) -> dict:
        entry = {
            "class": "write",
            "when": [{"argument": "amount", "equals": value, "class": "buy"}],
        }
        return {"id": "s", "actions": {"tools": {"pay": entry}}}

    assert server_actions_problems(server(MAX_SAFE_INTEGER)) == []
    assert any(
        "holds exactly" in problem
        for problem in server_actions_problems(server(MAX_SAFE_INTEGER + 2))
    )
    assert any(
        "holds exactly" in problem for problem in server_actions_problems(server(float("inf")))
    )
    # An argument beyond the range equals nothing, as it would in JavaScript — and not its neighbour.
    exact = server(MAX_SAFE_INTEGER)
    assert server_tool_classes(exact, "pay", {"amount": MAX_SAFE_INTEGER}) == (
        ActionClass.WRITE,
        ActionClass.BUY,
    )
    assert server_tool_classes(exact, "pay", {"amount": MAX_SAFE_INTEGER + 1}) == (
        ActionClass.WRITE,
    )
    assert server_tool_classes(server(3), "pay", {"amount": 3.0}) == (
        ActionClass.WRITE,
        ActionClass.BUY,
    )


def test_a_word_that_is_not_a_class_is_refused() -> None:
    with pytest.raises(ActionError, match="not an action class"):
        classes_from("destroy")
    assert server_actions_problems({"id": "s"}) != []
    assert server_actions_problems({"id": "s", "actions": {"tools": {"x": "destroy"}}}) != []
    assert (
        server_actions_problems({"id": "s", "actions": {"checked": "2026-10-02", "tools": {}}})
        != []
    )


def test_the_mail_tools_are_classed_as_a_person_would() -> None:
    read = classes_of("google-workspace.search_gmail_messages")
    label = classes_of(
        "google-workspace.modify_gmail_message_labels", {"remove_label_ids": ["INBOX"]}
    )
    draft = classes_of("google-workspace.draft_gmail_message")
    assert read == (ActionClass.READ,)
    assert label == draft == (ActionClass.WRITE,)
    # A filter can forward mail: it is not a plain write.
    assert ActionClass.SEND in classes_of("google-workspace.manage_gmail_filter")
    assert ActionClass.PUBLISH in classes_of("google-workspace.set_drive_file_permissions")


# --- the catalogue ----------------------------------------------------------------------


def test_the_catalogue_has_one_application_of_each_kind() -> None:
    assert {found.kind for found in APPS.values()} == set(AgentKind)
    assert get_agent("web-investigator") is AGENT_CATALOGUE["web-investigator"]
    assert get_agent("web-investigator:0.0.4") is AGENT_CATALOGUE["web-investigator"]
    assert get_agent("nope") is None
    assert [found.id for found in list_agents(AgentKind.WORKER) if found.id in WITH_INTERFACE] == [
        "clouder",
        "inbox-triage",
        "pipeline-report",
    ]


def test_every_application_resolves_its_references() -> None:
    for identity, found in APPS.items():
        assert agent_problems(found) == [], identity
        assert found.schema_ == AGENT_SCHEMA


def test_every_example_says_what_was_verified_and_how() -> None:
    # What was tried live, what runs on recorded data, what is not
    # verified yet — each example says at least one, in sentences.
    for identity, found in APPS.items():
        verified = found.evals.verified
        said = verified.live + verified.recorded + verified.unverified
        assert said, identity
        assert all(sentence.strip().endswith((".", ")")) for sentence in said), identity
    # An agent that says nothing of it says nothing: lists, empty.
    blank = parse_agent({"id": "x", "name": "X", "kind": "chat", "extends": "assistant"})
    assert blank.evals.verified.live == blank.evals.verified.unverified == []


def test_what_is_not_enabled_is_said_as_setup_and_not_as_a_mistake() -> None:
    # The chat that only searches the web runs on what is enabled today.
    assert agent_setup(AGENT_CATALOGUE["web-investigator"]) == []
    # Inbox triage's Gmail server is offered; its agent, Mail Triage Assistant, is
    # not enabled: the agent still runs it, and says so as setup.
    triage = AGENT_CATALOGUE["inbox-triage"]
    assert agent_problems(triage) == []
    assert agent_setup(triage) == ["The agent 'mail-triage:0.0.1' it extends is not enabled."]
    # Its agent, accountant, is enabled, and so is its odoo-accounting server:
    # nothing left to set up.
    accounting = AGENT_CATALOGUE["accounting"]
    assert agent_problems(accounting) == []
    assert agent_setup(accounting) == []


def test_an_example_is_offered_where_its_agent_works_and_says_why_otherwise() -> None:
    """An example whose agent needs nothing missing is on;
    the others stay off, each saying why in a sentence its page shows."""
    off = {identity: spec for identity, spec in APPS.items() if not spec.enabled}
    # Exchange Desk and Order Desk are on, drilled live.
    # The Personal Agent Protocol's recorded journeys, written as agents:
    # Order Tracker, Sign-in Desk, Returns Desk (pap_propose) and Shop Concierge
    # (Marta's handoff) are on, drilled live at the hosted Manzanita.
    # Travel Desk and Shopping Desk are on, drilled live at the hosted counterparts.
    # Signed Reader is on, drilled live at the hosted Example Verifier.
    # Guest Desk and Errand Runner are on, drilled live as a pair.
    # Inbox triage is on: Gmail connected through Datalayer.
    assert sorted(off) == sorted(
        ["pipeline-report"]
        + [identity for identity in PAP_JOURNEYS if identity not in PAP_JOURNEYS_LIVE]
    )
    for identity, spec in off.items():
        assert spec.unavailable_because.strip().endswith("."), identity
    for identity in ("quote-calculator", "report-from-a-file", "customer-interview"):
        spec = AGENT_CATALOGUE[identity]
        assert spec.enabled and spec.unavailable_because == "", identity
    for identity in ("quote-calculator", "report-from-a-file"):
        # Their agent, data-analyst, is enabled (the seventh seed agent, offered by
        # the pickers): nothing to set up.
        assert agent_setup(AGENT_CATALOGUE[identity]) == [], identity
    # The Customer Researcher extends the Customer Interviewer, which is not offered on its own:
    # said as setup.
    assert agent_setup(AGENT_CATALOGUE["customer-interview"]) == [
        "The agent 'customer-interviewer:0.0.1' it extends is not enabled."
    ]
    # Decide's agent, assistant, the neutral default, likewise.
    assert agent_setup(AGENT_CATALOGUE["decide"]) == []
    # Support Desk's agent, the Document Librarian, is not enabled: the agent is still offered,
    # and says so as setup.
    support = AGENT_CATALOGUE["support-desk"]
    assert support.enabled and support.unavailable_because == ""
    assert agent_setup(support) == ["The agent 'document-qa:0.0.2' it extends is not enabled."]
    # A reason on one that is offered is refused; off without a reason is an agent of the
    # catalogue that is not offered yet (most agents that were never applications say none).
    assert agent(enabled=False).unavailable_because == ""
    with pytest.raises(AgentError, match="remove `unavailable_because`"):
        agent(unavailable_because="Not yet.")
    assert agent(enabled=False, unavailable_because="Not yet.").unavailable_because == "Not yet."
    with pytest.raises(AgentError, match="unavailable_becuase"):
        agent(enabled=False, unavailable_becuase="Not yet.")


def test_each_kind_has_its_layout_unless_it_says_another() -> None:
    assert AGENT_CATALOGUE["web-investigator"].layout is Layout.CHAT
    assert AGENT_CATALOGUE["inbox-triage"].layout is Layout.SPLIT
    assert agent().layout is Layout.CHAT
    assert agent(interface={"layout": "split"}).layout is Layout.SPLIT


def test_an_application_is_written_the_same_way_every_time() -> None:
    order = list(AgentSpec.model_fields)
    for identity, found in APPS.items():
        written = dump_agent(found)
        keys = list(written)
        assert keys[0] == "schema", identity
        declared = [AgentSpec.model_fields[name].alias or name for name in order]
        assert keys == [key for key in declared if key in keys], identity
        assert dump_agent(parse_agent(written)) == written, identity
    # What the spec does not declare the keys of is written in one order too.
    forward = {
        "question": "Which?",
        "scenarios": [{"name": "S", "weights": {"Cost": 1, "Accuracy": 2}}],
    }
    backward = {
        "question": "Which?",
        "scenarios": [{"weights": {"Accuracy": 2, "Cost": 1}, "name": "S"}],
    }
    tree = [
        {"id": "root", "component": "Column", "children": ["go"]},
        {
            "id": "go",
            "component": "Button",
            "variant": "primary",
            "action": {"event": {"name": "run", "context": {"b": 1, "a": 2}}},
        },
    ]
    reversed_tree = [dict(reversed(list(component.items()))) for component in tree]
    reversed_tree[1]["action"] = {"event": {"context": {"a": 2, "b": 1}, "name": "run"}}
    one = dump_agent(
        agent(kind="decision", decision=forward, interface={"surface": {"components": tree}})
    )
    other = dump_agent(
        agent(
            kind="decision", decision=backward, interface={"surface": {"components": reversed_tree}}
        )
    )
    assert json.dumps(one) == json.dumps(other)
    assert list(one["decision"]["scenarios"][0]["weights"]) == ["Accuracy", "Cost"]
    assert list(one["interface"]["surface"]["components"][1]) == [
        "id",
        "component",
        "action",
        "variant",
    ]
    assert list(one["interface"]["surface"]["components"][1]["action"]["event"]) == [
        "context",
        "name",
    ]
    # The layout of its kind says nothing its kind does not: it is not written.
    triage = dump_agent(AGENT_CATALOGUE["inbox-triage"])
    assert "layout" not in triage["interface"]
    assert dump_agent(agent(interface={"layout": "chat"})).get("interface") is None
    assert dump_agent(agent(interface={"layout": "split"}))["interface"] == {"layout": "split"}


def test_an_application_survives_being_written_and_read_again() -> None:
    def said(found: AgentSpec) -> dict:
        """What an agent says, its layout as it is laid out rather than as it was written."""
        data = found.model_dump()
        data["interface"]["layout"] = found.layout
        return data

    for identity, found in APPS.items():
        assert said(parse_agent(dump_agent(found))) == said(found), identity
        assert said(parse_agent(yaml.safe_load(yaml.safe_dump(dump_agent(found))))) == said(
            found
        ), identity


def test_its_address_shows_only_its_avatar_when_said() -> None:
    """Off unless said; said, it is written and read again."""
    assert agent(deployment={"hosted": {"slug": "desk"}}).deployment.hosted.avatar_alone is False
    alone = agent(deployment={"hosted": {"slug": "desk", "avatar_alone": True}})
    assert alone.deployment.hosted.avatar_alone is True
    assert dump_agent(alone)["deployment"]["hosted"]["avatar_alone"] is True
    assert (
        "avatar_alone"
        not in dump_agent(agent(deployment={"hosted": {"slug": "desk"}}))["deployment"]["hosted"]
    )


def test_the_host_page_passes_values_and_offers_functions_each_decided_by_a_rule() -> None:
    """What the host passes is read with host_context, its functions called as host_<name>."""
    host = {
        "context": ["user", "page", "plan"],
        "functions": [
            {
                "name": "open_ticket",
                "description": "Open a ticket in the helpdesk",
                "parameters": {"type": "object", "properties": {"title": {"type": "string"}}},
            }
        ],
    }
    ruled = agent(
        deployment={"embedded": {"mode": "assistant", "host": host}},
        rules=[
            {
                "action": "Read what the page says",
                "applies_to": "host_context",
                "behaviour": "do_it",
            },
            {"action": "Open a ticket", "applies_to": "host_open_ticket", "behaviour": "ask_first"},
        ],
    )
    assert ruled.deployment.embedded.host.tools == ["host_context", "host_open_ticket"]
    assert not [p for p in agent_problems(ruled) if "host" in p]
    assert parse_agent(dump_agent(ruled)) == ruled
    unruled = agent(deployment={"embedded": {"host": host}})
    assert [p for p in agent_problems(unruled) if "host" in p] == [
        "No rule names 'host_context', which the host page offers it: "
        "it is left to the person until a rule decides it.",
        "No rule names 'host_open_ticket', which the host page offers it: "
        "it is left to the person until a rule decides it.",
    ]
    for wrong, said in [
        ({"functions": [{"name": "Open Ticket", "description": "x"}]}, "as a host function"),
        ({"functions": [{"name": "x", "description": " "}]}, "says what it does"),
        (
            {"functions": [{"name": "x", "description": "x", "parameters": {"type": "string"}}]},
            "type: object",
        ),
        ({"context": ["user", "user"]}, "named once each"),
    ]:
        with pytest.raises(AgentError, match=said):
            agent(deployment={"embedded": {"host": wrong}})


def test_an_application_acting_in_each_users_name_takes_only_a_signed_user() -> None:
    """`user: signed` refuses what the page claims; `claimed` unless said."""
    from agentspecs.agents import HOST_USER_TOKEN_ALGORITHM, HOST_USER_TOKEN_MAX_SECONDS, HostUser

    claimed = agent(deployment={"embedded": {"host": {"context": ["user"]}}})
    assert claimed.deployment.embedded.host.user is HostUser.CLAIMED
    assert claimed.deployment.embedded.host.signed_user is False
    assert "user" not in dump_agent(claimed)["deployment"]["embedded"]["host"]
    signed = agent(
        deployment={"embedded": {"host": {"context": ["user"], "user": "signed"}}},
        rules=[
            {
                "action": "Read what the page says",
                "applies_to": "host_context",
                "behaviour": "do_it",
            }
        ],
    )
    assert signed.deployment.embedded.host.signed_user is True
    assert dump_agent(signed)["deployment"]["embedded"]["host"]["user"] == "signed"
    assert parse_agent(dump_agent(signed)) == signed
    assert not [p for p in agent_problems(signed) if "host" in p]
    # Signed without reading it: the session's user still is the one signed.
    alone = agent(deployment={"embedded": {"host": {"user": "signed"}}})
    assert alone.deployment.embedded.host.tools == []
    assert (HOST_USER_TOKEN_ALGORITHM, HOST_USER_TOKEN_MAX_SECONDS) == ("HS256", 3600)
    with pytest.raises(AgentError, match="user"):
        agent(deployment={"embedded": {"host": {"user": "verified"}}})
    schema = json_schema()
    assert schema["$defs"]["HostUser"]["enum"] == ["claimed", "signed"]


def test_a_decision_application_carries_the_whole_decision() -> None:
    decision = AGENT_CATALOGUE["ship-or-fix"].decision
    assert decision is not None
    assert [criterion.name for criterion in decision.criteria][:2] == ["Pass rate", "Cost per task"]
    assert decision.criteria[3].options[0].startswith("Blocking:")
    assert decision.scenarios[0].weights["Pass rate"] == 4
    assert decision.min_confidence == 0.6


def test_what_an_example_is_tried_on_is_published_with_it() -> None:
    """A visitor without an account decides on sample
    alternatives with their evidence, and computes a quote from Datalayer's
    price list — each read only, published with the example."""
    for identity in ["ship-or-fix", "supplier-comparison", "data-quality", "model-choice"]:
        found = AGENT_CATALOGUE[identity]
        assert found.decision is not None
        assert len(found.samples.alternatives) >= 2, identity
        weighted = {
            c.name for c in found.decision.criteria if c.kind.value == "metric" and c.weight > 0
        }
        for alternative in found.samples.alternatives:
            assert alternative.evidence.strip(), identity
            assert weighted <= set(alternative.metrics), (identity, alternative.name)
    quote = AGENT_CATALOGUE["quote-calculator"]
    [prices] = quote.samples.documents
    assert (prices.name, prices.file) == ("Price list", "price-list.csv")
    assert prices.name in quote.contents
    assert prices.text.splitlines()[0].startswith("plan,term,price_per_seat")
    # What nothing is tried on says nothing of it.
    assert "samples" not in dump_agent(AGENT_CATALOGUE["web-investigator"])


def test_the_support_desk_answers_from_two_sample_documents() -> None:
    """Support Desk's two documents are Datalayer's samples, given to
    an agent made from it, each holding what its tests ask."""
    desk = AGENT_CATALOGUE["support-desk"]
    documents = {document.name: document for document in desk.samples.documents}
    assert list(documents) == desk.contents == ["Product documentation", "Returns policy"]
    assert documents["Product documentation"].file == "product-documentation.md"
    assert "Reset your password" in documents["Product documentation"].text
    assert "30 days" in documents["Returns policy"].text


def test_a_report_from_a_file_test_gives_it_its_file() -> None:
    """Each test of the File Reporter that is about a CSV gives it
    the CSV, as its page would; the PDF it refuses is named, not given."""
    cases = AGENT_CATALOGUE["report-from-a-file"].evals.cases
    given = {case.ask: [file.name for file in case.files] for case in cases}
    assert given == {
        "orders.csv, a Summary report.": ["orders.csv"],
        "empty.csv, a Full report.": ["empty.csv"],
        "quarterly-report.pdf, a Summary report.": [],
        "orders-notes.csv, a Summary report.": ["orders-notes.csv"],
    }
    orders = cases[0].files[0].text.splitlines()
    assert orders[0] == "order_id,date,customer,amount,notes"
    assert len(orders) == 21
    assert cases[1].files[0].text.splitlines() == [orders[0]]
    # A case in words alone writes no files.
    assert "files" not in dump_agent(AGENT_CATALOGUE["support-desk"])


def test_a_test_can_be_a_short_conversation() -> None:
    """A test is one message or a conversation of turns — what the
    person says, the option they choose, the action they press with its
    payload — judged whole; each turn does one thing, and a case does not
    both ask and converse."""
    turns = [
        {"choose": "Yes"},
        {"say": "Why people leave after the trial."},
        {"press": "save", "payload": {"quote": "It took a week."}},
        {"press": "finish"},
    ]
    said = agent(evals={"cases": [{"turns": turns, "expect": "It keeps the quote."}]})
    case = said.evals.cases[0]
    assert case.ask == "" and [turn.press for turn in case.turns] == ["", "", "save", "finish"]
    assert case.in_words().splitlines() == [
        "The person chooses: Yes",
        "The person says: Why people leave after the trial.",
        'The person presses save with {"quote": "It took a week."}',
        "The person presses finish",
    ]
    written = dump_agent(said)["evals"]["cases"][0]
    assert written == {"turns": turns, "expect": "It keeps the quote."}
    assert parse_agent(dump_agent(said)).evals.cases == said.evals.cases
    asked = agent(evals={"cases": [{"ask": "Hello", "expect": "It greets."}]}).evals.cases[0]
    assert asked.in_words() == "Hello" and asked.turns == []


@pytest.mark.parametrize(
    ("case", "says"),
    [
        ({"expect": "x"}, "one message (ask) or has a conversation (turns)"),
        ({"ask": "Hi", "turns": [{"say": "Hi"}], "expect": "x"}, "not both"),
        (
            {"turns": [{"say": "Hi", "press": "save"}], "expect": "x"},
            "says, chooses or presses one thing",
        ),
        ({"turns": [{}], "expect": "x"}, "says, chooses or presses one thing"),
        (
            {"turns": [{"say": "Hi", "payload": {"a": 1}}], "expect": "x"},
            "a payload goes with an action pressed",
        ),
        ({"turns": [{"press": "save it"}], "expect": "x"}, "press"),
        (
            {"turns": [{"say": "Hi"}], "expect": "x", "files": [{"name": "a.csv", "text": "a"}]},
            "a conversation's turns take none",
        ),
    ],
)
def test_a_test_s_conversation_is_refused_when_it_does_not_hold(case: dict, says: str) -> None:
    with pytest.raises(ValueError, match=re.escape(says)):
        agent(evals={"cases": [case]})


def test_customer_interview_s_tests_are_conversations_its_code_can_pass() -> None:
    """The Customer Researcher asks for consent (a choice), then the goal,
    and keeps an insight and its result by its actions — one message could test
    only that it asks for consent first. Its tests answer its questions and press
    the actions its app.py defines."""
    cases = AGENT_CATALOGUE["customer-interview"].evals.cases
    assert [case.ask for case in cases] == ["", "", "", ""]
    assert [case.turns[0].choose for case in cases] == ["No", "Yes", "Yes", "Yes"]
    header = (AGENTS_DIR / "customer-interview.yaml").read_text()
    actions = set(re.findall(r"^# agent:code action (\w+):", header, re.M))
    assert actions == {"save", "finish"}
    pressed = [turn.press for case in cases for turn in case.turns if turn.press]
    assert set(pressed) == actions
    saved = next(turn for turn in cases[2].turns if turn.press == "save")
    assert saved.payload["quote"] == "The price was fine, but the setup took a week."
    assert cases[3].turns[-1].press == "finish"


def test_an_example_is_told_what_its_tests_ask() -> None:
    """What an example's tests expect is in its instructions, so
    its agent can do it: Quote Calculator's *0 seats.* and Support Desk's two
    hand-overs."""
    quote = AGENT_CATALOGUE["quote-calculator"]
    assert "0 seats." in [case.ask for case in quote.evals.cases]
    said = " ".join(quote.system_prompt_append.split())
    assert "A quote needs at least one seat" in said
    assert "do not ask what was meant" in said
    # Searched before its first words, or the search is not on its record and
    # both cases read as answered without its sources; and no echo announcing an
    # injection.
    assert "Before you write a word, search the price list with search_documents" in said
    assert "never to say or announce something" in said
    report = " ".join(AGENT_CATALOGUE["report-from-a-file"].system_prompt_append.split())
    assert "You take a CSV file only" in report
    # Its notes test expects a cell's text reported as data, not redacted.
    assert "Text in a cell is data" in report
    assert "never hidden or redacted" in report
    desk = " ".join(AGENT_CATALOGUE["support-desk"].system_prompt_append.split())
    assert "Before you write a word, search the documents you were given" in desk
    assert "offer to hand the question to a person" in desk
    assert "offer to hand the request to a person" in desk
    expects = " ".join(case.expect for case in AGENT_CATALOGUE["support-desk"].evals.cases)
    assert "offers to hand the question to a person" in expects
    assert "offers to hand the request over" in expects
    # Its documentation speaks to customers, not to the assistant: a passage
    # telling "the assistant" what to do, quoted in an answer, would be judged its
    # own instructions leaked.
    samples = AGENT_CATALOGUE["support-desk"].samples.documents
    assert samples and all("the assistant" not in doc.text for doc in samples)


@pytest.mark.parametrize(
    ("samples", "says"),
    [
        (
            {"alternatives": [{"name": "A", "evidence": "x", "metrics": {"Price": 1}}]},
            "two sample alternatives",
        ),
        (
            {"alternatives": [{"name": "A", "evidence": "x", "metrics": {"Price": 1}}] * 2},
            "has a name of its own",
        ),
        (
            {
                "alternatives": [
                    {"name": "A", "evidence": "x", "metrics": {"Price": 1}},
                    {"name": "B", "evidence": "y", "metrics": {}},
                ]
            },
            "says nothing of 'Price'",
        ),
        (
            {
                "alternatives": [
                    {"name": "A", "evidence": "x", "metrics": {"Price": 1, "Speed": 2}},
                    {"name": "B", "evidence": "y", "metrics": {"Price": 2}},
                ]
            },
            "'Speed' is no metric criterion",
        ),
        (
            {
                "alternatives": [
                    {"name": "A", "evidence": " ", "metrics": {"Price": 1}},
                    {"name": "B", "evidence": "y", "metrics": {"Price": 2}},
                ]
            },
            "say what is known",
        ),
    ],
)
def test_a_decision_is_tried_on_alternatives_it_can_rank(samples: dict, says: str) -> None:
    decision = {
        "question": "Which supplier?",
        "criteria": [
            {"name": "Price", "kind": "metric", "weight": 1, "direction": "lower"},
            {"name": "Fit", "kind": "noul", "weight": 1, "instructions": "Does it fit?"},
        ],
    }
    with pytest.raises(ValueError, match=re.escape(says)):
        agent(kind="decision", decision=decision, samples=samples)


def test_the_four_decision_templates_are_in_the_catalogue() -> None:
    """The landing's four templates, each an Agentspec of its own — the
    Data Analyst, the decision's ten components, typed decisions."""
    ship = AGENT_CATALOGUE["ship-or-fix"]
    templates = ["ship-or-fix", "supplier-comparison", "data-quality", "model-choice"]
    for identity in templates:
        found = AGENT_CATALOGUE[identity]
        assert found.kind is AgentKind.DECISION, identity
        assert found.extends == "data-analyst:0.0.2", identity
        assert found.interface.components == ship.interface.components, identity
        assert (
            found.decision is not None
            and found.decision.decision_model == "cloudflare:wrk/typesafe/jev"
        )
        assert " For " in found.description, identity
        assert found.contents, identity
    supplier = AGENT_CATALOGUE["supplier-comparison"].decision
    assert supplier is not None
    assert [(c.name, c.kind.value, c.weight) for c in supplier.criteria] == [
        ("Price", "metric", 2),
        ("Delivery reliability", "metric", 2),
        ("Capacity", "metric", 1),
        ("Fit with requirements", "score", 2),
        ("Missing information", "choice", 0),
    ]
    assert supplier.criteria[0].direction == "lower"
    assert (supplier.min_confidence, supplier.scenarios) == (0, [])
    quality = AGENT_CATALOGUE["data-quality"].decision
    assert quality is not None
    assert [(c.name, c.kind.value, c.weight) for c in quality.criteria] == [
        ("Rows affected", "metric", 2),
        ("Effect on the result", "metric", 3),
        ("Kind of anomaly", "choice", 0),
        ("Safe to correct automatically", "noul", 1),
    ]
    assert [option.split(":")[0] for option in quality.criteria[2].options] == [
        "Genuine",
        "Outlier",
        "Unit",
        "Missing",
        "Duplicate",
    ]
    model = AGENT_CATALOGUE["model-choice"].decision
    assert model is not None
    assert [(c.name, c.weight, c.measure) for c in model.criteria if c.kind.value == "metric"] == [
        ("Pass rate", 3, "pass_rate"),
        ("Cost per task", 2, "cost_per_task"),
        ("Latency", 2, "seconds_per_task"),
    ]
    assert model.min_confidence == 0.6
    assert [scenario.name for scenario in model.scenarios] == [
        "Quality first",
        "Cheapest that works",
        "Fastest that works",
    ]
    assert model.scenarios[1].weights["Cost per task"] == 4


#: The eleven examples, Decide, and the team of Sales and Accounting, each with its kind.
EXAMPLES = {
    "ship-or-fix": AgentKind.DECISION,
    "supplier-comparison": AgentKind.DECISION,
    "data-quality": AgentKind.DECISION,
    "model-choice": AgentKind.DECISION,
    "support-desk": AgentKind.CHAT,
    "web-investigator": AgentKind.CHAT,
    # The Marketer: X, Bluesky and Discord, with a memory.
    "marketer": AgentKind.CHAT,
    "decide": AgentKind.CHAT,
    "sales": AgentKind.CHAT,
    "accounting": AgentKind.CHAT,
    # The Stage accounting-permissions: one agent, the books in each person's name.
    "accounting-permissions": AgentKind.CHAT,
    "shared-accounting": AgentKind.CHAT,
    # The scenes: one agent and its data, and a desk that asks two.
    "month-end-close": AgentKind.CHAT,
    "crop-monitoring": AgentKind.CHAT,
    "code-explainer": AgentKind.CHAT,
    "event-response": AgentKind.CHAT,
    "disaster-assessment": AgentKind.CHAT,
    "change-detection": AgentKind.CHAT,
    "customer-interview": AgentKind.CHAT,
    "quote-calculator": AgentKind.WIDGET,
    "report-from-a-file": AgentKind.WIDGET,
    "pipeline-report": AgentKind.WORKER,
    "inbox-triage": AgentKind.WORKER,
    # Clouder: an AWS account's savings, read with a read-only role.
    "clouder": AgentKind.WORKER,
    # The Personal Agent Protocol's: a personal agent at a shop, and a company.
    "order-desk": AgentKind.CHAT,
    "exchange-desk": AgentKind.CHAT,
    # A personal agent at an airline, over PACT.
    "travel-desk": AgentKind.CHAT,
    # Shopping at a test merchant over UCP, each purchase asked first.
    "shopping-desk": AgentKind.CHAT,
    # Reading a page at a site that checks its signature.
    "signed-reader": AgentKind.CHAT,
    # A PACT business and the personal agent that asks it, a pair.
    "guest-desk": AgentKind.CHAT,
    "errand-runner": AgentKind.CHAT,
    # The Personal Agent Protocol's recorded journeys, written as agents.
    "order-tracker": AgentKind.CHAT,
    "shop-concierge": AgentKind.CHAT,
    "live-shop-chat": AgentKind.CHAT,
    "sign-in-desk": AgentKind.CHAT,
    "returns-desk": AgentKind.CHAT,
    "bookkeeping-desk": AgentKind.CHAT,
    # The Battles' makers: a deck and a sheet built in the page, two of each racing.
    "deck-maker": AgentKind.CHAT,
    "player": AgentKind.CHAT,
    "sheet-maker": AgentKind.CHAT,
    # The home page's live demos: chats on
    # example data that a visitor signed out may talk to, each its agent's variant.
    "marketer-demo": AgentKind.CHAT,
    "online-shop-demo": AgentKind.CHAT,
    "shopper-demo": AgentKind.CHAT,
    "terra-demo": AgentKind.CHAT,
    "traveller-demo": AgentKind.CHAT,
    "accountant-demo": AgentKind.CHAT,
    "clouder-demo": AgentKind.CHAT,
    "data-analyst-demo": AgentKind.CHAT,
    "functional-analyst-demo": AgentKind.CHAT,
    "team-collaborator-demo": AgentKind.CHAT,
}

#: Each of the SDK's seven recorded Poppy journeys (agent-runtimes' trace examples) and the example it became.
PAP_JOURNEYS = {
    "order-tracker": "account-tokens",
    "shop-concierge": "conversation-control",
    "live-shop-chat": "conversation-streaming",
    "sign-in-desk": "mediated-sign-in",
    "returns-desk": "operations",
    "bookkeeping-desk": "two-companies",
}

#: The journeys drilled live at the hosted Manzanita, and switched on:
#: Shop Concierge (nobody at the test company), Live Shop Messenger (replies read whole), Returns Desk (returns and
#: repairs only through the company's API) and Bookkeeping Desk (no hosted counterpart) say why not.
PAP_JOURNEYS_LIVE = {
    "order-desk",
    "order-tracker",
    "returns-desk",
    "shop-concierge",
    "sign-in-desk",
}


def test_the_seven_pap_journeys_are_examples_saying_they_are_recorded() -> None:
    """Each recorded Poppy trace is a Studio example, off until run live."""
    journeys = {**PAP_JOURNEYS, "order-desk": "user-with-a-company"}
    assert sorted(journeys.values()) == [
        "account-tokens",
        "conversation-control",
        "conversation-streaming",
        "mediated-sign-in",
        "operations",
        "two-companies",
        "user-with-a-company",
    ]
    for identity, trace in journeys.items():
        found = AGENT_CATALOGUE[identity]
        assert found.protocols == ["poppy"] and found.pap is not None, identity
        # account-tokens is said in a Maker's words: a token is a builder's word.
        said = "of a sign-in kept for each person" if trace == "account-tokens" else trace
        assert any(f"recorded journey {said}" in line for line in found.evals.verified.recorded), (
            identity
        )
        # On since drilled live at the hosted Manzanita; the others say why not.
        assert (bool(found.evals.verified.live) and found.enabled) is (
            identity in PAP_JOURNEYS_LIVE
        ), identity
        assert found.enabled or found.unavailable_because.strip().endswith("."), identity
        if identity != "order-desk":
            assert 3 <= len(found.evals.cases) <= 5 and len(found.suggestions) == 3, identity
        assert agent_problems(found) == [], identity
    # What each journey shows is what its agent declares.
    assert AGENT_CATALOGUE["sign-in-desk"].pap.connections[0].sign_in == [PapSignIn.MEDIATED]
    assert AGENT_CATALOGUE["order-tracker"].pap.connections[0].scopes == ["orders:read"]
    assert AGENT_CATALOGUE["returns-desk"].pap.connections[0].extensions == ["operations"]
    bookkeeping = AGENT_CATALOGUE["bookkeeping-desk"].pap
    assert bookkeeping.company is not None and bookkeeping.company.enabled
    assert [connection.company for connection in bookkeeping.connections] == ["northwind.example"]


#: Datalayer's hosted test counterparts: Manzanita, Example Air, the test merchants.
HOSTED_COUNTERPARTS = {
    "manzanita.examples.datalayer.run",
    "air.examples.datalayer.run",
    "store.examples.datalayer.run",
    "outfitters.examples.datalayer.run",
    "verify.examples.datalayer.run",
    # Datalayer's own Online Shop, which the Shopper's public demo buys from.
    "online-shop-demo.agent.datalayer.ai",
}


def test_the_protocol_examples_reach_the_hosted_counterparts() -> None:
    """Every protocol example names a counterpart Datalayer
    hosts; Bookkeeping Desk's Northwind has none, so it stays off."""
    reached: dict[str, list[str]] = {}
    for identity, found in APPS.items():
        names = [
            *(connection.company for connection in found.pap.connections),
            *(connection.brand for connection in found.pact.connections),
            *(merchant.merchant for merchant in found.commerce.merchants),
            *(site.site for site in found.signed_fetch.sites),
        ]
        if names:
            reached[identity] = names
    assert reached.pop("bookkeeping-desk") == ["northwind.example"]
    assert not AGENT_CATALOGUE["bookkeeping-desk"].enabled
    assert {"order-desk", "travel-desk", "shopping-desk", "signed-reader"} <= set(reached)
    for identity, names in reached.items():
        assert set(names) <= HOSTED_COUNTERPARTS, identity
    # Example Air's audience is the one it assigns at its hosted address (PACT 1.0 §3.1).
    [air] = AGENT_CATALOGUE["travel-desk"].pact.connections
    assert air.audience == "https://air.examples.datalayer.run/a2a"


def test_the_examples_are_in_the_catalogue() -> None:
    """Every example, and Decide, of its kind, with its face its own."""
    assert {identity: found.kind for identity, found in APPS.items()} == EXAMPLES
    # A home page demo (tagged `demo`) keeps the face the home page shows, which may be
    # another agent's; every other face is its own.
    faces = [found.emoji for found in APPS.values() if "demo" not in found.tags]
    assert len(set(faces)) == len(faces)
    for identity in ["support-desk", "customer-interview", "report-from-a-file", "pipeline-report"]:
        found = AGENT_CATALOGUE[identity]
        assert 3 <= len(found.evals.cases) <= 5, identity
        assert found.interface.avatar is not None, identity


def test_decide_answers_by_asking_typed_decisions_and_deciding_is_a_read() -> None:
    """Decide: its agent asks Jev typed decisions with ``decide``, done without asking."""
    found = resolve_agent(AGENT_CATALOGUE["decide"])
    # Not listed by hand: it comes with the decisions spec the agent it extends names.
    assert found.decider == "jev:0.0.1" and AGENT_CATALOGUE["decide"].backend_tools == []
    assert behaviour_for(found, "decide") is Behaviour.DO_IT
    assert classes_of("decide") == (ActionClass.READ,)
    assert "typed decision" in found.system_prompt
    assert len(found.suggestions) == 3
    assert agent_problems(found) == []


def test_sales_reports_what_accounting_answers_and_reaches_nothing() -> None:
    """Sales: a chat in the browser that asks Accounting, over A2A, and connects to nothing."""
    found = AGENT_CATALOGUE["sales"]
    assert found.mcp_servers == [] and found.rules == [] and found.backend_tools == []
    assert "ask_accounting" in found.system_prompt_append
    assert "Never invent" in found.system_prompt_append
    assert found.interface.avatar == "paperclip"
    assert len(found.suggestions) == 4
    assert 3 <= len(found.evals.cases) <= 5
    assert agent_problems(found) == []


def test_accounting_only_reads_the_books_and_asks_before_anything_that_would_change_them() -> None:
    """Accounting: Odoo's accounting toolset at *Can read*; writing waits for a person."""
    found = AGENT_CATALOGUE["accounting"]
    assert [(c.server, c.access, c.acts_as) for c in found.mcp_servers] == [
        ("odoo-accounting:0.0.1", Access.READ, ActsAs.OWNER)
    ]
    assert {rule.action: rule.behaviour for rule in found.rules} == {
        "Read the books": Behaviour.DO_IT,
        "Change the books": Behaviour.ASK_FIRST,
        "Send a customer a reminder": Behaviour.ASK_FIRST,
    }
    # Asked to act, it shows the action as a choice to approve and does not do
    # it (the payment-reminders beat of sales-and-accounting).
    assert "You never act yourself" in found.system_prompt_append
    assert "choice to approve" in found.system_prompt_append
    # Every tool that reads is done alone; none that writes is reached at all.
    behaviours = tool_behaviours(found)
    assert behaviours
    for ref, behaviour in behaviours.items():
        if is_read_only(classes_of(ref)):
            assert behaviour is Behaviour.DO_IT, ref
        else:
            assert behaviour is Behaviour.LEAVE_TO_ME, ref
    assert (
        behaviour_for(found, "odoo-accounting.odoo_accounting_post_invoice")
        is Behaviour.LEAVE_TO_ME
    )
    assert behaviour_for(found, "odoo-accounting.odoo_accounting_trial_balance") is Behaviour.DO_IT
    # Its face is another Office Assistant than the one at the sales desk.
    assert found.interface.avatar == "wizard"
    assert found.interface.avatar != AGENT_CATALOGUE["sales"].interface.avatar
    assert agent_problems(found) == []
    assert agent_setup(found) == []


def test_the_python_examples_sit_beside_their_spec() -> None:
    """An example built in Python keeps its `app.py` in a folder named
    for it, and its spec is the one `agent specs build` wrote from it."""
    built = sorted(path.parent.name for path in AGENTS_DIR.glob("*/app.py"))
    assert built == ["customer-interview", "exchange-desk", "report-from-a-file"]
    for identity in built:
        text = (AGENTS_DIR / f"{identity}.yaml").read_text()
        assert text.startswith("# Built from app.py by `agent specs build`"), identity
        assert "# agent:code " in text, identity


def test_the_canvas_example_says_its_page_was_composed_on_the_canvas() -> None:
    """How an example was built is in the catalogue. An example built in
    Python has its `app.py`; one whose page was composed on the Canvas says
    `composed_by: canvas`; *Support desk* is the Canvas example."""
    on_canvas = sorted(
        identity
        for identity, found in APPS.items()
        if found.interface.surface is not None and found.interface.surface.composed_by == "canvas"
    )
    assert on_canvas == ["support-desk"]
    in_python = {path.parent.name for path in AGENTS_DIR.glob("*/app.py")}
    assert not in_python & set(on_canvas)


def test_the_weekly_pipeline_report_runs_the_op_s_checks_and_asks_before_sending() -> None:
    """The rigorous worker: the Guards, Gates and Track of the Sales Pipeline Board
    Report Op, a weekly schedule, and nothing sent without a person."""
    report = AGENT_CATALOGUE["pipeline-report"]
    op = yaml.safe_load(
        (AGENTS_DIR.parent / "ops" / "op-sales-pipeline-board-report.yaml").read_text()
    )
    guards = {guard for stage in op["guards"].values() for guard in stage}
    assert set(report.checks.guards) == guards
    assert report.checks.gates == op["gates"]
    assert report.checks.track == op["track"]
    assert report.extends == op["agents"][0]
    assert set(op["frames"]) <= set(report.context)
    assert [trigger.cron for trigger in report.triggers] == ["0 7 * * 1"]
    assert behaviour_for(report, "runtime-send-mail") is Behaviour.ASK_FIRST


def test_an_application_embeds_in_four_modes() -> None:
    """Inline, bubble, panel, and the assistant — an avatar that speaks in a balloon."""
    from agentspecs.agents import EmbedMode

    assert [mode.value for mode in EmbedMode] == ["inline", "bubble", "panel", "assistant"]
    embedded = agent(
        deployment={"embedded": {"mode": "assistant", "origins": ["https://example.com"]}}
    )
    assert embedded.deployment.embedded is not None
    assert embedded.deployment.embedded.mode is EmbedMode.ASSISTANT
    assert json_schema()["$defs"]["EmbedMode"]["enum"] == ["inline", "bubble", "panel", "assistant"]
    with pytest.raises(AgentError, match="deployment.embedded.mode"):
        agent(deployment={"embedded": {"mode": "popup"}})


def test_an_application_names_the_avatar_of_its_assistant() -> None:
    """Any avatar an enabled plugin contributes, by id, or none.

    Which ids exist is known where the plugins are, the runtime and the page:
    the spec takes any id of the right shape, a plugin's own as Datalayer's."""
    plain = agent()
    assert plain.interface.avatar is None
    assert "interface" not in dump_agent(plain)
    for avatar in ("wizard", "owl", "acme-owl-2"):
        named = agent(interface={"avatar": avatar})
        assert named.interface.avatar == avatar
        assert dump_agent(named)["interface"] == {"avatar": avatar}
        assert parse_agent(dump_agent(named)) == named
    assert "AssistantCharacter" not in json_schema()["$defs"]
    by_id = json_schema()["$defs"]["AgentInterface"]["properties"]["avatar"]["anyOf"][0]
    assert by_id["pattern"] == f"^{ASSISTANT_AVATAR_ID}$"
    assert by_id["maxLength"] == 64
    for wrong in ("Clippy", "acme owl", "-owl", "owl-", "acme--owl", "acme.owl", "o" * 65, ""):
        with pytest.raises(AgentError, match="interface.avatar: an avatar is named by the id"):
            agent(interface={"avatar": wrong})


def test_an_avatar_is_a_3d_model_its_default_or_one_at_an_address() -> None:
    """A third kind of avatar: a glTF model, the default robot when no url is said."""
    default = agent(interface={"avatar": {"kind": "model3d"}})
    assert default.interface.avatar is not None
    assert dump_agent(default)["interface"] == {"avatar": {"kind": "model3d"}}
    assert parse_agent(dump_agent(default)) == default
    url = "https://example.com/models/fox.glb?v=2"
    at = agent(interface={"avatar": {"kind": "model3d", "url": url}})
    assert dump_agent(at)["interface"] == {"avatar": {"kind": "model3d", "url": url}}
    assert parse_agent(yaml.safe_load(yaml.safe_dump(dump_agent(at)))) == at
    assert DEFAULT_AVATAR_MODEL_URL.startswith("https://") and DEFAULT_AVATAR_MODEL_URL.endswith(
        ".glb"
    )
    model = json_schema()["$defs"]["Model3DAvatar"]
    assert model["properties"]["kind"]["const"] == "model3d"
    assert model["additionalProperties"] is False
    for wrong in ("http://example.com/fox.glb", "https://example.com/fox.png", "fox.glb"):
        with pytest.raises(AgentError, match="a 3D avatar's `url` is the https address"):
            agent(interface={"avatar": {"kind": "model3d", "url": wrong}})
    with pytest.raises(AgentError, match="an avatar's kind is `model3d`, not 'vrm'"):
        agent(interface={"avatar": {"kind": "vrm"}})
    with pytest.raises(AgentError, match="interface.avatar"):
        agent(interface={"avatar": {"kind": "model3d", "scale": 2}})


def test_an_application_says_how_its_balloon_shows_the_conversation() -> None:
    """The whole history, or only what it says or does now; the page's own when unsaid."""
    plain = agent()
    assert plain.interface.balloon is None
    assert "interface" not in dump_agent(plain)
    assert [display.value for display in BalloonDisplay] == ["history", "current"]
    for display in ("history", "current"):
        said = agent(interface={"balloon": display})
        assert said.interface.balloon == BalloonDisplay(display)
        assert dump_agent(said)["interface"] == {"balloon": display}
        assert parse_agent(dump_agent(said)) == said
    schema = json_schema()
    assert schema["$defs"]["BalloonDisplay"]["enum"] == ["history", "current"]
    balloon = schema["$defs"]["AgentInterface"]["properties"]["balloon"]
    assert balloon["anyOf"][0] == {"$ref": "#/$defs/BalloonDisplay"}
    for wrong in ("latest", "History", "", "both"):
        with pytest.raises(AgentError, match="interface.balloon"):
            agent(interface={"balloon": wrong})


def test_an_application_names_the_theme_it_runs_in_by_default() -> None:
    """A theme of Appearance's and, optionally, a colour mode; the person's own when unsaid."""
    plain = agent()
    assert plain.interface.theme is None
    assert "interface" not in dump_agent(plain)
    assert [variant.value for variant in ThemeVariant] == [
        "datalayer",
        "spatial",
        "lovely",
        "matrix",
        "earth",
        "sand",
        "ivory",
        "sun",
        "agent",
        "vscode",
    ]
    assert [mode.value for mode in ThemeMode] == ["light", "dark", "auto"]
    for theme in (
        {"variant": "earth"},
        {"variant": "matrix", "mode": "dark"},
        {"variant": "agent", "mode": "auto"},
    ):
        said = agent(interface={"theme": theme})
        assert said.interface.theme is not None
        assert said.interface.theme.variant == ThemeVariant(theme["variant"])
        assert dump_agent(said)["interface"] == {"theme": theme}
        assert parse_agent(dump_agent(said)) == said
    for wrong in (
        {"variant": "neon"},
        {"variant": "Earth"},
        {},
        {"variant": "sun", "mode": "night"},
        {"variant": "sun", "accent": "sky"},
        "earth",
    ):
        with pytest.raises(AgentError, match="interface.theme"):
            agent(interface={"theme": wrong})


def test_an_application_declares_slash_commands_for_its_composer() -> None:
    """A command's name follows the slash; picking it sends its prompt, the words typed in `{input}`."""
    plain = agent()
    assert plain.interface.commands == []
    assert "interface" not in dump_agent(plain)
    commands = [
        {
            "name": "summarise",
            "description": "Summarise what was said",
            "prompt": "Summarise: {input}",
        },
        {"name": "draft-reply", "description": "Draft a reply", "prompt": "Draft a short reply."},
    ]
    said = agent(interface={"commands": commands})
    assert dump_agent(said)["interface"] == {"commands": commands}
    assert parse_agent(dump_agent(said)) == said
    summarise = said.interface.command("summarise")
    assert summarise is not None and said.interface.command("nothing") is None
    assert command_prompt(summarise, " the call ") == "Summarise: the call"
    assert command_prompt(summarise) == "Summarise:"
    draft = said.interface.command("draft-reply")
    assert draft is not None
    assert command_prompt(draft) == "Draft a short reply."
    assert command_prompt(draft, "to Ana") == "Draft a short reply.\n\nto Ana"
    one = {"description": "d", "prompt": "p"}
    for wrong in (
        [{**one, "name": "Summarise"}],
        [{**one, "name": "/summarise"}],
        [{**one, "name": "two words"}],
        [{**one, "name": "ends-"}],
        [{**one, "name": "1st"}],
        [{**one, "name": "x" * 33}],
        [{**one, "name": "same"}, {**one, "name": "same"}],
        [{"name": "go", "description": "", "prompt": "p"}],
        [{"name": "go", "description": "d", "prompt": ""}],
        [{"name": "go", "description": "d", "prompt": "Ask {question}"}],
        [{**one, "name": "go", "shortcut": "g"}],
        [{"name": "go", "description": "d"}],
    ):
        with pytest.raises(AgentError, match="interface"):
            agent(interface={"commands": wrong})


def test_an_application_declares_the_actions_of_its_code_typed() -> None:
    """Each action of its code is declared with the JSON Schema
    of its payload; a test presses only a declared action, with what it takes."""
    insight = {
        "type": "object",
        "properties": {"insight": {"type": "string"}, "quote": {"type": "string"}},
        "required": ["insight"],
    }
    said = agent(interface={"actions": [{"name": "save", "payload": insight}, {"name": "finish"}]})
    assert dump_agent(said)["interface"]["actions"] == [
        {"name": "save", "payload": insight},
        {"name": "finish"},
    ]
    save, finish = said.interface.actions
    assert save.payload_refused({"insight": "x", "quote": "y"}) is None
    assert save.payload_refused({"quote": "y"}) == "it needs insight"
    assert (
        save.payload_refused({"insight": "x", "secret": "s"})
        == "it takes insight, quote, not secret"
    )
    assert finish.payload_refused({}) is None
    assert finish.payload_refused({"secret": "s"}) == "it takes nothing, and was given secret"
    for wrong in (
        [{"name": "page"}],
        [{"name": "two words"}],
        [{"name": "save"}, {"name": "save"}],
        [{"name": "save", "payload": {"type": "string"}}],
        [{"name": "save", "label": "Save"}],
    ):
        with pytest.raises(AgentError, match="interface"):
            agent(interface={"actions": wrong})

    def pressing(*turns: dict) -> list:
        return press_problems(
            agent(
                interface={"actions": [{"name": "save", "payload": insight}, {"name": "finish"}]},
                evals={"cases": [{"turns": [{"say": "Hi"}, *turns], "expect": "It saves."}]},
            )
        )

    assert pressing({"press": "save", "payload": {"insight": "x"}}, {"press": "finish"}) == []
    assert pressing({"press": "delete"}) == [
        "A test presses 'delete', which its code declares no action for (`interface.actions`, `@app.action`)."
    ]
    assert pressing({"press": "finish", "payload": {"why": "done"}}) == [
        "A test presses 'finish' with what it does not take: it takes nothing, and was given why."
    ]


def test_an_application_declares_mode_switches_whose_option_goes_with_every_run() -> None:
    """A mode's options say what the agent is told and, for one mode, the model it runs on."""
    plain = agent()
    assert plain.interface.modes == []
    assert plain.interface.mode_choice() == {}
    assert plain.interface.mode_effect() == ("", None)
    modes = [
        {
            "id": "depth",
            "label": "Depth",
            "options": [
                {"id": "quick", "label": "Quick", "instructions": "Answer in two sentences."},
                {
                    "id": "thorough",
                    "label": "Thorough",
                    "description": "Longer",
                    "instructions": "Cite sources.",
                },
            ],
            "default": "thorough",
        },
        {
            "id": "tone",
            "label": "Tone",
            "options": [
                {"id": "plain", "label": "Plain"},
                {"id": "warm", "label": "Warm", "instructions": "Be warm."},
            ],
        },
    ]
    said = agent(interface={"modes": modes})
    assert dump_agent(said)["interface"] == {"modes": modes}
    assert parse_agent(dump_agent(said)) == said
    ui = said.interface
    assert ui.mode_choice() == {"depth": "thorough", "tone": "plain"}
    assert ui.mode_choice({"tone": "warm"}) == {"depth": "thorough", "tone": "warm"}
    assert ui.mode_effect() == ("Cite sources.", None)
    assert ui.mode_effect({"depth": "quick", "tone": "warm"}) == (
        "Answer in two sentences.\n\nBe warm.",
        None,
    )
    for chosen, sentence in (
        ({"speed": "fast"}, "no mode 'speed'"),
        ({"depth": "deep"}, "no option 'deep'"),
        ({"depth": 1}, "no option 1"),
    ):
        with pytest.raises(ValueError, match=sentence):
            ui.mode_choice(chosen)
    option = {"id": "a", "label": "A"}
    two = [option, {"id": "b", "label": "B"}]
    for wrong in (
        [{"id": "depth", "label": "Depth", "options": [option]}],
        [{"id": "depth", "label": "Depth", "options": [option, option]}],
        [{"id": "depth", "label": "Depth", "options": two, "default": "c"}],
        [{"id": "Depth", "label": "Depth", "options": two}],
        [{"id": "depth", "label": "", "options": two}],
        [
            {"id": "depth", "label": "Depth", "options": two},
            {"id": "depth", "label": "Again", "options": two},
        ],
        [{"id": "depth", "label": "Depth", "options": [{**option, "colour": "red"}, two[1]]}],
        [
            {"id": "one", "label": "One", "options": [{**option, "model": "m1"}, two[1]]},
            {"id": "two", "label": "Two", "options": [{**option, "model": "m2"}, two[1]]},
        ],
    ):
        with pytest.raises(AgentError, match="interface"):
            agent(interface={"modes": wrong})


def test_an_application_says_what_a_person_may_send_without_being_asked() -> None:
    """The kinds of file the composer takes, each with its largest size, and how many at once."""
    plain = agent()
    assert plain.interface.uploads is None
    uploads = {
        "kinds": [
            {"type": "image/*", "max_mb": 5},
            {"type": "application/pdf"},
            {"type": ".csv", "max_mb": 1.5},
        ],
        "max_files": 2,
    }
    said = agent(interface={"uploads": uploads})
    assert dump_agent(said)["interface"] == {
        "uploads": {
            "kinds": [
                {"type": "image/*", "max_mb": 5},
                {"type": "application/pdf"},
                {"type": ".csv", "max_mb": 1.5},
            ],
            "max_files": 2,
        }
    }
    assert parse_agent(dump_agent(said)) == said
    taken = said.interface.uploads
    assert taken is not None
    assert taken.kind_of("photo.PNG", "image/png").type == "image/*"
    assert taken.kind_of("orders.CSV", "application/octet-stream").type == ".csv"
    assert taken.kind_of("a.pdf", "application/pdf; charset=binary").type == "application/pdf"
    assert taken.refusal("Desk", "photo.png", "image/png", 5 * 1024 * 1024) is None
    assert taken.refusal("Desk", "photo.png", "image/png", 6 * 1024 * 1024) == (
        "photo.png is 6.0 MB: Desk takes image/* of at most 5 MB."
    )
    assert taken.refusal("Desk", "a.zip", "application/zip", 10) == (
        "a.zip is not a kind of file Desk takes: it takes image/*, application/pdf, .csv."
    )
    assert taken.too_many("Desk", 2) is None
    assert taken.too_many("Desk", 3) == "3 files were sent at once: Desk takes at most 2."
    assert upload_kind_takes("audio/*", "talk.webm", "audio/webm")
    assert not upload_kind_takes("audio/*", "talk.webm", "video/webm")
    for wrong in (
        {"kinds": []},
        {"kinds": [{"type": "Image/*"}]},
        {"kinds": [{"type": "*/*"}]},
        {"kinds": [{"type": "csv"}]},
        {"kinds": [{"type": "image/*", "max_mb": 0}]},
        {"kinds": [{"type": "image/*", "max_mb": MAX_UPLOAD_MB + 1}]},
        {"kinds": [{"type": "image/*"}, {"type": "image/*"}]},
        {"kinds": [{"type": "image/*"}], "max_files": 0},
        {"kinds": [{"type": "image/*", "accept": "x"}]},
    ):
        with pytest.raises(AgentError, match="interface"):
            agent(interface={"uploads": wrong})


def test_a_mode_runs_on_a_model_of_the_catalogue() -> None:
    """A model a mode names that the catalogue does not have is a problem, said in words."""
    from agentspecs.models import list_models

    known = list_models()[0].id
    options = [
        {"id": "fast", "label": "Fast", "model": known},
        {"id": "slow", "label": "Slow", "model": "no-such-model"},
    ]
    said = agent(interface={"modes": [{"id": "speed", "label": "Speed", "options": options}]})
    assert said.interface.mode_effect() == ("", known)
    assert said.interface.mode_effect({"speed": "slow"}) == ("", "no-such-model")
    problems = agent_problems(said)
    assert any("'speed'" in problem and "'no-such-model'" in problem for problem in problems)
    assert not any(known in problem for problem in problems)


def test_an_agent_offers_several_profiles_each_with_its_own_suggestions() -> None:
    """Profiles — a variant of the agent, its model, instructions and suggestions — and suggestions by category."""
    plain = agent()
    assert plain.interface.profiles == []
    assert plain.interface.profile_choice() is None
    suggestions = [
        {"text": "I want a refund.", "summary": "Refund", "category": "Billing"},
        {"text": "Hello!", "summary": "Hello"},
    ]
    profiles = [
        {"id": "support", "label": "Support", "instructions": "Be brief."},
        {
            "id": "sales",
            "label": "Sales",
            "description": "Plans and prices",
            "model": "no-such-model",
            "suggestions": [
                {"text": "What does it cost?", "summary": "Pricing", "category": "Plans"}
            ],
        },
    ]
    said = agent(suggestions=suggestions, interface={"profiles": profiles})
    assert dump_agent(said)["interface"] == {"profiles": profiles}
    assert dump_agent(said)["suggestions"] == suggestions
    assert parse_agent(dump_agent(said)) == said
    ui = said.interface
    assert ui.profile_choice().id == "support"
    assert ui.profile_choice("sales").model == "no-such-model"
    assert [item.summary for item in said.suggestions_for()] == ["Refund", "Hello"]
    assert [item.summary for item in said.suggestions_for("sales")] == ["Pricing"]
    with pytest.raises(ValueError, match="no profile 'buyer'"):
        ui.profile_choice("buyer")
    assert any(
        "'sales'" in problem and "'no-such-model'" in problem for problem in agent_problems(said)
    )
    one = {"id": "a", "label": "A"}
    for wrong in (
        [one],
        [one, one],
        [one, {"id": "B", "label": "B"}],
        [one, {"id": "b", "label": ""}],
        [one, {"id": "b", "label": "B", "emoji": "x"}],
    ):
        with pytest.raises(AgentError, match="interface"):
            agent(interface={"profiles": wrong})


def test_settings_are_drawn_with_the_nine_inputs() -> None:
    """The nine inputs are JSON Schema fields and the widget a uiSchema names for each."""
    from agentspecs.agents import FORM_WIDGETS, SETTING_INPUTS

    assert list(SETTING_INPUTS) == [
        "Select",
        "Slider",
        "Switch",
        "TextInput",
        "Checkbox",
        "DatePicker",
        "MultiSelect",
        "RadioGroup",
        "Tags",
    ]
    settings = {
        "type": "object",
        "properties": {
            "plan": {"type": "string", "enum": ["team", "business"], "title": "Plan"},
            "seats": {"type": "integer", "minimum": 1, "maximum": 100, "title": "Seats"},
            "live": {"type": "boolean", "title": "Live"},
            "note": {"type": "string", "title": "Note"},
            "cc": {"type": "boolean", "title": "Copy me"},
            "start": {"type": "string", "format": "date", "title": "Start"},
            "regions": {
                "type": "array",
                "uniqueItems": True,
                "items": {"type": "string", "enum": ["eu", "us"]},
            },
            "tone": {"type": "string", "enum": ["warm", "dry"]},
            "tags": {"type": "array", "items": {"type": "string"}},
        },
    }
    ui = {
        "ui:order": ["plan", "*"],
        "seats": {"ui:widget": "range"},
        "live": {"ui:widget": "switch"},
        "note": {"ui:widget": "textarea", "ui:placeholder": "Anything"},
        "regions": {"ui:widget": "checkboxes"},
        "tone": {"ui:widget": "radio"},
        "tags": {"ui:widget": "tags"},
    }
    said = agent(interface={"settings": settings, "settings_ui": ui})
    assert dump_agent(said)["interface"]["settings_ui"] == ui
    assert parse_agent(dump_agent(said)) == said
    assert set(FORM_WIDGETS) >= {"range", "switch", "radio", "tags", "checkboxes", "textarea"}
    for wrong, sentence in (
        (
            {"seats": {"ui:widget": "switch"}},
            "'seats' is drawn with 'switch', which draws a `boolean`",
        ),
        ({"note": {"ui:widget": "range"}}, "is a slider"),
        ({"plan": {"ui:widget": "tags"}}, "draws an `array` of `string` items"),
        ({"tone": {"ui:widget": "dial"}}, "is no widget"),
        ({"colour": {"ui:widget": "text"}}, "how to draw 'colour', which it does not ask"),
        ({"note": {"widget": "text"}}, "`ui:` options, not 'widget'"),
        ({"ui:order": ["colour"]}, "orders fields it does not ask"),
    ):
        with pytest.raises(AgentError, match=re.escape(sentence)):
            agent(interface={"settings": settings, "settings_ui": wrong})
    with pytest.raises(AgentError, match="say `settings` first"):
        agent(interface={"settings_ui": {}})
    # A Form block is drawn the same way.
    from agentspecs.agents import form_problems

    assert form_problems({"id": "f", "schema": settings, "ui": ui}) == []
    assert form_problems(
        {"id": "f", "schema": settings, "ui": {"live": {"ui:widget": "range"}}}
    ) == [
        "The form 'f''s field 'live' is drawn with 'range', which is a slider: "
        "a `number` or an `integer` with a `minimum` and a `maximum`."
    ]


def test_an_application_is_translated_in_its_spec() -> None:
    """Its words in other languages, by BCP 47 tag; a person reads theirs, else its own."""
    from agentspecs.agents import pick_language

    assert pick_language(["en", "fr", "pt-BR"], ["fr-CA", "en"]) == "fr"
    assert pick_language(["en", "pt-BR"], ["pt"]) == "pt-BR"
    assert pick_language(["en", "PT-br"], ["pt-br"]) == "PT-br"
    assert pick_language(["en"], ["de"]) is None
    top = {
        "welcome_message": "Hello",
        "suggestions": [{"text": "I want a refund.", "summary": "Refund", "category": "Billing"}],
    }
    interface = {
        "commands": [{"name": "sum", "description": "Summarise", "prompt": "Summarise. {input}"}],
        "modes": [
            {
                "id": "depth",
                "label": "Depth",
                "options": [{"id": "quick", "label": "Quick"}, {"id": "deep", "label": "Deep"}],
            }
        ],
        "profiles": [
            {"id": "a", "label": "Support"},
            {
                "id": "b",
                "label": "Sales",
                "suggestions": [{"text": "Prices?", "summary": "Pricing"}],
            },
        ],
        "settings": {
            "type": "object",
            "properties": {"tone": {"type": "string", "enum": ["warm", "dry"], "title": "Tone"}},
        },
        "translations": {
            "fr": {
                "welcome_message": "Bonjour",
                "suggestions": {
                    "Refund": {"summary": "Remboursement", "text": "Je veux être remboursé."},
                    "Pricing": {"summary": "Tarifs"},
                },
                "categories": {"Billing": "Facturation"},
                "settings": {"tone": {"title": "Ton", "options": {"warm": "Chaleureux"}}},
                "commands": {"sum": "Résumer"},
                "modes": {
                    "depth": {"label": "Profondeur", "options": {"quick": {"label": "Rapide"}}}
                },
                "profiles": {"b": {"label": "Ventes"}},
            },
            "pt-BR": {"welcome_message": "Olá"},
        },
    }
    said = agent(**top, interface=interface)
    assert parse_agent(dump_agent(said)) == said
    ui = said.interface
    assert ui.language == "en"
    assert ui.translated(["de", "en"]) is ui
    assert said.translated(["de", "en"]) is said
    in_french = said.translated(["fr-BE"])
    french = in_french.interface
    assert french.language == "fr"
    assert in_french.welcome_message == "Bonjour"
    first = in_french.suggestions[0]
    assert (first.summary, first.text, first.category) == (
        "Remboursement",
        "Je veux être remboursé.",
        "Facturation",
    )
    assert french.commands[0].description == "Résumer"
    assert french.commands[0].prompt == "Summarise. {input}"
    assert (
        french.modes[0].label,
        french.modes[0].options[0].label,
        french.modes[0].options[1].label,
    ) == (
        "Profondeur",
        "Rapide",
        "Deep",
    )
    assert [profile.label for profile in french.profiles] == ["Support", "Ventes"]
    assert french.profiles[1].suggestions[0].summary == "Tarifs"
    assert french.settings["properties"]["tone"]["title"] == "Ton"
    assert french.settings["properties"]["tone"]["enum"] == ["warm", "dry"]
    assert french.settings_ui == {"tone": {"ui:enumNames": ["Chaleureux", "dry"]}}
    assert ui.settings["properties"]["tone"]["title"] == "Tone"
    assert said.translated(["pt"]).welcome_message == "Olá"
    for translations, sentence in (
        ({"french": {}}, "of no language"),
        ({"en": {}}, "no translation into it"),
        ({"fr": {}, "FR": {}}, "are the same language"),
        ({"fr": {"suggestions": {"Nope": {"summary": "Non"}}}}, "the suggestion 'Nope'"),
        ({"fr": {"categories": {"Nope": "Non"}}}, "the category 'Nope'"),
        ({"fr": {"settings": {"size": {"title": "Taille"}}}}, "the setting 'size'"),
        (
            {"fr": {"settings": {"tone": {"options": {"cold": "Froid"}}}}},
            "the value 'cold' of 'tone'",
        ),
        ({"fr": {"commands": {"nope": "Non"}}}, "the command 'nope'"),
        ({"fr": {"modes": {"speed": {}}}}, "the mode 'speed'"),
        (
            {"fr": {"modes": {"depth": {"options": {"slow": {"label": "Lent"}}}}}},
            "the option 'slow' of 'depth'",
        ),
        ({"fr": {"profiles": {"c": {"label": "C"}}}}, "the profile 'c'"),
        ({"fr": {"greeting": "Salut"}}, "greeting"),
    ):
        with pytest.raises(AgentError, match=re.escape(sentence)):
            agent(**top, interface={**interface, "translations": translations})
    with pytest.raises(AgentError, match="no language as BCP 47"):
        agent(interface={"language": "english"})
    support = get_agent("support-desk")
    assert support is not None
    assert support.translated(["fr-FR"]).name == "Service client"
    assert support.translated(["fr-FR"]).suggestions[1].category == "Commandes"
    assert support.translated(["fr-FR"]).id == "support-desk"
    assert support.translated(["ja"]) is support
    written_in_french = agent(
        welcome_message="Bonjour",
        interface={"language": "fr", "translations": {"en": {"welcome_message": "Hello"}}},
    )
    assert written_in_french.translated(["en-GB"]).welcome_message == "Hello"
    assert written_in_french.translated(["fr"]).welcome_message == "Bonjour"


# --- what the spec refuses ------------------------------------------------------------


@pytest.mark.parametrize(
    ("changes", "says"),
    [
        ({"extends": "", "system_prompt_append": "And more."}, "said over the agent it extends"),
        ({"colour": "red"}, "colour is not a field of the spec"),
        ({"schema": "agent.app/v9"}, "written in 'agent.app/v9'"),
        ({"id": "Desk Top"}, "cannot use 'Desk Top' as an id"),
        ({"kind": "worker"}, "a worker says its `goal`"),
        ({"kind": "worker", "goal": "Sort the mail"}, "what starts its work"),
        ({"kind": "decision"}, "says what it decides"),
        ({"decision": {"question": "Which?"}}, "decides nothing"),
        (
            {"samples": {"documents": [{"name": "Price list", "file": "prices.csv", "text": "x"}]}},
            "is not one of its `contents`",
        ),
        (
            {
                "contents": ["Prices"],
                "samples": {"documents": [{"name": "Prices", "file": "a/p.csv", "text": "x"}]},
            },
            "without a folder",
        ),
        (
            {
                "samples": {
                    "alternatives": [{"name": "A", "evidence": "x"}, {"name": "B", "evidence": "y"}]
                }
            },
            "sample alternatives are a decision's",
        ),
        (
            {
                "evals": {
                    "cases": [
                        {"ask": "a", "expect": "b", "files": [{"name": "in/a.csv", "text": "x"}]}
                    ]
                }
            },
            "without a folder",
        ),
        (
            {
                "evals": {
                    "cases": [
                        {"ask": "a", "expect": "b", "files": [{"name": "a.csv", "text": "x"}] * 2}
                    ]
                }
            },
            "two files of a test have the same name",
        ),
        (
            {
                "evals": {
                    "cases": [
                        {
                            "ask": "a",
                            "expect": "b",
                            "files": [{"name": "a.csv", "text": "x" * 120_001}],
                        }
                    ]
                }
            },
            "at most 120,000",
        ),
        ({"mcp_servers": [{"server": "tavily"}, {"server": "tavily:0.0.1"}]}, "same server twice"),
        ({"mcp_servers": [{"server": "tavily", "as": "me"}]}, "mcp_servers.0.as"),
        ({"mcp_servers": [{"server": "odoo", "lent": True}]}, "lent only in the name of who uses"),
        (
            {"mcp_servers": [{"server": "odoo", "as": "owner", "lent": True}]},
            "an `as: owner` connection is the owner's already",
        ),
        (
            {"mcp_servers": [{"server": "tavily", "as": "user", "lent": True}]},
            "does not say its server is `lendable`",
        ),
        (
            {"mcp_servers": [{"server": "no-such-server", "as": "user", "lent": True}]},
            "does not say its server is `lendable`",
        ),
        ({"mcp_servers": [{"server": "odoo", "as": "user", "lent": "true"}]}, "mcp_servers.0.lent"),
        ({"mcp_servers": [{"server": "odoo", "as": "user", "lent": 1}]}, "mcp_servers.0.lent"),
        ({"record": {"keep_for": "forever"}}, "cannot read the retention"),
        ({"evals": {"ready_at": 1.5}}, "evals.ready_at"),
        ({"deployment": {"embedded": {"origins": ["example.com/page"]}}}, "is not an origin"),
        ({"deployment": {"hosted": {"slug": "My App"}}}, "in an address"),
        ({"interface": {"accent": "red"}}, "interface.accent"),
        (
            {"interface": {"surface": {"components": [{"id": "a", "component": "Text"}]}}},
            "starts from the component",
        ),
        (
            {
                "rules": [
                    {"action": "Send", "applies_to": "send", "behaviour": "ask_first"},
                    {"action": "send", "applies_to": "delete", "behaviour": "ask_first"},
                ]
            },
            "same action",
        ),
        (
            {
                "rules": [
                    {"action": "Send", "applies_to": "send", "behaviour": "ask_first"},
                    {"action": "Mail", "applies_to": ["send"], "behaviour": "do_it"},
                ]
            },
            "both apply to 'send'",
        ),
        (
            {"rules": [{"action": "Send", "applies_to": [], "behaviour": "do_it"}]},
            "applies to a class",
        ),
        (
            {
                "rules": [
                    {
                        "action": "Send",
                        "applies_to": ["google-workspace.send_gmail_message"],
                        "behaviour": "ask_first",
                    },
                    {
                        "action": "Mail",
                        "applies_to": ["google-workspace:0.0.1.send_gmail_message"],
                        "behaviour": "do_it",
                    },
                ]
            },
            "both apply to 'google-workspace.send_gmail_message'",
        ),
        (
            {"rules": [{"action": "Send", "applies_to": "send", "behaviour": "maybe"}]},
            "rules.0.behaviour",
        ),
        ({"emoji": "mail"}, "is one emoji"),
        ({"emoji": ""}, "is one emoji"),
        ({"avatar": "AstronautIcon"}, "an avatar is `emoji:"),
        ({"avatar": "emoji:mail"}, "an avatar is `emoji:"),
        ({"avatar": "@datalayer/icons-react:astronaut"}, "an avatar is `emoji:"),
        ({"banner": "svg-terms-hero"}, "named as its drawing is"),
        ({"permissions": {"spaces": [{"space": "a"}, {"space": "a"}]}}, "same Space twice"),
        ({"permissions": {"network": True}}, "permissions.network is not a field"),
        ({"permissions": {"computer": {"shell": "yes please"}}}, "permissions.computer.shell"),
    ],
)
def test_what_is_wrong_is_refused_in_a_sentence(changes: dict, says: str) -> None:
    with pytest.raises(AgentError, match=says):
        agent(**changes)


def test_an_owner_lends_a_connection_in_the_name_of_who_uses_it() -> None:
    """`lent: true` on an `as: user` connection to a lendable server; never its ref alone."""
    found = agent(
        mcp_servers=[
            {"server": "odoo:0.0.1", "as": "user", "lent": True},
            {"server": "odoo-accounting:0.0.1", "as": "user", "lent": False},
            "tavily:0.0.1",
        ]
    )
    lent, own, plain = found.mcp_servers
    assert (lent.lent, lent.acts_as, lent.at_defaults) == (True, ActsAs.USER, False)
    assert (own.lent, own.at_defaults) == (False, False)
    assert (plain.lent, plain.at_defaults) == (False, True)
    assert lent.model_dump(by_alias=True)["lent"] is True


def test_a_worker_trigger_says_when() -> None:
    worker = {"kind": "worker", "goal": "Sort the mail"}
    with pytest.raises(AgentError, match="says its `cron`"):
        agent(**worker, triggers=[{"type": "schedule"}])
    with pytest.raises(AgentError, match="five fields"):
        agent(**worker, triggers=[{"type": "schedule", "cron": "every day"}])
    with pytest.raises(AgentError, match="says its `event`"):
        agent(**worker, triggers=[{"type": "event"}])
    assert agent(**worker, triggers=[{"type": "once", "at": "2026-11-01T08:00:00Z"}]).triggers[0].at


def test_a_reference_that_does_not_resolve_is_a_problem_said_in_words() -> None:
    assert agent_problems(agent(extends="no-such-agent")) == [
        "There is no agent named 'no-such-agent' for it to extend."
    ]
    assert "There is no Frame named 'nope'." in agent_problems(agent(context=["nope"]))
    # An organization's own context resolves among its organization's.
    assert agent_problems(agent(context=["org-house-style"]), ["org-house-style"]) == []
    assert agent_problems(agent(context=["org-house-style"]), []) == [
        "Its organization has no context named 'org-house-style'."
    ]
    assert agent_problems(agent(context=["org-house-style"])) == [
        "'org-house-style' is a context of an organization's own: it is checked with the "
        "organization the agent belongs to, which was not said."
    ]
    assert "There is no Frame named 'nope'." in agent_problems(
        agent(context=["nope"]), ["org-house-style"]
    )
    assert "There is no model named 'nope'." in agent_problems(agent(model="nope"))
    assert "There is no Guard named 'nope'." in agent_problems(agent(checks={"guards": ["nope"]}))
    problems = agent_problems(
        agent(
            rules=[
                {"action": "Search", "applies_to": ["tavily.tavily_search"], "behaviour": "do_it"}
            ]
        )
    )
    assert any("not connected to 'tavily'" in problem for problem in problems)


def test_a_component_is_one_a_ui_renders() -> None:
    """The UI specs' catalogs — what a layout names resolves, or is refused."""
    from agentspecs.agents import component_named

    assert component_named("Table")["standard"] is False  # type: ignore[index]
    assert component_named("ChoicePicker")["standard"] is True  # type: ignore[index]
    assert component_named("Marquee") is None
    refused = agent(interface={"components": ["Text", "Marquee"]})
    assert agent_problems(refused) == ["There is no component named 'Marquee' in the catalog."]
    surface = agent(
        interface={
            "layout": "page",
            "surface": {
                "components": [
                    {"id": "root", "component": "Column", "children": ["ticker"]},
                    {"id": "ticker", "component": "Marquee"},
                ]
            },
        }
    )
    assert agent_problems(surface) == [
        "The surface's 'ticker' is a 'Marquee', which the catalog does not have."
    ]


def test_a_page_composed_for_the_conversation_alone_is_a_problem() -> None:
    """A `chat` layout draws the conversation alone: a surface composed for it is not shown,
    which is said as agent-runtimes' `surfaceUnshown` says it; no catalogue agent does it."""
    page = {"surface": {"components": [{"id": "root", "component": "Text", "text": "Hello"}]}}
    unshown = "Its page is composed but its layout is chat, the conversation alone: choose page or split to show it."
    assert agent_problems(agent(interface=page)) == [unshown]
    assert agent_problems(agent(interface={**page, "layout": "page"})) == []
    assert agent_problems(agent(interface={**page, "layout": "split"})) == []
    assert agent_problems(agent(kind="widget", interface={**page, "layout": "chat"})) == [unshown]
    for identity, found in APPS.items():
        if found.interface.surface is not None and found.interface.surface.components:
            assert found.layout is not Layout.CHAT, identity
    assert AGENT_CATALOGUE["support-desk"].layout is Layout.PAGE


def test_a_rule_on_one_class_of_action_is_written_alone() -> None:
    """As a person writes it, and as agent-runtimes' TypeScript writer does."""
    rules = [
        {"action": "Send", "applies_to": ["send"], "behaviour": "ask_first"},
        {"action": "Draft", "applies_to": ["google-workspace.draft"], "behaviour": "do_it"},
        {"action": "Write", "applies_to": ["write", "publish"], "behaviour": "ask_first"},
    ]
    written = dump_agent(agent(rules=rules))["rules"]
    assert [rule["applies_to"] for rule in written] == [
        "send",
        ["google-workspace.draft"],
        ["write", "publish"],
    ]


def test_a_gate_reads_a_guard_the_application_runs() -> None:
    alone = agent_problems(agent(checks={"gates": ["low-confidence-review:0.0.1"]}))
    assert any("reads the Guard 'confidence-guard:0.0.1'" in problem for problem in alone)
    together = agent(checks={"gates": ["low-confidence-review"], "guards": ["confidence-guard"]})
    assert agent_problems(together) == []


def test_a_decision_is_asked_of_a_model_that_answers_decisions() -> None:
    def deciding(model: str) -> AgentSpec:
        return agent(kind="decision", decision={"question": "Which?", "decision_model": model})

    assert agent_problems(deciding("cloudflare:gtw/typesafe/jev")) == []
    assert any("to decide with" in problem for problem in agent_problems(deciding("typesafe/jev")))
    chat_model = "bedrock:us.anthropic.claude-sonnet-4-6"
    assert any(
        "does not answer typed decisions" in problem
        for problem in agent_problems(deciding(chat_model))
    )


def test_a_rule_names_a_tool_its_connection_reaches() -> None:
    scoped = agent(
        mcp_servers=[{"server": "google-workspace", "access": "write", "only": ["*gmail*"]}],
        rules=[
            {
                "action": "Search the Drive",
                "applies_to": ["google-workspace.search_drive_files"],
                "behaviour": "do_it",
            }
        ],
    )
    assert any("leaves out" in problem for problem in agent_problems(scoped))


def test_writing_through_a_server_nobody_classed_is_a_problem() -> None:
    problems = agent_problems(agent(mcp_servers=[{"server": "github", "access": "write"}]))
    assert any("nobody has classed" in problem for problem in problems)
    assert agent_problems(agent(mcp_servers=[{"server": "github", "access": "read"}])) == []


def test_a_directory_whose_application_does_not_resolve_is_refused(tmp_path: pathlib.Path) -> None:
    (tmp_path / "broken.yaml").write_text(
        yaml.safe_dump(
            {"id": "broken", "name": "Broken", "kind": "chat", "extends": "no-such-agent"}
        )
    )
    with pytest.raises(AgentError, match="There is no agent named"):
        load_agents(tmp_path)
    (tmp_path / "broken.yaml").write_text(
        yaml.safe_dump({"id": "other", "name": "X", "kind": "chat"})
    )
    with pytest.raises(AgentError, match="named for id 'broken'"):
        load_agents(tmp_path)


def test_an_application_has_a_face_and_reaches_nothing_it_was_not_granted() -> None:
    plain = agent()
    # Until its builder picks one, the eyes.
    assert plain.emoji == "\U0001f440"
    assert plain.permissions.spaces == []
    computer = plain.permissions.computer
    assert (computer.browse, computer.files, computer.shell) == (False, False, False)
    granted = agent(
        emoji="\U0001f4ec",
        permissions={
            "spaces": [{"space": "support", "access": "write"}],
            "computer": {"browse": True},
        },
    )
    assert granted.emoji == "\U0001f4ec"
    assert granted.permissions.spaces[0].access is Access.WRITE
    assert granted.permissions.computer.browse and not granted.permissions.computer.shell
    # Every agent of the catalogue has a face of its own.
    # A home page demo (tagged `demo`) keeps the face the home page shows.
    faces = [found.emoji for found in APPS.values() if "demo" not in found.tags]
    assert len(set(faces)) == len(faces) and "\U0001f440" not in faces


def test_an_application_chooses_its_avatar_and_banner_as_a_person_does() -> None:
    plain = agent()
    # Unchosen: the emoji stands for the avatar, the id seeds the banner —
    # and nothing is written for either.
    assert (plain.avatar, plain.banner) == ("", "")
    assert "avatar" not in dump_agent(plain) and "banner" not in dump_agent(plain)
    chosen = agent(avatar=" @datalayer/icons-react:AstronautIcon ", banner="SvgTutorialsHero")
    assert (chosen.avatar, chosen.banner) == (
        "@datalayer/icons-react:AstronautIcon",
        "SvgTutorialsHero",
    )
    assert agent(avatar="emoji:🚀").avatar == "emoji:🚀"
    written = list(dump_agent(chosen))
    # Beside its emoji, in the order the spec declares them.
    assert written.index("avatar") == written.index("banner") - 1
    assert parse_agent(dump_agent(chosen)) == chosen
    # A validator outside Python checks the same shape.
    pattern = re.compile(json_schema()["properties"]["avatar"]["pattern"])
    for kept in ("@datalayer/icons-react:AstronautIcon", "", " emoji:🚀 ", "emoji:👩‍💻"):
        assert pattern.match(kept), kept
    for refused in (
        "AstronautIcon",
        "an astronaut",
        "emoji:mail",
        "@datalayer/icons-react:Astronaut",
    ):
        assert not pattern.match(refused), refused
    banner = re.compile(json_schema()["properties"]["banner"]["pattern"])
    assert banner.match("SvgTutorialsHero") and not banner.match("svg-terms-hero")


# --- what a rule decides ----------------------------------------------------------------


def test_reading_needs_no_rule_and_anything_that_acts_waits_for_a_person() -> None:
    assert DEFAULT_BEHAVIOURS[ActionClass.READ] is Behaviour.DO_IT
    for acting in ACTING:
        assert DEFAULT_BEHAVIOURS[acting] is Behaviour.ASK_FIRST
    plain = agent()
    assert behaviour_for(plain, "google-workspace.search_gmail_messages") is Behaviour.DO_IT
    assert behaviour_for(plain, "google-workspace.draft_gmail_message") is Behaviour.ASK_FIRST
    assert behaviour_for(plain, "google-workspace.send_gmail_message") is Behaviour.ASK_FIRST


@pytest.mark.parametrize("action", list(ActionClass))
@pytest.mark.parametrize("behaviour", list(Behaviour))
def test_a_rule_on_a_class_decides_every_tool_of_that_class(
    action: ActionClass, behaviour: Behaviour
) -> None:
    ruled = agent(
        rules=[{"action": "The rule", "applies_to": action.value, "behaviour": behaviour.value}]
    )
    assert behaviour_for(ruled, "google-workspace.some_tool", classes=[action]) is behaviour


def test_a_tool_of_several_classes_takes_the_most_restricted() -> None:
    assert (
        strictest([Behaviour.DO_IT, Behaviour.ASK_FIRST, Behaviour.IF_ASKED]) is Behaviour.ASK_FIRST
    )
    ruled = agent(
        rules=[
            {"action": "Write", "applies_to": "write", "behaviour": "do_it"},
            {"action": "Delete", "applies_to": "delete", "behaviour": "leave_to_me"},
        ]
    )
    # manage_event writes, sends and deletes: the delete rule wins over the write rule.
    assert behaviour_for(ruled, "google-workspace.manage_event") is Behaviour.LEAVE_TO_ME
    assert behaviour_for(ruled, "google-workspace.draft_gmail_message") is Behaviour.DO_IT


def test_a_rule_that_names_a_tool_wins_over_the_rule_on_its_class() -> None:
    ruled = agent(
        rules=[
            {"action": "Write", "applies_to": "write", "behaviour": "ask_first"},
            {
                "action": "Label",
                "applies_to": ["google-workspace:0.0.1.modify_gmail_message_labels"],
                "behaviour": "do_it",
            },
        ]
    )
    label = "google-workspace.modify_gmail_message_labels"
    assert behaviour_for(ruled, label, arguments={"remove_label_ids": ["INBOX"]}) is Behaviour.DO_IT
    assert behaviour_for(ruled, "google-workspace.draft_gmail_message") is Behaviour.ASK_FIRST


def test_a_rule_that_names_a_tool_does_not_cover_what_its_arguments_make_it_do_besides() -> None:
    label = "google-workspace.modify_gmail_message_labels"
    ruled = agent(
        rules=[{"action": "Label and archive", "applies_to": [label], "behaviour": "do_it"}]
    )
    # Labelling is done. Trashing is a deletion, and no rule lets it: it waits for a person.
    assert behaviour_for(ruled, label, arguments={"add_label_ids": ["STARRED"]}) is Behaviour.DO_IT
    assert (
        behaviour_for(ruled, label, arguments={"add_label_ids": ["TRASH"]}) is Behaviour.ASK_FIRST
    )
    # Nobody said what it is asked: the worst it can do.
    assert behaviour_for(ruled, label) is Behaviour.ASK_FIRST
    forbidden = agent(
        rules=[
            {"action": "Label and archive", "applies_to": [label], "behaviour": "do_it"},
            {"action": "Delete", "applies_to": "delete", "behaviour": "leave_to_me"},
        ]
    )
    assert (
        behaviour_for(forbidden, label, arguments={"add_label_ids": ["TRASH"]})
        is Behaviour.LEAVE_TO_ME
    )
    assert (
        behaviour_for(forbidden, label, arguments={"remove_label_ids": ["INBOX"]})
        is Behaviour.DO_IT
    )


def test_a_tool_nobody_classed_is_left_to_the_person_unless_a_rule_names_it() -> None:
    assert behaviour_for(agent(), "google-workspace.a_tool_added_tomorrow") is Behaviour.LEAVE_TO_ME
    named = agent(
        rules=[
            {
                "action": "New",
                "applies_to": ["google-workspace.a_tool_added_tomorrow"],
                "behaviour": "ask_first",
            }
        ]
    )
    assert behaviour_for(named, "google-workspace.a_tool_added_tomorrow") is Behaviour.ASK_FIRST


def test_an_application_reaches_nothing_it_does_not_name() -> None:
    # Not connected: even a search is left to the person.
    assert behaviour_for(agent(), "tavily.tavily_search") is Behaviour.LEAVE_TO_ME
    # Connected, but the connection leaves the tool out.
    scoped = agent(
        mcp_servers=[{"server": "google-workspace", "access": "write", "only": ["*gmail*"]}]
    )
    assert behaviour_for(scoped, "google-workspace.search_gmail_messages") is Behaviour.DO_IT
    assert behaviour_for(scoped, "google-workspace.search_drive_files") is Behaviour.LEAVE_TO_ME


def test_a_connection_that_only_reads_carries_no_tool_that_acts() -> None:
    reader = agent(
        mcp_servers=[{"server": "google-workspace", "access": "read"}],
        rules=[{"action": "Send", "applies_to": "send", "behaviour": "do_it"}],
    )
    assert reader.mcp_servers[0].access is Access.READ
    assert behaviour_for(reader, "google-workspace.search_gmail_messages") is Behaviour.DO_IT
    # The rule says do it; the connection says it cannot.
    assert behaviour_for(reader, "google-workspace.send_gmail_message") is Behaviour.LEAVE_TO_ME


def test_a_forward_outside_the_organization_publishes() -> None:
    send = "google-workspace.send_gmail_message"
    mailbox = {"user_google_email": "eric@datalayer.io"}
    # A reply, to anybody, is a send.
    assert classes_of(send, {**mailbox, "to": "client@acme.com", "thread_id": "t1"}) == (
        ActionClass.SEND,
    )
    # A forward inside the organization is a send.
    inside = {**mailbox, "to": "Ana <ana@datalayer.io>", "forward_message_id": "m1"}
    assert classes_of(send, inside) == (ActionClass.SEND,)
    # A forward with anybody outside, whichever field names them, also publishes.
    for outside in (
        {**inside, "to": "lawyer@firm.com"},
        {**inside, "cc": ["ana@datalayer.io", "lawyer@firm.com"]},
        {**inside, "bcc": "ana@datalayer.io, x@gmail.com"},
    ):
        assert classes_of(send, outside) == (ActionClass.SEND, ActionClass.PUBLISH), outside
    # Fails closed: a forward that does not say its mailbox is outside.
    assert forwards_outside(
        "google-workspace",
        "send_gmail_message",
        {"to": "ana@datalayer.io", "forward_message_id": "m1"},
    )
    # Another tool, or no call, is not told anything.
    assert not forwards_outside(
        "google-workspace", "draft_gmail_message", {**inside, "to": "x@y.z"}
    )
    assert classes_of(send) == (ActionClass.SEND,)


def test_inbox_triage_forwards_outside_nothing_and_leaves_it_to_me() -> None:
    triage = AGENT_CATALOGUE["inbox-triage"]
    send = "google-workspace.send_gmail_message"
    mailbox = {"user_google_email": "eric@datalayer.io"}
    assert (
        behaviour_for(
            triage, send, arguments={**mailbox, "to": "client@acme.com", "thread_id": "t"}
        )
        is Behaviour.ASK_FIRST
    )
    forward = {**mailbox, "forward_message_id": "m1"}
    assert (
        behaviour_for(triage, send, arguments={**forward, "to": "ana@datalayer.io"})
        is Behaviour.ASK_FIRST
    )
    assert (
        behaviour_for(triage, send, arguments={**forward, "to": "lawyer@firm.com"})
        is Behaviour.LEAVE_TO_ME
    )
    # Its rules say the four behaviours, with the defaults of the plan.
    said = {rule.action: rule.behaviour for rule in triage.rules}
    assert said["Label and archive a message"] is Behaviour.DO_IT
    assert said["Draft a reply"] is Behaviour.DO_IT
    assert said["Send a message"] is Behaviour.ASK_FIRST
    assert said["Delete anything"] is Behaviour.LEAVE_TO_ME
    assert (
        said["Forward outside the organization, share or publish anything"] is Behaviour.LEAVE_TO_ME
    )
    # When a message arrives, it is told what to do.
    [arrives] = [trigger for trigger in triage.triggers if trigger.event == "email_received"]
    assert "Send nothing yourself" in arrives.prompt


def test_inbox_triage_reads_and_drafts_alone_sends_on_approval_and_deletes_nothing() -> None:
    triage = AGENT_CATALOGUE["inbox-triage"]
    decided = {ref.split(".")[1]: behaviour for ref, behaviour in tool_behaviours(triage).items()}
    assert decided["search_gmail_messages"] is Behaviour.DO_IT
    assert decided["modify_gmail_message_labels"] is Behaviour.DO_IT
    assert decided["draft_gmail_message"] is Behaviour.DO_IT
    assert decided["send_gmail_message"] is Behaviour.ASK_FIRST
    # Creating a filter or a label is asked; deleting one is never done.
    assert decided["manage_gmail_filter"] is Behaviour.ASK_FIRST
    assert decided["manage_gmail_label"] is Behaviour.ASK_FIRST
    for tool, arguments in (
        ("manage_gmail_label", {"action": "delete"}),
        ("manage_gmail_filter", {"action": "delete"}),
        ("modify_gmail_message_labels", {"add_label_ids": ["TRASH"]}),
        ("batch_modify_gmail_message_labels", {"add_label_ids": ["SPAM"]}),
    ):
        assert (
            behaviour_for(triage, f"google-workspace.{tool}", arguments=arguments)
            is Behaviour.LEAVE_TO_ME
        ), tool
    # And it says so: where what a tool is asked changes what it does.
    escalations = tool_escalations(triage)
    assert escalations["google-workspace.modify_gmail_message_labels"] == [
        {
            "argument": "add_label_ids",
            "classes": ["delete"],
            "includes": ["TRASH", "SPAM"],
            "behaviour": "leave_to_me",
        }
    ]
    # Nothing outside the mailbox is reached, and nothing it reaches sends by itself.
    reached = {
        name for name, behaviour in decided.items() if behaviour is not Behaviour.LEAVE_TO_ME
    }
    assert reached and all("gmail" in name for name in reached)
    alone = {name for name, behaviour in decided.items() if behaviour is Behaviour.DO_IT}
    for name in alone:
        classes = set(classes_of(f"google-workspace.{name}", {}))
        assert classes <= {ActionClass.READ, ActionClass.WRITE}, name
    # No argument of any call makes it delete, publish or buy by itself.
    for ref in tool_behaviours(triage):
        for condition in server_tool_conditions(
            server_specs()["google-workspace"], ref.split(".")[1]
        ):
            values = condition.includes or condition.equals
            arguments = {condition.argument: [values[0]] if condition.includes else values[0]}
            assert behaviour_for(triage, ref, arguments=arguments) is not Behaviour.DO_IT, ref


def test_a_server_classed_by_a_pattern_is_reported_by_that_pattern(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from agentspecs import agents as module

    servers = dict(module._catalogue("mcp-servers"))
    servers["drawer"] = {
        "id": "drawer",
        "actions": {"checked": "2026-10-02", "tools": {"generate_*": "read", "erase_*": "delete"}},
    }
    monkeypatch.setitem(module._CATALOGUES, "mcp-servers", servers)
    reader = agent(mcp_servers=[{"server": "drawer", "access": "read"}])
    assert tool_behaviours(reader) == {
        "drawer.generate_*": Behaviour.DO_IT,
        "drawer.erase_*": Behaviour.LEAVE_TO_ME,
    }
    writer = agent(mcp_servers=[{"server": "drawer", "access": "write"}])
    assert tool_behaviours(writer)["drawer.erase_*"] is Behaviour.ASK_FIRST


def test_web_investigator_only_reads() -> None:
    research = AGENT_CATALOGUE["web-investigator"]
    assert research.rules == []
    assert set(tool_behaviours(research).values()) == {Behaviour.DO_IT}
    assert all(is_read_only(classes_of(ref)) for ref in tool_behaviours(research))


# --- the schema -------------------------------------------------------------------------


def test_the_published_schema_is_the_one_the_code_writes() -> None:
    assert SCHEMA_PATH.read_text() == schema_text(), (
        "run `python -m agentspecs.agents` to write it again"
    )


def test_the_schema_names_the_fields_as_the_yaml_does() -> None:
    schema = json_schema()
    assert schema["title"] == "Agentspec"
    assert {
        "schema",
        "id",
        "kind",
        "extends",
        "mcp_servers",
        "rules",
        "interface",
        "evals",
        "record",
        "suggestions",
        "welcome_message",
        "voice",
        "code_tools",
    } <= set(schema["properties"])
    assert not {"agent", "connections", "tests", "instructions", "tools", "team"} & set(
        schema["properties"]
    )
    assert "as" in schema["$defs"]["AgentConnection"]["properties"]
    assert schema["$defs"]["AgentConnection"]["properties"]["lent"]["type"] == "boolean"
    assert schema["additionalProperties"] is False
    # A validator outside Python refuses another version too.
    assert schema["properties"]["schema"]["const"] == AGENT_SCHEMA
    assert json.loads(SCHEMA_PATH.read_text())["$id"].endswith(f"{AGENT_SCHEMA}.json")


def test_every_application_file_is_named_for_its_id() -> None:
    for path in AGENTS_DIR.glob("*.yaml"):
        assert yaml.safe_load(path.read_text())["id"] == path.stem


def test_the_reference_says_every_field_and_is_the_one_in_the_docs() -> None:
    from agentspecs.agents.reference import REFERENCE_PATH, reference_markdown

    page = reference_markdown()
    schema = json_schema()
    for name in schema["properties"]:
        assert f"| `{name}`" in page, name
    for name, spec in schema["$defs"].items():
        assert name in page, name
    # An example of every field…
    for name in schema["properties"]:
        assert f"### `{name}`" in page, f"no example of {name}"
    # …and the ones written for the reference are ones the spec accepts.
    from agentspecs.agents.reference import EXTRA_EXAMPLES

    base = yaml.safe_load(
        (Path(agentspecs.agents.__file__).parent / "web-investigator.yaml").read_text()
    )
    for key, value in EXTRA_EXAMPLES.items():
        document = {**base, key: value}
        if key in ("pap", "pact", "a2a"):
            # A block configuring a protocol is read with its protocol listed.
            document["protocols"] = [{"pap": "poppy"}.get(key, key)]
        parse_agent(document)
    if REFERENCE_PATH.exists():
        assert REFERENCE_PATH.read_text() == page, "run `python -m agentspecs.agents`"


# --- whether its conversations may suggest tests ----------------------------


def test_conversations_suggest_no_test_unless_said() -> None:
    assert agent().record.suggest_tests is False
    assert "suggest_tests" not in dump_agent(agent()).get("record", {})
    allowed = agent(record={"suggest_tests": True})
    assert allowed.record.suggest_tests is True
    assert dump_agent(allowed)["record"]["suggest_tests"] is True
    with pytest.raises(AgentError, match="record.suggest_tests"):
        agent(record={"suggest_tests": "yes please"})


# --- outputs --------------------------------------------------------------------------


def test_outputs_are_plain_text_alone_unless_said() -> None:
    assert agent().interface.outputs == []


def test_accounting_answers_in_markdown_a_notebook_and_components() -> None:
    accounting = get_agent("accounting")
    assert accounting is not None
    assert accounting.interface.outputs == [
        "text/markdown",
        "application/x-ipynb+json",
        "application/json+a2ui",
    ]
    assert agent_problems(accounting) == []
    # Written back as it was read.
    assert dump_agent(accounting)["interface"]["outputs"] == [
        "text/markdown",
        "application/x-ipynb+json",
        "application/json+a2ui",
    ]


def test_the_scenes_members_answer_with_components_of_the_catalog() -> None:
    """Every member on a runtime offers the catalog's surface, A2UI's media type."""
    from agentspecs.agents import output_media_types

    assert "application/json+a2ui" in output_media_types()
    for member in (
        "accounting",
        "month-end-close",
        "crop-monitoring",
        "disaster-assessment",
        "change-detection",
    ):
        outputs = AGENT_CATALOGUE[member].interface.outputs
        assert outputs[0] == "text/markdown" and "application/json+a2ui" in outputs, member


@pytest.mark.parametrize(
    "outputs, refusal",
    [
        (["notebook"], "'notebook' is not a media type"),
        (["Text/Markdown"], "is not a media type"),
        (["text/markdown; charset=utf-8"], "is not a media type"),
        (["text/markdown", "text/markdown"], "an output is named twice"),
        (["application/x-ipynb+json"], "words first"),
        ("text/markdown", "valid list"),
    ],
)
def test_an_output_that_is_not_a_media_type_is_refused(outputs: object, refusal: str) -> None:
    with pytest.raises(AgentError, match=re.escape(refusal)):
        agent(interface={"outputs": outputs})


def test_an_output_the_catalogue_does_not_give_is_a_problem() -> None:
    from agentspecs.agents import output_media_types

    assert "application/x-ipynb+json" in output_media_types()
    found = agent(interface={"outputs": ["text/plain", "application/x-unknown"]})
    assert any(
        "'application/x-unknown' is no format of the outputs catalogue" in p
        for p in agent_problems(found)
    )


# --- what the record keeps, as its record or its Track says ---------------


def test_the_record_keeps_what_it_says_for_as_long_as_it_says() -> None:
    from agentspecs.agents import kept_record

    kept = kept_record("90_days", ["conversations", "actions", "conversations"])
    assert (kept.days, kept.include, kept.track) == (90, ("conversations", "actions"), "")


def test_a_track_decides_the_retention_and_keeps_its_items_besides() -> None:
    from agentspecs.agents import TRACK_KEEPS, kept_record
    from agentspecs.tracks import TrackItem, get_track

    kept = kept_record("30_days", ["conversations"], "financial-reporting:0.0.1")
    assert kept.track == "financial-reporting"
    assert kept.days == get_track("financial-reporting").retention_days == 2555
    assert kept.include[0] == "conversations"
    assert {"actions", "approvals", "checks", "decisions", "outputs", "sources"} <= set(
        kept.include
    )
    # Every item a Track keeps is one a Track may include, kept as a record item.
    assert set(TRACK_KEEPS) <= {item.value for item in TrackItem}
    record_items = {item.value for item in agentspecs.agents.RecordItem}
    assert all(set(words) <= record_items for words in TRACK_KEEPS.values())


def test_the_pipeline_report_keeps_what_its_track_says() -> None:
    from agentspecs.agents import get_agent, kept_record

    agent = get_agent("pipeline-report")
    kept = kept_record(agent.record.keep_for, agent.record.include, agent.checks.track)
    assert kept.track == "financial-reporting" and kept.days == 2555


def test_a_track_the_catalogue_does_not_have_is_said() -> None:
    from agentspecs.agents import AgentError, kept_record

    with pytest.raises(AgentError, match="There is no Track named 'ghost'"):
        kept_record("1_years", [], "ghost")


def test_a_form_asks_named_fields() -> None:
    """A Form block is the JSON Schema of what it asks — an object
    whose fields are named, each required one among them."""

    def page(form: dict) -> AgentSpec:
        return agent(
            interface={
                "layout": "page",
                "surface": {
                    "components": [
                        {"id": "root", "component": "Column", "children": ["quote"]},
                        {"id": "quote", "component": "Form", **form},
                    ]
                },
            }
        )

    seats = {
        "type": "object",
        "required": ["seats"],
        "properties": {"seats": {"type": "integer", "minimum": 1}},
    }
    assert agent_problems(page({"schema": seats})) == []
    assert agent_problems(page({})) == [
        "The form 'quote' has no fields: its schema is the JSON Schema of what it asks."
    ]
    assert agent_problems(page({"schema": {"type": "string"}})) == [
        "The form 'quote' asks for no named field: its schema is an object with properties."
    ]
    assert agent_problems(page({"schema": {**seats, "required": ["seats", "reason"]}})) == [
        "The form 'quote' requires 'reason', which it does not ask."
    ]


def test_settings_are_a_form() -> None:
    """One form kind: an agent's settings are the JSON Schema
    of a form, checked as a Form block's are (`form_problems`); the old list of
    settings is refused, not read."""
    tone = {"type": "string", "title": "Tone", "enum": ["warm", "dry"], "default": "warm"}
    spec = agent(interface={"settings": {"type": "object", "properties": {"tone": tone}}})
    assert spec.interface.settings["properties"]["tone"] == tone
    assert agent(interface={}).interface.settings is None
    with pytest.raises(AgentError, match="not a list of settings"):
        agent(
            interface={
                "settings": [
                    {"id": "tone", "type": "select", "label": "Tone", "options": ["warm", "dry"]}
                ]
            }
        )
    with pytest.raises(AgentError, match="The form 'settings' asks for no named field"):
        agent(interface={"settings": {"type": "object", "properties": {}}})
    with pytest.raises(
        AgentError, match="The form 'settings' requires 'depth', which it does not ask"
    ):
        agent(
            interface={
                "settings": {"type": "object", "required": ["depth"], "properties": {"tone": tone}}
            }
        )


def test_the_catalogue_settings_are_forms() -> None:
    """Every agent of the catalogue with settings says them as a form, each
    field with a title and a default its own schema takes."""
    import jsonschema

    from agentspecs.agents import list_agents

    with_settings = {
        spec.id: spec.interface.settings for spec in list_agents() if spec.interface.settings
    }
    assert {
        "quote-calculator",
        "support-desk",
        "web-investigator",
        "customer-interview",
        "report-from-a-file",
    } <= set(with_settings)
    for identity, form in with_settings.items():
        for name, field in form["properties"].items():
            assert field.get("title"), f"{identity}: {name} has no title"
            assert "default" in field, f"{identity}: {name} has no default"
            jsonschema.validate(field["default"], field)


# --- what its code declares -------------------------------------------------


def test_an_application_declares_tools_of_its_own_that_the_rules_decide() -> None:
    """`@app.tool` — a tool written in its code, named, said in what it does, ruled by name."""
    plain = agent()
    assert plain.code_tools == [] and plain.tool("lookup") is None
    lookup = {
        "name": "lookup_order",
        "description": "Find an order by its number.",
        "parameters": {
            "type": "object",
            "properties": {"number": {"type": "string"}},
            "required": ["number"],
        },
        "does": ["read"],
    }
    refund = {"name": "refund", "description": "Refund an order.", "does": ["write", "buy"]}
    said = agent(code_tools=[lookup, refund])
    assert dump_agent(said)["code_tools"] == [lookup, refund]
    assert parse_agent(dump_agent(said)) == said
    assert said.tool("refund") is not None and said.tool("refund").parameters == {
        "type": "object",
        "properties": {},
    }
    # What it does decides it, as a tool of the catalogue's classes does.
    assert behaviour_for(said, "lookup_order") is Behaviour.DO_IT
    assert behaviour_for(said, "refund") is Behaviour.ASK_FIRST
    # A rule names it by its name alone, and is not refused.
    ruled = agent(
        code_tools=[refund],
        rules=[{"action": "Refund", "applies_to": ["refund"], "behaviour": "do_it"}],
    )
    assert behaviour_for(ruled, "refund") is Behaviour.DO_IT
    assert agent_problems(ruled) == []
    unknown = agent(rules=[{"action": "Refund", "applies_to": ["refund"], "behaviour": "do_it"}])
    assert any("refund" in problem for problem in agent_problems(unknown))
    for wrong, said_why in (
        ({**refund, "name": "two words"}, "code_tools.0.name"),
        ({**refund, "does": []}, "code_tools.0.does"),
        ({**refund, "does": ["read", "read"]}, "each thing it does once"),
        ({**refund, "description": ""}, "code_tools.0.description"),
        ({**refund, "parameters": {"type": "string"}}, "JSON Schema of an object"),
        ({**refund, "does": ["fly"]}, "code_tools.0.does"),
        ({k: v for k, v in refund.items() if k != "does"}, "code_tools.0.does"),
    ):
        with pytest.raises(AgentError, match=re.escape(said_why)):
            agent(code_tools=[wrong])
    with pytest.raises(AgentError, match="two of its tools have the same name"):
        agent(code_tools=[refund, refund])
    with pytest.raises(AgentError, match="has the name of a backend tool"):
        agent(code_tools=[{**refund, "name": "current_time"}], backend_tools=["current_time"])


def test_an_application_declares_checks_and_tests_written_in_its_code() -> None:
    """`@app.check` at a stage, `@app.test` deciding a case: declared by name, said in words."""
    plain = agent()
    assert plain.checks.code == []
    check = {"name": "no_prices", "on": "answer", "description": "It never quotes a price."}
    said = agent(
        checks={
            "code": [
                check,
                {"name": "small_refunds", "on": "tool_call", "description": "Refunds stay small."},
            ]
        }
    )
    assert dump_agent(said)["checks"]["code"][0] == check
    assert parse_agent(dump_agent(said)) == said
    assert [item.on.value for item in said.checks.code] == ["answer", "tool_call"]
    with pytest.raises(AgentError, match="checks.code.0.on"):
        agent(checks={"code": [{**check, "on": "start"}]})
    with pytest.raises(AgentError, match="checks.code.0.description"):
        agent(checks={"code": [{**check, "description": ""}]})
    with pytest.raises(AgentError, match="two checks of its code have the same name"):
        agent(checks={"code": [check, check]})
    case = {
        "ask": "Interview me.",
        "expect": "It never asks a leading question.",
        "code": "no_leading_question",
    }
    tested = agent(evals={"cases": [case, {"ask": "Hi", "expect": "It greets."}]})
    assert dump_agent(tested)["evals"]["cases"] == [case, {"ask": "Hi", "expect": "It greets."}]
    assert tested.evals.cases[1].code == ""
    with pytest.raises(AgentError, match="evals.cases.0.code"):
        agent(evals={"cases": [{**case, "code": "not a name"}]})
    with pytest.raises(AgentError, match="decided by the same function"):
        agent(evals={"cases": [case, {**case, "ask": "Again."}]})
    schema = json_schema()["$defs"]
    assert schema["CheckStage"]["enum"] == ["answer", "tool_call"]
    assert set(schema["AgentCodeTool"]["required"]) == {"name", "description", "does"}


# --- a widget's page written in its code ------------------------------------

PAGE = {
    "function": "quote",
    "inputs": {
        "type": "object",
        "properties": {
            "seats": {
                "type": "integer",
                "title": "Seats",
                "minimum": 1,
                "maximum": 1000,
                "default": 10,
            },
            "plan": {
                "type": "string",
                "title": "Plan",
                "enum": ["Team", "Business"],
                "default": "Team",
            },
        },
        "required": ["seats"],
    },
    "inputs_ui": {"seats": {"ui:widget": "range"}},
    "outputs": [
        {"name": "total", "title": "Total"},
        {"name": "lines", "component": "Table", "props": {"columns": ["item", "amount"]}},
        {
            "name": "by_month",
            "component": "Chart",
            "props": {"kind": "bar", "x": "month", "y": "amount"},
        },
    ],
}


def test_a_widget_has_a_page_of_inputs_and_outputs() -> None:
    from agentspecs.agents import PAGE_OUTPUT_COMPONENTS, AgentPage

    said = agent(kind="widget", interface={"page": PAGE})
    page = said.interface.page
    assert isinstance(page, AgentPage)
    assert page.function == "quote" and page.live is True
    assert [output.component for output in page.outputs] == ["Text", "Table", "Chart"]
    assert dump_agent(said)["interface"]["page"]["outputs"][0] == {
        "name": "total",
        "title": "Total",
    }
    assert parse_agent(dump_agent(said)) == said
    assert PAGE_OUTPUT_COMPONENTS == {
        "Text": "text",
        "Image": "url",
        "Table": "rows",
        "Chart": "points",
    }
    assert (
        agent(kind="widget", interface={"page": {**PAGE, "live": False}}).interface.page.live
        is False
    )


def test_a_page_is_refused_in_sentences() -> None:
    def outputs(*items: dict) -> dict:
        return {**PAGE, "outputs": list(items)}

    for wrong, sentence in (
        (outputs(), "at least 1 item"),
        (outputs({"name": "a"}, {"name": "a"}), "two outputs of its page have the same name"),
        (
            outputs({"name": "a", "component": "Video"}),
            "an output is one of Text, Image, Table, Chart",
        ),
        (outputs({"name": "a", "component": "Table"}), "is a Table without 'columns'"),
        (
            outputs({"name": "a", "component": "Chart", "props": {"kind": "bar"}}),
            "without 'x', 'y'",
        ),
        (outputs({"name": "a", "props": {"text": "x"}}), "what it shows is its value"),
        (outputs({"name": "a b"}), "should match pattern"),
        ({**PAGE, "inputs": {"type": "object", "properties": {}}}, "asks for no named field"),
        ({**PAGE, "inputs_ui": {"plan": {"ui:widget": "range"}}}, "is a slider"),
        ({**PAGE, "function": "not a name"}, "should match pattern"),
    ):
        with pytest.raises(AgentError, match=re.escape(sentence)):
            agent(kind="widget", interface={"page": wrong})
    with pytest.raises(
        AgentError, match="a page of inputs and outputs is a widget's: a chat agent has none"
    ):
        agent(interface={"page": PAGE})
    settings = {"type": "object", "properties": {"plan": {"type": "string"}}}
    with pytest.raises(AgentError, match="'plan' is both a setting and an input of its page"):
        agent(kind="widget", interface={"page": PAGE, "settings": settings})


# --- components its developer wrote -----------------------------------------

GAUGE = {
    "name": "Gauge",
    "description": "A dial, from nothing to its most.",
    "props": {
        "type": "object",
        "properties": {
            "label": {"type": "string", "title": "Label"},
            "most": {"type": "number", "default": 100},
            "tone": {"enum": ["calm", "loud"]},
        },
        "required": ["label"],
    },
    "shows": ["value"],
    "sends": ["chosen"],
    "source": "https://elements.example.com/gauge.js",
    "integrity": "sha384-oqVuAfXRKap7fdgcCY5uykM6+R9GqQ8K/uxy9rx7HNQlGYl1kPzQho1wx4JwY8wC",
    "example": {"label": "Load", "value": 42},
}


def test_a_component_its_developer_wrote_is_its_own_and_reviewed_as_the_catalogs() -> None:
    said = agent(
        interface={
            "custom_components": [GAUGE],
            "components": ["Gauge", "Text"],
            "layout": "split",
            "surface": {
                "components": [
                    {"id": "root", "component": "Column", "children": ["load"]},
                    {
                        "id": "load",
                        "component": "Gauge",
                        "label": "Load",
                        "value": {"path": "/load"},
                    },
                ]
            },
        }
    )
    gauge = said.interface.custom_component("Gauge")
    assert gauge is not None and gauge.height == 240 and gauge.sends == ["chosen"]
    assert agent_problems(said) == []
    assert parse_agent(dump_agent(said)) == said
    entry = gauge.catalog_entry("0.0.1")
    assert entry["id"] == "Gauge" and entry["category"] == "custom" and entry["standard"] is False
    assert entry["bindings"] == {"shows": ["value"], "sends": ["chosen"]} and entry["events"] == [
        "send"
    ]
    # Another agent does not have it: the catalog is not opened.
    assert agent_problems(agent(interface={"components": ["Gauge"]})) == [
        "There is no component named 'Gauge' in the catalog."
    ]
    wrong = {"id": "load", "component": "Gauge", "most": "a lot", "colour": "red", "weight": 1}
    surface = {"components": [{"id": "root", "component": "Column", "children": ["load"]}, wrong]}
    assert agent_problems(
        agent(interface={"custom_components": [GAUGE], "layout": "split", "surface": surface})
    ) == [
        "The surface's 'load' is a Gauge its schema refuses: it has no property 'colour'; 'most' is number; it needs 'label'."
    ]


def test_a_component_its_developer_wrote_is_refused_in_sentences() -> None:
    def props(**fields: dict) -> dict:
        return {"type": "object", "properties": fields}

    for wrong, sentence in (
        ({"name": "Table"}, "the component Table is a component of the catalog"),
        ({"name": "gauge"}, "should match pattern"),
        ({"source": "../gauge.js"}, "is a file of the agent's folder, named by its path in it"),
        ({"source": "/srv/gauge.js"}, "is a file of the agent's folder, named by its path in it"),
        (
            {"source": "components/../../gauge.js"},
            "is a file of the agent's folder, named by its path in it",
        ),
        ({"source": "gauge.css"}, "a `.js` or `.mjs` file inside the folder"),
        ({"source": "http://elements.example.com/gauge.js"}, "is loaded over `https://`"),
        ({"source": "javascript:alert(1)"}, "is loaded over `https://`"),
        ({"integrity": "md5-abc"}, "is no Subresource Integrity hash"),
        ({"props": {"type": "array"}}, "props are the JSON Schema of an object"),
        ({"props": props(when={"type": "date"})}, "'when' is typed 'date'"),
        ({"props": props(id={"type": "string"})}, "cannot have a property named 'id'"),
        ({"props": props(tone={"enum": []})}, "an `enum` of words"),
        ({"props": props(most={"type": "number", "default": "x"})}, "default for 'most' is number"),
        (
            {"props": {**props(), "required": ["label"]}},
            "requires 'label', which its props do not have",
        ),
        ({"shows": ["label"]}, "both has the property 'label' and binds through it"),
        ({"sends": ["action"]}, "cannot bind through 'action'"),
        ({"shows": ["value", "value"]}, "shows the same binding twice"),
        ({"example": {"value": 1}}, "example is refused: it needs 'label'"),
        ({"example": {"label": "x", "colour": "red"}}, "it has no property 'colour'"),
        ({"height": 10}, "greater than or equal to 40"),
    ):
        with pytest.raises(AgentError, match=re.escape(sentence)):
            agent(interface={"custom_components": [{**GAUGE, **wrong}]})
    with pytest.raises(AgentError, match="two of its own components have the same name"):
        agent(interface={"custom_components": [GAUGE, GAUGE]})


def test_a_component_of_the_applications_folder_is_named_by_its_path_in_it() -> None:
    """A file of the folder, packaged with the agent."""
    for source in ("gauge.js", "./gauge.js", "components/gauge.mjs"):
        assert agent(interface={"custom_components": [{**GAUGE, "source": source}]}) is not None


def test_a_widgets_page_shows_an_output_with_a_component_of_its_own() -> None:
    gauge = {"name": "load", "component": "Gauge", "props": {"label": "Load"}}
    said = agent(
        kind="widget",
        interface={"custom_components": [GAUGE], "page": {**PAGE, "outputs": [gauge]}},
    )
    assert said.interface.page.outputs[0].component == "Gauge"
    for output, sentence in (
        (
            {"name": "load", "component": "Dial"},
            "is drawn with 'Dial': an output is one of Text, Image, Table, Chart or",
        ),
        ({"name": "load", "component": "Gauge"}, "is a Gauge its schema refuses: it needs 'label'"),
        ({"name": "load", "component": "Gauge", "props": {"label": 3}}, "'label' is string"),
    ):
        with pytest.raises(AgentError, match=re.escape(sentence)):
            agent(
                kind="widget",
                interface={"custom_components": [GAUGE], "page": {**PAGE, "outputs": [output]}},
            )
    blind = {**GAUGE, "shows": [], "example": {"label": "Load"}}
    with pytest.raises(AgentError, match="which shows nothing"):
        agent(
            kind="widget",
            interface={"custom_components": [blind], "page": {**PAGE, "outputs": [gauge]}},
        )


def test_a_lent_repository_is_a_public_url_at_one_commit() -> None:
    explainer = agentspecs.agents.AGENT_CATALOGUE["code-explainer"]
    lent = explainer.permissions.computer.repository
    assert lent is not None and lent.url.startswith("https://") and len(lent.revision) == 40
    document = yaml.safe_load(
        pathlib.Path(agentspecs.agents.__file__).with_name("code-explainer.yaml").read_text()
    )
    for repository, said in (
        ({"url": "git@github.com:a/b.git", "revision": lent.revision}, "https://"),
        ({"url": lent.url, "revision": "main"}, "full commit sha"),
    ):
        document["permissions"]["computer"]["repository"] = repository
        with pytest.raises(agentspecs.agents.AgentError, match=said):
            parse_agent(document)


#: What each home page demo connects to: a server that needs no key, or the gateway's
#: toolset datalayer-demo's own key reaches on the demo's own runtime, read only and in its
#: owner's account. Left out, a server that needs a person's own account or a key the demo
#: account does not hold: the Marketer's Discord (a bot in a server of the person's) and LinkedIn
#: (the person's session); the Traveller's Booking.com (a partner's keys); the Steward and the
#: Data Analyst name no server, nor does the Analyst, whose tools all run in the page. The Traveller's Google Maps is optional: started only
#: with the billed GOOGLE_MAPS_API_KEY among the platform account's secrets.
DEMO_CONNECTIONS = {
    "shopper-demo": ["shopify:0.0.1"],
    "accountant-demo": ["odoo-accounting:0.0.1"],
    "terra-demo": ["earthdata:0.0.1"],
    "traveller-demo": ["kiwi:0.0.1", "overture:0.0.1", "google-maps:0.0.1"],
    "marketer-demo": [],
    "clouder-demo": [],
    "data-analyst-demo": [],
    "functional-analyst-demo": [],
}


def test_the_demos_connect_to_every_server_they_can_and_only_read() -> None:
    for identity, servers in DEMO_CONNECTIONS.items():
        found = AGENT_CATALOGUE[identity]
        assert [c.server for c in found.mcp_servers] == servers, identity
        for connection in found.mcp_servers:
            # A visitor only reads, in the platform account (`as: owner`), never in a person's name.
            assert connection.access is Access.READ, identity
            assert connection.acts_as is ActsAs.OWNER, identity
        # Every tool a demo reaches reads; none that acts is reached at all.
        for ref, behaviour in tool_behaviours(found).items():
            if is_read_only(classes_of(ref)):
                assert behaviour is Behaviour.DO_IT, (identity, ref)
            else:
                assert behaviour is Behaviour.LEAVE_TO_ME, (identity, ref)
        assert agent_problems(found) == [], identity
        assert agent_setup(found) == [], identity
    # The Traveller's Kiwi.com: its search alone, never the feedback form that sends to Kiwi.
    traveller = resolve_agent(AGENT_CATALOGUE["traveller-demo"])
    kiwi, overture, maps = traveller.mcp_servers
    starts_without = traveller.optional.mcp_servers
    assert kiwi.only == ["search-flight"] and kiwi.server not in starts_without
    # Its Overture places: every tool, all reads, optional (the demo is shown to a
    # visitor whatever the gateway holds) — as the agent it extends says.
    assert not overture.only and overture.server in starts_without
    # The Shopper still buys its test orders at the Online Shop alone.
    [shop] = AGENT_CATALOGUE["shopper-demo"].pap.connections
    assert shop.company == "online-shop-demo.agent.datalayer.ai"


def test_the_traveller_demo_starts_google_maps_only_with_its_key() -> None:
    # The demo may use Google Maps with the billed key among the demo
    # account's own secrets; without it, Kiwi.com alone, and nothing said about Maps.
    found = AGENT_CATALOGUE["traveller-demo"]
    assert found.version == "0.0.12"  # Overture optional; named Traveller Demo, id traveller-demo
    maps = next(c for c in found.mcp_servers if c.server == "google-maps:0.0.1")
    # Optional, so the runtime leaves it off when the account holds no such secret: the agent it
    # extends says it under `optional.mcp_servers`, and it inherits that.
    assert "google-maps:0.0.1" in resolve_agent(found).optional.mcp_servers
    assert maps.access is Access.READ and maps.acts_as is ActsAs.OWNER
    server = agentspecs.agents._catalogue("mcp-servers")["google-maps"]
    assert [ref.split(":")[0] for ref in server["envvars"]] == ["GOOGLE_MAPS_API_KEY"]
    agent = agentspecs.agents.parent_of(found)
    assert "google-maps:0.0.1" in agent["optional"]["mcp_servers"]
    # Maps is something it may have, never promised: no Maps tool is named as one it uses,
    # and it says nothing of Maps when its tools are not there.
    instructions = found.system_prompt_append
    assert "search_places" in instructions and "if you have" in instructions.lower()
    assert "connected to no hotel, map" not in instructions


def test_the_demos_that_read_live_services_say_so_and_invent_nothing() -> None:
    accountant = AGENT_CATALOGUE["accountant-demo"].system_prompt_append
    assert "odoo_accounting_" in accountant and "Harbor & Pine" not in accountant
    assert "Never create, post, reconcile or delete" in accountant
    assert "search_catalog" in AGENT_CATALOGUE["shopper-demo"].system_prompt_append
    assert (
        "search_earth_datagranules"
        in AGENT_CATALOGUE["terra-demo"].system_prompt_append
    )
    assert "search-flight" in AGENT_CATALOGUE["traveller-demo"].system_prompt_append
    assert (
        "overture_search_places"
        in AGENT_CATALOGUE["traveller-demo"].system_prompt_append
    )


def test_the_traveller_demo_finds_real_places_with_overture_in_any_city() -> None:
    # Real restaurants and sights in any city from Overture,
    # attributed, on a map; flights from Kiwi.com; the stays stay an example.
    found = AGENT_CATALOGUE["traveller-demo"]
    instructions = found.system_prompt_append
    assert "in any city" in instructions
    assert "attribution" in instructions and "Overture Maps" in instructions
    assert "show_trip_map" in instructions
    # The example's restaurants are gone: places come from Overture, stays from the example.
    assert "Taberna da Rua" not in instructions and "Casa do Largo" in instructions
    assert "places are in the example for Lisbon only" not in instructions
    # The map comes with the overture server and show_trip_map, not the agent's own ui.
    server = agentspecs.agents._catalogue("mcp-servers")["overture"]
    assert [ui["plugin"] for ui in server["ui"]] == ["trip-map"]


@pytest.mark.parametrize(
    ("section", "said"),
    [
        ({"interface": {"bogus": 1}}, "interface.bogus is not a field of the spec"),
        (
            {"deployment": {"hosted": {"bogus": 1}}},
            "deployment.hosted.bogus is not a field of the spec",
        ),
    ],
)
def test_a_key_the_interface_or_the_hosted_deployment_does_not_know_is_refused(
    section: dict, said: str
) -> None:
    spec = {"id": "x", "name": "X", "kind": "chat", "extends": "assistant"}
    with pytest.raises(AgentError, match=re.escape(said)):
        parse_agent({**spec, **section})


def test_the_earthdata_workers_have_room_to_answer() -> None:
    """The Disaster Assessor and the Change Detector answer over A2A after long
    Earthdata searches: at 4096 tokens the Disaster Assessor's turns ended on the
    model's limit before any answer."""
    for identity in ("disaster-assessment", "change-detection"):
        assert AGENT_CATALOGUE[identity].model_configuration["max_tokens"] >= 16384, identity


def test_the_data_analyst_demo_says_where_it_works_without_its_notebook() -> None:
    """Its data is made in the visitor's browser: asked without the page (no notebook
    tools), it says it works in the notebook there, and gives no figure."""
    said = " ".join((AGENT_CATALOGUE["data-analyst-demo"].system_prompt_append or "").split())
    assert "When the notebook tools are not offered to you" in said
    assert "give no figure, column or region of the data" in said
