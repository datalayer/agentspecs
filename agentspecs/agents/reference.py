# Copyright (c) 2025-2026 Datalayer, Inc.
#
# BSD 3-Clause License

"""The Agentspec reference, generated from its JSON Schema.

Every field, what it means in a sentence, its default, and an example taken
from the agents of the catalogue — so that the reference cannot drift from
what the spec accepts, nor show an example the spec would refuse; and the
mapping of the fields of the two specs it replaces (the module's
``RENAMED_FIELDS``). ``python -m agentspecs.agents`` writes it beside the schema.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml

#: Where the page is kept in the documentation site, when the checkout has one.
REFERENCE_PATH = Path(__file__).resolve().parents[2] / "docs" / "docs" / "agents" / "reference.md"


def _ref_name(ref: str) -> str:
    return ref.rsplit("/", 1)[-1]


def type_of(prop: Mapping[str, Any]) -> str:
    """A field's type, in words a reader of the reference uses."""
    if "$ref" in prop:
        return f"[{_ref_name(prop['$ref'])}](#{_ref_name(prop['$ref']).lower()})"
    if "const" in prop:
        return f"`{prop['const']}`"
    if "enum" in prop:
        return " \\| ".join(f"`{value}`" for value in prop["enum"] if value != "")
    for key in ("anyOf", "oneOf"):
        if key in prop:
            kinds = [type_of(option) for option in prop[key] if option.get("type") != "null"]
            return " or ".join(kinds) or "null"
    kind = prop.get("type")
    if kind == "array":
        return f"list of {type_of(prop.get('items') or {})}"
    if kind == "object":
        extra = prop.get("additionalProperties")
        return f"mapping of {type_of(extra)}" if isinstance(extra, dict) else "mapping"
    return {"string": "text", "integer": "integer", "number": "number", "boolean": "true or false"}.get(
        str(kind), str(kind or "any")
    )


def _default(prop: Mapping[str, Any]) -> str:
    if "default" not in prop:
        return "—"
    value = prop["default"]
    if value in ("", [], {}, None):
        return "empty"
    return f"`{json.dumps(value, ensure_ascii=False)}`"


def _cell(text: str) -> str:
    return " ".join(str(text or "").split()).replace("|", "\\|")


#: For what no agent of the catalogue sets, an example the spec accepts
#: (a test reads each one into an agent of the catalogue).
EXTRA_EXAMPLES: Dict[str, Any] = {
    "pap": {
        "profile": "draft-01",
        "connections": [
            {
                "id": "orders",
                "company": "example.com",
                "access": "read",
                "as": "user",
                "scopes": ["orders:read"],
                "interfaces": ["agent", "openapi"],
                "sign_in": ["direct", "device"],
                "extensions": ["operations"],
            }
        ],
        "company": {
            "enabled": False,
            "scopes": [
                {
                    "name": "orders:read",
                    "description": "Read your orders",
                    "changes": "none",
                    "personal_data": True,
                },
                {"name": "orders:write", "description": "Exchange an order you approved"},
            ],
            "excluded_tasks": [
                {
                    "task": "Close an account",
                    "alternative": {
                        "instructions": "Close it on the website, under Settings.",
                        "references": [{"type": "web", "url": "https://example.com/settings"}],
                    },
                }
            ],
            "extensions": ["operations"],
        },
    },
    "a2a": {
        "extensions": [
            {
                "uri": "https://shop.example/extensions/gift-wrap/v1",
                "description": "Wraps an order as a gift.",
                "required": False,
                "params": {"papers": ["red", "gold"]},
            }
        ],
    },
    "model": "bedrock:us.anthropic.claude-sonnet-5-5",
    "skills": ["crawl:0.0.1"],
    "backend_tools": ["current-time:0.0.1"],
    "code_tools": [
        {
            "name": "lookup_order",
            "description": "Find an order by its number.",
            "parameters": {
                "type": "object",
                "properties": {"number": {"type": "string"}},
                "required": ["number"],
            },
            "does": ["read"],
        }
    ],
    "permissions": {
        "spaces": [{"space": "support", "access": "read"}],
        "computer": {"browse": True},
    },
    "checks": {
        "guards": ["confidence-guard:0.0.1"],
        "gates": ["low-confidence-review"],
    },
    "system_prompt_prepend": "You work for the support team of Example Corp.",
    "voice": {"enabled": True, "output": "on_request", "voice": "kokoro-af-heart", "language": "en-US"},
    "memory_config": {"vector_store": "faiss"},
    "capabilities": [{"type": "budget", "max_cost_usd": 2}],
    "avatar": "@datalayer/icons-react:AstronautIcon",
    "banner": "SvgTutorialsHero",
}


class _ExampleDumper(yaml.SafeDumper):
    """Writes text of several lines as a block (``|``), as a spec's file does."""


