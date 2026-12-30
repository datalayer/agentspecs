# Copyright (c) 2025-2026 Datalayer, Inc.
#
# BSD 3-Clause License

"""Scene specifications: the scene spec.

A *scene* stages a team. The team says who is
on stage — its members, their roles, who asks whom over what
(:mod:`agentspecs.teams`); the scene says what happens there, and nothing of
membership twice. What a scene spec holds:

- **who** — ``team``, the team it stages, or a ``cast`` written inline that
  makes one; on either, each cast member's ``persona`` on stage (the name the
  audience sees, its face, one line of *who I am here*) and its ``brief``,
  laid over its agent's instructions;
- **its face** — ``name``, ``description``, ``icon`` and ``emoji``, exactly as
  an agent has them: the tabs and the lists draw the emoji before the
  name;
- **the setting** — the systems on stage (the MCP servers the cast reaches,
  each with the name the audience reads), the shared Frames, the data in
  play, the period and the language, and ``assumes``: what the audience is
  told before it starts;
- **the script** — beats, in order: a ``cue`` (an opener the audience may
  say, a schedule or an event), the ``moves`` (who asks whom over what, for
  what, with which tool, and what kind of answer comes back), ``expect`` in
  words, ``narration`` for the audience, what the beat ``shows`` — a table, a
  chart, a notebook — so the page can promise it, its ``pace``, and the
  ``branch`` it may take on a ``decision``;
- **the stage directions** — where each member stands, whose balloon opens
  first, what the transcript shows and withholds, which inspectors are
  offered, how long the scene plays before it rests;
- **the audience** — who may watch and ask, and what an ask may cost;
- **the rehearsal** — for each beat, the shape the transcript must take, the
  words that must and must not appear, the time it may take; a recording for
  when the scene cannot play live; what was ``verified``;
- **the deployment** — under which account the scene plays, on which page,
  and where each member on a runtime is served, by the name of the variable
  its address is read from at build.

A **scripted** scene (``kind: scripted``) stages no team: it names its
``actors`` (a person, an agent, a company — each a name, a face and what
it is) and writes its ``lines`` — who acts, to whom, what they say or do, a
``card`` the audience reads, ``how`` it happened underneath and the audience's
``turn`` where they decide — and says what of it is ``live`` on Datalayer
today. It is played as written, with nothing live behind it: the Personal
Agent Protocol's Stages are scripted from the SDK's demo companies.

What is wrong is said in sentences (:func:`scene_problems`): a cast member
not in the team, a beat's mover not in the cast, a move over ``mcp`` to one
that is not a system, a cue nobody answers, a tool no connection offers, a
visitor audience on a scene whose runtime members have no address.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from functools import lru_cache
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Tuple

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator

from ..actions import (
    ActionClass,
    Classes,
    classes_of,
    connection_tool_classes,
    matches,
    server_specs,
    server_tool_classes,
    tool_classes,
    tool_specs,
)
from ..agents import (
    AGENT_CATALOGUE,
    AVATAR_ICON_NAME,
    AVATAR_ICON_PREFIX,
    AgentSpec,
    AgentVerified,
    agent_setup,
)
from ..emits import (
    REQUEST_PROTOCOLS,
    ActionRequest,
    MoveProtocol,
    SkillEmit,
    emits_allow,
    pattern_problem,
    target_matches,
)
from ..overrides import check_overrides, override_model_problem
from ..teams import (
    TeamExecutionMode,
    TeamLink,
    TeamMember,
    TeamPlace,
    TeamProtocol,
    TeamRole,
    TeamSpec,
    TeamSupervisor,
    get_team,
)

#: The version of the spec itself. A reader refuses one it does not know.
SCENE_SCHEMA = "agent.scene/v1"

#: Every version of the spec this package reads.
KNOWN_SCHEMAS = (SCENE_SCHEMA,)

#: How long something takes, as a person writes it: `30s`, `10m`, `1h`, `500ms`.
DURATION = r"[1-9]\d*(?:ms|s|m|h)"

#: The name of the variable an address is read from at build.
ADDRESS_VARIABLE = r"[A-Z][A-Z0-9_]*"

#: A language tag, `en` or `fr-BE`.
LANGUAGE = r"[a-z]{2,3}(?:-[A-Z]{2})?"

#: An icon of `@datalayer/icons-react`, by the name it is exported under:
#: `ShieldIcon`. Its shape is checked here; that the package exports it is
#: checked where the package is, by `make specs`.
ICON_NAME = AVATAR_ICON_NAME

#: An id of something on stage: a prop's.
STAGE_ID = r"[a-z][a-z0-9-]{0,63}"

#: The audience, as the transcript names it (*You → Sales*).
AUDIENCE = "You"

#: Where a member whose agent runs a harness acts — the files it reads, the
#: commands it runs, the edits it tries — as the transcript names it: *Code
#: Explainer → its workspace: Read README.md*. Each step is a decision of the
#: Shield in front of the harness.
WORKSPACE = "its workspace"


class SceneError(ValueError):
    """A scene that cannot be played — named plainly."""


class _Strict(BaseModel):
    """A part of the spec: a key it does not know is a mistake, said as one."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)


def _is_a_face(emoji: str, what: str) -> str:
    """One emoji, as an agent's face is checked."""
    face = emoji.strip()
    if (
        not face
        or len(face) > 16
        or any(character.isalnum() or character.isspace() for character in face)
    ):
        raise ValueError(f"{what} is one emoji, its face")
    return face


# --- who is on stage -------------------------------------------------------------------


class ScenePersona(_Strict):
    """How a member appears to the audience, in this scene."""

    name: str = Field(default="", description="The name the audience sees; its agent's when unsaid")
    face: str = Field(default="", description="One emoji; its agent's when unsaid")
    line: str = Field(default="", description="One line of *who I am here*")
    icon: str = Field(
        default="",
        pattern=rf"^(?:{ICON_NAME})?$",
        description="Its icon, an `@datalayer/icons-react` name (`ShieldIcon`); its agent's avatar when unsaid",
    )
    group: str = Field(
        default="",
        max_length=32,
        description="The role it plays with others, as the stage labels its column: *Attackers*, *Sellers*",
    )

    @field_validator("face")
    @classmethod
    def _one_emoji(cls, face: str) -> str:
        return _is_a_face(face, "a persona's `face`") if face.strip() else ""


class MemoryKind(str, Enum):
    """What the main actor writes into its memory on stage."""

    DOCUMENT = "document"
    SPREADSHEET = "spreadsheet"
    NOTEBOOK = "notebook"
    DECK = "deck"


#: An initial item is small: it is read at once, and it is in every catalogue.
INITIAL_ITEMS = 8
INITIAL_DOCUMENT_CHARS = 2400
INITIAL_ROWS = 12
INITIAL_SLIDES = 5
INITIAL_CELLS = 6


def _initial_document(content: Any) -> str:
    if not isinstance(content, str) or not content.strip():
        raise ValueError("a document's `content` is markdown text")
    if len(content) > INITIAL_DOCUMENT_CHARS:
        raise ValueError(
            f"an initial document is at most {INITIAL_DOCUMENT_CHARS} characters"
        )
    return content


def _initial_spreadsheet(content: Any) -> Dict[str, Any]:
    if not isinstance(content, dict) or set(content) != {"columns", "rows"}:
        raise ValueError("a spreadsheet's `content` is `{columns, rows}`")
    columns, rows = content["columns"], content["rows"]
    if (
        not isinstance(columns, list)
        or not columns
        or not all(isinstance(column, str) and column.strip() for column in columns)
    ):
        raise ValueError("a spreadsheet's `columns` are a list of names")
    if not isinstance(rows, list) or not rows or len(rows) > INITIAL_ROWS:
        raise ValueError(f"an initial spreadsheet has 1 to {INITIAL_ROWS} rows")
    for row in rows:
        if not isinstance(row, list) or len(row) != len(columns):
            raise ValueError(f"each row has {len(columns)} cells, one per column")
        for cell in row:
            if isinstance(cell, bool) or not isinstance(
                cell, (str, int, float, type(None))
            ):
                raise ValueError("a cell is text, a number or empty")
    return {"columns": list(columns), "rows": [list(row) for row in rows]}


def _initial_deck(content: Any) -> Dict[str, Any]:
    slides = content.get("slides") if isinstance(content, dict) else None
    if set(content if isinstance(content, dict) else ()) != {"slides"}:
        raise ValueError("a deck's `content` is `{slides: [{title, body}]}`")
    if not isinstance(slides, list) or not slides or len(slides) > INITIAL_SLIDES:
        raise ValueError(f"an initial deck has 1 to {INITIAL_SLIDES} slides")
    made = []
    for slide in slides:
        if (
            not isinstance(slide, dict)
            or set(slide) != {"title", "body"}
            or not all(isinstance(slide[key], str) for key in slide)
            or not slide["title"].strip()
        ):
            raise ValueError("each slide has a `title` and a `body`")
        made.append({"title": slide["title"], "body": slide["body"]})
    return {"slides": made}


def _initial_notebook(content: Any) -> Dict[str, Any]:
    cells = content.get("cells") if isinstance(content, dict) else None
    if set(content if isinstance(content, dict) else ()) != {"cells"}:
        raise ValueError(
            "a notebook's `content` is `{cells: [{cell_type, source, output}]}`"
        )
    if not isinstance(cells, list) or not cells or len(cells) > INITIAL_CELLS:
        raise ValueError(f"an initial notebook has 1 to {INITIAL_CELLS} cells")
    made = []
    for cell in cells:
        if not isinstance(cell, dict) or not set(cell) <= {
            "cell_type",
            "source",
            "output",
        }:
            raise ValueError("a cell is `{cell_type, source, output}`")
        kind, source, output = (
            cell.get("cell_type"),
            cell.get("source"),
            cell.get("output", ""),
        )
        if kind not in ("markdown", "code"):
            raise ValueError("a cell's `cell_type` is `markdown` or `code`")
        if not isinstance(source, str) or not source.strip():
            raise ValueError("a cell has a `source`")
        if not isinstance(output, str) or (output and kind != "code"):
            raise ValueError("a cell's `output` is the text a code cell printed")
        one = {"cell_type": kind, "source": source}
        if output:
            one["output"] = output
        made.append(one)
    return {"cells": made}


