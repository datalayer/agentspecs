# Copyright (c) 2025-2026 Datalayer, Inc.
#
# BSD 3-Clause License

"""The flows: a DAG of agents, its catalogue, and the model a stored flow follows."""

from __future__ import annotations

import json

import pytest

from agentspecs import flows
from agentspecs.agents import AGENT_CATALOGUE


#: A flow's start and end, where they are drawn.
TERMINALS = {"start": {"position": {"x": 0, "y": -140}}, "end": {"position": {"x": 0, "y": 420}}}


def _wired(nodes, edges):
    """The edges, with the start given the agents nothing precedes and the end those that precede nothing."""
    ids = [node["id"] for node in nodes]
    targets = {edge["target"] for edge in edges}
    sources = {edge["source"] for edge in edges}
    return (
        [{"source": "start", "target": node_id} for node_id in dict.fromkeys(ids) if node_id not in targets]
        + list(edges)
        + [{"source": node_id, "target": "end"} for node_id in dict.fromkeys(ids) if node_id not in sources]
    )


def _flow(nodes, edges, wire=True, **fields):
    return flows.Flow.model_validate(
        {"name": "A flow", **TERMINALS, "nodes": nodes, "edges": _wired(nodes, edges) if wire else edges, **fields}
    )


def _node(node_id, agentspec="web-investigator:0.0.4"):
    return {"id": node_id, "agentspec": agentspec}


def test_the_catalogue_illustrates_each_pattern():
    assert {spec.pattern for spec in flows.FLOW_CATALOGUE.values()} == set(flows.FLOW_PATTERNS)
    assert flows.get_flow("market-briefing") is flows.FLOW_CATALOGUE["market-briefing"]
    assert flows.get_flow("market-briefing:0.0.1") is flows.FLOW_CATALOGUE["market-briefing"]
    assert flows.get_flow("market-briefing:9.9.9") is None


@pytest.mark.parametrize("spec", list(flows.FLOW_CATALOGUE.values()), ids=lambda spec: spec.id)
def test_every_catalogue_node_names_an_agentspec_of_the_catalogue_at_its_version(spec):
    for node in spec.nodes:
        agent_id, version = flows.agent_ref_parts(node.base)
        agent = AGENT_CATALOGUE.get(agent_id)
        assert agent is not None, f"{spec.id}/{node.id}: no agentspec {agent_id!r}"
        assert version is None or agent.version == version, f"{spec.id}/{node.id}: {agent_id} is at {agent.version}"


def test_layers_run_the_agents_in_order_and_together_when_they_can():
    briefing = flows.FLOW_CATALOGUE["market-briefing"]
    assert flows.flow_layers(briefing) == [["competitors", "news", "trends"], ["briefing"]]
    assert flows.upstream_of(briefing, "briefing") == ["competitors", "news", "trends"]
    diamond = flows.FLOW_CATALOGUE["data-quality-pipeline"]
    assert flows.flow_layers(diamond) == [["acquire"], ["clean"], ["quality", "analyze"], ["report"]]


def test_a_person_flow_names_their_agents_by_uid_and_may_be_empty_while_drafted():
    drafted = _flow([], [])
    assert flows.flow_layers(drafted) == []
    mine = _flow([_node("a", "01M95727WKAS7V92AXK2YVBR4J"), _node("b")], [{"source": "a", "target": "b"}])
    assert flows.is_agent_uid(mine.nodes[0].base)
    assert not flows.is_agent_uid(mine.nodes[1].base)


@pytest.mark.parametrize(
    ("nodes", "edges", "refusal"),
    [
        ([_node("a"), _node("a")], [], "share the id"),
        ([_node("a")], [{"source": "a", "target": "z"}], "no node of the flow"),
        ([_node("a")], [{"source": "a", "target": "a"}], "its own output"),
        ([_node("a"), _node("b")], [{"source": "a", "target": "b"}, {"source": "a", "target": "b"}], "twice"),
        (
            [_node("a"), _node("b"), _node("c")],
            [{"source": "a", "target": "b"}, {"source": "b", "target": "c"}, {"source": "c", "target": "a"}],
            "loop",
        ),
        ([_node("a", "Not An Agent")], [], "neither an agent uid"),
        ([_node("a", {"system_prompt_append": "x"})], [], "extends an agentspec"),
        ([_node("a", {"extends": "web-investigator:0.0.4", "includes": ["x"]})], [], "includes nothing"),
    ],
)
def test_a_flow_that_is_no_dag_is_refused(nodes, edges, refusal):
    with pytest.raises(ValueError, match=refusal):
        _flow(nodes, edges)


def test_a_stored_flow_has_no_catalogue_fields_and_no_unknown_ones():
    with pytest.raises(ValueError):
        _flow([_node("a")], [], id="research-to-report")
    with pytest.raises(ValueError):
        flows.Flow.model_validate(
            {"name": "x", **TERMINALS, "nodes": [{"id": "a", "agentspecUid": "01M95727WKAS7V92AXK2YVBR4J"}], "edges": []}
        )


def test_a_catalogue_flow_names_no_person_agent():
    with pytest.raises(ValueError, match="person's agent"):
        flows.FlowSpec.model_validate(
            {
                "id": "mine",
                "name": "Mine",
                **TERMINALS,
                "nodes": [_node("a", "01M95727WKAS7V92AXK2YVBR4J")],
                "edges": _wired([_node("a")], []),
            }
        )


def test_the_schema_beside_the_specs_is_the_model_s():
    assert json.loads(flows.SCHEMA_PATH.read_text()) == flows.json_schema()


