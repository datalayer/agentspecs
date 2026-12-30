# Copyright (c) 2025-2026 Datalayer, Inc.
#
# BSD 3-Clause License

"""Flow specifications.

An *Agent Flow* is a directed acyclic graph of agents: each node is one agent
and what it is asked, each edge says that the output of its source is an input
of its target. A run of a flow runs the agents in topological order — the
agents of one layer together — and gives each agent the outputs of the agents
before it, after its own prompt.

A node's ``agentspec`` is the agent it runs, said one of three ways:

- a catalogue agentspec, ``<id>`` or ``<id>:<version>`` (``web-investigator:0.0.4``);
- the uid of one of a person's own agents (a ULID, ``01M95727WKAS7V92AXK2YVBR4J``),
  as the flows a person draws on ``/agents/flows`` do;
- an agentspec of the node's own that ``extends`` one of those two and says
  what it overrides or adds, with the composition every agentspec has
  (:mod:`agentspecs.compose`): lists add (``"!replace"`` starts from nothing,
  ``"!remove x"`` drops one), mappings merge, scalars override, ``null``
  resets, ``system_prompt_append`` is said after the parent's prompt.
  :func:`resolve_node_agentspec` flattens it into the agent the node runs.

Every flow has a *start* and an *end*, always there and never removed: the
reserved ids ``start`` and ``end`` that edges name besides the agents. An
edge from ``start`` says an agent begins the flow, an edge to ``end`` that its
output is the flow's output. In a flow with agents, every agent is reached
from the start and leads to the end: a run runs the agents between them.

:class:`Flow` is what a flow *is*, wherever it is kept: the scheduler stores
a person's flows as a ``Flow`` and refuses one this model refuses.
:class:`FlowSpec` is a flow of the catalogue: a ``Flow`` with an id, a version
and the fields a gallery draws. One YAML per flow under ``flows/``;
``python -m agentspecs.flows`` writes the JSON Schema beside the specs and the
reference page of the documentation.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Union

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

FLOWS_DIR = Path(__file__).parent
_ROOT = FLOWS_DIR.parent.parent

#: The JSON Schema of a flow spec, beside the specs.
SCHEMA_PATH = FLOWS_DIR / "flow.schema.json"

#: Where the reference page is kept in the documentation site, when the checkout has one.
REFERENCE_PATH = _ROOT / "docs" / "docs" / "flows" / "index.md"

#: A person's agent: a ULID (Crockford base 32, 26 characters).
_AGENT_UID = re.compile(r"^[0-9A-HJKMNP-TV-Za-hjkmnp-tv-z]{26}$")
#: A catalogue agentspec: its id, and its version when pinned.
_AGENT_REF = re.compile(r"^[a-z0-9][a-z0-9-]*(:\d+\.\d+\.\d+)?$")
_NODE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$")
_SPEC_ID = re.compile(r"^[a-z][a-z0-9-]{0,63}$")

#: The flow's start and end: ids an edge names besides the agents, never an agent's.
START = "start"
END = "end"
TERMINALS = (START, END)

#: The shapes a catalogue flow illustrates.
FLOW_PATTERNS = ("sequential", "fan-out-fan-in", "diamond", "critic")


class FlowError(ValueError):
    """A flow this model refuses."""


def is_agent_uid(agent: str) -> bool:
    """Whether an agentspec reference is the uid of a person's agent (else a catalogue agentspec)."""
    return bool(_AGENT_UID.match(agent or ""))


def _is_ref(agent: Any) -> bool:
    return isinstance(agent, str) and (is_agent_uid(agent) or bool(_AGENT_REF.match(agent)))


def agent_ref_parts(agent: str) -> tuple[str, Optional[str]]:
    """A catalogue agentspec ref as its id and its version (``None`` when not pinned)."""
    base, _, version = agent.partition(":")
    return base, version or None


class FlowPosition(BaseModel):
    """Where the node is drawn on the canvas; nothing a run reads."""

    model_config = ConfigDict(extra="forbid")

    x: float = Field(..., description="Horizontal position on the canvas")
    y: float = Field(..., description="Vertical position on the canvas")