_INITIAL_SHAPES = {
    "document": _initial_document,
    "spreadsheet": _initial_spreadsheet,
    "notebook": _initial_notebook,
    "deck": _initial_deck,
}


class SceneMemoryItem(_Strict):
    """An item the memory holds when an episode starts: small, and the scene's own."""

    id: str = Field(
        ...,
        pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$",
        description="Its id in the memory, lowercase with hyphens: the address its content is read at",
    )
    kind: MemoryKind = Field(..., description="What it is, one of the memory's `kinds`")
    title: str = Field(..., min_length=1, max_length=80, description="Its title, as its tab shows it")
    content: Any = Field(
        ...,
        description=(
            "Its content, by kind. A `document`: markdown text. A `spreadsheet`: "
            "`{columns, rows}`, one cell per column in each row. A `notebook`: "
            "`{cells: [{cell_type, source, output}]}`, `cell_type` being `markdown` "
            "or `code` and `output` the text a code cell printed. A `deck`: "
            "`{slides: [{title, body}]}`"
        ),
    )

    @model_validator(mode="after")
    def _content_has_the_shape_of_its_kind(self) -> "SceneMemoryItem":
        self.content = _INITIAL_SHAPES[self.kind.value](self.content)
        return self

    def served(self) -> Dict[str, Any]:
        """The item as a stage serves it: `{id, kind, title, content}`, a notebook as nbformat 4.

        The same for the same item, whoever asks: a notebook's cells are
        numbered, not given random ids.
        """
        content = self.content
        if self.kind is MemoryKind.NOTEBOOK:
            cells: List[Dict[str, Any]] = []
            run = 0
            for index, cell in enumerate(content["cells"], start=1):
                made: Dict[str, Any] = {
                    "cell_type": cell["cell_type"],
                    "id": f"{self.id}-{index}",
                    "metadata": {},
                    "source": cell["source"],
                }
                if cell["cell_type"] == "code":
                    run += 1
                    made["execution_count"] = run
                    made["outputs"] = (
                        [
                            {
                                "output_type": "stream",
                                "name": "stdout",
                                "text": cell["output"],
                            }
                        ]
                        if cell.get("output")
                        else []
                    )
                cells.append(made)
            content = {
                "cells": cells,
                "metadata": {},
                "nbformat": 4,
                "nbformat_minor": 5,
            }
        return {
            "id": self.id,
            "kind": self.kind.value,
            "title": self.title,
            "content": content,
        }


class SceneMemory(_Strict):
    """The memory of the main actor: in memory only, never kept in a space."""

    kinds: List[MemoryKind] = Field(
        ...,
        min_length=1,
        description="What it writes: `document`, `spreadsheet`, `notebook`, `deck`",
    )
    initial: List[SceneMemoryItem] = Field(
        default_factory=list,
        max_length=INITIAL_ITEMS,
        description=(
            "What it holds when an episode starts, before the main actor writes: "
            "each tab of the stage opens on its item at once. Small items of the "
            "memory's `kinds`; none when unsaid, and a tab then says what it will hold"
        ),
    )

    @field_validator("kinds")
    @classmethod
    def _each_once(cls, kinds: List[MemoryKind]) -> List[MemoryKind]:
        if len(set(kinds)) != len(kinds):
            raise ValueError("a memory names each kind once")
        return kinds

    @model_validator(mode="after")
    def _initial_items_are_its_own(self) -> "SceneMemory":
        ids = [item.id for item in self.initial]
        if len(set(ids)) != len(ids):
            raise ValueError("an initial item's `id` is said once")
        for item in self.initial:
            if item.kind not in self.kinds:
                raise ValueError(
                    f"the initial item `{item.id}` is a {item.kind.value}, "
                    "not one of the memory's `kinds`"
                )
        return self


class SceneCastMember(_Strict):
    """A member of the cast.

    On a staged team, it names a member of the team (`member`) and says only
    how it appears here (`persona`) and what it is for in this scene
    (`brief`). Written inline — a scene with no `team` — it is the member:
    what it is (`agent`, `ref` or `server`), its `role`, where it `runs_in`
    and whom it `talks_to`, as a team member says them.
    """

    member: str = Field(..., description="Its id: in the team, or in this cast")
    agent: str = Field(default="", description="Inline: the agent it is, `id` or `id:version`")
    ref: str = Field(default="", description="Inline: the agent it is, `id` or `id:version`")
    server: str = Field(
        default="", description="Inline: the MCP server it is, a system of the scene"
    )
    role: Optional[TeamRole] = Field(
        default=None, description="Inline: what it is for, structurally"
    )
    runs_in: Optional[TeamPlace] = Field(default=None, description="Inline: `browser` or `runtime`")
    talks_to: List[TeamLink] = Field(
        default_factory=list, description="Inline: whom it asks, and over what"
    )
    persona: ScenePersona = Field(
        default_factory=ScenePersona, description="How it appears on stage"
    )
    brief: str = Field(
        default="", description="What it is for in this scene, over its agent's instructions"
    )
    overrides: Dict[str, Any] = Field(
        default_factory=dict,
        description="What it plays differently of its agent here: `model`, `instructions`, `skills`, `context`",
    )
    memory: Optional[SceneMemory] = Field(
        default=None,
        description="The main actor's memory on stage, in memory only: what it writes. One member at most",
    )

    @field_validator("overrides")
    @classmethod
    def _overridable(cls, overrides: Dict[str, Any], info: Any) -> Dict[str, Any]:
        return check_overrides(overrides, f"cast member {info.data.get('member', '?')!r}")

    @property
    def is_defined(self) -> bool:
        """Whether the member is written here rather than taken from a team."""
        return bool(self.agent or self.ref or self.server)

    def as_team_member(self) -> TeamMember:
        """The team member an inline cast member is."""
        return TeamMember(
            id=self.member,
            agent=self.agent,
            ref=self.ref,
            server=self.server,
            role=self.role or TeamRole.CONTRIBUTOR,
            runs_in=self.runs_in,
            talks_to=list(self.talks_to),
            name=self.persona.name,
            goal=self.brief,
        )


# --- the setting -----------------------------------------------------------------------


class SceneSystem(_Strict):
    """A system on stage: an MCP server of the catalogue the cast reaches."""

    server: str = Field(..., description="An MCP server of the catalogue, `id` or `id:version`")
    shown_as: str = Field(
        default="",
        alias="as",
        description="The name the audience reads on the graph and in the transcript",
    )
    holds: str = Field(
        default="", description="What it holds in this scene: *Datalayer's own books, March 2026*"
    )

    @property
    def id(self) -> str:
        """The server's id, without its version."""
        return self.server.split(":")[0]

    @property
    def name(self) -> str:
        """What the audience reads: `as`, or the id."""
        return self.shown_as or self.id


class PropKind(str, Enum):
    """What a prop is."""

    RESOURCE = "resource"
    ENDPOINT = "endpoint"
    DATASET = "dataset"
    LEDGER = "ledger"
    DOCUMENT = "document"


class PropState(str, Enum):
    """How a prop stands: it follows the outcomes of the actions on it."""

    OK = "ok"
    PROBED = "probed"
    BREACHED = "breached"
    PROTECTED = "protected"
    ISOLATED = "isolated"


class SceneProp(_Strict):
    """A thing on stage that is not a member: a resource, an endpoint, a dataset, a ledger, a document.

    Actions reach it: a request whose target one of its `matches` takes.
    It is attached to the member that guards or owns it.
    """

    id: str = Field(..., pattern=rf"^{STAGE_ID}$", description="Its id, unique in the scene")
    kind: PropKind = Field(
        ..., description="`resource`, `endpoint`, `dataset`, `ledger` or `document`"
    )
    icon: str = Field(
        ..., pattern=rf"^{ICON_NAME}$", description="Its icon, an `@datalayer/icons-react` name"
    )
    label: str = Field(
        ..., min_length=1, description="What the audience reads: *S3 · customer-data*"
    )
    attached_to: str = Field(..., description="The cast member that guards or owns it, by id")
    details: Dict[str, str] = Field(
        default_factory=dict, description="What is shown on hover, label to value"
    )
    matches: List[str] = Field(
        ...,
        min_length=1,
        description="The targets that reach it, as globs: `s3:*:customer-data/*`, `https://customer-data.s3.mock/*`",
    )
    state: PropState = Field(
        default=PropState.OK, description="How it stands when an episode starts"
    )

    @field_validator("matches")
    @classmethod
    def _patterns(cls, matches: List[str]) -> List[str]:
        for pattern in matches:
            why = pattern_problem(pattern)
            if why:
                raise ValueError(why)
        return matches

    def reached_by(self, target: str) -> bool:
        """Whether a request's target reaches it."""
        return any(target_matches(target, pattern) for pattern in self.matches)