def _text(dumper: yaml.SafeDumper, value: str) -> yaml.ScalarNode:
    if "\n" in value.strip():
        return dumper.represent_scalar("tag:yaml.org,2002:str", value, style="|")
    return dumper.represent_scalar("tag:yaml.org,2002:str", value)


_ExampleDumper.add_representer(str, _text)


def _catalogue_files() -> List[Path]:
    return sorted((Path(__file__).resolve().parent).glob("*.yaml"))


def examples() -> Dict[str, Any]:
    """For each top-level field, an example: as an agent of the catalogue
    writes it — its file, not its dump, which leaves out what is at its
    default — and otherwise one of :data:`EXTRA_EXAMPLES`."""
    found: Dict[str, Any] = {}
    for path in _catalogue_files():
        document = yaml.safe_load(path.read_text()) or {}
        for key, value in document.items():
            found.setdefault(key, value)
    for key, value in EXTRA_EXAMPLES.items():
        found.setdefault(key, value)
    return found


def _table(properties: Mapping[str, Any], required: List[str]) -> List[str]:
    lines = ["| Field | Type | Meaning | Default |", "| --- | --- | --- | --- |"]
    for name, prop in properties.items():
        field = f"`{name}`" + (" (required)" if name in required else "")
        lines.append(
            f"| {field} | {_cell(type_of(prop))} | {_cell(prop.get('description', ''))} | {_cell(_default(prop))} |"
        )
    return lines


def _mapping() -> List[str]:
    """The fields of the two former specs, the application's and the agent's, and their names now."""
    from agentspecs.agents import RENAMED_FIELDS, RENAMED_INTERFACE_FIELDS, RETIRED_SCHEMAS

    lines = [
        "## From the application and agent specs",
        "",
        "The application spec is retired: an application is an agent. A document written as "
        + ", ".join(f"`schema: {schema}`" for schema in RETIRED_SCHEMAS)
        + " is refused, and so is a field of either former spec that has another name now:",
        "",
        "| Field | Now |",
        "| --- | --- |",
    ]
    lines += [f"| `{field}` | {_cell(said)} |" for field, said in RENAMED_FIELDS.items()]
    lines += [f"| `interface.{field}` | {_cell(said)} |" for field, said in RENAMED_INTERFACE_FIELDS.items()]
    lines += [
        "| `notifications` (addresses) | `notification_addresses`; `notifications` names the channels "
        "an approval reaches a person on |",
        "| `connections[].optional` | `optional.mcp_servers`, said once for the agent |",
    ]
    return lines


def reference_markdown(schema: Optional[Mapping[str, Any]] = None) -> str:
    """The reference page, as Markdown."""
    from agentspecs.agents import AGENT_SCHEMA, json_schema

    schema = schema or json_schema()
    definitions: Mapping[str, Any] = schema.get("$defs") or {}
    lines: List[str] = [
        "---",
        "sidebar_position: 2",
        "title: Agentspec reference",
        "---",
        "",
        "<!-- Generated by `python -m agentspecs.agents` from the JSON Schema. Do not edit. -->",
        "",
        "# Agentspec reference",
        "",
        f"Every field of an Agentspec (`schema: {AGENT_SCHEMA}`), what it means, its default, and an example "
        "taken from an agent of the catalogue. Nothing is written for a field at its default.",
        "",
        "## The agent",
        "",
        *_table(schema.get("properties") or {}, list(schema.get("required") or [])),
        "",
        *_mapping(),
        "",
        "## Examples",
        "",
        "Each from an agent of the catalogue, as its file writes it.",
        "",
    ]
    for name, value in examples().items():
        lines += [f"### `{name}`", "", "```yaml", yaml.dump({name: value}, Dumper=_ExampleDumper, sort_keys=False, allow_unicode=True).rstrip(), "```", ""]
    objects = {name: spec for name, spec in definitions.items() if spec.get("properties")}
    choices = {name: spec for name, spec in definitions.items() if "enum" in spec}
    if objects:
        lines += ["## Parts", ""]
        for name, spec in objects.items():
            lines += [f"### {name}", ""]
            if spec.get("description"):
                lines += [_cell(spec["description"]), ""]
            lines += [*_table(spec["properties"], list(spec.get("required") or [])), ""]
    if choices:
        # Each choice is a heading, so that a link to it (`#recorditem`) is to an anchor
        # Docusaurus knows: an `<a id>` inside a table cell is not collected as one.
        lines += ["## Choices", ""]
        for name, spec in choices.items():
            values = ", ".join(f"`{value}`" for value in spec["enum"] if value != "")
            lines += [f"### {name} {{#{name.lower()}}}", "", values, ""]
    return "\n".join(lines).rstrip() + "\n"