class FlowNode(BaseModel):
    """One agent of the flow and what it is asked."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., description="The node's id, unique in the flow (e.g. 'research')")
    agentspec: Union[str, Dict[str, Any]] = Field(
        ...,
        description=(
            "The agent it runs: a catalogue agentspec ('<id>' or '<id>:<version>'), the uid (ULID) "
            "of one of the person's agents, or an agentspec of its own that `extends` one of them "
            "and overrides or adds fields"
        ),
    )
    label: str = Field(default="", description="What the node is called on the canvas")
    prompt: str = Field(
        default="",
        description="What the agent is asked; the outputs of its upstream agents follow it",
    )
    position: Optional[FlowPosition] = Field(default=None, description="Where it is drawn")

    @model_validator(mode="after")
    def _known_shapes(self) -> "FlowNode":
        if not _NODE_ID.match(self.id):
            raise ValueError(f"node id {self.id!r}: letters, digits, '-', '_' or '.', at most 64")
        if self.id in TERMINALS:
            raise ValueError(f"node id {self.id!r} is the flow's {self.id}, never an agent's")
        if isinstance(self.agentspec, dict):
            if not _is_ref(self.agentspec.get("extends")):
                raise ValueError(
                    f"node {self.id!r}: an agentspec of its own extends an agentspec '<id>[:<version>]' or an agent uid"
                )
            if "includes" in self.agentspec:
                raise ValueError(f"node {self.id!r}: a node's agentspec extends one agent and includes nothing")
        elif not _is_ref(self.agentspec):
            raise ValueError(
                f"node {self.id!r}: agentspec {self.agentspec!r} is neither an agent uid nor an agentspec '<id>[:<version>]'"
            )
        return self

    @property
    def base(self) -> str:
        """The agentspec the node runs, or the one its own extends."""
        return str(self.agentspec["extends"]) if isinstance(self.agentspec, dict) else self.agentspec

    @property
    def extended(self) -> bool:
        """Whether the node says an agentspec of its own over its base."""
        return isinstance(self.agentspec, dict)


class FlowEdge(BaseModel):
    """The output of ``source`` is an input of ``target``; ``start`` begins the flow, ``end`` takes its output."""

    model_config = ConfigDict(extra="forbid")

    source: str = Field(..., description="The node whose output is given, or 'start' (the agent begins the flow)")
    target: str = Field(..., description="The node it is given to, or 'end' (its output is the flow's)")


class FlowTerminal(BaseModel):
    """The flow's start or end: always there, never removed; where it is drawn."""

    model_config = ConfigDict(extra="forbid")

    position: FlowPosition = Field(..., description="Where it is drawn")


def _agent_edges(edges: List[FlowEdge]) -> List[FlowEdge]:
    """The edges between agents: those of the start and the end order nothing."""
    return [edge for edge in edges if edge.source != START and edge.target != END]


def _layers(nodes: List[FlowNode], edges: List[FlowEdge]) -> Optional[List[List[str]]]:
    incoming: Dict[str, int] = {node.id: 0 for node in nodes}
    for edge in edges:
        incoming[edge.target] += 1
    layers: List[List[str]] = []
    ready = [node.id for node in nodes if incoming[node.id] == 0]
    placed = 0
    while ready:
        layers.append(ready)
        placed += len(ready)
        following: List[str] = []
        for node_id in ready:
            for edge in edges:
                if edge.source == node_id:
                    incoming[edge.target] -= 1
                    if incoming[edge.target] == 0:
                        following.append(edge.target)
        ready = following
    return layers if placed == len(nodes) else None