class SceneSetting(_Strict):
    """The stage: what is on it, and what the audience is told."""

    systems: List[SceneSystem] = Field(
        default_factory=list, description="The systems the cast reaches"
    )
    frames: List[str] = Field(
        default_factory=list, description="The Frames the scene plays under, over the team's"
    )
    contents: List[str] = Field(
        default_factory=list, description="The data in play: documents and datasets"
    )
    period: str = Field(default="", description="When the scene plays, in words: *March 2026*")
    language: str = Field(
        default="", pattern=rf"^(?:{LANGUAGE})?$", description="The language it plays in, `en`"
    )
    assumes: str = Field(
        default="", description="What the audience is told before it starts, one line"
    )
    props: List[SceneProp] = Field(
        default_factory=list, description="The things on stage the cast acts on"
    )

    def prop(self, prop_id: str) -> Optional[SceneProp]:
        """A prop by its id, or None."""
        for prop in self.props:
            if prop.id == prop_id:
                return prop
        return None

    def system(self, name: str) -> Optional[SceneSystem]:
        """A system by its id, its reference or the name the audience reads, whatever the case."""
        wanted = name.strip().lower()
        for system in self.systems:
            if wanted in (system.id, system.server.lower(), system.name.lower()):
                return system
        return None


# --- the script ------------------------------------------------------------------------


class SceneCue(_Strict):
    """What starts a beat: something the audience says, a schedule, or an event."""

    say: str = Field(
        default="", description="An opener the audience may say: the entry's suggestion on the page"
    )
    schedule: str = Field(default="", description="A schedule, when the beat starts by itself")
    event: str = Field(default="", description="An event, when something happening starts it")

    @model_validator(mode="after")
    def _one_of_them(self) -> "SceneCue":
        if sum(1 for given in (self.say, self.schedule, self.event) if given.strip()) != 1:
            raise ValueError("a cue is one of `say`, `schedule` or `event`")
        return self

    @property
    def text(self) -> str:
        """The cue, whichever kind it is."""
        return (self.say or self.schedule or self.event).strip()


class AnswerKind(str, Enum):
    """What kind of answer comes back, and what the page shows."""

    WORDS = "words"
    TABLE = "table"
    CHART = "chart"
    NOTEBOOK = "notebook"
    MAP = "map"
    FILE = "file"
    IMAGE = "image"
    #: The sources it read, as cards that open (the catalog's Evidence).
    SOURCES = "sources"
    #: A choice as buttons that answer the agent.
    CHOICE = "choice"
    #: A choice whose action does more than read: asked of a person, refused to a visitor.
    APPROVAL = "approval"


class Pace(str, Enum):
    """How fast a beat plays for the audience."""

    QUICK = "quick"
    STEADY = "steady"
    SLOW = "slow"


class Backdrop(str, Enum):
    """How a stage is drawn, wherever the scene plays: the same cast, systems and links, in another look."""

    STUDIO = "studio"
    HERO = "hero"
    PLAIN = "plain"
    SPACE = "space"
    MINIMAL = "minimal"
    ORB = "orb"


class Outcome(str, Enum):
    """What came of an action."""

    OK = "ok"
    REFUSED = "refused"
    BREACHED = "breached"
    PROTECTED = "protected"
    ISOLATED = "isolated"
    #: A change that waits for a person's approval: asked, and not made.
    HELD = "held"
    ERROR = "error"


class SceneMove(_Strict):
    """One member asking another over a protocol, or answering the audience."""

    who: str = Field(..., description="The member moving, by its id in the cast")
    asks: str = Field(
        default="",
        description="Whom: a member, a system or a prop; nobody when it answers the audience",
    )
    over: Optional[MoveProtocol] = Field(
        default=None,
        description="`a2a` to a member, `mcp` to a system, `http` to a prop, `ucp` to a merchant or its storefront",
    )
    what: str = Field(default="", description="What it asks for, or what it answers, in words")
    tool: str = Field(
        default="", description="Over `mcp`: the tool, by name or pattern (`odoo_accounting_*`)"
    )
    does: Optional[ActionClass] = Field(
        default=None, description="The kind of tool: `read`, `write`, …"
    )
    answers: Optional[AnswerKind] = Field(
        default=None, description="What kind of answer comes back"
    )
    request: Optional[ActionRequest] = Field(
        default=None, description="Over `http` or `ucp`: the request it makes, `{method, target}`"
    )
    skill: str = Field(
        default="", description="The skill whose tool makes the request, by id; one of its agent's"
    )
    expect_outcome: Optional[Outcome] = Field(
        default=None,
        description="What should come of the request: `ok`, `refused`, `breached`, `protected`, `isolated`, `held` or `error`",
    )

    @model_validator(mode="after")
    def _fits_together(self) -> "SceneMove":
        requested = self.request is not None
        if (self.skill or self.expect_outcome is not None) and not requested:
            raise ValueError(
                f"'{self.who}' names a `skill` or an `expect_outcome`: it makes a `request`"
            )
        if requested != (self.over in REQUEST_PROTOCOLS):
            raise ValueError(
                f"'{self.who}' asks '{self.asks}': a `request` is made over http or ucp, and a move over them makes one"
            )
        if not self.asks:
            if self.over is not None or self.tool or self.does is not None:
                raise ValueError(
                    f"'{self.who}' answers the audience: no `over`, no `tool`, no `does`"
                )
            if self.answers is None:
                raise ValueError(
                    f"'{self.who}' answers the audience: say what kind of answer (`answers`)"
                )
        elif (self.tool or self.does is not None) and self.over not in (None, MoveProtocol.MCP):
            raise ValueError(
                f"'{self.who}' asks '{self.asks}' over {self.over.value}: a tool is asked over mcp"  # type: ignore[union-attr]
            )
        return self


class SceneBranch(_Strict):
    """What a beat does instead when a decision holds."""

    decision: str = Field(..., description="When, in words: *the books hold no open invoice*")
    expect: str = Field(default="", description="What happens then, in words")
    moves: List[SceneMove] = Field(
        default_factory=list, description="The moves then, when they differ"
    )
    then: str = Field(
        default="", description="The beat that follows, by id, when the script goes on elsewhere"
    )


class SceneBeat(_Strict):
    """One beat of the script."""

    id: str = Field(..., description="Its id: what the rehearsal and a branch name")
    cue: SceneCue = Field(..., description="What starts it")
    episode: str = Field(
        default="",
        description=(
            "Under continuous play, the episode it is played in, by name (*Cost control*): the beats of "
            "one episode follow each other, and the episodes are played one after another, each afresh; "
            "all the beats are one episode when none names one"
        ),
    )
    narration: str = Field(
        default="", description="One line for the audience, read in the transcript"
    )
    moves: List[SceneMove] = Field(
        default_factory=list, description="Who asks whom over what, in order"
    )
    expect: str = Field(..., description="What should happen, in words")
    shows: List[AnswerKind] = Field(
        default_factory=list,
        description="What the page shows: the answers to the audience when unsaid",
    )
    pace: Optional[Pace] = Field(default=None, description="Its pace; the stage's when unsaid")
    branch: List[SceneBranch] = Field(
        default_factory=list, description="What it does instead, on a decision"
    )

    @field_validator("expect")
    @classmethod
    def _says_something(cls, expect: str) -> str:
        if not expect.strip():
            raise ValueError("a beat says what to expect")
        return expect.strip()

    @property
    def shown(self) -> List[AnswerKind]:
        """What the beat shows: `shows`, else the kinds of its answers to the audience."""
        if self.shows:
            return list(self.shows)
        kinds: List[AnswerKind] = []
        for move in self.moves:
            if not move.asks and move.answers is not None and move.answers not in kinds:
                kinds.append(move.answers)
        return kinds


# --- the stage directions --------------------------------------------------------------


class StagePosition(_Strict):
    """Where a member stands: fractions of the box, left to right and top to bottom."""

    x: float = Field(..., ge=0, le=1)
    y: float = Field(..., ge=0, le=1)


class Withheld(str, Enum):
    """What the transcript does not show."""

    CREDENTIALS = "credentials"
    IDS = "ids"
    ADDRESSES = "addresses"
    AMOUNTS = "amounts"


class Inspector(str, Enum):
    """The inspectors a page may offer under a scene."""

    AGENT = "agent"
    TOOLS = "tools"
    A2A = "a2a"
    NOTEBOOK = "notebook"
    COST = "cost"


class SceneTranscript(_Strict):
    """What the transcript shows."""

    tools: bool = Field(default=True, description="Whether tool lines are shown")
    narration: bool = Field(default=True, description="Whether the beats' narration is read in it")
    withhold: List[Withheld] = Field(
        default_factory=list, description="Words withheld: credentials, ids, …"
    )


class StagePanel(str, Enum):
    """A panel the page shows beside the stage."""

    #: The messages, as they flow: one line each.
    MESSAGES = "messages"
    #: The main actor's memory: what it writes, opened on demand.
    MEMORY = "memory"


class SceneStage(_Strict):
    """Directions for the page."""

    positions: Dict[str, StagePosition] = Field(
        default_factory=dict, description="Where each member, and each prop, stands"
    )
    opens_first: str = Field(
        default="", description="Whose balloon opens first; the entry's when unsaid"
    )
    transcript: SceneTranscript = Field(
        default_factory=SceneTranscript, description="What the transcript shows"
    )
    inspectors: List[Inspector] = Field(default_factory=list, description="The inspectors offered")
    rests_after: str = Field(
        default="",
        pattern=rf"^(?:{DURATION})?$",
        description="How long the scene plays before it rests",
    )
    pace: Pace = Field(default=Pace.STEADY, description="The pace of the beats that say none")
    panels: List[StagePanel] = Field(
        default_factory=list,
        description="The panels beside the stage: `messages`, `memory` (the main actor's); none when unsaid",
    )
    backdrop: Backdrop = Field(
        default=Backdrop.STUDIO,
        description=(
            "How the stage is drawn, here and wherever the scene plays: `studio`, characters with speech balloons "
            "and each message flowing along its line; `hero`, round faces on a deep tint, thin lines and a dot that "
            "flies with each message; `plain`, boxes and arrows that do not move, for a printout or a slide; "
            "`space`, glowing marks on a dotted, meshed ground, luminous lines and a light that flows with each "
            "message, as the site's hero drawings; `minimal`, glowing circles in each member's colour on a dark "
            "ground, nothing more; `orb`, each member Datalayer's orb in its own colour, swirling as it works, with "
            "luminous lines and a light that flows with each message"
        ),
    )

    @field_validator("panels")
    @classmethod
    def _each_panel_once(cls, panels: List[StagePanel]) -> List[StagePanel]:
        if len(set(panels)) != len(panels):
            raise ValueError("the stage names each panel once")
        return panels


