# Copyright (c) 2025-2026 Datalayer, Inc.
#
# BSD 3-Clause License

"""Composing and extending specs: `extends` and `includes`.

Four specs that share a sandbox variant, a toolset and a set of conventions
should not drift apart by hand, so a spec can say what it builds on:

    extends: agent-base:0.0.1        # inheritance — "the same agent, adjusted"
    includes: [notebook-surfaces]   # composition — "this bundle, wherever needed"

A **fragment** is not a runnable agent: no model, no system prompt, only
capability. That distinction is what avoids a recursion trap — if the notebook
specialists inherited from the base agent they would inherit its subagent list,
and `@NotebookCompactor` could delegate to itself. Shared capability goes in a
fragment; only the base declares subagents.

Resolution happens when a catalogue is generated, so what is generated stays
flat, a runtime keeps no inheritance logic, and the result of a merge is
visible in a diff. The rules are documented under `docs/modularity`.

This is the mechanism an agent uses to extend an agent
(`agentspecs.agents.resolve_agent`). It is here so that the package that
documents the rules also applies them.
"""

from __future__ import annotations

import json
import re
from typing import Any, Iterable, Optional

#: How deep an inheritance chain may go before it stops being readable.
MAX_EXTENDS_DEPTH = 3

#: List fields every agent spec has. Every list a spec says is cumulative, these
#: and any other (`ui`…): its parent's entries, then its own (`merge_lists`).
LIST_FIELDS = (
    "tags",
    "backend_tools",
    "skills",
    "mcp_servers",
    "frontend_tools",
    "envvars",
    "suggestions",
)

#: Keyed collections merged entry by entry.
KEYED_FIELDS = {
    "frontend_render_tools": "tool",
}

#: Markers a child uses to drop something a parent granted.
REMOVE_PREFIX = "!remove "
REPLACE_MARKER = "!replace"


class CompositionError(ValueError):
    """A spec graph that cannot be resolved, named plainly."""


# A version is digits and dots (`0.0.4`), which a model's id is not
# (`bedrock:us.anthropic.claude-sonnet-4-6` is one whole identity).
_VERSION = re.compile(r"\d+(\.\d+)+")


def _key_of(entry: Any) -> str:
    """The identity of a list entry, ignoring its version."""
    text = str(entry)
    base, _, version = text.rpartition(":")
    return base if base and _VERSION.fullmatch(version) else text


def merge_lists(parent: list[Any], child: list[Any]) -> list[Any]:
    """Append the child's entries to the parent's, honouring the markers.

    Append rather than replace, because the common case is "the parent's tools
    plus mine": the parent's entries first, then the child's, each once, the
    child's entry for the same one (`_identity`) replacing the parent's in its
    place (`merge_onto`). `!replace` starts from nothing; `!remove x` drops one
    thing the parent granted — which a least-privilege specialist needs to be
    able to say.
    """
    if REPLACE_MARKER in child:
        remaining = [c for c in child if c != REPLACE_MARKER]
        return merge_lists([], remaining)

    removals = {
        _key_of(str(entry)[len(REMOVE_PREFIX) :])
        for entry in child
        if isinstance(entry, str) and entry.startswith(REMOVE_PREFIX)
    }
    additions = [
        entry for entry in child if not (isinstance(entry, str) and entry.startswith(REMOVE_PREFIX))
    ]
    merged = merge_onto(list(parent), additions)
    return [
        entry
        for entry in merged
        if _identity(entry)[1] not in removals or _identity(entry)[0] == "value"
    ]


def merge_keyed(parent: list[Any], child: list[Any], key: str) -> list[Any]:
    """Merge two lists of dicts by a key, child winning."""
    by_key: dict[str, Any] = {}
    order: list[str] = []
    for entry in [*parent, *child]:
        if not isinstance(entry, dict):
            continue
        identity = str(entry.get(key))
        if identity not in by_key:
            order.append(identity)
        by_key[identity] = {**by_key.get(identity, {}), **entry}
    return [by_key[identity] for identity in order]


def merge_spec(parent: dict[str, Any], child: dict[str, Any]) -> dict[str, Any]:
    """Merge a child spec onto its parent (`merge_onto`): a list cumulative (`merge_lists`, its
    markers honoured), a mapping merged, a scalar the child's unless it is an
    empty text, and an explicit `null` resetting what the parent said."""
    merged = dict(parent)

    for field, value in child.items():
        if field in ("extends", "includes"):
            continue
        inherited = parent.get(field)
        if value is None:
            merged.pop(field, None)
        elif field in KEYED_FIELDS and isinstance(value, list):
            merged[field] = merge_keyed(list(inherited or []), value, KEYED_FIELDS[field])
        elif isinstance(value, list):
            merged[field] = merge_lists(
                list(inherited) if isinstance(inherited, list) else [], value
            )
        elif field == "system_prompt_prepend":
            merged["system_prompt"] = f"{value}\n\n{parent.get('system_prompt', '')}".strip()
        elif field == "system_prompt_append":
            merged["system_prompt"] = f"{parent.get('system_prompt', '')}\n\n{value}".strip()
        else:
            merged[field] = merge_onto(inherited, value) if field in parent else _said(value)

    return merged