class Flow(BaseModel):
    """A flow of agents: what the scheduler keeps of a person's flow, and what it runs."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(..., min_length=1, description="Display name")
    description: str = Field(default="", description="What the flow does")
    tags: List[str] = Field(default_factory=list, description="Categorization tags")
    start: FlowTerminal = Field(..., description="Where the flow begins: its edges name 'start' as their source")
    end: FlowTerminal = Field(..., description="Where the flow ends: its edges name 'end' as their target; their outputs are the flow's")
    nodes: List[FlowNode] = Field(default_factory=list, description="The agents of the flow")
    edges: List[FlowEdge] = Field(default_factory=list, description="Whose output goes to whom, the start's and the end's included")

    @model_validator(mode="after")
    def _is_a_dag(self) -> "Flow":
        ids: set[str] = set()
        for node in self.nodes:
            if node.id in ids:
                raise ValueError(f"two nodes share the id {node.id!r}")
            ids.add(node.id)
        seen: set[tuple[str, str]] = set()
        for edge in self.edges:
            if edge.target == START:
                raise ValueError(f"the edge {edge.source} -> start: nothing is given to the start")
            if edge.source == END:
                raise ValueError(f"the edge end -> {edge.target}: the end gives nothing")
            if edge.source == START and edge.target == END:
                raise ValueError("the edge start -> end runs no agent")
            for end in (edge.source, edge.target):
                if end not in ids and end not in TERMINALS:
                    raise ValueError(f"the edge {edge.source} -> {edge.target} names {end!r}, which is no node of the flow")
            if edge.source == edge.target:
                raise ValueError(f"the node {edge.source!r} is given its own output")
            if (edge.source, edge.target) in seen:
                raise ValueError(f"the edge {edge.source} -> {edge.target} is there twice")
            seen.add((edge.source, edge.target))
        if _layers(self.nodes, _agent_edges(self.edges)) is None:
            raise ValueError("the edges close a loop: a flow runs each agent once, in order")
        # Every agent between the start and the end: reached from the one, leading to the other.
        following: Dict[str, List[str]] = {}
        preceding: Dict[str, List[str]] = {}
        for edge in self.edges:
            following.setdefault(edge.source, []).append(edge.target)
            preceding.setdefault(edge.target, []).append(edge.source)

        def reach(origin: str, step: Dict[str, List[str]]) -> set[str]:
            seen_ids, todo = {origin}, [origin]
            while todo:
                for other in step.get(todo.pop(), []):
                    if other not in seen_ids:
                        seen_ids.add(other)
                        todo.append(other)
            return seen_ids

        from_start, to_end = reach(START, following), reach(END, preceding)
        for node in self.nodes:
            if node.id not in from_start:
                raise ValueError(f"the agent {node.id!r} is not reached from the start: connect the start, or an agent before it, to it")
            if node.id not in to_end:
                raise ValueError(f"the agent {node.id!r} does not lead to the end: connect it, or an agent after it, to the end")
        return self


class FlowSpec(Flow):
    """A flow of the catalogue: a :class:`Flow`, with an id, a version, and how a gallery draws it."""

    id: str = Field(..., description="Unique flow identifier (e.g. 'research-to-report')")
    version: str = Field(default="0.0.1", description="Flow spec version")
    enabled: bool = Field(default=True)
    pattern: str = Field(default="sequential", description="The shape it illustrates: " + ", ".join(FLOW_PATTERNS))
    icon: str = Field(default="git-merge", description="Icon identifier")
    emoji: str = Field(default="\U0001f517", description="Emoji representation")

    @model_validator(mode="after")
    def _catalogue_fields(self) -> "FlowSpec":
        if not _SPEC_ID.match(self.id):
            raise ValueError(f"flow id {self.id!r}: lower case letters, digits and '-'")
        if self.pattern not in FLOW_PATTERNS:
            raise ValueError(f"flow {self.id!r}: pattern {self.pattern!r} is not one of {', '.join(FLOW_PATTERNS)}")
        if not self.nodes:
            raise ValueError(f"flow {self.id!r}: a catalogue flow has agents")
        for node in self.nodes:
            if is_agent_uid(node.base):
                raise ValueError(f"flow {self.id!r}: node {node.id!r} names a person's agent; the catalogue names agentspecs")
        return self


def flow_layers(flow: Flow) -> List[List[str]]:
    """The layers a run goes through: the agents of one layer have all their inputs from the layers before."""
    layers = _layers(flow.nodes, _agent_edges(flow.edges))
    if layers is None:  # A Flow refuses a loop; this is never reached for a validated one.
        raise FlowError("the edges close a loop")
    return layers


def resolve_node_agentspec(node: FlowNode, person_agent: Optional[Mapping[str, Any]] = None) -> Any:
    """The agent a node runs, flat (an ``agentspecs.agents.AgentSpec``).

    A catalogue base is read from the catalogue and flattened. A person's agent
    (a uid) is not the catalogue's: its spec, as the person keeps it, is
    ``person_agent``; the node's own agentspec is said over it with the same
    composition, and its ``extends`` is kept, as a person's agent always has it.
    """
    from ..agents import AgentError, current_agent_ref, get_agent, parse_agent, resolve_agent  # noqa: PLC0415
    from ..compose import merge_spec  # noqa: PLC0415

    if is_agent_uid(node.base):
        if person_agent is None:
            raise FlowError(f"node {node.id!r} runs the person's agent {node.base}: its spec is needed to resolve it")
        # Kept as the person keeps it, `extends` and all: a run starts an agent
        # from the catalogue agent it extends (`session_payload`), so the node's
        # own fields are said over the person's spec and not flattened.
        mine = dict(person_agent)
        if node.extended:
            own = dict(node.agentspec)  # type: ignore[arg-type]
            own.pop("extends", None)
            # Said around the prompt the agent ends up with: a person's agent
            # that writes no prompt of its own inherits its parent's, so the
            # node's words stay an append (a prepend) and are not made its prompt.
            around = {key: own.pop(key) for key in ("system_prompt_prepend", "system_prompt_append") if key in own}
            mine = merge_spec(mine, own)
            for key, words in around.items():
                if mine.get("system_prompt"):
                    prompt = str(mine["system_prompt"])
                    mine["system_prompt"] = f"{words}\n\n{prompt}" if key == "system_prompt_prepend" else f"{prompt}\n\n{words}"
                else:
                    said = str(mine.get(key) or "")
                    mine[key] = f"{words}\n\n{said}".strip() if key == "system_prompt_prepend" else f"{said}\n\n{words}".strip()
        try:
            return parse_agent(mine)
        except AgentError as error:
            raise FlowError(f"node {node.id!r}: {error}") from None
    if not node.extended:
        try:
            return resolve_agent(node.base)
        except AgentError as error:
            raise FlowError(f"node {node.id!r}: {error}") from None
    parent = get_agent(current_agent_ref(node.base))
    if parent is None:
        raise FlowError(f"node {node.id!r} extends {node.base}, which the catalogue does not have")
    own = {"id": parent.id, "name": node.label or parent.name, **dict(node.agentspec)}  # type: ignore[arg-type]
    try:
        return resolve_agent(own)
    except AgentError as error:
        raise FlowError(f"node {node.id!r}: {error}") from None


def upstream_of(flow: Flow, node_id: str) -> List[str]:
    """The agents whose outputs ``node_id`` is given, in the order of the flow's edges (the start gives none)."""
    return [edge.source for edge in flow.edges if edge.target == node_id and edge.source != START]