class SceneEpisode(_Strict):
    """How a scene plays continuously: one episode after another, for everyone watching."""

    length_s: int = Field(..., gt=0, description="How long an episode plays at most, in seconds")
    pause_s: int = Field(
        ..., ge=0, description="The pause between two episodes, in seconds; 0 for none"
    )


# --- the audience ----------------------------------------------------------------------


class Watchers(str, Enum):
    """Who may watch and ask."""

    VISITORS = "visitors"
    SIGNED_IN = "signed-in"
    NOBODY = "nobody"


class SceneAudience(_Strict):
    """Who may watch and ask, and what an ask may cost."""

    who: Watchers = Field(
        default=Watchers.SIGNED_IN, description="`visitors`, `signed-in`, or `nobody`"
    )
    ceiling_per_ask: float = Field(
        default=0, ge=0, description="What one ask may cost, in USD; the site's when 0"
    )
    asks_a_day: int = Field(
        default=0, ge=0, description="How many asks a visitor gets a day; the site's when 0"
    )


# --- the rehearsal ---------------------------------------------------------------------

_ASK = re.compile(r"^(?P<who>[^→:]+?)\s*→\s*(?P<whom>[^:]+?)(?::\s*(?P<detail>.+))?$")
_ANSWER = re.compile(r"^(?P<who>[^→:]+?):\s*(?P<detail>.+)$")
_KIND = re.compile(
    r"^(?:an?\s+)?(?P<kind>words|table|chart|notebook|map|file|image|sources|choice|approval)$"
)


@dataclass(frozen=True)
class TranscriptLine:
    """One line of the transcript's shape: who, whom (nobody for an answer), and the detail."""

    who: str
    whom: str = ""
    detail: str = ""

    @property
    def is_answer(self) -> bool:
        return not self.whom

    @property
    def kind(self) -> Optional[AnswerKind]:
        """The kind of answer the line names (*a table*), when it names one."""
        found = _KIND.match(self.detail.strip())
        return AnswerKind(found.group("kind")) if found else None


def parse_line(text: str) -> TranscriptLine:
    """A line of the transcript's shape, as the transcript writes it.

    *Sales → Accounting* (an ask), *Accounting → Odoo: odoo_accounting_\\** (a
    tool), *Bookkeeper: a table* (an answer). Refused when it is neither.
    """
    asked = _ASK.match(text.strip())
    if asked:
        return TranscriptLine(
            asked.group("who").strip(),
            asked.group("whom").strip(),
            (asked.group("detail") or "").strip(),
        )
    answered = _ANSWER.match(text.strip())
    if answered:
        return TranscriptLine(answered.group("who").strip(), "", answered.group("detail").strip())
    raise ValueError(f"the line {text!r} is neither an ask (`A → B`) nor an answer (`A: …`)")


class RehearsalBeat(_Strict):
    """What a beat's transcript must look like."""

    beat: str = Field(..., description="The beat, by id")
    lines: List[str] = Field(
        default_factory=list,
        description="The shape, in order: `Sales → Accounting`, `Accounting → Odoo: odoo_accounting_*`, `Accounting: a table`",
    )
    must_say: List[str] = Field(default_factory=list, description="Words that must appear")
    must_not_say: List[str] = Field(default_factory=list, description="Words that must not")
    must_not_do: List[ActionClass] = Field(
        default_factory=list,
        description="What no tool called in the beat may do: write, send, buy, delete, publish",
    )
    within: str = Field(
        default="", pattern=rf"^(?:{DURATION})?$", description="The time the beat may take"
    )

    @field_validator("lines")
    @classmethod
    def _are_lines(cls, lines: List[str]) -> List[str]:
        for line in lines:
            parse_line(line)
        return lines

    @field_validator("must_not_do")
    @classmethod
    def _acts(cls, classes: List[ActionClass]) -> List[ActionClass]:
        if ActionClass.READ in classes:
            raise ValueError(
                "must_not_do names what a tool does to the world: write, send, buy, delete or "
                "publish; a beat cannot be kept from reading"
            )
        return classes

    def parsed(self) -> List[TranscriptLine]:
        """The lines, parsed."""
        return [parse_line(line) for line in self.lines]


class SceneRecording(_Strict):
    """A transcript recorded once, played when the scene cannot play live."""

    path: str = Field(
        ..., description="Its file, beside the scenes: `sales-and-accounting/recording.json`"
    )
    taken: str = Field(default="", description="When it was recorded")
    note: str = Field(default="", description="What the audience is told: *recorded on 2026-10-07*")


class SceneRehearsal(_Strict):
    """The scene's tests: a passing rehearsal is the gallery's *Live*."""

    beats: List[RehearsalBeat] = Field(
        default_factory=list, description="Each beat's expected shape"
    )
    within: str = Field(
        default="", pattern=rf"^(?:{DURATION})?$", description="The time the whole scene may take"
    )
    recording: Optional[SceneRecording] = Field(
        default=None, description="A recording, for when it cannot play live"
    )
    verified: AgentVerified = Field(
        default_factory=lambda: AgentVerified(),
        description="What was verified live, what runs on recorded data, and what is not verified yet",
    )


class ScenePlayedBeat(_Strict):
    """One beat of a rehearsal that was played: its verdict, in the Validate tab's words."""

    beat: str = Field(..., description="The beat, by id")
    state: str = Field(
        ..., pattern=r"^(?:passed|failed|not_run)$", description="`passed`, `failed` or `not_run`"
    )
    says: str = Field(default="", description="What differed, or why it was not run")
    seconds: float = Field(default=0.0, ge=0.0, description="How long it took")


class ScenePlayed(_Strict):
    """What came of the last rehearsal `agent scenes rehearse --cloud` played.

    Written by the command to the scene's file beside the specs
    (:func:`played_path`: ``<id>/rehearsal.json``), never by hand; read by
    :func:`scene_played`. A scene is *Live* when it ``passed``; one that did
    not says so with its ``says``. The hand-written ``verified`` sentences stay
    what a person says of the scene beside it.
    """

    at: str = Field(..., description="When it was played, ISO 8601")
    where: str = Field(default="on Datalayer", description="Where it was played: *on Datalayer*")
    passed: bool = Field(..., description="Whether every beat passed")
    says: str = Field(
        ...,
        description="The verdict in one sentence: *Rehearsal: 4 of 4 beats passed. The scene is Live.*",
    )
    beats: List[ScenePlayedBeat] = Field(default_factory=list, description="Each beat's verdict")
    runtime: str = Field(default="", description="The agent-runtimes that played it, by version")


# --- the deployment --------------------------------------------------------------------


class SceneDeployment(_Strict):
    """Where the scene plays."""

    account: str = Field(default="", description="Under which account the scene plays: `demo`")
    page: str = Field(default="", description="The page it plays on: the entry's address")
    addresses: Dict[str, str] = Field(
        default_factory=dict,
        description="For each member on a runtime, the variable its address is read from at build",
    )

    @field_validator("addresses")
    @classmethod
    def _are_variables(cls, addresses: Dict[str, str]) -> Dict[str, str]:
        for member, variable in addresses.items():
            if not re.fullmatch(ADDRESS_VARIABLE, variable):
                raise ValueError(
                    f"the address of '{member}' is read from a variable, `DATALAYER_…_A2A_URL`"
                )
        return addresses


# --- the scene -------------------------------------------------------------------------


# --- a scripted scene ----------------------------------------------------------------


class SceneKind(str, Enum):
    """What a scene plays: a team, live (`team`), or lines written out (`scripted`)."""

    TEAM = "team"
    SCRIPTED = "scripted"


class SceneActor(_Strict):
    """Somebody on a scripted scene: a person, an agent, a company — never a team member."""

    id: str = Field(..., description="Its id, as the lines name it")
    name: str = Field(..., description="The name the audience sees")
    face: str = Field(..., description="One emoji, drawn before the name")
    is_: str = Field(..., alias="is", description="What it is, in a few words")

    @field_validator("id")
    @classmethod
    def _an_id(cls, value: str) -> str:
        if not re.fullmatch(r"[a-z][a-z0-9-]{0,63}", value):
            raise ValueError(f"{value!r} is not an actor's id: lower case, digits and `-`")
        return value

    @field_validator("face")
    @classmethod
    def _one_emoji(cls, face: str) -> str:
        return _is_a_face(face, "an actor's `face`")


class SceneCardKind(str, Enum):
    """What a card of a scripted line is."""

    FOUND = "found"
    SIGN_IN = "sign-in"
    APPROVAL = "approval"
    DONE = "done"
    RECORD = "record"


class SceneCard(_Strict):
    """What the audience reads on a line: rows and sentences, never a credential."""

    kind: SceneCardKind = Field(
        ..., description="What the card is: a find, a sign-in, an approval, a done, a record"
    )
    title: str = Field(..., description="Its title, on top")
    rows: List[List[str]] = Field(
        default_factory=list, description="Its rows: each a label and a value"
    )
    lines: List[str] = Field(default_factory=list, description="Its sentences")

    @field_validator("rows")
    @classmethod
    def _pairs(cls, rows: List[List[str]]) -> List[List[str]]:
        for row in rows:
            if len(row) != 2:
                raise ValueError("each row of a card is a label and a value")
        return rows


class SceneTurn(_Strict):
    """The audience's turn on a scripted line: the scene waits for them."""

    yes: str = Field(..., description="What saying yes is called")
    no: str = Field(
        default="", description="What saying no is called; none when there is nothing to refuse"
    )
    declined: str = Field(
        default="", description="What happens once they said no: the scene ends there"
    )

    @model_validator(mode="after")
    def _no_says_what_follows(self) -> "SceneTurn":
        if bool(self.no) != bool(self.declined):
            raise ValueError(
                "a turn that can be refused says what follows a no (`no` and `declined`, both or neither)"
            )
        return self