def _lookup(
    ref: str,
    catalogue: dict[str, dict[str, Any]],
    kind: str,
) -> dict[str, Any]:
    base = _key_of(ref)
    spec = catalogue.get(base) or catalogue.get(ref)
    if spec is None:
        known = ", ".join(sorted(catalogue)[:8]) or "nothing"
        raise CompositionError(f"{kind} {ref!r} is not defined (known: {known}…)")
    return spec


def resolve_spec(
    spec: dict[str, Any],
    specs: dict[str, dict[str, Any]],
    fragments: dict[str, dict[str, Any]],
    *,
    _seen: Optional[tuple[str, ...]] = None,
) -> dict[str, Any]:
    """Flatten one spec's `extends` chain and `includes`.

    Fragments are applied first and inheritance second, so a child's own
    `extends` parent can override capability a fragment brought in.
    """
    seen = _seen or ()
    identity = str(spec.get("id") or "")
    # A cycle is a catalogue spec met twice on the way up. A spec of its own
    # (a saved one) may carry the id of the catalogue spec it extends: it is
    # not that spec, and the walk starts at its parent.
    walked = identity if specs.get(identity) is spec else ""
    if walked and walked in seen:
        chain = " → ".join([*seen, identity])
        raise CompositionError(f"Circular spec inheritance: {chain}")
    if len(seen) >= MAX_EXTENDS_DEPTH:
        raise CompositionError(
            f"Inheritance deeper than {MAX_EXTENDS_DEPTH} at {identity!r}: "
            "a spec graph nobody can read is worse than a repeated field"
        )

    resolved: dict[str, Any] = {}

    for include in spec.get("includes") or []:
        fragment = _lookup(str(include), fragments, "Fragment")
        resolved = merge_spec(resolved, {k: v for k, v in fragment.items() if k != "id"})

    parent_ref = spec.get("extends")
    if parent_ref:
        parent = _lookup(str(parent_ref), specs, "Parent spec")
        parent_resolved = resolve_spec(parent, specs, fragments, _seen=(*seen, walked) if walked else seen)
        # The parent is applied over this spec's fragments, so what the parent
        # chain says with `!replace` and `!remove` reaches them too. Resolving
        # the parent consumed those markers; they are read again from the
        # chain as it is written.
        replaced, removed = _list_directives(parent, specs, fragments)
        for field in [key for key, value in resolved.items() if isinstance(value, list)]:
            if field in replaced:
                del resolved[field]
            elif removed.get(field):
                resolved[field] = [
                    entry
                    for entry in resolved[field]
                    if _identity(entry)[1] not in removed[field] or _identity(entry)[0] == "value"
                ]
        resolved = merge_spec(resolved, parent_resolved)

    return merge_spec(resolved, spec)


def _list_directives(
    spec: dict[str, Any],
    specs: dict[str, dict[str, Any]],
    fragments: dict[str, dict[str, Any]],
) -> tuple[set[str], dict[str, set[str]]]:
    """The `!replace` and `!remove` markers of a spec and of what it extends.

    Read from every spec of the chain as it is written, and from the
    fragments each of them includes: a marker is the chain's whichever of its
    parts says it. Returns the list fields the chain replaces, and for each
    list field the keys it removes — what a spec lower in the order has to
    give up.
    """
    replaced: set[str] = set()
    removed: dict[str, set[str]] = {}

    def read(source: dict[str, Any]) -> None:
        for field, entries in source.items():
            if not isinstance(entries, list):
                continue
            if REPLACE_MARKER in entries:
                replaced.add(field)
            for entry in entries:
                if isinstance(entry, str) and entry.startswith(REMOVE_PREFIX):
                    removed.setdefault(field, set()).add(_key_of(entry[len(REMOVE_PREFIX) :]))

    current: Optional[dict[str, Any]] = spec
    for _ in range(MAX_EXTENDS_DEPTH + 1):
        if current is None:
            break
        read(current)
        for include in current.get("includes") or []:
            fragment = fragments.get(_key_of(str(include))) or fragments.get(str(include))
            if fragment is not None:
                read(fragment)
        parent_ref = current.get("extends")
        current = (
            specs.get(_key_of(str(parent_ref))) or specs.get(str(parent_ref))
            if parent_ref
            else None
        )
    return replaced, removed