@pytest.mark.parametrize("spec", list(flows.FLOW_CATALOGUE.values()), ids=lambda spec: spec.id)
def test_every_catalogue_node_resolves_to_the_agent_it_runs(spec):
    for node in spec.nodes:
        assert flows.resolve_node_agentspec(node).id == flows.agent_ref_parts(node.base)[0]


def test_a_node_overrides_or_extends_its_agentspec_with_the_agentspecs_composition():
    bookkeeping = flows.FLOW_CATALOGUE["month-end-bookkeeping"]
    nodes = {node.id: node for node in bookkeeping.nodes}
    # A list adds: the spreadsheet analyst gains Karbon, read only, for the checklist.
    checklist = flows.resolve_node_agentspec(nodes["checklist"])
    assert nodes["checklist"].extended and checklist.id == "spreadsheet-analyst"
    assert [getattr(server, "server", server) for server in checklist.mcp_servers] == ["karbon:0.0.1"]
    assert checklist.name == "Checklist · Karbon"
    assert nodes["ledger"].extended and not nodes["bank"].extended
    assert [getattr(server, "server", server) for server in flows.resolve_node_agentspec(nodes["ledger"]).mcp_servers] == ["xero:0.0.1"]


def test_the_accounting_flow_feeds_mercury_xero_pipedrive_and_karbon_into_checks_and_a_review_pack():
    bookkeeping = flows.FLOW_CATALOGUE["month-end-bookkeeping"]
    servers = {
        getattr(server, "server", server)
        for node in bookkeeping.nodes
        for server in flows.resolve_node_agentspec(node).mcp_servers
    }
    assert {"mercury:0.0.1", "xero:0.0.1", "karbon:0.0.1"} <= servers
    assert flows.flow_layers(bookkeeping) == [["bank", "ledger", "deals", "checklist"], ["checks"], ["close"]]
    assert flows.entry_nodes(bookkeeping) == ["bank", "ledger", "deals", "checklist"]
    assert flows.exit_nodes(bookkeeping) == ["close"]
    # Nothing is posted from the flow: a posting asks its own approval.
    assert "separate approval" in {node.id: node for node in bookkeeping.nodes}["close"].prompt


def test_a_person_agent_is_resolved_from_its_own_spec_and_extended_the_same_way():
    node = flows.FlowNode.model_validate(
        {"id": "a", "agentspec": {"extends": "01M95727WKAS7V92AXK2YVBR4J", "system_prompt_append": "IN THE FLOW"}}
    )
    with pytest.raises(flows.FlowError, match="its spec is needed"):
        flows.resolve_node_agentspec(node)
    mine = {"id": "my-researcher", "name": "My researcher", "extends": "web-investigator:0.0.4"}
    resolved = flows.resolve_node_agentspec(node, person_agent=mine)
    assert resolved.id == "my-researcher"
    # Kept on the catalogue agent it extends: the run starts that agent.
    assert resolved.extends == "web-investigator:0.0.4"
    # Its words follow the prompt it inherits: the person wrote none, so they stay an append.
    assert not resolved.system_prompt
    assert resolved.system_prompt_append == "IN THE FLOW"
    from agentspecs.agents import resolve_agent, written

    flat = resolve_agent(written(resolved))
    web = resolve_agent("web-investigator:0.0.4")
    assert flat.system_prompt.startswith(web.system_prompt.strip()[:40])
    assert flat.system_prompt.endswith("IN THE FLOW")
    plain = flows.FlowNode.model_validate({"id": "b", "agentspec": "01M95727WKAS7V92AXK2YVBR4J"})
    assert flows.resolve_node_agentspec(plain, person_agent=mine).extends == "web-investigator:0.0.4"


def test_every_flow_has_a_start_and_an_end_that_no_agent_takes():
    for missing in ("start", "end"):
        body = {"name": "x", **TERMINALS, "nodes": [], "edges": []}
        del body[missing]
        with pytest.raises(ValueError, match=missing):
            flows.Flow.model_validate(body)
    for reserved in flows.TERMINALS:
        with pytest.raises(ValueError, match="never an agent's"):
            _flow([_node(reserved)], [])


@pytest.mark.parametrize(
    ("edges", "refusal"),
    [
        ([{"source": "a", "target": "start"}], "nothing is given to the start"),
        ([{"source": "end", "target": "a"}], "the end gives nothing"),
        ([{"source": "start", "target": "end"}], "runs no agent"),
    ],
)
def test_the_start_only_gives_and_the_end_only_takes(edges, refusal):
    with pytest.raises(ValueError, match=refusal):
        _flow([_node("a")], [{"source": "start", "target": "a"}, {"source": "a", "target": "end"}, *edges], wire=False)


def test_every_agent_lies_between_the_start_and_the_end():
    with pytest.raises(ValueError, match="not reached from the start"):
        _flow([_node("a"), _node("b")], [{"source": "start", "target": "a"}, {"source": "a", "target": "end"}, {"source": "b", "target": "end"}], wire=False)
    with pytest.raises(ValueError, match="does not lead to the end"):
        _flow([_node("a"), _node("b")], [{"source": "start", "target": "a"}, {"source": "start", "target": "b"}, {"source": "a", "target": "end"}], wire=False)
    # A flow being drawn: its start and end alone.
    assert _flow([], [], wire=False).nodes == []


def test_the_start_and_the_end_order_nothing_and_say_where_the_flow_begins_and_ends():
    briefing = flows.FLOW_CATALOGUE["market-briefing"]
    assert flows.entry_nodes(briefing) == ["competitors", "news", "trends"]
    assert flows.exit_nodes(briefing) == ["briefing"]
    assert flows.upstream_of(briefing, "news") == []
    for spec in flows.FLOW_CATALOGUE.values():
        assert spec.start.position.y < min(node.position.y for node in spec.nodes)
        assert spec.end.position.y > max(node.position.y for node in spec.nodes)