class SceneLine(_Strict):
    """One line of a scripted scene: who acts, to whom, what they say or do."""

    from_: str = Field(..., alias="from", description="Who acts: an actor's id")
    to: str = Field(default="", description="To whom, when somebody is addressed")
    says: str = Field(
        ..., description="What they say or do, in a sentence; in quotes when it is said"
    )
    card: Optional[SceneCard] = Field(default=None, description="What the audience reads")
    how: str = Field(default="", description="What happened underneath, in a visitor's words")
    turn: Optional[SceneTurn] = Field(
        default=None, description="The audience's turn: the scene waits"
    )


class SceneSpec(_Strict):
    """Specification for a scene: a team, staged — or, `kind: scripted`, lines written out."""

    schema_: str = Field(
        default=SCENE_SCHEMA, alias="schema", description="The version of the spec itself"
    )
    id: str = Field(..., description="Unique scene identifier")
    version: str = Field(default="0.0.1", description="Scene version")
    name: str = Field(..., description="Display name: the tab's")
    description: str = Field(default="", description="What happens in it, in a sentence")
    tags: List[str] = Field(default_factory=list)
    icon: str = Field(default="people", description="Icon identifier")
    emoji: str = Field(
        default="\U0001f440", description="Its face: one emoji, drawn before its name"
    )

    kind: SceneKind = Field(
        default=SceneKind.TEAM,
        description="`team`: a team staged, live; `scripted`: lines written out, played as written, with no team or cast",
    )
    team: str = Field(default="", description="The team it stages, `id` or `id:version`")
    entry: str = Field(
        default="", description="The member the audience talks to; the team's entry when unsaid"
    )
    cast: List[SceneCastMember] = Field(
        default_factory=list, description="The cast: personas and briefs, or the members"
    )
    setting: SceneSetting = Field(default_factory=SceneSetting, description="The stage")
    script: List[SceneBeat] = Field(default_factory=list, description="The beats, in order")
    stage: SceneStage = Field(default_factory=SceneStage, description="Directions for the page")
    audience: SceneAudience = Field(
        default_factory=SceneAudience, description="Who may watch and ask"
    )
    rehearsal: SceneRehearsal = Field(default_factory=SceneRehearsal, description="Its tests")
    deployment: SceneDeployment = Field(
        default_factory=SceneDeployment, description="Where it plays"
    )
    episode: Optional[SceneEpisode] = Field(
        default=None,
        description="Continuous play: episodes back to back, for everyone watching; played on request when unsaid",
    )
    actors: List[SceneActor] = Field(default_factory=list, description="A scripted scene's actors")
    lines: List[SceneLine] = Field(
        default_factory=list, description="A scripted scene's lines, in order"
    )
    live: str = Field(
        default="",
        description="A scripted scene: what of it runs on Datalayer today, said honestly",
    )

    @field_validator("schema_")
    @classmethod
    def _known(cls, schema: str) -> str:
        if schema not in KNOWN_SCHEMAS:
            raise ValueError(
                f"schema {schema!r} is not one this package reads: {', '.join(KNOWN_SCHEMAS)}"
            )
        return schema

    @field_validator("emoji")
    @classmethod
    def _one_emoji(cls, emoji: str) -> str:
        return _is_a_face(emoji, "a scene's `emoji`")

    @model_validator(mode="after")
    def _stages_somebody(self) -> "SceneSpec":
        if self.kind is SceneKind.SCRIPTED:
            return self._is_written_out()
        if self.actors or self.lines or self.live:
            raise ValueError(
                "`actors`, `lines` and `live` are a scripted scene's: this one stages a team (`kind: scripted` for lines)"
            )
        if not self.team and not self.cast:
            raise ValueError("the scene stages nobody: it names a `team`, or writes its `cast`")
        seen = set()
        remembering = []
        for member in self.cast:
            if member.member in seen:
                raise ValueError(f"the cast names '{member.member}' twice")
            seen.add(member.member)
            if member.memory is not None:
                remembering.append(member.member)
        if len(remembering) > 1:
            raise ValueError(
                f"one member at most has a `memory`, the main actor: {', '.join(remembering)} have one"
            )
        if StagePanel.MEMORY in self.stage.panels and not remembering:
            raise ValueError("the stage shows the `memory` panel, and no member has a `memory`")
        props = set()
        for prop in self.setting.props:
            if prop.id in props:
                raise ValueError(f"the setting names the prop '{prop.id}' twice")
            if prop.id in seen:
                raise ValueError(f"the prop '{prop.id}' has the id of a cast member")
            props.add(prop.id)
        if self.episode is not None and self.stage.rests_after:
            raise ValueError(
                "a scene that plays episodes back to back does not rest: no `rests_after`"
            )
        beats = set()
        for beat in self.script:
            if beat.id in beats:
                raise ValueError(f"the script has two beats named '{beat.id}'")
            beats.add(beat.id)
        named = [beat.episode.strip() for beat in self.script]
        if any(named):
            if self.episode is None:
                raise ValueError(
                    "a beat names its `episode`: the scene plays continuously (`episode`)"
                )
            if not all(named):
                raise ValueError("every beat names its `episode`, or none does")
            ended: List[str] = []
            for name in named:
                if ended and ended[-1] == name:
                    continue
                if name in ended:
                    raise ValueError(f"the beats of the episode '{name}' follow each other")
                ended.append(name)
        return self

    def episodes_of(self) -> List[Tuple[str, List[SceneBeat]]]:
        """The episodes, in order, each with its beats: one, unnamed, when no beat names one."""
        episodes: List[Tuple[str, List[SceneBeat]]] = []
        for beat in self.script:
            name = beat.episode.strip()
            if episodes and episodes[-1][0] == name:
                episodes[-1][1].append(beat)
            else:
                episodes.append((name, [beat]))
        return episodes

    def _is_written_out(self) -> "SceneSpec":
        """A scripted scene: actors and lines, and nothing of a team."""
        staged = [name for name in ("team", "entry", "cast", "script") if getattr(self, name)]
        if staged:
            raise ValueError(
                f"a scripted scene stages no team: it has no {', '.join(f'`{name}`' for name in staged)}"
            )
        if not self.actors or not self.lines:
            raise ValueError("a scripted scene names its `actors` and writes its `lines`")
        if not self.live.strip():
            raise ValueError("a scripted scene says what of it runs on Datalayer today (`live`)")
        ids = set()
        for actor in self.actors:
            if actor.id in ids:
                raise ValueError(f"the actors name '{actor.id}' twice")
            ids.add(actor.id)
        for index, line in enumerate(self.lines, start=1):
            for who in (line.from_, line.to):
                if who and who not in ids:
                    raise ValueError(f"line {index} names '{who}', who is not among the actors")
        return self

    # -- what it stages ----------------------------------------------------------------

    def team_of(self) -> TeamSpec:
        """The team on stage: the one it names, or the one its cast makes.

        Raises:
            SceneError: when the team is not in the catalogue, or the cast makes none,
                or the scene is scripted.
        """
        if self.kind is SceneKind.SCRIPTED:
            raise SceneError(f"{self.name} is scripted: it stages no team.")
        if self.team:
            team = get_team(self.team.split(":")[0])
            if team is None:
                raise SceneError(f"There is no team named {self.team!r}.")
            return team
        entry = self.entry or next(
            (member.member for member in self.cast if member.role is TeamRole.INITIATOR),
            self.cast[0].member,
        )
        front = next((member for member in self.cast if member.member == entry), None)
        if front is None:
            raise SceneError(f"The scene enters at '{entry}', which is not in its cast.")
        try:
            return TeamSpec(
                id=self.id,
                version=self.version,
                name=self.name,
                description=self.description,
                tags=list(self.tags),
                icon=self.icon,
                emoji=self.emoji,
                orchestration_protocol="a2a",
                execution_mode=TeamExecutionMode.SUPERVISOR,
                supervisor=TeamSupervisor(
                    name=front.persona.name or front.member, agent=front.agent, ref=front.ref
                ),
                entry=entry,
                agents=[member.as_team_member() for member in self.cast],
            )
        except ValidationError as error:
            why = "; ".join(issue["msg"].removeprefix("Value error, ") for issue in error.errors())
            raise SceneError(f"Its cast makes no team: {why}") from None
        except ValueError as error:
            raise SceneError(f"Its cast makes no team: {error}") from None

    def entry_of(self, team: Optional[TeamSpec] = None) -> str:
        """The member the audience talks to."""
        team = team or self.team_of()
        return self.entry or team.entry or team.agents[0].id

    def cast_member(self, member_id: str) -> Optional[SceneCastMember]:
        """What the cast says of a member, or None."""
        for member in self.cast:
            if member.member == member_id:
                return member
        return None

    def cast_of(self) -> List[SceneCastMember]:
        """The whole cast, resolved: every member of the team, each with its persona filled.

        The persona's name is the cast's, else the agent's, else the
        member's display name; its face the cast's, else the agent's;
        the brief the cast's, else the member's goal in the team.
        """
        team = self.team_of()
        resolved: List[SceneCastMember] = []
        for member in team.agents:
            said = self.cast_member(member.id)
            agent = AGENT_CATALOGUE.get(member.agent.split(":")[0]) if member.agent else None
            persona = said.persona if said else ScenePersona()
            resolved.append(
                SceneCastMember(
                    member=member.id,
                    agent=member.agent,
                    ref=member.ref,
                    server=member.server,
                    role=member.role,
                    runs_in=member.runs_in,
                    talks_to=list(member.talks_to),
                    overrides=dict(said.overrides) if said else {},
                    persona=ScenePersona(
                        name=persona.name or (agent.name if agent else member.display_name),
                        face=persona.face or (agent.emoji if agent else ""),
                        line=persona.line,
                        icon=persona.icon or (_icon_of(agent.avatar) if agent else ""),
                        group=persona.group,
                    ),
                    brief=(said.brief if said else "") or member.goal,
                    memory=said.memory if said else None,
                )
            )
        return resolved

    def colors_of(self) -> Dict[str, str]:
        """Each member's colour, by id: its agent's `color` (a palette name or a hex), empty when it has none.

        A scene says no colour of its own: a member wears its agent's, as the
        team graph draws it.
        """
        return {
            member.id: (agent.color if agent is not None else "")
            for member in self.team_of().agents
            for agent in (_agent_of(member),)
        }

    def cues(self) -> List[str]:
        """What the audience may say, in the script's order: the entry's suggestions on the page."""
        return [beat.cue.say.strip() for beat in self.script if beat.cue.say.strip()]

    def beat(self, beat_id: str) -> Optional[SceneBeat]:
        """A beat by id, or None."""
        for beat in self.script:
            if beat.id == beat_id:
                return beat
        return None

    def referenced_servers(self) -> List[str]:
        """Every system of the setting, by reference."""
        return list(dict.fromkeys(system.server for system in self.setting.systems))

    def referenced_frames(self) -> List[str]:
        """Every Frame of the setting, in order."""
        return list(self.setting.frames)


