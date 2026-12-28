# Copyright (c) 2025-2026 Datalayer, Inc.
#
# BSD 3-Clause License

"""Requests and what a skill may emit.

A scene's move may say the request it makes (``request: {method, target}``)
and a skill says the requests its tools may make (``emits``). A target is
one of two shapes:

- a URL, ``https://customer-data.s3.mock/exports/orders.csv``;
- an API call shaped as a cloud provider writes it, ``service:Action``, with
  the resource after a second colon: ``s3:GetObject:customer-data/exports``.

A pattern is the same shape with ``*`` where anything goes; it is matched as
a glob, whole, case-sensitive (:func:`target_matches`). A tool call no
pattern of its skill allows is refused, and recorded as an ``error`` action.

Kept light and apart from the catalogues: the skills generator and the
scenes both read it.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from enum import Enum
from fnmatch import fnmatchcase

from pydantic import BaseModel, ConfigDict, Field, field_validator


class MoveProtocol(str, Enum):
    """What one member asks another, a system or a prop over."""

    A2A = "a2a"
    MCP = "mcp"
    ACP = "acp"
    #: A plain HTTP call: to a prop (a mock cloud resource, a ledger, a dataset).
    HTTP = "http"
    #: The Universal Commerce Protocol: to a merchant, or its storefront.
    UCP = "ucp"


#: The protocols a request is made over, and a skill emits.
REQUEST_PROTOCOLS = (MoveProtocol.HTTP, MoveProtocol.UCP)


class HttpMethod(str, Enum):
    """The method of a request."""

    GET = "GET"
    HEAD = "HEAD"
    POST = "POST"
    PUT = "PUT"
    PATCH = "PATCH"
    DELETE = "DELETE"


#: A URL target.
URL_TARGET = r"https?://[a-z0-9.-]+(?::\d+)?(?:/\S*)?"
#: An API target: `service:Action`, then `:resource` when it acts on one.
API_TARGET = r"[a-z][a-z0-9-]*:[A-Z][A-Za-z0-9]*(?::\S+)?"
#: A URL pattern: a URL with `*` in its host or its path.
URL_PATTERN = r"https?://[a-z0-9.*-]+(?::\d+)?(?:/\S*)?"
#: An API pattern: `service:Action` with `*` in the action, then `:resource-glob`.
API_PATTERN = r"[a-z][a-z0-9-]*:[A-Za-z0-9*]+(?::\S+)?"

_TARGET = re.compile(rf"(?:{URL_TARGET})|(?:{API_TARGET})")
_PATTERN = re.compile(rf"(?:{URL_PATTERN})|(?:{API_PATTERN})")


def target_problem(target: str) -> str | None:
    """Why a target is not one, or None."""
    if _TARGET.fullmatch(target):
        return None
    return (
        f"{target!r} is not a target: a URL (`https://host/path`) or an API call "
        "(`service:Action`, `service:Action:resource`)"
    )


def pattern_problem(pattern: str) -> str | None:
    """Why a target pattern is not one, or None."""
    if _PATTERN.fullmatch(pattern):
        return None
    return (
        f"{pattern!r} is not a target pattern: a URL with `*` (`https://*.s3.mock/*`) "
        "or an API call with `*` (`s3:*:customer-data/*`)"
    )


def target_matches(target: str, pattern: str) -> bool:
    """Whether a target matches a pattern, as a glob, whole."""
    return fnmatchcase(target, pattern)


class ActionRequest(BaseModel):
    """A request a move makes: its method and its target."""

    model_config = ConfigDict(extra="forbid")

    method: HttpMethod = Field(..., description="`GET`, `POST`, …")
    target: str = Field(
        ...,
        description=(
            "A URL, or an API call `service:Action[:resource]`, "
            "as `s3:GetObject:customer-data/exports`"
        ),
    )

    @field_validator("target")
    @classmethod
    def _a_target(cls, target: str) -> str:
        why = target_problem(target)
        if why:
            raise ValueError(why)
        return target


class SkillEmit(BaseModel):
    """A request a skill's tools may make: over what, with which method, to which targets."""

    model_config = ConfigDict(extra="forbid")

    over: MoveProtocol = Field(..., description="`http` or `ucp`")
    method: HttpMethod | None = Field(default=None, description="The method; any when unsaid")
    target_pattern: str = Field(
        ..., description="The targets, as a glob: `https://*.ucp.mock/checkout-sessions*`"
    )

    @field_validator("over")
    @classmethod
    def _a_request_protocol(cls, over: MoveProtocol) -> MoveProtocol:
        if over not in REQUEST_PROTOCOLS:
            allowed = " or ".join(protocol.value for protocol in REQUEST_PROTOCOLS)
            raise ValueError(f"a skill emits requests over {allowed}, not {over.value}")
        return over

    @field_validator("target_pattern")
    @classmethod
    def _a_pattern(cls, pattern: str) -> str:
        why = pattern_problem(pattern)
        if why:
            raise ValueError(why)
        return pattern

    def allows(self, over: MoveProtocol, method: HttpMethod, target: str) -> bool:
        """Whether this emit allows a request."""
        return (
            self.over is over
            and (self.method is None or self.method is method)
            and target_matches(target, self.target_pattern)
        )


def emits_allow(
    emits: Iterable[SkillEmit], over: MoveProtocol, method: HttpMethod, target: str
) -> bool:
    """Whether any emit of a skill allows a request."""
    return any(emit.allows(over, method, target) for emit in emits)


__all__ = [
    "API_PATTERN",
    "API_TARGET",
    "REQUEST_PROTOCOLS",
    "URL_PATTERN",
    "URL_TARGET",
    "ActionRequest",
    "HttpMethod",
    "MoveProtocol",
    "SkillEmit",
    "emits_allow",
    "pattern_problem",
    "target_matches",
    "target_problem",
]