def entry_nodes(flow: Flow) -> List[str]:
    """The agents the flow begins with: those the start is connected to."""
    return [edge.target for edge in flow.edges if edge.source == START]


def exit_nodes(flow: Flow) -> List[str]:
    """The agents whose outputs are the flow's: those connected to the end."""
    return [edge.source for edge in flow.edges if edge.target == END]


def load_flows(flows_dir: Path = FLOWS_DIR) -> List[FlowSpec]:
    """Every flow spec of a directory, each named for its id."""
    specs: List[FlowSpec] = []
    for yaml_file in sorted(flows_dir.glob("*.yaml")):
        data = yaml.safe_load(yaml_file.read_text()) or {}
        try:
            spec = FlowSpec.model_validate(data)
        except ValueError as error:
            raise FlowError(f"{yaml_file.name}: {error}") from error
        if spec.id != yaml_file.stem:
            raise FlowError(f"{yaml_file.name}: the file is named for {yaml_file.stem!r}, the spec says {spec.id!r}")
        specs.append(spec)
    return specs


FLOW_CATALOGUE: Dict[str, FlowSpec] = {spec.id: spec for spec in load_flows()}


def get_flow(flow_id: str) -> Optional[FlowSpec]:
    """A flow of the catalogue by id (``<id>`` or ``<id>:<version>``), or None."""
    base, _, version = flow_id.partition(":")
    spec = FLOW_CATALOGUE.get(base)
    if spec is None or (version and spec.version != version):
        return None
    return spec