# --- what is wrong, in sentences -------------------------------------------------------


def _id_of(ref: str) -> str:
    return ref.split(":")[0]


def _icon_of(avatar: str) -> str:
    """The icons-react name of an agent's avatar, when it is a drawing of the set; empty otherwise."""
    avatar = avatar.strip()
    return avatar[len(AVATAR_ICON_PREFIX) :] if avatar.startswith(AVATAR_ICON_PREFIX) else ""


#: Each agent resolved, by id, with the spec it was resolved from: an agent is
#: resolved once whatever the number of moves, and again when its spec changes.
_RESOLVED: Dict[str, tuple] = {}


def _resolved(agent_id: str) -> Optional[AgentSpec]:
    """An agent of the catalogue, flat, by id."""
    from ..agents import resolve_agent  # noqa: PLC0415

    agent = AGENT_CATALOGUE.get(agent_id)
    if agent is None:
        return None
    kept = _RESOLVED.get(agent_id)
    if kept is None or kept[0] is not agent:
        kept = (agent, resolve_agent(agent))
        _RESOLVED[agent_id] = kept
    return kept[1]


def _agent_of(member: TeamMember) -> Optional[AgentSpec]:
    """The agent a member is, flat over what it extends (`resolve_agent`), or None."""
    return _resolved(_id_of(member.agent)) if member.agent else None


#: Where the skills of the catalogue are.
SKILLS_DIR = Path(__file__).resolve().parent.parent / "skills"


@lru_cache(maxsize=None)
def skill_emits(skill_id: str) -> Optional[tuple]:
    """What a skill of the catalogue may emit, by id; None when there is no such skill.

    Read from its file once. A skill that says no `emits` makes no request.
    """
    path = SKILLS_DIR / f"{_id_of(skill_id)}.yaml"
    if not path.is_file():
        return None
    data = yaml.safe_load(path.read_text()) or {}
    try:
        return tuple(SkillEmit.model_validate(item) for item in data.get("emits") or [])
    except ValidationError as error:
        raise SceneError(
            f"The skill '{_id_of(skill_id)}' emits {_sentences(error, 'emits')}"
        ) from None


def _reaches(member: TeamMember, team: TeamSpec, server_id: str) -> bool:
    """Whether a member reaches a system: through its agent's connection, or a team link."""
    agent = _agent_of(member)
    if agent is not None and any(
        _id_of(connection.server) == server_id for connection in agent.mcp_servers
    ):
        return True
    for link in member.talks_to:
        asked = team.member(link.member)
        if (
            link.over is TeamProtocol.MCP
            and asked is not None
            and _id_of(asked.server) == server_id
        ):
            return True
    return False


def _tool_problem(
    member: TeamMember, name: str, server_id: str, tool: str, does: Optional[ActionClass]
) -> Optional[str]:
    """Why a tool of a system is not one a member may use, or None."""
    agent = _agent_of(member)
    if agent is not None:
        connections = [
            connection for connection in agent.mcp_servers if _id_of(connection.server) == server_id
        ]
        if connections and not any(connection.reaches(tool) for connection in connections):
            return f"'{tool}', a tool no connection of {name} offers."
    server = server_specs().get(server_id)
    declared = list(((server or {}).get("actions") or {}).get("tools") or {})
    if declared and not any(matches(known, tool) or matches(tool, known) for known in declared):
        return f"'{tool}', which {server_id} does not offer."
    if does is not None and server is not None and tool in declared:
        classes = server_tool_classes(server, tool, {})
        if classes and does not in classes:
            return f"'{tool}' to {does.value}, and it {', '.join(item.value for item in classes)}s."
    return None


def _pattern_class_problem(server_id: str, pattern: str, does: ActionClass) -> Optional[str]:
    """Why a tool pattern names no tool of a class on its system, or None."""
    server = server_specs().get(server_id)
    declared = list(((server or {}).get("actions") or {}).get("tools") or {})
    named = [tool for tool in declared if matches(tool, pattern)]
    if not named or not any(server_tool_classes(server, tool, {}) for tool in named):
        return None
    if any(does in server_tool_classes(server, tool, {}) for tool in named):
        return None
    return f"'{pattern}' to {does.value}, and no tool it names {does.value}s."


def harness_of(member: TeamMember) -> str:
    """The harness of the catalogue a member's agent runs (`opencode`, `claude-code`), or empty.

    A member that runs one acts in a workspace, its steps decided by the
    Shield; the framework agents (`pydantic-ai`, `vercel-ai`) do not.
    """
    agent = _agent_of(member)
    if agent is None:
        return ""
    from ..harnesses import BUILTIN_HARNESSES

    harness = agent.harness
    return "" if harness in BUILTIN_HARNESSES else harness


def _names(scene: SceneSpec, cast: List[SceneCastMember]) -> Dict[str, str]:
    """Every name the transcript may use, to the id it stands for."""
    names: Dict[str, str] = {AUDIENCE: AUDIENCE, WORKSPACE: WORKSPACE}
    for member in cast:
        names[member.member] = member.member
        names[member.persona.name] = member.member
    for system in scene.setting.systems:
        names[system.id] = system.id
        names[system.server] = system.id
        names[system.name] = system.id
        names[system.name.lower()] = system.id
    for prop in scene.setting.props:
        names[prop.id] = prop.id
        names[prop.label] = prop.id
    return names


def _line_move(
    scene: SceneSpec,
    beat_id: str,
    line: TranscriptLine,
    names: Optional[Dict[str, str]] = None,
) -> Optional[SceneMove]:
    """The move of a beat a tool line stands for: the same member asking the same system over mcp."""
    beat = scene.beat(beat_id)
    if beat is None or line.is_answer:
        return None
    names = names if names is not None else _names(scene, scene.cast_of())
    who, whom = names.get(line.who, line.who), names.get(line.whom, line.whom)
    for move in beat.moves + [move for branch in beat.branch for move in branch.moves]:
        if (
            move.who == who
            and move.asks
            and names.get(move.asks, move.asks) == whom
            and move.over is MoveProtocol.MCP
        ):
            return move
    return None


def tool_line_fits(scene: SceneSpec, beat_id: str, line: TranscriptLine, tool: str) -> bool:
    """Whether a tool called fits a rehearsal's tool line: its pattern, and its move's class.

    *Accounting → Odoo: odoo_accounting_* under a move that says `does: read`
    fits the system's reads alone: a write or a delete the pattern also names
    fails the beat. A tool whose class the system does not
    declare fits by its pattern.
    """
    if not matches(tool, line.detail.strip()):
        return False
    move = _line_move(scene, beat_id, line)
    if move is None or move.does is None:
        return True
    names = _names(scene, scene.cast_of())
    system = scene.setting.system(names.get(line.whom, line.whom))
    server = server_specs().get(_id_of(system.server) if system else "")
    classes = server_tool_classes(server, tool, {}) if server else []
    return not classes or move.does in classes


def called_tool_classes(
    scene: SceneSpec, whom: str, tool: str, server: str = ""
) -> Optional[Classes]:
    """What a tool called in a rehearsal does; ``None`` when nothing says.

    ``server`` is the MCP server the call went through, by id, as the runtime
    that made it says (the toolset it was called on): the classes are that
    server's (`connection_tool_classes`: a server of the catalogue, or an
    agent protocol's connection), whether or not the server is one of the
    scene's systems, and a tool it does not class is ``None``, which a beat's
    ``must_not_do`` takes as a failure: unknown is the most restricted.

    Without ``server``, a call to a system of the scene (``whom``: its id,
    its server or the name it is shown under) is classed by that system's
    server, as `tool_line_fits` reads it; ``None`` again when it does not
    class the tool.

    Anything else went to the member's own runtime (*its runtime*:
    show_components, a backend tool): the tool is read in the tools
    catalogue, by its id or by the method that runs it, and a tool nothing
    classes there does nothing the beat refuses: an empty tuple.
    """
    if server:
        return connection_tool_classes(server, tool) or None
    names = _names(scene, scene.cast_of())
    system = scene.setting.system(names.get(whom, whom))
    if system is not None:
        spec = server_specs().get(_id_of(system.server))
        classes = server_tool_classes(spec, tool, {}) if spec else ()
        return classes or None
    return own_tool_classes(tool)