#: What names an object in a list, the first of these it has: a child's version
#: of an object its parent's list has under the same name replaces it.
IDENTITY_KEYS = ("id", "plugin", "name", "tool", "server")


def _identity(entry: Any) -> Any:
    """What an entry of a list is known by: its reference without its version
    (`crawl` for `crawl:0.0.1`), the first of `IDENTITY_KEYS` an object has,
    else the entry itself. A ref and an object naming the same thing are the
    same entry: `tavily:0.0.1` and `{server: tavily:0.0.1, access: read}` in
    `mcp_servers`, the object written over the ref replacing it."""
    if isinstance(entry, str):
        return ("ref", _key_of(entry))
    if isinstance(entry, dict):
        for key in IDENTITY_KEYS:
            if entry.get(key) not in (None, ""):
                return ("ref", _key_of(str(entry[key])))
    return ("value", json.dumps(entry, sort_keys=True, default=str))


def _unsaid(value: Any) -> bool:
    """A value that says nothing: an empty text. An explicit `null` says
    something — reset what the base said — and an empty list adds nothing."""
    return isinstance(value, str) and not value.strip()


def merge_onto(base: Any, over: Any) -> Any:
    """One value said over another: what an agent says over the one it extends.

    Lists are cumulative: the base's entries first, then the other's, each
    once — the other's version of an entry known by the same identity
    (`_identity`) replacing the base's, whole, in its place; an empty list
    adds nothing. Mappings merge key by key with the same rule; a key only one
    of them has is kept, and a key the other says `null` (YAML `null`, `~`) is
    reset: the base's value is removed. Anything else — a scalar, or two values
    of different shapes — is the other's, unless the other is an empty text,
    when the base's is kept.
    """
    if isinstance(base, list) and isinstance(over, list):
        # The markers a top-level list says (`merge_lists`) are said the same
        # in a list inside a block: `!replace` starts from nothing, `!remove x`
        # drops one entry the base has.
        if REPLACE_MARKER in over:
            base = []
        removals = _removals(over)
        over = [_said(entry) for entry in over if not _is_marker(entry)]
        base = [
            entry
            for entry in base
            if _identity(entry)[1] not in removals or _identity(entry)[0] == "value"
        ]
        merged: list[Any] = []
        where: dict[Any, int] = {}
        for entry in base:
            identity = _identity(entry)
            if identity in where:
                continue
            where[identity] = len(merged)
            merged.append(entry)
        for entry in over:
            identity = _identity(entry)
            if identity in where:
                merged[where[identity]] = entry
            else:
                where[identity] = len(merged)
                merged.append(entry)
        return merged
    if isinstance(base, dict) and isinstance(over, dict):
        result = dict(base)
        for key, value in over.items():
            if value is None:
                # An explicit `null` resets what the base said.
                result.pop(key, None)
            else:
                result[key] = merge_onto(base[key], value) if key in base else _said(value)
        return result
    return base if _unsaid(over) else _said(over)


def _is_marker(entry: Any) -> bool:
    """Whether a list entry is a marker of composition: `!replace`, or `!remove <ref>`."""
    return isinstance(entry, str) and (entry == REPLACE_MARKER or entry.startswith(REMOVE_PREFIX))


def _removals(entries: list[Any]) -> set[str]:
    """The keys a list's `!remove <ref>` markers drop."""
    return {
        _key_of(entry[len(REMOVE_PREFIX) :])
        for entry in entries
        if isinstance(entry, str) and entry.startswith(REMOVE_PREFIX)
    }


def _said(value: Any) -> Any:
    """A value as it is when nothing is under it: its lists, at any depth of its
    mappings, without their markers (a marker says something of a base only)."""
    if isinstance(value, list):
        return [_said(entry) for entry in value if not _is_marker(entry)]
    if isinstance(value, dict):
        return {key: _said(inner) for key, inner in value.items()}
    return value


def resolve_all(
    specs: Iterable[dict[str, Any]],
    fragments: Iterable[dict[str, Any]] = (),
) -> list[dict[str, Any]]:
    """Flatten a whole catalogue, leaving specs that compose nothing untouched."""
    by_id = {str(s.get("id")): s for s in specs if s.get("id")}
    fragments_by_id = {str(f.get("id")): f for f in fragments if f.get("id")}

    return [
        resolve_spec(spec, by_id, fragments_by_id)
        if (spec.get("extends") or spec.get("includes"))
        else spec
        for spec in by_id.values()
    ]