def json_schema() -> Dict[str, object]:
    """The JSON Schema of a flow spec."""
    schema = FlowSpec.model_json_schema()
    schema["$schema"] = "https://json-schema.org/draft/2020-12/schema"
    schema["$id"] = "https://agentspecs.datalayer.tech/schemas/flow.json"
    schema["title"] = "Flow"
    return schema


def schema_text() -> str:
    return json.dumps(json_schema(), indent=2, sort_keys=True) + "\n"


def _cell(text: object) -> str:
    words = " ".join(str(text if text is not None else "").split())
    return words.replace("|", "\\|").replace("<", "&lt;").replace("{", "\\{").replace("}", "\\}")


def reference_text() -> str:
    """The reference page: what a flow is, and every flow of the catalogue."""
    lines = [
        "<!-- Generated by `python -m agentspecs.flows` from flows/*.yaml. Do not edit. -->",
        "",
        "# Flows Specifications",
        "",
        "An Agent Flow is a directed acyclic graph of agents. Each node is one agent and what it is asked;",
        "each edge gives the output of its source to its target. A run runs the agents in order, the",
        "agents of one layer together, and gives each the outputs of the agents before it, after its own prompt.",
        "",
        "A node's `agentspec` is a catalogue agentspec (`<id>` or `<id>:<version>`), the uid of one of a",
        "person's agents, or an agentspec of its own that `extends` one of them and overrides or adds fields",
        "(lists add, mappings merge, scalars override, `system_prompt_append` follows the parent's prompt).",
        "The flows a person draws are kept as this same model, without the catalogue fields.",
        "",
        "Every flow has a `start` and an `end`, always there and never removed. An edge from `start` says an",
        "agent begins the flow; an edge to `end` that its output is the flow's output. Every agent is reached",
        "from the start and leads to the end.",
        "",
        "## Fields",
        "",
        "| Field | What it is |",
        "| --- | --- |",
    ]
    for name, field in FlowSpec.model_fields.items():
        lines.append(f"| `{name}` | {_cell(field.description)} |")
    lines += ["", "## The catalogue", ""]
    for spec in FLOW_CATALOGUE.values():
        lines += [
            f"### {spec.emoji} {spec.name} (`{spec.id}`)",
            "",
            _cell(spec.description),
            "",
            f"Pattern: **{spec.pattern}**. Runs in {len(flow_layers(spec))} layers.",
            "",
            "| Node | Agent | Given the outputs of |",
            "| --- | --- | --- |",
        ]
        for node in spec.nodes:
            given = ", ".join(f"`{source}`" for source in upstream_of(spec, node.id)) or "the start"
            runs = f"`{node.base}`" + (" (extended)" if node.extended else "")
            lines.append(f"| `{node.id}` {_cell(node.label)} | {runs} | {given} |")
        lines.append("")
    return "\n".join(lines)


def main() -> None:
    SCHEMA_PATH.write_text(schema_text())
    if REFERENCE_PATH.parent.parent.is_dir():
        REFERENCE_PATH.parent.mkdir(parents=True, exist_ok=True)
        REFERENCE_PATH.write_text(reference_text())


if __name__ == "__main__":
    main()


__all__ = [
    "END",
    "FLOWS_DIR",
    "FLOW_CATALOGUE",
    "FLOW_PATTERNS",
    "Flow",
    "FlowEdge",
    "FlowError",
    "FlowNode",
    "FlowPosition",
    "FlowSpec",
    "FlowTerminal",
    "START",
    "TERMINALS",
    "agent_ref_parts",
    "flow_layers",
    "entry_nodes",
    "exit_nodes",
    "get_flow",
    "is_agent_uid",
    "json_schema",
    "load_flows",
    "reference_text",
    "resolve_node_agentspec",
    "schema_text",
    "upstream_of",
]