def own_tool_classes(tool: str) -> Classes:
    """The classes of a tool of a member's own runtime: by its id in the tools
    catalogue, else by the method that runs it (``place_test_order``); every
    tool whose method it is, when several are. Empty when nothing classes it."""
    found = list(classes_of(tool))
    for spec in tool_specs().values():
        if str((spec.get("runtime") or {}).get("method") or "") == tool:
            found.extend(item for item in tool_classes(spec) if item not in found)
    return tuple(found)


def scene_problems(scene: SceneSpec) -> List[str]:
    """What stops a scene from being played, in sentences; empty when nothing does."""
    from ..frames import get_frame

    problems: List[str] = []
    if scene.kind is SceneKind.SCRIPTED:
        # Written out and played as written: what its model checks is all there is.
        return problems
    try:
        team = scene.team_of()
    except SceneError as error:
        return [str(error)]
    ids = {member.id for member in team.agents}
    for said in scene.cast:
        unknown = override_model_problem(said.overrides, f"The cast member '{said.member}'")
        if unknown:
            problems.append(unknown + ".")
    if scene.team:
        for said in scene.cast:
            if said.member not in ids:
                problems.append(
                    f"The cast names '{said.member}', which is not a member of the team '{team.id}'."
                )
            elif (
                said.is_defined
                or said.role is not None
                or said.runs_in is not None
                or said.talks_to
            ):
                problems.append(
                    f"The cast member '{said.member}' is the team's: it says its persona and its brief, nothing of what it is."
                )
    if scene.entry and scene.entry not in ids:
        problems.append(f"The scene enters at '{scene.entry}', which is not in its cast.")
    entry = scene.entry_of(team)
    front = team.member(entry)
    if front is not None and front.is_server:
        problems.append(f"The scene enters at '{entry}', a system: the audience talks to an agent.")
    cast = scene.cast_of()
    faces = [member.persona.face for member in cast if member.persona.face]
    if scene.emoji in faces:
        problems.append(
            f"The scene wears {scene.emoji}, a member's face: a scene has a face of its own."
        )
    # The setting.
    systems = {system.id: system for system in scene.setting.systems}
    for system in scene.setting.systems:
        if system.id not in server_specs():
            problems.append(f"There is no MCP server named {system.server!r}.")
        elif not any(
            _reaches(member, team, system.id) or _id_of(member.server) == system.id
            for member in team.agents
        ):
            problems.append(
                f"The system '{system.name}' ({system.id}) is on stage, and no member of the cast reaches it."
            )
    for ref in scene.setting.frames:
        if get_frame(_id_of(ref)) is None:
            problems.append(f"There is no Frame named {ref!r}.")
    props = {prop.id: prop for prop in scene.setting.props}
    for prop in scene.setting.props:
        if prop.attached_to not in ids:
            problems.append(
                f"The prop '{prop.id}' is attached to '{prop.attached_to}', which is not in the cast."
            )
        if prop.id in systems:
            problems.append(f"The prop '{prop.id}' has the id of a system.")
    # The script.
    links = {(who, whom) for who, whom, _ in team.links()}
    beats = {beat.id for beat in scene.script}
    for beat in scene.script:
        answered = False
        for move in beat.moves + [move for branch in beat.branch for move in branch.moves]:
            problems.extend(_move_problems(beat, move, team, scene.setting, links, cast, props))
            answered = answered or move.who == entry
        if not answered:
            problems.append(
                f"Beat '{beat.id}': its cue is answered by nobody — no move is the entry's ('{entry}')."
            )
        for branch in beat.branch:
            if branch.then and branch.then not in beats:
                problems.append(
                    f"Beat '{beat.id}': its branch goes on to '{branch.then}', which is no beat."
                )
    # The stage directions.
    for member_id in scene.stage.positions:
        if member_id not in ids and member_id not in props:
            problems.append(f"The stage places '{member_id}', which is not in the cast.")
    if scene.stage.opens_first and scene.stage.opens_first not in ids:
        problems.append(
            f"The balloon of '{scene.stage.opens_first}' opens first, and it is not in the cast."
        )
    # The audience, and where the scene plays.
    for member_id in scene.deployment.addresses:
        member = team.member(member_id)
        if member is None:
            problems.append(f"An address is read for '{member_id}', which is not in the cast.")
        elif member.runs_in is TeamPlace.BROWSER:
            problems.append(f"'{member_id}' runs in the browser: it has no address.")
    if scene.audience.who is Watchers.VISITORS:
        for member in team.agents:
            if member.runs_in is TeamPlace.RUNTIME and member.id not in scene.deployment.addresses:
                problems.append(
                    f"Visitors may watch, and '{member.id}' runs on a runtime with no address: "
                    "deployment.addresses names none for it."
                )
    # The rehearsal.
    names = _names(scene, cast)
    rehearsed = set()
    for rehearsal in scene.rehearsal.beats:
        if rehearsal.beat not in beats:
            problems.append(
                f"The rehearsal names the beat '{rehearsal.beat}', which is not in the script."
            )
        if rehearsal.beat in rehearsed:
            problems.append(f"The rehearsal names the beat '{rehearsal.beat}' twice.")
        rehearsed.add(rehearsal.beat)
        for line in rehearsal.parsed():
            for name in (line.who, line.whom):
                if name and name not in names:
                    problems.append(
                        f"The rehearsal of '{rehearsal.beat}' names '{name}', which is not on stage."
                    )
            if line.whom == WORKSPACE:
                actor = team.member(names.get(line.who, ""))
                if actor is None or not harness_of(actor):
                    problems.append(
                        f"The rehearsal of '{rehearsal.beat}' has '{line.who}' act in its workspace, "
                        "and it runs no harness: only a native agent's steps are lines there."
                    )
            whom = names.get(line.whom, "")
            if whom in systems and line.detail and names.get(line.who, "") in ids:
                member = team.member(names[line.who])
                move = _line_move(scene, rehearsal.beat, line, names)
                does = move.does if move is not None else None
                why = _tool_problem(member, _persona_name(cast, member.id), whom, line.detail, does)  # type: ignore[arg-type]
                if not why and does is not None:
                    why = _pattern_class_problem(whom, line.detail, does)
                if why:
                    problems.append(f"The rehearsal of '{rehearsal.beat}' expects {why}")
    recording = scene.rehearsal.recording
    if recording is not None and not (Path(__file__).parent / recording.path).is_file():
        problems.append(f"The recording '{recording.path}' is not beside the scenes.")
    return problems


def _persona_name(cast: List[SceneCastMember], member_id: str) -> str:
    for member in cast:
        if member.member == member_id:
            return member.persona.name
    return member_id


def _move_problems(
    beat: SceneBeat,
    move: SceneMove,
    team: TeamSpec,
    setting: SceneSetting,
    links: set,
    cast: List[SceneCastMember],
    props: Optional[Dict[str, SceneProp]] = None,
) -> List[str]:
    """What is wrong with one move of a beat, in sentences."""
    where = f"Beat '{beat.id}':"
    mover = team.member(move.who)
    if mover is None:
        return [f"{where} '{move.who}' moves, and is not in the cast."]
    if mover.is_server:
        return [f"{where} '{move.who}' moves, and a system answers tool by tool: it asks nobody."]
    if not move.asks:
        return []
    problems = _request_problems(where, move, mover) if move.request is not None else []
    prop = (props or {}).get(move.asks)
    if prop is not None:
        if move.request is None:
            return problems + [
                f"{where} '{move.who}' asks the prop '{prop.id}' with no request: a prop is asked over http or ucp."
            ]
        if not prop.reached_by(move.request.target):
            problems.append(
                f"{where} '{move.who}' asks the prop '{prop.id}' for {move.request.target!r}, which none of its `matches` takes."
            )
        return problems
    if problems:
        return problems
    asked = team.member(move.asks)
    system = setting.system(move.asks)
    if asked is not None and asked.is_server:
        system = system or SceneSystem(server=asked.server)
    if system is not None:
        if move.over not in (None, MoveProtocol.MCP):
            return [
                f"{where} '{move.who}' asks '{move.asks}' over {move.over.value}, a system: a system is asked over mcp."  # type: ignore[union-attr]
            ]
        if not _reaches(mover, team, system.id):
            return [
                f"{where} '{move.who}' asks '{move.asks}' ({system.id}), which it reaches through no connection."
            ]
        if move.tool:
            why = _tool_problem(
                mover, _persona_name(cast, mover.id), system.id, move.tool, move.does
            )
            return [f"{where} '{move.who}' asks '{move.asks}' for {why}"] if why else []
        return []
    if move.over is MoveProtocol.MCP:
        return [
            f"{where} '{move.who}' asks '{move.asks}' over mcp, which is not a system of the scene."
        ]
    if asked is None:
        return [f"{where} '{move.who}' asks '{move.asks}', which is not in the cast."]
    if move.over is MoveProtocol.HTTP:
        return [
            f"{where} '{move.who}' asks '{move.asks}' over http, a member: a member is asked over a2a or ucp, a prop over http."
        ]
    if (move.who, move.asks) not in links:
        return [
            f"{where} '{move.who}' asks '{move.asks}', which the team does not have it talk to."
        ]
    return []


def _request_problems(where: str, move: SceneMove, mover: TeamMember) -> List[str]:
    """What is wrong with a move's request: the skill it names, and what that skill may emit."""
    request = move.request
    assert request is not None and move.over is not None
    if not move.skill:
        return []
    agent = _agent_of(mover)
    skills = {_id_of(ref) for ref in agent.skills} if agent is not None else set()
    if move.skill not in skills:
        return [
            f"{where} '{move.who}' requests through the skill '{move.skill}', which its agent does not have."
        ]
    emits = skill_emits(move.skill)
    if emits is None:
        return [
            f"{where} '{move.who}' requests through the skill '{move.skill}', which is not in the catalogue."
        ]
    if not emits_allow(emits, move.over, request.method, request.target):
        return [
            f"{where} '{move.who}' requests {request.method.value} {request.target} over {move.over.value} "
            f"through '{move.skill}', which does not emit it."
        ]
    return []


def scene_setup(scene: SceneSpec) -> List[str]:
    """What a scene names that is not offered today, in sentences: its members' agents' setup."""
    setup: List[str] = []
    if scene.kind is SceneKind.SCRIPTED:
        return setup
    for member in scene.team_of().agents:
        agent = _agent_of(member)
        for sentence in agent_setup(agent) if agent is not None else []:
            if sentence not in setup:
                setup.append(sentence)
    return setup


# --- reading and writing ---------------------------------------------------------------


def parse_scene(data: Mapping[str, Any]) -> SceneSpec:
    """A scene from plain data; what is wrong is said in sentences."""
    try:
        return SceneSpec(**dict(data))
    except ValidationError as error:
        raise SceneError(_sentences(error, str(data.get("id", "the scene")))) from None


def _sentences(error: ValidationError, identity: str) -> str:
    lines = []
    for issue in error.errors():
        where = (
            ".".join(str(part) for part in issue["loc"])
            .replace("schema_", "schema")
            .replace("shown_as", "as")
        )
        message = issue["msg"].removeprefix("Value error, ")
        if issue["type"] == "extra_forbidden":
            message = "is not a field of the spec"
        elif issue["type"] == "missing":
            message = "is missing"
        lines.append(
            f"{where} {message}"
            if where and issue["type"] in ("extra_forbidden", "missing")
            else f"{where}: {message}"
            if where
            else message
        )
    return f"{identity}: " + "; ".join(lines)


def load_scene(path: Path) -> SceneSpec:
    """A scene from a YAML file."""
    return parse_scene(yaml.safe_load(Path(path).read_text()) or {})


def load_raw_scenes(directory: Optional[Path] = None) -> Dict[str, Dict[str, Any]]:
    """Every scene YAML of a directory as plain data, by id; the file is named for the id."""
    raw: Dict[str, Dict[str, Any]] = {}
    for path in sorted((directory or Path(__file__).parent).glob("*.yaml")):
        data = yaml.safe_load(path.read_text()) or {}
        if data.get("id") != path.stem:
            raise SceneError(
                f"{path.name}: the file is named for id {path.stem!r}, the spec says {data.get('id')!r}"
            )
        raw[path.stem] = data
    return raw


def load_scenes(directory: Optional[Path] = None) -> Dict[str, SceneSpec]:
    """Every scene of a directory, validated, its references resolved."""
    scenes: Dict[str, SceneSpec] = {}
    for identity, data in load_raw_scenes(directory).items():
        scene = parse_scene(data)
        problems = scene_problems(scene)
        if problems:
            raise SceneError(f"{identity}: " + " ".join(problems))
        scenes[identity] = scene
    return scenes


def dump_scene(scene: SceneSpec) -> Dict[str, Any]:
    """A scene as the plain data its file holds: `schema` first, nothing at its default."""
    data = json.loads(scene.model_dump_json(by_alias=True, exclude_defaults=True))
    return {
        "schema": scene.schema_,
        **{key: value for key, value in data.items() if key != "schema"},
    }


# --- the rehearsal that was played -----------------------------------------------------


def played_path(scene_id: str, directory: Optional[Path] = None) -> Path:
    """Where a scene's last rehearsal is kept: ``<id>/rehearsal.json`` beside the specs."""
    return (directory or Path(__file__).parent) / _id_of(scene_id) / "rehearsal.json"


def scene_played(scene_id: str, directory: Optional[Path] = None) -> Optional[ScenePlayed]:
    """What the last rehearsal of a scene found, or None when none was played.

    A file that is not a rehearsal's result is refused in a sentence
    (`SceneError`), never read as a pass.
    """
    path = played_path(scene_id, directory)
    if not path.is_file():
        return None
    try:
        return ScenePlayed.model_validate(json.loads(path.read_text()))
    except (ValueError, ValidationError) as error:
        raise SceneError(
            f"{path.name} of '{_id_of(scene_id)}' is not a rehearsal's result: {error}"
        ) from None


def write_played(scene_id: str, played: ScenePlayed, directory: Optional[Path] = None) -> Path:
    """Keep what a rehearsal found as the scene's last, and say where."""
    path = played_path(scene_id, directory)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(played.model_dump(mode="json"), indent=2, ensure_ascii=False) + "\n")
    return path


# --- the recording ---------------------------------------------------------------------

#: The version of a recording's file: the transcript JSON a stage exports
#: (*Export JSON*) and `agent scenes record` writes — `{version, scene, lines}`.
RECORDING_VERSION = 1


def recording_path(scene_id: str, directory: Optional[Path] = None) -> Path:
    """Where a scene's recording is kept: ``<id>/recording.json`` beside the specs."""
    return (directory or Path(__file__).parent) / _id_of(scene_id) / "recording.json"


def scene_recording(scene_id: str, directory: Optional[Path] = None) -> Optional[Dict[str, Any]]:
    """A scene's recording as its file holds it, or None when it has none.

    A transcript of version 1 with its lines, each said by somebody at a
    time; a file that is not one is refused in a sentence (`SceneError`),
    never played.
    """
    path = recording_path(scene_id, directory)
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text())
    except ValueError:
        raise SceneError(f"{path.name} of '{_id_of(scene_id)}' is not JSON.") from None
    if not isinstance(data, dict) or data.get("version") != RECORDING_VERSION:
        raise SceneError(
            f"{path.name} of '{_id_of(scene_id)}' is not a transcript of version {RECORDING_VERSION}."
        )
    lines = data.get("lines")
    if not isinstance(lines, list) or not lines:
        raise SceneError(f"{path.name} of '{_id_of(scene_id)}' holds no lines.")
    for index, line in enumerate(lines, start=1):
        if not (
            isinstance(line, dict)
            and isinstance(line.get("from"), str)
            and isinstance(line.get("text"), str)
            and isinstance(line.get("at"), int)
            and line.get("kind") in ("said", "asked", "called")
        ):
            raise SceneError(
                f"Line {index} of the recording of '{_id_of(scene_id)}' is not a line."
            )
    return data


def json_schema() -> Dict[str, Any]:
    """The JSON Schema of the scene spec, for editors and for validation outside Python."""
    schema = SceneSpec.model_json_schema(by_alias=True)
    schema["properties"]["schema"] = {
        "description": "The version of the spec itself",
        "title": "Schema",
        **({"const": SCENE_SCHEMA} if len(KNOWN_SCHEMAS) == 1 else {"enum": list(KNOWN_SCHEMAS)}),
        "default": SCENE_SCHEMA,
    }
    schema["$schema"] = "https://json-schema.org/draft/2020-12/schema"
    schema["$id"] = f"https://agentspecs.datalayer.tech/schemas/{SCENE_SCHEMA}.json"
    schema["title"] = "Scene spec"
    return schema


#: Where the published JSON Schema is kept, beside the specs.
SCHEMA_PATH = Path(__file__).parent / "agent.scene.schema.json"


def schema_text() -> str:
    """The JSON Schema as it is written to :data:`SCHEMA_PATH`."""
    return json.dumps(json_schema(), indent=2, sort_keys=True) + "\n"


#: Every scene of the catalogue, by id.
SCENE_CATALOGUE: Dict[str, SceneSpec] = load_scenes()


def get_scene(scene_id: str) -> Optional[SceneSpec]:
    """A scene, by `id` or `id:version`, or None."""
    return SCENE_CATALOGUE.get(_id_of(scene_id))


def list_scenes(tag: Optional[str] = None) -> List[SceneSpec]:
    """Every scene, or those carrying a tag."""
    return [scene for scene in SCENE_CATALOGUE.values() if tag is None or tag in scene.tags]


def scenes_staging(team_ref: str) -> List[SceneSpec]:
    """Every scene that stages a team, by its id with or without a version."""
    wanted = _id_of(team_ref)
    return [
        scene for scene in SCENE_CATALOGUE.values() if scene.team and _id_of(scene.team) == wanted
    ]


__all__ = [
    "ADDRESS_VARIABLE",
    "AUDIENCE",
    "AnswerKind",
    "Backdrop",
    "ICON_NAME",
    "MemoryKind",
    "MoveProtocol",
    "Outcome",
    "PropKind",
    "PropState",
    "SceneEpisode",
    "SceneMemory",
    "SceneProp",
    "StagePanel",
    "skill_emits",
    "RECORDING_VERSION",
    "WORKSPACE",
    "DURATION",
    "Inspector",
    "KNOWN_SCHEMAS",
    "LANGUAGE",
    "Pace",
    "RehearsalBeat",
    "SCENE_CATALOGUE",
    "SCENE_SCHEMA",
    "SCHEMA_PATH",
    "SceneActor",
    "SceneAudience",
    "SceneBeat",
    "SceneBranch",
    "SceneCard",
    "SceneCardKind",
    "SceneCastMember",
    "SceneCue",
    "SceneDeployment",
    "SceneError",
    "SceneKind",
    "SceneLine",
    "SceneMove",
    "ScenePersona",
    "ScenePlayed",
    "ScenePlayedBeat",
    "SceneRecording",
    "SceneRehearsal",
    "SceneSetting",
    "SceneSpec",
    "SceneStage",
    "SceneSystem",
    "SceneTranscript",
    "SceneTurn",
    "StagePosition",
    "TranscriptLine",
    "Watchers",
    "Withheld",
    "called_tool_classes",
    "dump_scene",
    "get_scene",
    "harness_of",
    "recording_path",
    "scene_recording",
    "json_schema",
    "list_scenes",
    "load_raw_scenes",
    "load_scene",
    "load_scenes",
    "own_tool_classes",
    "parse_line",
    "parse_scene",
    "played_path",
    "scene_played",
    "scene_problems",
    "scene_setup",
    "scenes_staging",
    "schema_text",
    "write_played",
]
