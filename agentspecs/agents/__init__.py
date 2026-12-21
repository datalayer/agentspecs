# Copyright (c) 2025-2026 Datalayer, Inc.
#
# BSD 3-Clause License

"""Agent specifications: the Agentspec (`schema: agent/v1`).

An *agent* is what a person uses and relies on: a model, a prompt, tools and
skills, with an interface, rules, tests and a place to run. Four kinds — a
**chat** (the default), a **widget** (inputs and outputs, no conversation
needed), a **decision** (alternatives ranked on criteria) and a **worker** (a
goal, triggers, an activity feed) — and one spec for all four.

What an agent says over the agent it ``extends`` composes with it
(:mod:`agentspecs.compose`): lists add, mappings merge, scalars override, an
explicit ``null`` resets. The Frames it works under are its ``context``.

What it says:

- **who it builds on** — ``extends`` (an agent of the catalogue, ``id`` or
  ``id:version``) and ``includes`` (fragments), with the
  ``system_prompt`` it says, or ``system_prompt_append`` and
  ``system_prompt_prepend`` over the one it extends, and its ``model``;
- **what it works under and knows** — ``context`` (Frames) and ``contents``;
- **who it is** — its ``name``, and its ``emoji``: the face it is known by
  wherever it appears; optionally an ``avatar`` and a ``banner``, drawings
  chosen by name as a person chooses theirs on their profile; and its
  ``presentation``, what it is as one Markdown document, for a page that
  presents it beside its conversation (``agentspecs.presentation``);
- **what it reaches** — ``mcp_servers``: an MCP server, how far (``read`` or
  ``write``), in whose name (the builder's, or each user's) and which of its
  tools; ``skills``, ``backend_tools``, ``frontend_tools`` and the tools of its
  own code (``code_tools``); and ``permissions``: the Spaces it reads or
  writes, and what it may do on its own computer. It reaches nothing it does
  not name;
- **when it acts alone, and when it asks** — ``rules``, in four behaviours;
- **what the user sees** — ``welcome_message``, ``suggestions``, ``voice``
  and ``interface``;
- **how it is verified** — ``evals``;
- **what is kept of what it did** — ``record``;
- **where it goes** — ``deployment``;
- **how it runs** — ``harness``, ``runtime_engine``, ``sandbox_variant``,
  ``identity``, ``policy``, its hooks and the rest agent-runtimes reads.

A rule is written in a person's words (``action``) and applies to what a tool
does (``applies_to``): a class of action — see :mod:`agentspecs.actions` — or
named tools. The words are read by people; the classes are what is enforced.
"""

from __future__ import annotations

import json
import re
from enum import Enum
from pathlib import Path
from typing import (
    Annotated,
    Any,
    Dict,
    List,
    Literal,
    Mapping,
    Optional,
    Sequence,
    Tuple,
    Union,
    get_args,
)

import yaml
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    ValidationError,
    field_validator,
    model_validator,
)
from pydantic.json_schema import SkipJsonSchema

from ..actions import (
    ActionClass,
    ActionError,
    classes_from,
    classes_of,
    is_pattern,
    matches,
    server_tool_conditions,
    split_ref,
)
from ..compose import REMOVE_PREFIX, REPLACE_MARKER, CompositionError, resolve_spec
from ..mcp_servers import server_is_lendable
from ..presentation import PRESENTATION_MAX, presentation_problems
from ..custom_ui import CustomUi, checked_custom_ui
from ..ui import UiChoice, ui_choices_problems

_ROOT = Path(__file__).parent.parent

#: The version of the spec itself. A reader refuses one it does not know.
AGENT_SCHEMA = "agent/v1"

#: Every version of the spec this package reads.
KNOWN_SCHEMAS = (AGENT_SCHEMA,)

#: How an avatar or a banner is named: as its drawing is, ``AstronautIcon``.
DRAWING_NAME = r"[A-Z][A-Za-z0-9]{0,63}"

#: What a validator outside Python checks a banner against:
#: nothing, or a drawing's name, around the spaces Python lets go.
_DRAWING_SCHEMA = {"pattern": rf"^\s*({DRAWING_NAME})?\s*$"}

#: How an avatar is kept, as core's ``avatarChoice`` keeps a person's: prefixed
#: by what it is — ``emoji:👀``, or ``@datalayer/icons-react:AstronautIcon``.
AVATAR_EMOJI_PREFIX = "emoji:"
AVATAR_ICON_PREFIX = "@datalayer/icons-react:"
AVATAR_ICON_NAME = r"[A-Z][A-Za-z0-9]{0,62}Icon"

#: What a validator outside Python checks an avatar against: nothing, an
#: emoji avatar (no letter, digit or space after the prefix), or an icon's.
_AVATAR_SCHEMA = {
    "pattern": rf"^\s*(emoji:[^\sA-Za-z0-9]{{1,32}}|@datalayer/icons-react:{AVATAR_ICON_NAME})?\s*$"
}

#: How the avatar of a floating assistant is named: by the id a UI
#: plugin contributes it under, ``paperclip`` or ``acme-owl``. Which ids exist
#: is known only where the plugins are, the runtime and the page.
ASSISTANT_AVATAR_ID = r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*"

#: The 3D model an avatar of kind ``model3d`` shows when it names no ``url``:
#: RobotExpressive, by Tomás Laulhé (Quaternius), CC0 1.0, with Don McCurdy's
#: facial morph targets, from the three.js repository at r170, served by jsDelivr.
DEFAULT_AVATAR_MODEL_URL = "https://cdn.jsdelivr.net/gh/mrdoob/three.js@r170/examples/models/gltf/RobotExpressive/RobotExpressive.glb"

#: What a 3D avatar's ``url`` may be: an https address of a glTF model.
AVATAR_MODEL_URL = r"https://[^\s]+\.(?:glb|gltf)(?:[?#][^\s]*)?"

#: The share of test conversations that has to pass for an agent to be ready.
DEFAULT_READY_AT = 0.8


class AgentError(ValueError):
    """An agent that cannot be used — named plainly."""


class AgentKind(str, Enum):
    """What kind of agent it is: what its user meets."""

    CHAT = "chat"
    """A conversation, with starters, settings, and widgets in the answers."""

    WIDGET = "widget"
    """A page of inputs and outputs: fill, run, read."""

    DECISION = "decision"
    """Alternatives, criteria, a ranking the user adjusts, a saved decision."""

    WORKER = "worker"
    """A goal, triggers, an activity feed; it reports back and asks for approval."""


class Behaviour(str, Enum):
    """What an agent does when it meets an action: the four a person chooses from."""

    DO_IT = "do_it"
    """It takes the action without asking."""

    IF_ASKED = "if_asked"
    """Only what the person approved in advance: an action, a scope, an end."""

    ASK_FIRST = "ask_first"
    """It waits for an approval."""

    LEAVE_TO_ME = "leave_to_me"
    """It never does it, and hands it over."""


#: From the freest to the most restricted; a tool of several classes takes the last that applies.
_STRICTNESS = (Behaviour.DO_IT, Behaviour.IF_ASKED, Behaviour.ASK_FIRST, Behaviour.LEAVE_TO_ME)


def strictest(behaviours: Sequence[Behaviour]) -> Behaviour:
    """The most restricted of several behaviours."""
    return max(behaviours, key=_STRICTNESS.index)


class Access(str, Enum):
    """How far a connection goes."""

    READ = "read"
    WRITE = "write"


class ActsAs(str, Enum):
    """In whose name a connection acts."""

    OWNER = "owner"
    """The builder's account, for everybody who uses the agent."""

    USER = "user"
    """Each user's own account, asked of them when they first need it."""


class Layout(str, Enum):
    """How the agent is laid out."""

    CHAT = "chat"
    PAGE = "page"
    SPLIT = "split"


#: The layout a kind starts with.
DEFAULT_LAYOUTS = {
    AgentKind.CHAT: Layout.CHAT,
    AgentKind.WIDGET: Layout.PAGE,
    AgentKind.DECISION: Layout.PAGE,
    AgentKind.WORKER: Layout.SPLIT,
}

#: The media type of an answer drawn as A2UI surfaces.
A2UI_OUTPUT = "application/json+a2ui"

#: The UI plugin every agent's chat has in its toolbar without listing it in `ui`, unless it
#: leaves it out (`interface.composer_portal_disabled`): the Composer button, how it is built, read only.
COMPOSER_PORTAL = "composer-portal"

#: The UI plugin every agent has in its chat's footer without listing it in `ui`, unless it leaves
#: it out (`interface.plugin_manager_disabled`): the plug button that opens the plugins manager.
PLUGIN_MANAGER = "plugin-manager"


def ui_for(
    kind: Union[AgentKind, str],
    layout: Union[Layout, str, None] = None,
    outputs: Sequence[str] = (),
    signs_in: bool = False,
    own_components: bool = False,
) -> List[Dict[str, str]]:
    """The UI plugins an agent is drawn with, as its `ui` lists them.

    What agent-runtimes' `appPreset` mounts for it. A decision: its page alone, drawn by its
    host. Every other kind: the conversation — `chat`, which stands for the conversation base
    the runtime mounts — then the A2UI surfaces when it answers in
    ``application/json+a2ui``, the sign-in card when it signs people in at companies (`pap`),
    its page, its layout and the Canvas's blocks when its layout is not `chat`, and its own
    components when it has some. What a host adds (the Preview's sidebar, a frame) is not the
    agent's. The layout is the kind's own when unsaid.

    agent-runtimes' ``uiFor`` (``src/apps/apps/appspec.ts``) is the same function: both are
    held to ``agent_runtimes/tests/fixtures/app_ui.json``.
    """
    kind = AgentKind(kind)
    if kind is AgentKind.DECISION:
        return [{"plugin": "app-page"}]
    drawn = [{"plugin": "chat"}]
    if A2UI_OUTPUT in outputs:
        drawn.append({"plugin": "a2ui-surface", "renderer": "a2ui"})
    if signs_in:
        drawn.append({"plugin": "poppy-sign-in"})
    if Layout(layout or DEFAULT_LAYOUTS[kind]) is not Layout.CHAT:
        drawn += [{"plugin": "page-layout"}, {"plugin": "app-page"}, {"plugin": "canvas-blocks"}]
    if own_components:
        drawn.append({"plugin": "app-components"})
    return drawn


class Accent(str, Enum):
    """The one colour of an agent; everything else is neutral."""

    GREEN = "green"
    ROSE = "rose"
    SKY = "sky"
    LIME = "lime"
    SUN = "sun"
    VIOLET = "violet"


class _Strict(BaseModel):
    """A part of the spec: a key it does not know is a mistake, said as one."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)


# --- what it reaches, and its rules ---------------------------------------------------


class AgentConnection(_Strict):
    """An MCP server the agent reaches: an entry of its `mcp_servers`.

    Written as a ref alone (`tavily:0.0.1`), it is the server at its defaults:
    read, in the builder's name, every tool. Whether the agent starts without it
    when its secrets are not set up is said once for the agent, under
    `optional.mcp_servers`.
    """

    server: str = Field(..., description="An MCP server of the catalogue, `id` or `id:version`")
    access: Access = Field(default=Access.READ, description="How far: `read`, or `write`")
    acts_as: ActsAs = Field(
        default=ActsAs.OWNER,
        alias="as",
        description="In whose name: `owner` (the builder's account) or `user` (each user's own)",
    )
    only: List[str] = Field(
        default_factory=list,
        description=(
            "The tools of the server the agent may use, by name or pattern (`*gmail*`: "
            "`*` is any run of characters, `?` any one); all of them when empty. "
            "A tool left out is not reached at all"
        ),
    )
    lent: bool = Field(
        default=False,
        strict=True,
        description=(
            "Whether its owner lends it: an `as: user` connection to a server the catalogue "
            "says is `lendable`, reached with the owner's secrets for whoever opens a session "
            "on the agent, each call still decided for the person who asks"
        ),
    )

    @model_validator(mode="before")
    @classmethod
    def _from_a_ref(cls, data: Any) -> Any:
        if isinstance(data, str):
            return {"server": data}
        return data

    @model_validator(mode="after")
    def _lent_where_lendable(self) -> AgentConnection:
        if not self.lent:
            return self
        if self.acts_as is not ActsAs.USER:
            raise ValueError(
                f"The connection to {self.server!r} is lent only in the name of who uses "
                "the agent (`as: user`): an `as: owner` connection is the owner's already."
            )
        if not server_is_lendable(_catalogue("mcp-servers").get(_id_of(self.server)) or {}):
            raise ValueError(
                f"The connection to {self.server!r} cannot be lent: the catalogue does not say "
                "its server is `lendable`."
            )
        return self

    @property
    def at_defaults(self) -> bool:
        """Whether it says nothing but the server: written as its ref alone."""
        return (
            self.access is Access.READ
            and self.acts_as is ActsAs.OWNER
            and not self.only
            and not self.lent
        )

    def reaches(self, tool_name: str) -> bool:
        """Whether the connection lets the agent use a tool of its server."""
        return not self.only or any(matches(tool_name, pattern) for pattern in self.only)


_PAP_DOMAIN = re.compile(r"^(?=.{1,253}$)([a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$")
_PAP_SCOPE = re.compile(r"^[\x21\x23-\x5b\x5d-\x7e]{1,128}$")
_PAP_EXTENSION = re.compile(
    r"^(?:[a-z][a-z0-9_-]{0,63}|[a-z0-9.-]+\.[a-z]{2,63}/[a-z0-9_.-]{1,64})$"
)


#: The Personal Agent Protocol profiles Datalayer speaks: `draft-01` names
#: the profile the Agentspec has said since the first draft; the SDK it is read
#: with implements draft 0.3 (`PROTOCOL_PROFILE` 0.3).
PapProfile = Literal["draft-01"]
PAP_PROFILES: Tuple[str, ...] = get_args(PapProfile)


def pap_profile_problem(value: object) -> Optional[str]:
    """What is wrong with a `pap` block's profile, in a sentence; None when it is one Datalayer speaks."""
    spoken = " or ".join(PAP_PROFILES)
    if value is None or value == "":
        return f"Its `pap` block names no Personal Agent Protocol profile: add `profile: {PAP_PROFILES[-1]}`."
    if value not in PAP_PROFILES:
        return f"This agent asks for Personal Agent Protocol profile “{value}”; Datalayer speaks {spoken}."
    return None


class PapInterface(str, Enum):
    """How a Personal Agent Protocol company is reached (Poppy §3.1)."""

    AGENT = "agent"
    OPENAPI = "openapi"
    MCP = "mcp"
    WEB = "web"


class PapSignIn(str, Enum):
    """How a person signs in at a company, in the order the agent prefers."""

    DIRECT = "direct"
    DEVICE = "device"
    MEDIATED = "mediated"


def _pap_scope(value: str) -> str:
    if not _PAP_SCOPE.fullmatch(value):
        raise ValueError(f"{value!r} is not an OAuth scope")
    return value


def _pap_scopes(values: List[str]) -> List[str]:
    if len(set(values)) != len(values):
        raise ValueError("a scope is named twice")
    for value in values:
        _pap_scope(value)
    return values


def _pap_extensions(values: List[str]) -> List[str]:
    for value in values:
        if not _PAP_EXTENSION.fullmatch(value):
            raise ValueError(
                f"{value!r} is not an extension name: a protocol one (`operations`) "
                "or one under a domain its publisher controls (`example.com/gift-wrap`)"
            )
    return values


class AgentPapConnection(_Strict):
    """A company the agent works with as a Personal Agent.

    The company is named by its domain, the discovery input, and nothing else:
    its endpoints, issuer and metadata are what discovery verifies and are kept
    by the deployment, never here, and no credential is ever part of a spec.
    `access` and `as` mean what they mean for every connection.
    """

    id: str = Field(..., description="Stable within the agent: `orders`")
    company: str = Field(
        ..., description="The company's domain, as discovery takes it: `example.com`"
    )
    access: Access = Field(default=Access.READ, description="How far: `read`, or `write`")
    acts_as: ActsAs = Field(
        default=ActsAs.USER,
        alias="as",
        description="In whose account: `user` (each person signs in to their own) or `owner`",
    )
    scopes: List[str] = Field(default_factory=list, description="The fewest scopes the agent needs")
    interfaces: List[PapInterface] = Field(
        default_factory=lambda: [PapInterface.AGENT], description="How it reaches the company"
    )
    sign_in: List[PapSignIn] = Field(
        default_factory=lambda: [PapSignIn.DIRECT, PapSignIn.DEVICE],
        description=(
            "Sign-in modes the agent accepts, preferred first; which of them the company "
            "offers is read from its issuer (`grant_types_supported`, Mediated from its `poppy.json`)"
        ),
    )
    extensions: List[str] = Field(
        default_factory=list, description="Extensions it uses: `operations`"
    )

    @field_validator("id")
    @classmethod
    def _an_id(cls, value: str) -> str:
        if not re.fullmatch(r"[a-z][a-z0-9_-]{0,63}", value):
            raise ValueError(f"{value!r} is not a connection id: lower case, digits, `-` and `_`")
        return value

    @field_validator("company")
    @classmethod
    def _a_domain(cls, value: str) -> str:
        if not _PAP_DOMAIN.fullmatch(value):
            raise ValueError(
                f"{value!r} is not a company domain: only the domain, as `example.com` — "
                "no scheme, path, port or address; discovery finds the rest"
            )
        return value

    @field_validator("scopes")
    @classmethod
    def _scopes(cls, values: List[str]) -> List[str]:
        return _pap_scopes(values)

    @field_validator("extensions")
    @classmethod
    def _extensions(cls, values: List[str]) -> List[str]:
        return _pap_extensions(values)

    @model_validator(mode="after")
    def _coherent(self) -> "AgentPapConnection":
        if not self.interfaces or len(set(self.interfaces)) != len(self.interfaces):
            raise ValueError(
                f"the connection {self.id!r} reaches the company in at least one way, each once"
            )
        if not self.sign_in or len(set(self.sign_in)) != len(self.sign_in):
            raise ValueError(
                f"the connection {self.id!r} accepts at least one sign-in mode, each once"
            )
        if PapInterface.WEB in self.interfaces:
            raise ValueError(
                f"the connection {self.id!r} cannot browse the company's website yet: "
                "an isolated browser per person comes first"
            )
        return self


class PapAgents(str, Enum):
    """Which personal agents a company agent accepts."""

    ANY = "any"
    REGISTERED = "registered"


_PAP_ACTION = re.compile(r"^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)*$")


class AgentPapOperation(_Strict):
    """Something a personal agent may ask the agent to do for the person,
    done only once they approve its exact terms (Operations v2).

    Asked by a personal agent, the agent itself does not call `tool`:
    the company answers with the operation, its arguments the terms, and the
    personal agent asks the person about that revision. Its request sent again
    with their approval runs the tool, with those arguments and only once.
    """

    action: str = Field(description="The action's name at this company, e.g. `orders.exchange`")
    tool: str = Field(description="The agent's tool that does it, called with the terms")
    summary: str = Field(
        description="What the person is shown, with `{term}` for each term, e.g. "
        "`Exchange order {order_id} for size {size}`; never written by the model"
    )

    @field_validator("action")
    @classmethod
    def _action(cls, value: str) -> str:
        if not _PAP_ACTION.fullmatch(value):
            raise ValueError(f"{value!r} is not an action name: lower-case words joined by dots")
        return value

    @field_validator("summary")
    @classmethod
    def _summary(cls, value: str) -> str:
        import string  # noqa: PLC0415

        if not value.strip():
            raise ValueError("an operation says what it does")
        try:
            fields = [name for _, name, _, _ in string.Formatter().parse(value) if name is not None]
        except ValueError as error:
            raise ValueError(f"the summary is not a template: {error}") from error
        for name in fields:
            if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name):
                raise ValueError(f"`{{{name}}}` names no term: a term is one plain name")
        return value


class PapScopeChanges(str, Enum):
    """The most consequential thing a scope lets an agent do (Poppy draft 0.3 §4.4)."""

    NONE = "none"
    REVERSIBLE = "reversible"
    IRREVERSIBLE = "irreversible"


class AgentPapCompanyScope(_Strict):
    """A scope the company offers: its name, what it allows, and its hints (Poppy draft 0.3 §4.4).

    The description is published in `auth.scopes`; the hints, when given, in
    `auth.scope_hints`. Without them the hints are derived from the Rules
    classes of the tools behind the scope.
    """

    name: str = Field(description="The scope, in OAuth syntax: `orders:read`")
    description: str = Field(description="What it allows, as a person reads it: `Read your orders`")
    changes: Optional[PapScopeChanges] = Field(
        default=None,
        description="What its most consequential use changes: `none`, `reversible` or `irreversible`",
    )
    personal_data: Optional[bool] = Field(
        default=None, description="Whether it reads or changes the person's personal data"
    )

    @field_validator("name")
    @classmethod
    def _a_scope(cls, value: str) -> str:
        return _pap_scope(value)

    @field_validator("description")
    @classmethod
    def _described(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("a scope says what it allows")
        return value


class PapReferenceType(str, Enum):
    """Where an alternative points (Poppy draft 0.3 §8.2)."""

    OPENAPI = "openapi"
    MCP = "mcp"
    WEB = "web"


class AgentPapReference(_Strict):
    """One place an alternative points to: an OpenAPI operation, an MCP tool, or a page."""

    type: PapReferenceType = Field(description="`openapi`, `mcp` or `web`")
    url: str = Field(
        description="Its HTTPS URL: the API's or server's the company lists, or the page"
    )
    operation_id: Optional[str] = Field(default=None, description="For `openapi`: the operation")
    tool: Optional[str] = Field(default=None, description="For `mcp`: the tool")

    @field_validator("url")
    @classmethod
    def _https(cls, value: str) -> str:
        from urllib.parse import urlsplit  # noqa: PLC0415

        parts = urlsplit(value)
        if parts.scheme != "https" or not parts.hostname or parts.username or parts.password:
            raise ValueError(f"`{value}` is not an HTTPS URL")
        return value

    @model_validator(mode="after")
    def _complete(self) -> "AgentPapReference":
        if self.type is PapReferenceType.OPENAPI and not self.operation_id:
            raise ValueError("an `openapi` reference names its `operation_id`")
        if self.type is PapReferenceType.MCP and not self.tool:
            raise ValueError("an `mcp` reference names its `tool`")
        if self.type is not PapReferenceType.OPENAPI and self.operation_id is not None:
            raise ValueError("only an `openapi` reference names an `operation_id`")
        if self.type is not PapReferenceType.MCP and self.tool is not None:
            raise ValueError("only an `mcp` reference names a `tool`")
        return self


class AgentPapAlternative(_Strict):
    """Another way to do an excluded task (Poppy draft 0.3 §8.2): instructions, references, or both."""

    instructions: Optional[str] = Field(
        default=None,
        description="What the person or their agent can do instead, at most 2000 characters",
    )
    references: List[AgentPapReference] = Field(
        default_factory=list, description="Where to do it instead"
    )

    @field_validator("instructions")
    @classmethod
    def _instructions(cls, value: Optional[str]) -> Optional[str]:
        if value is not None and not (value.strip() and len(value) <= 2000):
            raise ValueError("an alternative's instructions are 1 to 2000 characters")
        return value

    @model_validator(mode="after")
    def _says_something(self) -> "AgentPapAlternative":
        if self.instructions is None and not self.references:
            raise ValueError("an alternative gives instructions or references")
        return self


class AgentPapExcludedTask(_Strict):
    """A task the company chose not to offer through the protocol (Poppy draft 0.3 §8.1)."""

    task: str = Field(description="The task, as a person says it, at most 200 characters")
    alternative: Optional[AgentPapAlternative] = Field(
        default=None, description="Another way to do it"
    )

    @field_validator("task")
    @classmethod
    def _task(cls, value: str) -> str:
        if not value.strip() or len(value) > 200:
            raise ValueError("an excluded task is said in 1 to 200 characters")
        return value


class AgentPapCompany(_Strict):
    """The agent is a company personal agents work with.

    Published at Poppy 0.3 as published: the agent's `avatar` is served to personal agents
    as the company's logo (`organization.logo_uri`), and `sign_in_disabled` turns sign-in off
    for them (`auth.disabled`), the company then answering them signed out only. At Poppy draft 0.4
    its website says two things of itself (§6): `web_unscoped`, a browser signed in for the person
    has everything the account can do there (`web.unscoped`), and `web_disabled`, personal agents
    are asked to use its agent and APIs rather than its website (`web.disabled`). The protocol
    versions it serves are the platform's, never an Agentspec's.
    """

    enabled: bool = Field(
        default=False, description="Whether it publishes itself as a company at Deploy"
    )
    signed_out: bool = Field(
        default=True, description="Whether a personal agent may ask before signing in"
    )
    sign_in_disabled: bool = Field(
        default=False,
        description=(
            "Whether it offers personal agents no sign-in (`auth.disabled`): they ask only what anybody "
            "may ask, in nobody's account, whatever scopes it lists for its other clients"
        ),
    )
    web_unscoped: bool = Field(
        default=False,
        description=(
            "Whether a browser signed in for the person on its website has everything the account can do "
            "there, not only what the person approved (`web.unscoped`, Poppy draft 0.4 §6): the person is told so "
            "when they sign in. Needs the `web` interface"
        ),
    )
    web_disabled: bool = Field(
        default=False,
        description=(
            "Whether it asks personal agents not to use its website, but its agent and APIs (`web.disabled`, "
            "Poppy draft 0.4 §6): a preference, not enforced. It then lists no `web` interface, and offers "
            "`agent` or `openapi`"
        ),
    )
    publish_skills: bool = Field(
        default=False,
        description=(
            "Whether it publishes the agent's skills to personal agents as a `skill_index` "
            "(Poppy 0.3 §9.4, the pinned Agent Skills revision): only the skills whose SKILL.md says "
            "it is public and that need no secret are listed, Company content granting no access"
        ),
    )
    interfaces: List[PapInterface] = Field(
        default_factory=lambda: [PapInterface.AGENT],
        description=(
            "How personal agents reach it: `agent`, `openapi`, `mcp`, and `web` — its pages, "
            "a browser joining the person's Session through the one-time-code form (Poppy draft 0.3 §6)"
        ),
    )
    scopes: List[AgentPapCompanyScope] = Field(
        default_factory=list,
        description="The scopes it offers, each with what it allows and its hints",
    )
    excluded_tasks: List[AgentPapExcludedTask] = Field(
        default_factory=list,
        description="Tasks it does not offer through the protocol, each with another way when there is one",
    )
    extensions: List[str] = Field(
        default_factory=list, description="Extensions it offers: `operations`"
    )
    personal_agents: PapAgents = Field(
        default=PapAgents.ANY, description="`any`, or `registered` only"
    )
    registered_agents: List[str] = Field(
        default_factory=list,
        description="The personal agents it accepts when `registered` only: each one's `client_id` URL",
    )
    operations: SkipJsonSchema[List[AgentPapOperation]] = Field(
        default_factory=list,
        exclude=True,
        description=(
            "What it does for the person once they confirm (the `operations` extension): derived from the "
            "agent's `openapi`, each operation carrying `x-pap`, and never written here"
        ),
    )

    @field_validator("scopes")
    @classmethod
    def _scopes(cls, values: List[AgentPapCompanyScope]) -> List[AgentPapCompanyScope]:
        names = [scope.name for scope in values]
        if len(set(names)) != len(names):
            raise ValueError("a scope is named twice")
        return values

    @field_validator("excluded_tasks")
    @classmethod
    def _excluded_tasks(cls, values: List[AgentPapExcludedTask]) -> List[AgentPapExcludedTask]:
        tasks = [task.task.strip().lower() for task in values]
        if len(set(tasks)) != len(tasks):
            raise ValueError("an excluded task is listed twice")
        return values

    @field_validator("extensions")
    @classmethod
    def _extensions(cls, values: List[str]) -> List[str]:
        return _pap_extensions(values)

    def scope_names(self) -> List[str]:
        """The names of the scopes it offers, in order."""
        return [scope.name for scope in self.scopes]

    @field_validator("registered_agents")
    @classmethod
    def _registered_agents(cls, values: List[str]) -> List[str]:
        from urllib.parse import urlsplit  # noqa: PLC0415

        for value in values:
            parts = urlsplit(value)
            # A client_id is the HTTPS URL of its metadata document (spec 4.1).
            if parts.scheme != "https" or not parts.hostname or parts.fragment or parts.username:
                raise ValueError(f"`{value}` is not a personal agent's client_id: an HTTPS URL")
        if len(set(values)) != len(values):
            raise ValueError("a personal agent is registered twice")
        return values

    @model_validator(mode="after")
    def _coherent(self) -> "AgentPapCompany":
        if self.enabled and not self.scopes and not self.signed_out:
            raise ValueError("a company that admits nobody signed out offers at least one scope")
        if self.enabled and self.sign_in_disabled and not self.signed_out:
            raise ValueError(
                "a company that offers personal agents no sign-in answers them signed out: "
                "say `signed_out`, or offer sign-in"
            )
        if not self.interfaces or len(set(self.interfaces)) != len(self.interfaces):
            raise ValueError("a company is reached in at least one way, each once")
        if self.web_unscoped and PapInterface.WEB not in self.interfaces:
            raise ValueError(
                "a website that gives the account's full access is offered: add the `web` interface"
            )
        if self.web_disabled and PapInterface.WEB in self.interfaces:
            raise ValueError(
                "a company asking personal agents not to use its website does not offer `web`"
            )
        if self.web_disabled and not {PapInterface.AGENT, PapInterface.OPENAPI} & set(
            self.interfaces
        ):
            raise ValueError(
                "a company asking personal agents not to use its website offers `agent` or `openapi`"
            )
        if self.personal_agents is PapAgents.REGISTERED and not self.registered_agents:
            raise ValueError("a company for registered personal agents names at least one")
        if self.registered_agents and self.personal_agents is not PapAgents.REGISTERED:
            raise ValueError("registered personal agents are named only when it accepts them alone")
        if self.operations and "operations" not in self.extensions:
            raise ValueError("operations are offered with the `operations` extension")
        actions = [operation.action for operation in self.operations]
        if len(set(actions)) != len(actions):
            raise ValueError("an action is declared twice")
        tools = [operation.tool for operation in self.operations if operation.tool is not None]
        if len(set(tools)) != len(tools):
            raise ValueError("a tool does one action")
        return self


#: A PACT scope, as a Brand defines it: `orders:read`, `booking:change`.
_PACT_SCOPE = re.compile(r"^[a-z][a-z0-9_.-]{0,63}:[a-z][a-z0-9_.-]{0,63}$")


class AgentPactConnection(_Strict):
    """A business the agent asks for each person, over PACT 1.0.

    The Brand is named by its domain — its Agent Card is at
    `https://<brand>/.well-known/agent-card.json` (PACT §2.1) — and its
    Provider's `audience`, which the Provider assigns at registration and
    the personal-agent JWT carries. Always in each person's own name:
    PACT acts for a person. No credential is ever part of a spec.
    """

    id: str = Field(..., description="Stable within the agent: `support`")
    brand: str = Field(..., description="The business's domain: `example.com`")
    audience: str = Field(..., description="The audience its Provider assigned (PACT §3.1)")
    access: Access = Field(
        default=Access.READ,
        description=(
            "How far: `read` (asks as the agent alone), or `write` (also for the person, delegated)"
        ),
    )
    scopes: List[str] = Field(
        default_factory=list,
        description="The Brand's scopes it may ask the person for: `orders:read`",
    )

    @field_validator("id")
    @classmethod
    def _an_id(cls, value: str) -> str:
        if not re.fullmatch(r"[a-z][a-z0-9_-]{0,63}", value):
            raise ValueError(f"{value!r} is not a connection id: lower case, digits, `-` and `_`")
        return value

    @field_validator("brand")
    @classmethod
    def _a_domain(cls, value: str) -> str:
        if not _PAP_DOMAIN.fullmatch(value):
            raise ValueError(
                f"{value!r} is not a business's domain: only the domain, as `example.com`"
            )
        return value

    @field_validator("audience")
    @classmethod
    def _an_audience(cls, value: str) -> str:
        if not value.strip() or len(value) > 512 or any(c.isspace() for c in value):
            raise ValueError(
                "the audience is the string the Brand's Provider assigned, without spaces"
            )
        return value

    @field_validator("scopes")
    @classmethod
    def _scopes(cls, values: List[str]) -> List[str]:
        if len(set(values)) != len(values):
            raise ValueError("a scope is named twice")
        for value in values:
            if not _PACT_SCOPE.fullmatch(value):
                raise ValueError(f"{value!r} is not a PACT scope: `resource:verb`")
        return values


def _https_url(value: str, what: str) -> str:
    from urllib.parse import urlsplit  # noqa: PLC0415

    parts = urlsplit(value)
    if (
        parts.scheme != "https"
        or not parts.hostname
        or parts.fragment
        or parts.username
        or parts.query
    ):
        raise ValueError(f"`{value}` is not {what}: an HTTPS URL")
    return value


class AgentPactRegisteredAgent(_Strict):
    """A personal agent the business accepts (PACT 1.0 §3.1): its issuer, and where its keys are.

    Registered by the Maker, as `pap.company.registered_agents`: a personal-agent JWT is verified against the keys of a registered
    issuer only, and any other is refused.
    """

    issuer: str = Field(..., description="The personal agent's `iss`, an HTTPS URL")
    jwks_uri: str = Field(..., description="Where its public keys are (a JWKS), an HTTPS URL")

    @field_validator("issuer")
    @classmethod
    def _an_issuer(cls, value: str) -> str:
        return _https_url(value, "a personal agent's issuer")

    @field_validator("jwks_uri")
    @classmethod
    def _a_jwks_uri(cls, value: str) -> str:
        return _https_url(value, "where a personal agent's keys are")


class AgentPactBusiness(_Strict):
    """The agent answers as a PACT business.

    Published at its deployment's own address: its A2A Agent Card names
    Datalayer as the Provider and the agent's owner as the Brand; its
    A2A interface verifies each personal-agent JWT against a registered
    issuer's keys; with `scopes`, a person delegates to a personal agent
    through the Provider's device-code sign-in — their Datalayer sign-in — and
    every answer under their delegation carries a signed receipt.
    """

    enabled: bool = Field(
        default=False, description="Whether it is published as a business at Deploy"
    )
    brand: str = Field(
        default="",
        description="The Brand's name on its card: the agent's `owner` when unsaid",
    )
    scopes: Dict[str, str] = Field(
        default_factory=dict,
        description=(
            "What a person may let a personal agent do, `{scope: what the person is shown}`: "
            "`bookings:read: See your bookings`; none, it answers personal agents alone"
        ),
    )
    registered_agents: List[AgentPactRegisteredAgent] = Field(
        default_factory=list,
        description="The personal agents it accepts, each its issuer and its keys",
    )

    @field_validator("brand")
    @classmethod
    def _a_brand(cls, value: str) -> str:
        if len(value) > 120 or any(ch in value for ch in "<>\n"):
            raise ValueError("a Brand's name is one line of at most 120 characters")
        return value.strip()

    @field_validator("scopes")
    @classmethod
    def _scopes(cls, values: Dict[str, str]) -> Dict[str, str]:
        for scope, said in values.items():
            if not _PACT_SCOPE.fullmatch(scope):
                raise ValueError(f"{scope!r} is not a PACT scope: `resource:verb`")
            if not str(said or "").strip():
                raise ValueError(f"the scope {scope!r} says what the person lets it do")
        return values

    @model_validator(mode="after")
    def _coherent(self) -> "AgentPactBusiness":
        if self.enabled and not self.registered_agents:
            raise ValueError(
                "a business accepts the personal agents its Maker registered: name at least one"
            )
        issuers = [agent.issuer for agent in self.registered_agents]
        if len(set(issuers)) != len(issuers):
            raise ValueError("a personal agent is registered twice")
        return self


class AgentPact(_Strict):
    """PACT: the businesses it asks for each person, and
    whether it answers as one."""

    connections: List[AgentPactConnection] = Field(
        default_factory=list, description="Businesses, over PACT"
    )
    business: AgentPactBusiness = Field(
        default_factory=AgentPactBusiness, description="As a business"
    )

    @model_validator(mode="after")
    def _distinct(self) -> "AgentPact":
        ids = [connection.id for connection in self.connections]
        if len(set(ids)) != len(ids):
            raise ValueError("two PACT connections have the same id")
        # One grant per Brand (`datalayer_connection` `pact:<domain>`).
        brands = [connection.brand for connection in self.connections]
        if len(set(brands)) != len(brands):
            raise ValueError("the agent connects to the same business twice")
        return self


class PairRole(str, Enum):
    """Which side of a pair of examples an agent is."""

    BUSINESS = "business"
    PERSONAL_AGENT = "personal_agent"


class AgentPair(_Strict):
    """One of a pair of examples, a PACT business and the personal agent that asks it.

    A personal agent's issuer is its own agent's, known only once a copy
    exists: when a person has copied both of a pair, the Studio registers the
    personal agent's copy with the business's copy (`pact.business.registered_agents`)
    and points the personal agent at the business's own domain.
    """

    id: str = Field(..., description="The pair's id, the same on both of its agents")
    role: PairRole = Field(..., description="`business`, or `personal_agent`: the one that asks it")

    @field_validator("id")
    @classmethod
    def _an_id(cls, value: str) -> str:
        if not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?", value):
            raise ValueError(
                f"cannot use {value!r} as a pair's id: lower-case letters, digits and hyphens"
            )
        return value


class CommerceProtocol(str, Enum):
    """The commerce protocol a merchant is reached over."""

    UCP = "ucp"
    ACP = "acp"


#: An amount as written: digits, at most two decimals (`50`, `12.50`).
_AMOUNT = re.compile(r"^(0|[1-9][0-9]{0,8})(\.[0-9]{1,2})?$")


class AgentSpendLimit(_Strict):
    """The most one purchase may cost at a merchant."""

    amount: str = Field(..., description="At most this much, as written: `50`, `12.50`")
    currency: str = Field(..., description="Its currency, ISO 4217: `USD`")

    @field_validator("amount")
    @classmethod
    def _an_amount(cls, value: str) -> str:
        if not _AMOUNT.fullmatch(value) or float(value) <= 0:
            raise ValueError(
                f"{value!r} is not an amount: more than zero, at most two decimals, as `50` or `12.50`"
            )
        return value

    @field_validator("currency")
    @classmethod
    def _a_currency(cls, value: str) -> str:
        if not re.fullmatch(r"[A-Z]{3}", value):
            raise ValueError(f"{value!r} is not a currency: three capital letters, as `USD`")
        return value

    @property
    def minor_units(self) -> int:
        """The amount in the currency's minor units, as a checkout counts it: `12.50` is 1250."""
        whole, _, cents = self.amount.partition(".")
        return int(whole) * 100 + int((cents + "00")[:2])


class AgentCommerceMerchant(_Strict):
    """A merchant the agent shops at for each person, over UCP or ACP.

    Test merchants only, with no real payment — a
    purchase is always asked of the person first (*Ask me first*),
    as the exact checkout, and made at most once; Datalayer's gateway pays
    with a test instrument and refuses any merchant it does not know as a
    test one. Named by its domain (its profile at `/.well-known/ucp`, or
    `/.well-known/acp.json`), always in each person's own name. No
    credential is ever part of a spec.
    """

    id: str = Field(..., description="Stable within the agent: `example-store`")
    protocol: CommerceProtocol = Field(..., description="`ucp` or `acp`")
    merchant: str = Field(..., description="The merchant's domain: `store.example`")
    access: Access = Field(
        default=Access.READ,
        description=(
            "How far: `read` (searches and reads its checkouts), "
            "or `write` (also fills a checkout and buys, each purchase asked of the person)"
        ),
    )
    limit: Optional[AgentSpendLimit] = Field(
        default=None,
        description="The most one purchase may cost there: required for `write`",
    )

    @field_validator("id")
    @classmethod
    def _an_id(cls, value: str) -> str:
        if not re.fullmatch(r"[a-z][a-z0-9_-]{0,63}", value):
            raise ValueError(f"{value!r} is not a merchant id: lower case, digits, `-` and `_`")
        return value

    @field_validator("merchant")
    @classmethod
    def _a_domain(cls, value: str) -> str:
        if not _PAP_DOMAIN.fullmatch(value):
            raise ValueError(
                f"{value!r} is not a merchant's domain: only the domain, as `example.com`"
            )
        return value

    @model_validator(mode="after")
    def _a_limit_to_buy(self) -> "AgentCommerceMerchant":
        if self.access is Access.WRITE and self.limit is None:
            raise ValueError(
                f"the agent may buy at {self.merchant}: say the most one purchase may cost there (`limit`)"
            )
        if self.access is Access.READ and self.limit is not None:
            raise ValueError(
                f"the agent only reads at {self.merchant}: a spending limit says nothing there"
            )
        return self


class AgentCommerce(_Strict):
    """Commerce: the merchants it shops at for each person."""

    merchants: List[AgentCommerceMerchant] = Field(
        default_factory=list, description="Merchants, over UCP or ACP: test merchants only for now"
    )

    @model_validator(mode="after")
    def _distinct(self) -> "AgentCommerce":
        ids = [merchant.id for merchant in self.merchants]
        if len(set(ids)) != len(ids):
            raise ValueError("two merchants have the same id")
        # One grant per merchant (`datalayer_connection` `ucp:<domain>` or `acp:<domain>`).
        domains = [merchant.merchant for merchant in self.merchants]
        if len(set(domains)) != len(domains):
            raise ValueError("the agent connects to the same merchant twice")
        return self


class AgentSignedFetchSite(_Strict):
    """A website the agent reads pages of, each request signed.

    A *signed fetch* names exact sites, an allow-list.
    Datalayer's gateway reads a page there with `GET` only, on its safe
    egress path (public addresses only), each request signed with the
    agent's own Web Bot Auth key and recorded; reading is under the
    agent's Rules like any read. Named by its domain: no other host is
    reached, and no credential is ever part of a spec.
    """

    id: str = Field(..., description="Stable within the agent: `example-verifier`")
    site: str = Field(
        ..., description="The site's domain, exactly: `verify.examples.datalayer.run`"
    )

    @field_validator("id")
    @classmethod
    def _an_id(cls, value: str) -> str:
        if not re.fullmatch(r"[a-z][a-z0-9_-]{0,63}", value):
            raise ValueError(f"{value!r} is not a site id: lower case, digits, `-` and `_`")
        return value

    @field_validator("site")
    @classmethod
    def _a_domain(cls, value: str) -> str:
        if not _PAP_DOMAIN.fullmatch(value):
            raise ValueError(f"{value!r} is not a site's domain: only the domain, as `example.com`")
        return value


class AgentSignedFetch(_Strict):
    """Signed fetch: the sites it reads pages of, signed with its Web Bot Auth key."""

    sites: List[AgentSignedFetchSite] = Field(
        default_factory=list,
        description="Sites, each by its exact domain: read with GET only, every request signed",
    )

    @model_validator(mode="after")
    def _distinct(self) -> "AgentSignedFetch":
        ids = [site.id for site in self.sites]
        if len(set(ids)) != len(ids):
            raise ValueError("two sites have the same id")
        # One grant per site (`datalayer_connection` `signed-fetch:<domain>`).
        domains = [site.site for site in self.sites]
        if len(set(domains)) != len(domains):
            raise ValueError("the agent names the same site twice")
        return self


#: Names an A2A extension's params may not take: a card is public, a credential never goes on it.
_A2A_SECRET_PARAM = re.compile(
    r"(?i)(secret|token|password|passwd|api[_-]?key|private[_-]?key|credential|bearer)"
)
#: Datalayer's own A2A extensions, published by the runtime itself (orchestration, face).
_A2A_DATALAYER_EXTENSIONS = "https://datalayer.ai/extensions/"


def _a2a_params_safe(value: Any, path: str) -> None:
    if isinstance(value, dict):
        for key, item in value.items():
            if not isinstance(key, str):
                raise ValueError(f"the params of {path} are keyed by names")
            if _A2A_SECRET_PARAM.search(key):
                raise ValueError(
                    f"`{key}` looks like a credential: an Agent Card is public, so no secret goes in an extension's params"
                )
            _a2a_params_safe(item, f"{path}.{key}")
    elif isinstance(value, list):
        for item in value:
            _a2a_params_safe(item, path)
    elif value is not None and not isinstance(value, (str, int, float, bool)):
        raise ValueError(f"the params of {path} are JSON values")


class AgentA2AExtension(_Strict):
    """An A2A extension the agent's Agent Card advertises (A2A 1.0
    *Extensions*), beside the runtime's own.

    Named by its URI, as `capabilities.extensions` writes it; its params are
    published on the card as they are, so they never hold a credential.
    Datalayer's own extensions (orchestration, the face) are the runtime's,
    never declared here.
    """

    uri: str = Field(..., description="The extension's URI: `https://example.com/ext/gift-wrap/v1`")
    description: str = Field(default="", description="What it adds, for whoever reads the card")
    required: bool = Field(
        default=False,
        description="Whether a client must support it to talk to the agent at all",
    )
    params: Dict[str, Any] = Field(
        default_factory=dict,
        description="Its parameters on the card, as the extension defines them; public",
    )

    @field_validator("uri")
    @classmethod
    def _a_uri(cls, value: str) -> str:
        from urllib.parse import urlsplit  # noqa: PLC0415

        parts = urlsplit(value)
        if not (
            (
                parts.scheme == "https"
                and parts.hostname
                and not parts.username
                and not parts.fragment
            )
            or (parts.scheme == "urn" and parts.path)
        ):
            raise ValueError(f"{value!r} is not an extension URI: an `https://` URL or a `urn:`")
        if value.startswith(_A2A_DATALAYER_EXTENSIONS):
            raise ValueError(
                f"{value!r} is one of Datalayer's own extensions: the runtime publishes it, the agent does not"
            )
        return value

    @field_validator("params")
    @classmethod
    def _public(cls, value: Dict[str, Any]) -> Dict[str, Any]:
        _a2a_params_safe(value, "the extension")
        return value


class AgentA2A(_Strict):
    """A2A: what the agent's Agent Card says beside its name and skill."""

    extensions: List[AgentA2AExtension] = Field(
        default_factory=list,
        description="Extensions its card advertises, besides the runtime's own",
    )

    @model_validator(mode="after")
    def _distinct(self) -> "AgentA2A":
        uris = [extension.uri for extension in self.extensions]
        if len(set(uris)) != len(uris):
            raise ValueError("an A2A extension is declared twice")
        return self


class AgentPap(_Strict):
    """Personal Agent Protocol: the companies it works with, and whether it is one.

    A `pap` block names the profile it is written for: one
    Datalayer speaks, or it is refused in a sentence. An agent without the
    block has none.
    """

    profile: Optional[PapProfile] = Field(
        default=None,
        description="The Personal Agent Protocol profile it is written for: `draft-01`",
    )
    connections: List[AgentPapConnection] = Field(
        default_factory=list, description="Companies, as a personal agent"
    )
    company: AgentPapCompany = Field(default_factory=AgentPapCompany, description="As a company")

    @field_validator("profile", mode="before")
    @classmethod
    def _a_profile_spoken(cls, value: object) -> object:
        problem = pap_profile_problem(value)
        if problem:
            raise ValueError(problem)
        return value

    @model_validator(mode="after")
    def _distinct(self) -> "AgentPap":
        if self.model_fields_set and self.profile is None:
            raise ValueError(pap_profile_problem(None))
        ids = [connection.id for connection in self.connections]
        if len(set(ids)) != len(ids):
            raise ValueError("two Personal Agent Protocol connections have the same id")
        # One grant per company (`datalayer_connection` `pap:<domain>`, ADR-1).
        companies = [connection.company for connection in self.connections]
        if len(set(companies)) != len(companies):
            raise ValueError("the agent connects to the same company twice")
        return self


class AgentRule(_Strict):
    """When the agent acts alone, and when it asks."""

    action: str = Field(..., description="The action, in the words a person reads: `Send an email`")
    applies_to: Union[str, List[str]] = Field(
        ...,
        description=(
            "What the rule applies to: a class of action (`read`, `write`, `send`, `buy`, "
            "`delete`, `publish`), or named tools (`server.tool`, or a tool id)"
        ),
    )
    behaviour: Behaviour = Field(
        ..., description="`do_it`, `if_asked`, `ask_first` or `leave_to_me`"
    )

    @field_validator("action")
    @classmethod
    def _says_something(cls, action: str) -> str:
        if not action.strip():
            raise ValueError("a rule names its action in words")
        return action.strip()

    @property
    def targets(self) -> List[str]:
        """What the rule applies to, as a list."""
        return [self.applies_to] if isinstance(self.applies_to, str) else list(self.applies_to)

    @property
    def classes(self) -> Tuple[ActionClass, ...]:
        """The classes of action the rule applies to."""
        return tuple(ActionClass(item) for item in self.targets if item in _CLASS_NAMES)

    @property
    def tools(self) -> List[str]:
        """The tools the rule names."""
        return [item for item in self.targets if item not in _CLASS_NAMES]

    @model_validator(mode="after")
    def _applies_to_something(self) -> "AgentRule":
        if not self.targets or any(not str(item).strip() for item in self.targets):
            raise ValueError(
                f"the rule {self.action!r} applies to a class of action or to named tools"
            )
        if len(set(self.targets)) != len(self.targets):
            raise ValueError(f"the rule {self.action!r} names the same thing twice")
        return self


_CLASS_NAMES = frozenset(item.value for item in ActionClass)


# --- what the user sees ----------------------------------------------------------------


class AgentSuggestion(_Strict):
    """A first message offered to the user."""

    text: str = Field(..., min_length=1, description="What is sent when it is chosen")
    summary: str = Field(default="", description="What its button says; its text when unsaid")
    category: str = Field(
        default="",
        description=(
            "The heading it is offered under: the suggestions of one category are shown together, "
            "those without one first"
        ),
    )
    emoji: str = Field(default="", description="An emoji its button shows")
    icon: str = Field(default="", description="An icon its button shows, by name")

    @property
    def label(self) -> str:
        """What its button says: its summary, else its text."""
        return self.summary or self.text


#: What follows the slash: lower-case letters, digits and hyphens, a letter first.
COMMAND_NAME = r"[a-z](?:[a-z0-9-]{0,30}[a-z0-9])?"

#: Where a command's prompt takes the words typed after it.
COMMAND_INPUT = "{input}"

#: The id of a mode or of one of its options.
MODE_ID = r"[a-z][a-z0-9_-]{0,39}"


class AgentCommand(_Strict):
    """A slash command the user picks in the composer.

    Typing `/` lists the agent's commands; picking one sends its
    `prompt`, `{input}` replaced by the words typed after the command.
    """

    name: str = Field(
        ...,
        pattern=rf"^{COMMAND_NAME}$",
        description="What follows the slash: lower-case letters, digits and hyphens, a letter first (`summarise`)",
    )
    description: str = Field(..., min_length=1, description="What the composer's menu says it does")
    prompt: str = Field(
        ...,
        min_length=1,
        description=(
            "What is sent when it is picked: `{input}` stands for the words typed after it; "
            "without `{input}`, those words follow the prompt. An agent's code answers "
            "`/<name> {input}` itself (`@app.command`)"
        ),
    )

    @field_validator("prompt")
    @classmethod
    def _takes_input_only(cls, prompt: str) -> str:
        for placeholder in re.findall(r"\{[^{}]*\}", prompt):
            if placeholder != COMMAND_INPUT:
                raise ValueError(
                    f"a command's prompt takes the words typed after it as `{COMMAND_INPUT}`, not {placeholder}"
                )
        return prompt


def command_prompt(command: AgentCommand, words: str = "") -> str:
    """What a command sends: its prompt, the words typed after it in place of `{input}`."""
    words = words.strip()
    if COMMAND_INPUT in command.prompt:
        return command.prompt.replace(COMMAND_INPUT, words).strip()
    return f"{command.prompt}\n\n{words}" if words else command.prompt


class AgentModeOption(_Strict):
    """One position of a mode switch: what the agent is told, the model it runs on."""

    id: str = Field(..., pattern=rf"^{MODE_ID}$", description="Its id, what a run says it is in")
    label: str = Field(..., min_length=1, description="What the switch says")
    description: str = Field(default="", description="What it changes, in a sentence")
    instructions: str = Field(
        default="",
        description="What the agent is told besides its instructions, in every run in this mode",
    )
    model: Optional[str] = Field(
        default=None, description="The model a run in this mode runs on, in place of the agent's"
    )


class AgentMode(_Strict):
    """A mode switch in the composer: the person picks one of its options."""

    id: str = Field(
        ..., pattern=rf"^{MODE_ID}$", description="Its id, the key a run says its option under"
    )
    label: str = Field(..., min_length=1, description="What the switch is called")
    options: List[AgentModeOption] = Field(
        ..., min_length=2, description="Its positions, two at least"
    )
    default: Optional[str] = Field(
        default=None, description="The option it starts on; the first when unsaid"
    )

    @model_validator(mode="after")
    def _options_are_distinct(self) -> "AgentMode":
        ids = [option.id for option in self.options]
        if len(set(ids)) != len(ids):
            raise ValueError(f"two options of the mode {self.id!r} have the same id")
        if self.default is not None and self.default not in ids:
            raise ValueError(
                f"the mode {self.id!r} starts on {self.default!r}, which is not one of its options"
            )
        return self

    def option(self, option_id: Optional[str] = None) -> AgentModeOption:
        """An option by id, or the one it starts on."""
        wanted = option_id or self.default or self.options[0].id
        for option in self.options:
            if option.id == wanted:
                return option
        raise KeyError(f"The mode {self.id!r} has no option {wanted!r}.")


class AgentProfile(_Strict):
    """One of several assistants in one agent: a variant of it.

    The person picks a profile before the conversation starts, and keeps it to
    the end: its instructions are told to the agent on top of the
    agent's in every run, its model run in place of the agent's
    (a mode's model wins over it), and its suggestions offered in place of the
    agent's.
    """

    id: str = Field(
        ..., pattern=rf"^{MODE_ID}$", description="Its id, what a conversation says it is with"
    )
    label: str = Field(..., min_length=1, description="What the person picks it by")
    description: str = Field(
        default="", description="What it is for, in a sentence, beside its label"
    )
    instructions: str = Field(
        default="",
        description="What the agent is told besides its instructions, in every run with this profile",
    )
    model: Optional[str] = Field(
        default=None,
        description="The model it runs on, in place of the agent's; a mode's model wins over it",
    )
    suggestions: List[AgentSuggestion] = Field(
        default_factory=list,
        description="The first messages it offers, in place of the agent's; the agent's when empty",
    )


#: The inputs a setting is drawn with, each a JSON Schema field and
#: the widget its form's ``ui`` names for it (``ui:widget``; the schema's own
#: when unsaid): what the page draws with ``@datalayer/primer-rjsf``.
SETTING_INPUTS: Dict[str, Tuple[str, str]] = {
    "Select": ("a field with an `enum`", "select (its own)"),
    "Slider": ("a `number` or an `integer` with a `minimum` and a `maximum`", "range"),
    "Switch": ("a `boolean`", "switch"),
    "TextInput": ("a `string`", "text (its own), or textarea"),
    "Checkbox": ("a `boolean`", "checkbox (its own)"),
    "DatePicker": ("a `string` of `format: date`", "date (its own)"),
    "MultiSelect": (
        "an `array` of `uniqueItems` whose `items` have an `enum`",
        "select (its own), or checkboxes",
    ),
    "RadioGroup": ("a field with an `enum`", "radio"),
    "Tags": ("an `array` of `string` items without an `enum`", "tags"),
}

#: The widgets a form's ``ui`` may name (``ui:widget``), and the fields each draws.
FORM_WIDGETS = (
    "select",
    "radio",
    "range",
    "updown",
    "switch",
    "checkbox",
    "text",
    "textarea",
    "date",
    "checkboxes",
    "tags",
)


def _widget_refusal(widget: str, field: Mapping[str, Any]) -> Optional[str]:
    """Why a widget cannot draw a field, in words; None when it can."""
    kind = field.get("type")
    items = field.get("items") if isinstance(field.get("items"), Mapping) else {}
    if widget in ("select", "radio"):
        if "enum" in field or (widget == "radio" and kind == "boolean"):
            return None
        if widget == "select" and kind == "array" and "enum" in items:
            return None
        return "draws a choice: the field has an `enum`"
    if widget == "range":
        if kind in ("number", "integer") and "minimum" in field and "maximum" in field:
            return None
        return "is a slider: a `number` or an `integer` with a `minimum` and a `maximum`"
    if widget == "updown":
        return None if kind in ("number", "integer") else "draws a `number` or an `integer`"
    if widget in ("switch", "checkbox"):
        return None if kind == "boolean" else "draws a `boolean`"
    if widget in ("text", "textarea"):
        return None if kind == "string" else "draws a `string`"
    if widget == "date":
        return None if kind == "string" else "draws a `string` of `format: date`"
    if widget == "checkboxes":
        return (
            None
            if kind == "array" and "enum" in items
            else "draws an `array` whose `items` have an `enum`"
        )
    if widget == "tags":
        if kind == "array" and items.get("type") == "string" and "enum" not in items:
            return None
        return "draws an `array` of `string` items without an `enum`"
    return f"is no widget: {', '.join(FORM_WIDGETS)}"


def form_ui_problems(said: str, schema: Mapping[str, Any], ui: Any) -> List[str]:
    """What is wrong with how a form's fields are drawn, in sentences.

    ``ui`` is the form's uiSchema as ``@datalayer/primer-rjsf`` reads it: by
    field name, the ``ui:`` options of each — ``ui:widget`` one of
    :data:`FORM_WIDGETS` that draws the field — and ``ui:order`` at its top.
    """
    if not isinstance(ui, Mapping):
        return [f"{said} is drawn by field name: its `ui` is a mapping."]
    fields = schema.get("properties") if isinstance(schema.get("properties"), Mapping) else {}
    problems: List[str] = []
    for name, options in ui.items():
        if name == "ui:order":
            unknown = [item for item in options or [] if item != "*" and item not in fields]
            if not isinstance(options, list) or unknown:
                problems.append(
                    f"{said} orders fields it does not ask: {', '.join(map(repr, unknown)) or options!r}."
                )
            continue
        if str(name).startswith("ui:"):
            continue
        if name not in fields:
            problems.append(f"{said} says how to draw {name!r}, which it does not ask.")
            continue
        if not isinstance(options, Mapping):
            problems.append(f"{said}'s field {name!r} is drawn with `ui:` options, a mapping.")
            continue
        wrong = [key for key in options if not str(key).startswith("ui:") and key != "items"]
        if wrong:
            problems.append(
                f"{said}'s field {name!r} is drawn with `ui:` options, not {', '.join(map(repr, wrong))}."
            )
        widget = options.get("ui:widget")
        if widget is None:
            continue
        refusal = (
            _widget_refusal(str(widget), fields[name])
            if isinstance(fields[name], Mapping)
            else None
        )
        if refusal:
            problems.append(f"{said}'s field {name!r} is drawn with {widget!r}, which {refusal}.")
    return problems


#: A language, as BCP 47 tags it: a language of two or three
#: letters, then optionally its script, its region and its variants — ``fr``,
#: ``pt-BR``, ``zh-Hant-TW``.
LANGUAGE_TAG = re.compile(
    r"^[A-Za-z]{2,3}(?:-[A-Za-z]{4})?(?:-(?:[A-Za-z]{2}|[0-9]{3}))?(?:-(?:[A-Za-z0-9]{5,8}|[0-9][A-Za-z0-9]{3}))*$"
)


def pick_language(available: Sequence[str], preferred: Sequence[str]) -> Optional[str]:
    """The first language a person prefers that is available, or None.

    Tags are compared without case; a preferred tag also matches an available
    one of its language alone or of the same language (``fr-CA`` takes ``fr``,
    then ``fr-FR``), the exact one first.
    """
    by_tag = {tag.lower(): tag for tag in available}
    for wanted in preferred:
        tag = str(wanted).strip().lower()
        if not tag:
            continue
        if tag in by_tag:
            return by_tag[tag]
        language = tag.split("-")[0]
        if language in by_tag:
            return by_tag[language]
        for candidate, original in by_tag.items():
            if candidate.split("-")[0] == language:
                return original
    return None


class AgentSuggestionTranslation(_Strict):
    """A suggestion in another language."""

    summary: str = Field(default="", description="What its button says")
    text: str = Field(default="", description="What is sent when it is chosen")


class AgentFieldTranslation(_Strict):
    """A field of the settings in another language."""

    title: str = Field(default="", description="Its title")
    description: str = Field(default="", description="What it is for")
    options: Dict[str, str] = Field(
        default_factory=dict,
        description="What each value of its `enum` (or of its items') reads as, by the value; the value is sent",
    )


class AgentOptionTranslation(_Strict):
    """An option of a mode in another language."""

    label: str = Field(default="", description="What the switch says")
    description: str = Field(default="", description="What it changes")


class AgentModeTranslation(_Strict):
    """A mode in another language."""

    label: str = Field(default="", description="What the switch is called")
    options: Dict[str, AgentOptionTranslation] = Field(
        default_factory=dict, description="Its options, by id"
    )


class AgentProfileTranslation(_Strict):
    """A profile in another language."""

    label: str = Field(default="", description="What the person picks it by")
    description: str = Field(default="", description="What it is for")


class AgentTranslation(_Strict):
    """What a person reads of an agent, in another language.

    Each part is keyed by what names it in the spec: a suggestion by its label (its summary, else its text),
    a category by its words, a setting by its field, a command by its name,
    a mode and a profile by their ids. What is not translated is shown in
    the spec's own words; what is translated is shown, never sent, but a
    suggestion's text — the agent is written to in the person's language.
    """

    name: str = Field(default="", description="Its display name")
    description: str = Field(default="", description="What it does")
    welcome_message: str = Field(default="", description="What it says first")
    suggestions: Dict[str, AgentSuggestionTranslation] = Field(
        default_factory=dict, description="Its suggestions and its profiles', by their label"
    )
    categories: Dict[str, str] = Field(
        default_factory=dict, description="The suggestions' categories, by their words"
    )
    settings: Dict[str, AgentFieldTranslation] = Field(
        default_factory=dict, description="The fields of its settings, by name"
    )
    commands: Dict[str, str] = Field(
        default_factory=dict, description="Its commands' descriptions, by name"
    )
    modes: Dict[str, AgentModeTranslation] = Field(
        default_factory=dict, description="Its modes, by id"
    )
    profiles: Dict[str, AgentProfileTranslation] = Field(
        default_factory=dict, description="Its profiles, by id"
    )


class AgentSurface(_Strict):
    """The component tree the user meets, over the approved catalog (A2UI)."""

    protocol: str = Field(default="a2ui/v0.9", description="The protocol the tree is written in")
    components: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="The components, as the protocol's `updateComponents` carries them",
    )
    composed_by: str = Field(
        default="",
        description="Who composed it: a model's id, `canvas` (a person on the Canvas), `developer`, `template`",
    )
    composed_at: str = Field(default="", description="When, as an ISO date")

    @field_validator("components")
    @classmethod
    def _is_a_tree(cls, components: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        identities = []
        for component in components:
            if not component.get("id") or not component.get("component"):
                raise ValueError("every component of a surface has an `id` and a `component`")
            identities.append(component["id"])
        if len(set(identities)) != len(identities):
            raise ValueError("two components of the surface have the same id")
        if components and "root" not in identities:
            raise ValueError("a surface starts from the component whose id is `root`")
        return components


#: The name of a function of an agent's code: what `code` and a code
#: check name, and what an agent's own tool is called.
CODE_NAME = r"[A-Za-z_][A-Za-z0-9_]*"


#: The name of a component a developer writes: a word starting
#: with a capital letter, as the catalog's components are named.
CUSTOM_COMPONENT_NAME = r"[A-Z][A-Za-z0-9]{0,63}"

#: What a custom component's property may be typed: what the page's renderer
#: tells apart and checks, as for the catalog's own components.
CUSTOM_PROPERTY_TYPES = ("string", "integer", "number", "boolean", "array", "object")

#: The names every component of a surface already has, which a custom
#: component cannot declare again.
CUSTOM_RESERVED_NAMES = ("id", "component", "action", "weight", "visible_when", "children", "child")

#: Where a custom component's module is loaded from: an address
#: served over HTTPS, or this machine (`localhost`, `127.0.0.1`) while it is
#: being written.
CUSTOM_SOURCE = re.compile(
    r"(?:https://[A-Za-z0-9.-]+(?::\d+)?|http://(?:localhost|127\.0\.0\.1)(?::\d+)?)/\S*"
)

#: A custom component's module as a file of the agent's folder:
#: its path in the folder, a `.js` or `.mjs` file inside it — no
#: absolute path, no `..`. Packaged with the agent (`agent specs
#: package`), it is served by the server its package is installed beside.
CUSTOM_FILE = re.compile(
    r"(?:\./)?(?:[A-Za-z0-9_][A-Za-z0-9_.-]*/)*[A-Za-z0-9_][A-Za-z0-9_.-]*\.m?js"
)

#: A Subresource Integrity hash: the module as it was reviewed, and no other.
INTEGRITY = re.compile(r"sha(?:256|384|512)-[A-Za-z0-9+/]+={0,2}")

_JSON_TYPES: Dict[str, Tuple[type, ...]] = {
    "string": (str,),
    "integer": (int,),
    "number": (int, float),
    "boolean": (bool,),
    "array": (list,),
    "object": (dict,),
}


def _value_refused(name: str, field: Mapping[str, Any], value: Any) -> Optional[str]:
    """Why a value is not one a property of a custom component takes, or None."""
    if "enum" in field:
        return (
            None
            if value in field["enum"]
            else f"{name!r} is one of {', '.join(map(repr, field['enum']))}"
        )
    kind = field.get("type")
    takes = _JSON_TYPES.get(str(kind), ())
    if isinstance(value, bool) and kind != "boolean":
        return f"{name!r} is {kind}, not true or false"
    if not isinstance(value, takes):
        return f"{name!r} is {kind}"
    return None


def custom_props_refused(
    component: "AgentCustomComponent", props: Mapping[str, Any], bound: Sequence[str] = ()
) -> List[str]:
    """What a custom component's schema refuses of the properties given, in sentences.

    ``bound`` are the properties given elsewhere — bound to what the
    agent publishes — and not required here.
    """
    fields = component.props.get("properties") or {}
    problems = [f"it has no property {name!r}" for name in props if name not in fields]
    for name, value in props.items():
        if name in fields and not (isinstance(value, Mapping) and "path" in value):
            refused = _value_refused(name, fields[name], value)
            if refused:
                problems.append(refused)
    missing = [
        name
        for name in component.props.get("required") or []
        if name not in props and name not in bound
    ]
    problems += [f"it needs {name!r}" for name in missing]
    return problems


class AgentCustomComponent(_Strict):
    """A component the developer writes, an A2UI component of this
    agent only: the catalog grows for it, it does not open.

    Reviewed like any component of the catalog — its properties a JSON
    Schema, what it shows and sends bindings into the page's data — and drawn
    in a sandboxed frame of no origin, its module loaded from `source` and
    nothing else: what it is given is its properties and data, and what it
    gives back is what it sends.
    """

    name: str = Field(
        ...,
        pattern=rf"^{CUSTOM_COMPONENT_NAME}$",
        description="Its name on a surface, as a catalog component's (`Gauge`); none of the catalog's own",
    )
    description: str = Field(
        ..., min_length=1, description="What it is for, in a sentence: what the palette says"
    )
    props: Dict[str, Any] = Field(
        default_factory=lambda: {"type": "object", "properties": {}},
        description=(
            "Its properties, as the JSON Schema of an object: each typed `string`, `integer`, `number`, "
            "`boolean`, `array` or `object`, or an `enum` of words, with its `title`, `description` and "
            "`default`; `required` among them"
        ),
    )
    shows: List[str] = Field(
        default_factory=list,
        description="What it shows from the page's data: each a binding, given a path or a value in place",
    )
    sends: List[str] = Field(
        default_factory=list,
        description="What it sends back: each a binding it writes, then its `action` dispatched",
    )
    source: str = Field(
        ...,
        description=(
            "Its module, a built ES module whose default export draws it "
            "(`export default function (root, {props, send})`): an address over `https://`, or "
            "`http://localhost` while it is written; or a file of the agent's folder, by its "
            "path in it (`gauge.js`), packaged with the agent and served by the server its "
            "package is installed beside"
        ),
    )
    integrity: str = Field(
        default="",
        description=(
            "The module as it was reviewed: its Subresource Integrity hash (`sha384-…`); "
            "a module that differs is not drawn. Any module at the address when unsaid"
        ),
    )
    height: int = Field(
        default=240, ge=40, le=2000, description="Its height on the page, in pixels"
    )
    example: Optional[Dict[str, Any]] = Field(
        default=None,
        description="A configuration of it its schema accepts: what the palette previews",
    )

    @field_validator("source")
    @classmethod
    def _source_is_a_module_address(cls, source: str) -> str:
        if not re.match(r"^[a-z][a-z0-9+.-]*:", source):
            if not CUSTOM_FILE.fullmatch(source):
                raise ValueError(
                    f"the module {source!r} is a file of the agent's folder, named by its path in "
                    "it: a `.js` or `.mjs` file inside the folder (`gauge.js`, `components/gauge.js`)"
                )
            return source
        if not CUSTOM_SOURCE.fullmatch(source):
            raise ValueError(
                f"the module {source!r} is loaded over `https://`, or from `http://localhost` while it is written"
            )
        return source

    @field_validator("integrity")
    @classmethod
    def _integrity_is_a_hash(cls, integrity: str) -> str:
        if integrity and not INTEGRITY.fullmatch(integrity):
            raise ValueError(
                f"{integrity!r} is no Subresource Integrity hash: `sha384-` and the hash in base64"
            )
        return integrity

    @model_validator(mode="after")
    def _is_reviewable(self) -> "AgentCustomComponent":
        said = f"the component {self.name}"
        if component_named(self.name) is not None:
            raise ValueError(f"{said} is a component of the catalog: name yours otherwise")
        schema = self.props
        if schema.get("type") != "object" or not isinstance(schema.get("properties"), Mapping):
            raise ValueError(
                f"{said}'s props are the JSON Schema of an object, with its `properties`"
            )
        fields: Mapping[str, Any] = schema["properties"]
        for name, field in fields.items():
            if not re.fullmatch(CODE_NAME, name) or name in CUSTOM_RESERVED_NAMES:
                raise ValueError(f"{said} cannot have a property named {name!r}")
            if not isinstance(field, Mapping):
                raise ValueError(f"{said}'s property {name!r} is not a schema")
            if "enum" in field:
                values = field["enum"]
                if (
                    not isinstance(values, list)
                    or not values
                    or not all(isinstance(v, str) for v in values)
                ):
                    raise ValueError(
                        f"{said}'s property {name!r} is an `enum` of words, one at least"
                    )
            elif field.get("type") not in CUSTOM_PROPERTY_TYPES:
                raise ValueError(
                    f"{said}'s property {name!r} is typed {field.get('type')!r}: "
                    f"one of {', '.join(CUSTOM_PROPERTY_TYPES)}, or an `enum`"
                )
            if "default" in field:
                refused = _value_refused(name, field, field["default"])
                if refused:
                    raise ValueError(f"{said}'s default for {refused}")
        missing = [name for name in schema.get("required") or [] if name not in fields]
        if missing:
            raise ValueError(
                f"{said} requires {', '.join(map(repr, missing))}, which its props do not have"
            )
        for name in [*self.shows, *self.sends]:
            if not re.fullmatch(CODE_NAME, name) or name in CUSTOM_RESERVED_NAMES:
                raise ValueError(f"{said} cannot bind through {name!r}")
            if name in fields:
                raise ValueError(f"{said} both has the property {name!r} and binds through it")
        for bindings, what in ((self.shows, "shows"), (self.sends, "sends")):
            if len(set(bindings)) != len(bindings):
                raise ValueError(f"{said} {what} the same binding twice")
        if self.example is not None:
            given = {
                key: value
                for key, value in self.example.items()
                if key not in {*self.shows, *self.sends}
            }
            problems = custom_props_refused(self, given)
            if problems:
                raise ValueError(f"{said}'s example is refused: {'; '.join(problems)}")
        return self

    def catalog_entry(self, version: str) -> Dict[str, Any]:
        """It as the catalog lists a component: what the palette and the checks read."""
        return {
            "id": self.name,
            "name": self.name,
            "description": self.description,
            "category": "custom",
            "emoji": "🧩",
            "version": version,
            "standard": False,
            "properties": self.props,
            "bindings": {"shows": list(self.shows), "sends": list(self.sends)},
            "events": ["send"] if self.sends else [],
            **({"example": self.example} if self.example is not None else {}),
        }


#: What a page's output may be drawn with, and the property of each
#: that shows its value: a Text its words, an Image its address, a Table its
#: rows, a Chart its points.
PAGE_OUTPUT_COMPONENTS: Dict[str, str] = {
    "Text": "text",
    "Image": "url",
    "Table": "rows",
    "Chart": "points",
}


class AgentPageOutput(_Strict):
    """One thing a page shows for its inputs: a value, drawn with a component."""

    name: str = Field(
        ...,
        pattern=rf"^{CODE_NAME}$",
        description="Its name: what its code returns it under, and where the page shows it (`/outputs/<name>`)",
    )
    title: str = Field(default="", description="What a person reads above it; none when unsaid")
    component: str = Field(
        default="Text",
        description=(
            "What draws it: `Text` (words, unless said), `Image` (an address), `Table` (rows) or `Chart` "
            "(points), or a component of the agent's own (`interface.custom_components`), "
            "its value what it shows first"
        ),
    )
    props: Dict[str, Any] = Field(
        default_factory=dict,
        description="The component's other properties: a Table's `columns`, a Chart's `kind`, `x` and `y`",
    )

    @model_validator(mode="after")
    def _drawn(self) -> "AgentPageOutput":
        shows = PAGE_OUTPUT_COMPONENTS.get(self.component)
        if (
            shows is None
            and re.fullmatch(CUSTOM_COMPONENT_NAME, self.component)
            and not component_named(self.component)
        ):
            # A component of the agent's own: checked by its interface, which declares it.
            return self
        if shows is None:
            raise ValueError(
                f"the output {self.name!r} is drawn with {self.component!r}: "
                f"an output is one of {', '.join(PAGE_OUTPUT_COMPONENTS)}"
            )
        given = sorted({shows, "id", "component"} & set(self.props))
        if given:
            raise ValueError(
                f"the output {self.name!r} says {', '.join(repr(key) for key in given)} in its `props`: "
                "its id is its name, and what it shows is its value"
            )
        component = component_named(self.component) or {}
        required = (component.get("properties") or {}).get("required") or []
        missing = [key for key in required if key != shows and key not in self.props]
        if missing:
            raise ValueError(
                f"the output {self.name!r} is a {self.component} without "
                f"{', '.join(repr(key) for key in missing)}: say it in its `props`"
            )
        return self


class AgentPage(_Strict):
    """A widget's page written in its code: `@app.page`.

    Its inputs are a form, drawn on the page; as one changes, the function
    of its code runs again on them and the page shows what it returned, in
    place. Without its file nothing runs it, and validation says so.
    """

    function: str = Field(
        ..., pattern=rf"^{CODE_NAME}$", description="The function of its code that runs the page"
    )
    inputs: Dict[str, Any] = Field(
        ...,
        description=(
            "Its inputs: the JSON Schema of a form, an object of named fields, each with its `title` and "
            "its `default`; on the page at `/inputs/<name>`, checked by the runtime against the same schema"
        ),
    )
    inputs_ui: Optional[Dict[str, Any]] = Field(
        default=None,
        description="How its inputs are drawn, as `interface.settings_ui` draws the settings: a uiSchema by field name",
    )
    outputs: List[AgentPageOutput] = Field(
        ...,
        min_length=1,
        description="What it shows for its inputs, in order, each at `/outputs/<name>`",
    )
    live: bool = Field(
        default=True,
        description="Whether it runs again as an input changes; `false`: when the person presses Run",
    )

    @model_validator(mode="after")
    def _holds(self) -> "AgentPage":
        problems = form_problems({"id": "page inputs", "schema": self.inputs})
        if self.inputs_ui is not None:
            problems += form_ui_problems("The form 'page inputs'", self.inputs, self.inputs_ui)
        if problems:
            raise ValueError(" ".join(problems))
        names = [output.name for output in self.outputs]
        if len(set(names)) != len(names):
            raise ValueError("two outputs of its page have the same name")
        return self


#: The name its page's own run has (`@app.page`): no action of its code is called it.
PAGE_FUNCTION_ACTION = "page"


class AgentAction(_Strict):
    """An action of its code a person presses (`@app.action`).

    What its payload is, typed: the JSON Schema of an object, written from the
    pydantic model its code declares (`@app.action(name, payload=Model)`); an
    action declaring none takes nothing. The runtime offers it only where a
    display showed it, or to the session that runs it, each press with a
    token; a press of an action not declared here is refused, and its payload
    is checked against this schema before its code runs.
    """

    name: str = Field(
        ..., pattern=rf"^{CODE_NAME}$", description="Its name, as its button presses it"
    )
    description: str = Field(default="", description="What it does, in a sentence")
    payload: Optional[Dict[str, Any]] = Field(
        default=None,
        description=(
            "The JSON Schema of what it is pressed with, an object; none when it takes nothing "
            "(a press with anything is then refused)"
        ),
    )

    @field_validator("name")
    @classmethod
    def _not_the_page(cls, name: str) -> str:
        if name == PAGE_FUNCTION_ACTION:
            raise ValueError(
                f"{name!r} is what runs its page (`@app.page`): name the action otherwise"
            )
        return name

    @field_validator("payload")
    @classmethod
    def _is_an_object(cls, payload: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        if payload is None:
            return None
        if payload.get("type") != "object" or not isinstance(payload.get("properties", {}), dict):
            raise ValueError(
                "an action's `payload` is the JSON Schema of an object, its fields its properties"
            )
        return payload

    def payload_refused(self, payload: Mapping[str, Any]) -> Optional[str]:
        """Why a payload is not this action's, in a sentence; None when its fields are.

        Its fields only, by name: each required one there, none it does not
        declare. Their values are checked where its code runs, by its model.
        """
        if self.payload is None:
            if payload:
                return f"it takes nothing, and was given {', '.join(sorted(payload))}"
            return None
        fields = set((self.payload.get("properties") or {}).keys())
        unknown = sorted(set(payload) - fields)
        if unknown:
            return f"it takes {', '.join(sorted(fields)) or 'nothing'}, not {', '.join(unknown)}"
        missing = [name for name in self.payload.get("required") or [] if name not in payload]
        if missing:
            return f"it needs {', '.join(missing)}"
        return None


class ThemeVariant(str, Enum):
    """A theme of Datalayer's, as Appearance names it."""

    DATALAYER = "datalayer"
    SPATIAL = "spatial"
    LOVELY = "lovely"
    MATRIX = "matrix"
    EARTH = "earth"
    SAND = "sand"
    IVORY = "ivory"
    SUN = "sun"
    AGENT = "agent"
    VSCODE = "vscode"


class ThemeMode(str, Enum):
    """The colour mode a theme is worn in: `auto` follows the device."""

    LIGHT = "light"
    DARK = "dark"
    AUTO = "auto"


class AgentTheme(_Strict):
    """The theme an agent runs in by default."""

    variant: ThemeVariant = Field(
        description=(
            "The theme: `datalayer`, `spatial`, `lovely`, `matrix`, `earth`, `sand`, `ivory`, `sun`, `agent` or `vscode`"
        ),
    )
    mode: Optional[ThemeMode] = Field(
        default=None,
        description="`light`, `dark` or `auto` (the device's); the person's own when unsaid",
    )


class BalloonDisplay(str, Enum):
    """How a floating assistant's balloon shows the conversation."""

    HISTORY = "history"
    """Every message, scrolled, the composer last."""

    CURRENT = "current"
    """Only what it says or does now: the answer being written, or the tool it calls."""


class VoiceInput(str, Enum):
    """How a person talks to the agent.

    `push_to_talk`: the microphone in the composer, clicked or held.
    `hands_free`: a conversation by voice — the composer offers *Talk with
    it*; a turn ends after a short silence and is sent, the answer is said,
    and listening goes on; speaking over the agent stops its voice.
    Hands-free implies answers said as they are written (`output: always`).
    """

    OFF = "off"
    PUSH_TO_TALK = "push_to_talk"
    HANDS_FREE = "hands_free"


class VoiceOutput(str, Enum):
    """When its answers are heard."""

    OFF = "off"
    ON_REQUEST = "on_request"
    ALWAYS = "always"


class VoiceWhere(str, Enum):
    """Where its speech runs: in the person's browser, on Datalayer's servers, or the better of the two."""

    AUTO = "auto"
    DEVICE = "device"
    SERVER = "server"


#: A language as BCP 47 writes it, as far as voices need: `en`, `en-US`, `fr-FR`.
VOICE_LANGUAGE = r"[a-z]{2,3}(?:-[A-Z]{2})?"


class AgentVoice(_Strict):
    """Its voice: whether it listens, whether it speaks, with which voice, in which language.

    Off unless said. What is said becomes a message, and what is heard is the
    answer the conversation shows: the text stays the truth.
    """

    enabled: bool = Field(
        default=False, description="Whether it has a voice at all; off unless said"
    )
    input: VoiceInput = Field(
        default=VoiceInput.PUSH_TO_TALK,
        description=(
            "`off` or `push_to_talk` (click the microphone or hold it, speak; "
            "it stops when let go or once the person stops speaking)"
        ),
    )
    output: VoiceOutput = Field(
        default=VoiceOutput.ON_REQUEST,
        description="When its answers are heard: `off`, `on_request` (a Read aloud on each answer) or `always`",
    )
    voice: str = Field(
        default="",
        description=(
            "The voice it speaks with, an id of the voice catalogue (`kokoro-af-heart`); "
            "the language's first when unsaid"
        ),
    )
    language: str = Field(
        default="",
        pattern=rf"^(?:{VOICE_LANGUAGE})?$",
        description="The language it listens and speaks in, BCP 47 (`en-US`, `fr-FR`); the person's when unsaid",
    )
    where: VoiceWhere = Field(
        default=VoiceWhere.AUTO,
        description="Where its speech runs: `auto`, `device` (the person's browser) or `server` (Datalayer's)",
    )


#: A media type as an output names it: `type/subtype`, lowercase, no parameters.
MEDIA_TYPE = re.compile(r"[a-z0-9][a-z0-9.+-]*/[a-z0-9][a-z0-9.+-]*")

#: The outputs an answer in words comes in; an agent's first output is one.
TEXT_OUTPUTS = ("text/plain", "text/markdown")

#: The largest file a person may send an agent, in megabytes: what a runtime takes.
MAX_UPLOAD_MB = 25

#: A kind of file a person may send: a media type (`application/pdf`), a family of
#: them (`image/*`), or an extension (`.csv`).
UPLOAD_KIND = re.compile(
    r"(?:[a-z0-9][a-z0-9.+-]*/(?:\*|[a-z0-9][a-z0-9.+-]*)|\.[a-z0-9][a-z0-9_+-]*)"
)


def upload_kind_takes(kind: str, name: str, media_type: str) -> bool:
    """Whether a kind of file takes a file: an extension by its name, a media type or a family by its type."""
    if kind.startswith("."):
        return name.lower().endswith(kind)
    wanted = (media_type or "").split(";", 1)[0].strip().lower()
    if kind.endswith("/*"):
        return wanted.startswith(kind[:-1])
    return wanted == kind


class AgentUploadKind(_Strict):
    """A kind of file a person may send, and how large."""

    type: str = Field(
        ...,
        pattern=rf"^{UPLOAD_KIND.pattern}$",
        description=(
            "A media type (`application/pdf`), a family of them (`image/*`, `audio/*`) or an "
            "extension (`.csv`), lowercase"
        ),
    )
    max_mb: float = Field(
        default=10,
        gt=0,
        le=MAX_UPLOAD_MB,
        description=f"The largest file of this kind, in megabytes; {MAX_UPLOAD_MB} at most",
    )


class AgentUploads(_Strict):
    """What a person may send in the composer without being asked: images, files, audio.

    A file of a kind it does not name, larger than its kind takes, or one too
    many is refused, in a sentence — by the page before it is sent, and by the
    runtime when it is sent all the same.
    """

    kinds: List[AgentUploadKind] = Field(
        ..., min_length=1, description="The kinds of file it takes, each with its largest size"
    )
    max_files: int = Field(
        default=5, ge=1, le=20, description="The most files sent with one message"
    )

    @model_validator(mode="after")
    def _kinds_are_distinct(self) -> "AgentUploads":
        types = [kind.type for kind in self.kinds]
        if len(set(types)) != len(types):
            raise ValueError("two kinds of upload have the same type")
        return self

    def kind_of(self, name: str, media_type: str) -> Optional[AgentUploadKind]:
        """The first of its kinds that takes a file, or None."""
        return next(
            (kind for kind in self.kinds if upload_kind_takes(kind.type, name, media_type)), None
        )

    def refusal(self, app_name: str, name: str, media_type: str, size: int) -> Optional[str]:
        """Why a file is refused, in a sentence; None when it is taken."""
        kind = self.kind_of(name, media_type)
        if kind is None:
            taken = ", ".join(kind.type for kind in self.kinds)
            return f"{name} is not a kind of file {app_name} takes: it takes {taken}."
        if size > kind.max_mb * 1024 * 1024:
            return (
                f"{name} is {size / (1024 * 1024):.1f} MB: {app_name} takes {kind.type} "
                f"of at most {kind.max_mb:g} MB."
            )
        return None

    def too_many(self, app_name: str, count: int) -> Optional[str]:
        """Why so many files are refused at once, in a sentence; None when they are not."""
        if count > self.max_files:
            return f"{count} files were sent at once: {app_name} takes at most {self.max_files}."
        return None


#: An avatar named by the id a plugin contributes it under.
AvatarId = Annotated[str, StringConstraints(max_length=64, pattern=rf"^{ASSISTANT_AVATAR_ID}$")]


class AvatarKind(str, Enum):
    """What an avatar is, beside one named by id."""

    MODEL3D = "model3d"
    """A glTF model, drawn in 3D: idle when quiet, talking with its voice."""


class Model3DAvatar(_Strict):
    """An avatar that is a 3D model (glTF), drawn in the page with three.js."""

    kind: Literal[AvatarKind.MODEL3D] = Field(..., description="`model3d`")
    url: str = Field(
        default="",
        max_length=2048,
        json_schema_extra={"pattern": rf"^(?:{AVATAR_MODEL_URL})?$"},
        description=(
            "The https address of its model, a `.glb` or `.gltf`; when unsaid, Datalayer's "
            "default robot (RobotExpressive, CC0). Its animation named `Idle` plays while it is "
            "quiet; while it speaks, its mouth and head move with its voice"
        ),
    )

    @field_validator("url")
    @classmethod
    def _is_a_model_address(cls, url: str) -> str:
        if url and not re.fullmatch(AVATAR_MODEL_URL, url):
            raise ValueError(
                "a 3D avatar's `url` is the https address of a `.glb` or `.gltf` model"
            )
        return url


def translated_suggestion(item: AgentSuggestion, words: AgentTranslation) -> AgentSuggestion:
    """A suggestion as a translation says it, else in its own words."""
    said = words.suggestions.get(item.label)
    return item.model_copy(
        update={
            "summary": (said and said.summary) or item.summary,
            "text": (said and said.text) or item.text,
            "category": words.categories.get(item.category, item.category),
        }
    )


class AgentInterface(_Strict):
    """What the user sees, beside its welcome message, its suggestions and its voice."""

    layout: Optional[Layout] = Field(
        default=None, description="`chat`, `page` or `split`; the kind's own when unsaid"
    )
    accent: Optional[Accent] = Field(
        default=None,
        description=(
            "The agent's one colour, over whichever theme it runs in; unsaid, it wears the theme's own colours"
        ),
    )
    theme: Optional[AgentTheme] = Field(
        default=None,
        description=(
            "The theme it runs in by default, at its address, embedded, in the Studio's Preview and as an "
            "example: a `variant` and, optionally, a colour `mode`. The user's own when unsaid. Its "
            "`accent`, when it names one, colours it, whichever theme it is"
        ),
    )
    commands: List[AgentCommand] = Field(
        default_factory=list,
        description="Slash commands the user picks in the composer: typing `/` lists them",
    )
    modes: List[AgentMode] = Field(
        default_factory=list,
        description=(
            "Mode switches in the composer: the option picked goes with every run, its instructions "
            "told to the agent and its model run on"
        ),
    )
    actions: List[AgentAction] = Field(
        default_factory=list,
        description=(
            "The actions of its code a person presses (`@app.action`), each with "
            "the JSON Schema of its payload: what its buttons offer, with a token, and nothing else"
        ),
    )
    profiles: List[AgentProfile] = Field(
        default_factory=list,
        description=(
            "Several assistants in one agent, two at least: the person picks one before the "
            "conversation starts — the first unless they do — and keeps it to the end; its "
            "instructions, model and suggestions go with every run. None when unsaid"
        ),
    )
    settings: Optional[Dict[str, Any]] = Field(
        default=None,
        description=(
            "What the user may set: the JSON Schema of a form, an object of named fields, each with "
            "its `title` and its `default`. Drawn with `@datalayer/primer-rjsf` beside "
            "the conversation and on a deployment's Deploy card, its values go with every run and "
            "are checked by the runtime against the same schema. None when unsaid"
        ),
    )
    settings_ui: Optional[Dict[str, Any]] = Field(
        default=None,
        description=(
            "How the settings' fields are drawn, as `@datalayer/primer-rjsf` reads a uiSchema: by "
            "field name, its `ui:` options — `ui:widget` one of `select`, `radio`, `range`, "
            "`updown`, `switch`, `checkbox`, `text`, `textarea`, `date`, `checkboxes`, `tags` — and "
            "`ui:order`. Each field's own widget when unsaid"
        ),
    )
    language: str = Field(
        default="en",
        description="The language its own words are in, as BCP 47 tags it (`en`, `fr`, `pt-BR`)",
    )
    translations: Dict[str, AgentTranslation] = Field(
        default_factory=dict,
        description=(
            "What a person reads of it in other languages, by BCP 47 tag: its name, welcome message, "
            "suggestions and their categories, settings, commands, modes and profiles. The page shows "
            "the person's language when it has it, else its own words"
        ),
    )
    uploads: Optional[AgentUploads] = Field(
        default=None,
        description=(
            "What a person may send in the composer without being asked — images, files, audio — "
            "by kind, each with its largest size, and how many at once. None when "
            "unsaid: the composer offers no attachment, and a file sent with a message is refused"
        ),
    )
    components: List[str] = Field(
        default_factory=list,
        description="The components of the catalog the surface may use; the kind's own when empty",
    )
    custom_components: List[AgentCustomComponent] = Field(
        default_factory=list,
        description=(
            "Components its developer wrote, of this agent only: each named, its props "
            "a JSON Schema, its module's address; placed, shown and drawn as the catalog's own"
        ),
    )
    surface: Optional[AgentSurface] = Field(
        default=None, description="The component tree, when there is one"
    )
    page: Optional[AgentPage] = Field(
        default=None,
        description=(
            "A widget's page written in its code (`@app.page`): its inputs as a form, its "
            "outputs as values; run again as an input changes, its outputs shown in place. None when unsaid"
        ),
    )
    avatar: Optional[Union[AvatarId, Model3DAvatar]] = Field(
        default=None,
        description=(
            "The avatar its floating assistant shows, its appearance: by the id a plugin "
            "contributes it under (lowercase letters and digits, words joined by a hyphen): "
            "Datalayer's orb `orb`, in the theme's colours, acting out each of the assistant's "
            "states; Datalayer's own drawings `paperclip`, `wizard`, `cat` and `eyes`; "
            "the characters clippy.js publishes, Microsoft's, fetched from jsDelivr when shown "
            "(`clippy-js-clippy`, `clippy-js-merlin`, `clippy-js-links`, `clippy-js-rover`, "
            "`clippy-js-genie`, `clippy-js-genius`, `clippy-js-f1`, `clippy-js-peedy`, "
            "`clippy-js-rocky`, `clippy-js-bonzi`); or a Microsoft Agent character a plugin "
            "brings; or a 3D model, `{kind: model3d, url}`. The paper "
            "clip when unsaid; an id no enabled plugin contributes is refused where the plugins "
            "are known, the runtime and the page. Said here, it wins over a person's own choice "
            "in their settings"
        ),
    )
    balloon: Optional[BalloonDisplay] = Field(
        default=None,
        description=(
            "How its floating assistant's balloon shows the conversation: `history` (every "
            "message, scrolled, the composer last) or `current` (only what it says or does now, "
            "the answer being written or the tool it calls, in one balloon). The page's own "
            "when unsaid: `history` for the floating chat"
        ),
    )
    outputs: List[str] = Field(
        default_factory=list,
        json_schema_extra={
            "items": {"type": "string", "pattern": f"^{MEDIA_TYPE.pattern}$"},
            "uniqueItems": True,
        },
        description=(
            "The formats its answers come in, by media type, words first: `text/markdown`, "
            "then `application/x-ipynb+json` for a Jupyter notebook. Over A2A, its agent "
            "card's output modes; a caller asks for some of them (`acceptedOutputModes`). "
            "Plain text alone when unsaid"
        ),
    )
    composer_portal_disabled: bool = Field(
        default=False,
        description=(
            "Whether its chat leaves out the Composer button (the `composer-portal` UI plugin), which every "
            "agent's chat has in its toolbar otherwise, without listing it in `ui`: how it is built (its "
            "Canvas, its spec, its Python) is then not shown from its chat. An agent that sets it does not "
            "list `composer-portal` in `ui`"
        ),
    )
    plugin_manager_disabled: bool = Field(
        default=False,
        description=(
            "Whether it leaves out the plugins manager's button (the `plugin-manager` UI plugin), which every "
            "agent has in its chat's footer otherwise, without listing it in `ui`: its plugins are then not "
            "listed nor switched on and off from its page. An agent that sets it does not list "
            "`plugin-manager` in `ui`"
        ),
    )

    @field_validator("avatar", mode="before")
    @classmethod
    def _is_an_avatar(cls, value: Any) -> Any:
        # Said in one sentence, rather than as each shape of the union it is not.
        if isinstance(value, str) and not (
            len(value) <= 64 and re.fullmatch(ASSISTANT_AVATAR_ID, value)
        ):
            raise ValueError(
                "an avatar is named by the id a plugin contributes it under, lowercase words joined "
                "by a hyphen (`paperclip`, `acme-owl`), or is a 3D model, `{kind: model3d, url}`"
            )
        if isinstance(value, Mapping):
            if value.get("kind") != AvatarKind.MODEL3D.value:
                raise ValueError(
                    f"an avatar's kind is `model3d`, not {value.get('kind')!r}; "
                    "the others are named by id, as `wizard`"
                )
            url = value.get("url", "")
            if not isinstance(url, str) or (url and not re.fullmatch(AVATAR_MODEL_URL, url)):
                raise ValueError(
                    "a 3D avatar's `url` is the https address of a `.glb` or `.gltf` model"
                )
        return value

    @field_validator("settings", mode="before")
    @classmethod
    def _settings_are_a_form(cls, value: Any) -> Any:
        if isinstance(value, list):
            raise ValueError(
                "interface.settings is the JSON Schema of a form, an object of named fields "
                ", not a list of settings: say each one as a property, its title "
                "and its default"
            )
        return value

    @model_validator(mode="after")
    def _names_are_distinct(self) -> "AgentInterface":
        if self.settings is not None:
            problems = form_problems({"id": "settings", "schema": self.settings})
            if problems:
                raise ValueError(" ".join(problems))
        names = [command.name for command in self.commands]
        if len(set(names)) != len(names):
            raise ValueError("two commands have the same name")
        actions = [action.name for action in self.actions]
        if len(set(actions)) != len(actions):
            raise ValueError("two actions of its code have the same name")
        modes = [mode.id for mode in self.modes]
        if len(set(modes)) != len(modes):
            raise ValueError("two modes have the same id")
        choosing = [mode.id for mode in self.modes if any(option.model for option in mode.options)]
        if len(choosing) > 1:
            raise ValueError(
                f"only one mode chooses the model a run runs on, not {', '.join(choosing)}"
            )
        if self.settings_ui is not None:
            if self.settings is None:
                raise ValueError("`settings_ui` draws the settings' fields: say `settings` first")
            problems = form_ui_problems("The form 'settings'", self.settings, self.settings_ui)
            if problems:
                raise ValueError(" ".join(problems))
        profiles = [profile.id for profile in self.profiles]
        if len(set(profiles)) != len(profiles):
            raise ValueError("two profiles have the same id")
        if len(profiles) == 1:
            raise ValueError(
                "one profile is the agent itself: say two at least, or put its "
                "instructions, model and suggestions on the agent"
            )
        self._translations_hold()
        self._custom_components_hold()
        return self

    def custom_component(self, name: str) -> Optional[AgentCustomComponent]:
        """A component its developer wrote, by name, or None."""
        return next(
            (component for component in self.custom_components if component.name == name), None
        )

    def _custom_components_hold(self) -> None:
        """Its own components are named once, and its page's outputs drawn by one are given what it needs."""
        names = [component.name for component in self.custom_components]
        if len(set(names)) != len(names):
            raise ValueError("two of its own components have the same name")
        for output in self.page.outputs if self.page is not None else []:
            if output.component in PAGE_OUTPUT_COMPONENTS:
                continue
            component = self.custom_component(output.component)
            if component is None:
                raise ValueError(
                    f"the output {output.name!r} is drawn with {output.component!r}: an output is one of "
                    f"{', '.join(PAGE_OUTPUT_COMPONENTS)} or a component of its own (`custom_components`)"
                )
            if not component.shows:
                raise ValueError(
                    f"the output {output.name!r} is drawn with {output.component!r}, which shows nothing: "
                    "its value is what it shows first, under `shows`"
                )
            problems = custom_props_refused(component, output.props)
            if problems:
                raise ValueError(
                    f"the output {output.name!r} is a {output.component} its schema refuses: {'; '.join(problems)}"
                )

    def _translations_hold(self) -> None:
        """Every translation is of a language, and of something the agent says."""
        if not LANGUAGE_TAG.match(self.language):
            raise ValueError(
                f"{self.language!r} is no language as BCP 47 tags it: `en`, `fr`, `pt-BR`"
            )
        seen: Dict[str, str] = {}
        fields = dict((self.settings or {}).get("properties") or {})
        modes = {mode.id: mode for mode in self.modes}
        for tag, translation in self.translations.items():
            if not LANGUAGE_TAG.match(tag):
                raise ValueError(
                    f"the translation {tag!r} is of no language as BCP 47 tags it: `fr`, `pt-BR`"
                )
            if tag.lower() == self.language.lower():
                raise ValueError(f"its own words are in {self.language!r}: no translation into it")
            if tag.lower() in seen:
                raise ValueError(f"{seen[tag.lower()]!r} and {tag!r} are the same language")
            seen[tag.lower()] = tag
            said = f"The translation {tag!r}"
            unknown = [
                *(f"the setting {name!r}" for name in translation.settings if name not in fields),
                *(
                    f"the command {name!r}"
                    for name in translation.commands
                    if self.command(name) is None
                ),
                *(f"the mode {name!r}" for name in translation.modes if name not in modes),
                *(
                    f"the profile {name!r}"
                    for name in translation.profiles
                    if self.profile(name) is None
                ),
            ]
            for mode_id, mode in translation.modes.items():
                if mode_id in modes:
                    ids = {option.id for option in modes[mode_id].options}
                    unknown += [
                        f"the option {option!r} of {mode_id!r}"
                        for option in mode.options
                        if option not in ids
                    ]
            for name, field in translation.settings.items():
                values = _enum_values(fields.get(name))
                unknown += [
                    f"the value {value!r} of {name!r}"
                    for value in field.options
                    if value not in values
                ]
            if unknown:
                raise ValueError(
                    f"{said} translates what the agent does not say: {', '.join(unknown)}"
                )

    def profile(self, profile_id: str) -> Optional[AgentProfile]:
        """A profile by id, or None."""
        return next((profile for profile in self.profiles if profile.id == profile_id), None)

    def profile_choice(self, chosen: Optional[str] = None) -> Optional[AgentProfile]:
        """The profile a conversation is with: the one chosen, else the first; None without profiles.

        Raises
        ------
        ValueError
            When the profile chosen is not the agent's, or one is chosen and it has none.
        """
        if chosen:
            profile = self.profile(chosen)
            if profile is None:
                raise ValueError(f"There is no profile {chosen!r}.")
            return profile
        return self.profiles[0] if self.profiles else None

    def suggestion_problems(self, suggestions: Sequence[AgentSuggestion]) -> List[str]:
        """What its translations name of the suggestions that is not there: the agent's
        own (`suggestions`, at its top level) and its profiles'."""
        labels = {item.label for item in suggestions}
        labels |= {item.label for profile in self.profiles for item in profile.suggestions}
        categories = {item.category for item in suggestions if item.category}
        categories |= {
            item.category
            for profile in self.profiles
            for item in profile.suggestions
            if item.category
        }
        problems = []
        for tag, translation in self.translations.items():
            unknown = [
                *(
                    f"the suggestion {label!r}"
                    for label in translation.suggestions
                    if label not in labels
                ),
                *(
                    f"the category {name!r}"
                    for name in translation.categories
                    if name not in categories
                ),
            ]
            if unknown:
                problems.append(
                    f"The translation {tag!r} translates what the agent does not say: {', '.join(unknown)}"
                )
        return problems

    def translated(self, preferred: Sequence[str]) -> "AgentInterface":
        """What a person who prefers these languages reads: its words in
        the first of them it has a translation into, else its own.
        """
        tag = pick_language([self.language, *self.translations], preferred)
        if tag is None or tag not in self.translations:
            return self
        words = self.translations[tag]

        def starter(item: AgentSuggestion) -> AgentSuggestion:
            return translated_suggestion(item, words)

        settings = None
        if self.settings is not None:
            settings = json.loads(json.dumps(self.settings))
            for name, field in words.settings.items():
                target = settings["properties"][name]
                if field.title:
                    target["title"] = field.title
                if field.description:
                    target["description"] = field.description
        modes = [_mode_in(mode, words.modes.get(mode.id)) for mode in self.modes]
        return self.model_copy(
            update={
                "commands": [
                    command.model_copy(
                        update={
                            "description": words.commands.get(command.name) or command.description
                        }
                    )
                    for command in self.commands
                ],
                "modes": modes,
                "profiles": [
                    profile.model_copy(
                        update={
                            "label": (
                                words.profiles.get(profile.id) and words.profiles[profile.id].label
                            )
                            or profile.label,
                            "description": (
                                words.profiles.get(profile.id)
                                and words.profiles[profile.id].description
                            )
                            or profile.description,
                            "suggestions": [starter(item) for item in profile.suggestions],
                        }
                    )
                    for profile in self.profiles
                ],
                "settings": settings,
                "settings_ui": _with_option_names(self.settings_ui, words, settings),
                "language": tag,
                "translations": {},
            }
        )

    def command(self, name: str) -> Optional[AgentCommand]:
        """A command by its name, without the slash."""
        return next((command for command in self.commands if command.name == name), None)

    def mode_choice(self, chosen: Optional[Mapping[str, Any]] = None) -> Dict[str, str]:
        """The option of every mode a run is in: what was chosen, else where each starts.

        Raises
        ------
        ValueError
            When a mode or an option chosen is not the agent's.
        """
        chosen = dict(chosen or {})
        known = {mode.id: mode for mode in self.modes}
        for mode_id, option_id in chosen.items():
            mode = known.get(mode_id)
            if mode is None:
                raise ValueError(f"There is no mode {mode_id!r}.")
            if not isinstance(option_id, str) or option_id not in {
                option.id for option in mode.options
            }:
                raise ValueError(f"The mode {mode_id!r} has no option {option_id!r}.")
        return {mode.id: mode.option(chosen.get(mode.id)).id for mode in self.modes}

    def mode_effect(self, chosen: Optional[Mapping[str, Any]] = None) -> Tuple[str, Optional[str]]:
        """What a run in the modes chosen is told, and the model it runs on (None: the agent's)."""
        choice = self.mode_choice(chosen)
        options = [mode.option(choice[mode.id]) for mode in self.modes]
        instructions = "\n\n".join(
            option.instructions.strip() for option in options if option.instructions.strip()
        )
        model = next((option.model for option in options if option.model), None)
        return instructions, model

    @field_validator("outputs")
    @classmethod
    def _outputs_are_media_types(cls, outputs: List[str]) -> List[str]:
        for output in outputs:
            if not MEDIA_TYPE.fullmatch(output):
                raise ValueError(
                    f"{output!r} is not a media type, `type/subtype` in lowercase: `text/markdown`"
                )
        if len(set(outputs)) != len(outputs):
            raise ValueError("an output is named twice")
        if outputs and outputs[0] not in TEXT_OUTPUTS:
            raise ValueError(
                "its answers come in words first: "
                "the first output is `text/plain` or `text/markdown`"
            )
        return outputs


def _enum_values(field: Any) -> List[str]:
    """The values a field takes, or its items take, as words: what a translation names them by."""
    if not isinstance(field, Mapping):
        return []
    items = field.get("items") if isinstance(field.get("items"), Mapping) else {}
    return [str(value) for value in (field.get("enum") or items.get("enum") or [])]


def _mode_in(mode: AgentMode, words: Optional[AgentModeTranslation]) -> AgentMode:
    """A mode in another language: what is translated of it, else its own words."""
    if words is None:
        return mode
    options = []
    for option in mode.options:
        said = words.options.get(option.id)
        options.append(
            option.model_copy(
                update={
                    "label": (said and said.label) or option.label,
                    "description": (said and said.description) or option.description,
                }
            )
        )
    return mode.model_copy(update={"label": words.label or mode.label, "options": options})


def _with_option_names(
    ui: Optional[Dict[str, Any]], words: AgentTranslation, settings: Optional[Dict[str, Any]]
) -> Optional[Dict[str, Any]]:
    """The settings' uiSchema, a translated field's values named in the language (``ui:enumNames``)."""
    named = {name: field for name, field in words.settings.items() if field.options}
    if not named or settings is None:
        return ui
    drawn = json.loads(json.dumps(ui or {}))
    for name, field in named.items():
        values = _enum_values(settings["properties"].get(name))
        drawn.setdefault(name, {})["ui:enumNames"] = [
            field.options.get(value, value) for value in values
        ]
    return drawn


# --- how it is verified, and what is kept -------------------------------------------

#: How long a test's file can be: it is sent in the message, as a text file given
#: on a page is to an agent with no computer (agent-runtimes'
#: ``sessions.MAX_TEXT_CHARACTERS``).
TEST_FILE_CHARACTERS = 120_000


class AgentTestFile(_Strict):
    """A text file a test gives with what it asks, as a person gives one on its page."""

    name: str = Field(..., description="Its name, without a folder: `orders.csv`")
    text: str = Field(..., description="What it holds")

    @field_validator("name")
    @classmethod
    def _is_a_name(cls, name: str) -> str:
        if not re.fullmatch(SAMPLE_FILE, name):
            raise ValueError(f"a test's file is a name, without a folder: {name!r} is not one")
        return name

    @field_validator("text")
    @classmethod
    def _fits_a_message(cls, text: str) -> str:
        if len(text) > TEST_FILE_CHARACTERS:
            raise ValueError(
                f"a test's file is sent in the message: {len(text):,} characters, at most {TEST_FILE_CHARACTERS:,}"
            )
        return text


class AgentTestTurn(_Strict):
    """One turn of a test's conversation: what the person says, the option of a
    choice they pick, or an action of its code they press, with its payload.

    Each is sent as its page sends it, after the agent answered the turn
    before: a message, a choice answered in its option's words, an action by
    its name (``@app.action``).
    """

    say: str = Field(default="", description="What the person says")
    choose: str = Field(default="", description="The option they pick, of the choice it asked")
    press: str = Field(
        default="",
        pattern=rf"^(?:{CODE_NAME})?$",
        description="The action of its code they press, by name (`@app.action`)",
    )
    payload: Dict[str, Any] = Field(
        default_factory=dict, description="What the action is given with its press"
    )

    @model_validator(mode="after")
    def _one_thing_at_a_time(self) -> "AgentTestTurn":
        said = [key for key in ("say", "choose", "press") if getattr(self, key).strip()]
        if len(said) != 1:
            raise ValueError("a turn of a test either says, chooses or presses one thing")
        if self.payload and not self.press.strip():
            raise ValueError("a payload goes with an action pressed")
        return self

    def in_words(self) -> str:
        """The turn as a person reads it in a test's conversation."""
        if self.say.strip():
            return f"The person says: {self.say.strip()}"
        if self.choose.strip():
            return f"The person chooses: {self.choose.strip()}"
        given = json.dumps(self.payload, ensure_ascii=False) if self.payload else ""
        return f"The person presses {self.press}" + (f" with {given}" if given else "")


class AgentTestCase(_Strict):
    """An example of what the agent should do, in plain words.

    A case is one message (`ask`) or a short conversation (`turns`): what
    the person says, chooses and presses, in order, each after the
    agent answered the turn before — and what it should do is judged
    on the whole conversation.

    When plain words are not enough, its code decides it: `code`
    names the function of the agent's `app.py` that is given the
    conversation and says whether it passed — `@app.test` writes it. `expect`
    still says it in words: without its file, the case is judged by them.
    """

    ask: str = Field(
        default="", description="What it is asked, in one message; none when it has turns"
    )
    turns: List[AgentTestTurn] = Field(
        default_factory=list,
        description=(
            "The conversation it is had in, turn by turn, in place of one message: "
            "what the person says, chooses and presses"
        ),
    )
    expect: str = Field(..., description="What it should do")
    code: str = Field(
        default="",
        pattern=rf"^(?:{CODE_NAME})?$",
        description=(
            "The function of its code that decides the case, by name, when words are not enough; "
            "`expect` says it in words"
        ),
    )
    files: List[AgentTestFile] = Field(
        default_factory=list,
        description="Text files it is given with what it is asked, each in the message after it",
    )

    @model_validator(mode="after")
    def _asked_once(self) -> "AgentTestCase":
        if bool(self.ask.strip()) == bool(self.turns):
            raise ValueError(
                "a test asks one message (ask) or has a conversation (turns), not both"
            )
        if self.turns and self.files:
            raise ValueError(
                "a test's files go with the message it asks: a conversation's turns take none"
            )
        names = [file.name for file in self.files]
        if len(set(names)) != len(names):
            raise ValueError("two files of a test have the same name")
        return self

    def in_words(self) -> str:
        """What the test asks, as a person reads it: its message, or its conversation's turns."""
        if not self.turns:
            return self.ask
        return "\n".join(turn.in_words() for turn in self.turns)


class AgentVerified(_Strict):
    """What was verified, and how, each in a sentence a person reads.

    An example says it on its card and on its page: what was tried live,
    what runs on recorded data instead, and what is not verified yet. Said
    by whoever tried it; nothing here is computed.
    """

    live: List[str] = Field(default_factory=list, description="What was tried live, where and when")
    recorded: List[str] = Field(
        default_factory=list, description="What runs on recorded data, not on live calls"
    )
    unverified: List[str] = Field(default_factory=list, description="What is not verified yet")


class AgentEvalSuite(_Strict):
    """A suite it is evaluated on, as the agents' cards list it: a name, a category, its size."""

    name: str = Field(..., min_length=1, description="Its name")
    category: str = Field(
        default="", description="What it measures: `coding`, `reasoning`, `safety`…"
    )
    task_count: int = Field(default=0, ge=0, description="How many tasks it has")


class AgentEvals(_Strict):
    """How the agent is verified: its test conversations, and the suites it is evaluated on."""

    ready_at: float = Field(
        default=DEFAULT_READY_AT,
        ge=0,
        le=1,
        description="The share of tests that has to pass for the agent to be ready",
    )
    evalset: str = Field(
        default="", description="An evalset its runs validate against, when one is chosen"
    )
    cases: List[AgentTestCase] = Field(default_factory=list, description="Its test conversations")
    verified: AgentVerified = Field(
        default_factory=lambda: AgentVerified(),
        description="What was verified live, what runs on recorded data, and what is not verified yet",
    )
    suites: List[AgentEvalSuite] = Field(
        default_factory=list, description="The evaluation suites it is measured on, by name"
    )


class RecordItem(str, Enum):
    """What an agent may keep of what it did."""

    CONVERSATIONS = "conversations"
    ACTIONS = "actions"
    DECISIONS = "decisions"
    APPROVALS = "approvals"
    CHECKS = "checks"
    SOURCES = "sources"
    OUTPUTS = "outputs"
    FEEDBACK = "feedback"
    AUDIO = "audio"
    """What was said aloud, as sound: off unless named, kept 30 days at most, never for a public deployment."""
    DIFFS = "diffs"
    """A harness's edits whole — the file's old and new text — rather than each diff's hash and size."""
    TERMINALS = "terminals"
    """A harness's terminal output, rather than each command and its exit alone."""


_RETENTION = re.compile(r"^(?P<count>[1-9]\d*)_(?P<unit>day|days|month|months|year|years)$")

#: How long what was said aloud may be kept, at most.
AUDIO_KEPT_DAYS_AT_MOST = 30
_DAYS = {"day": 1, "month": 30, "year": 365}


def retention_days(keep_for: str) -> int:
    """A retention as days: `90_days`, `18_months`, `1_years`."""
    matched = _RETENTION.match(keep_for.strip())
    if matched is None:
        raise AgentError(
            f"cannot read the retention {keep_for!r}: write `90_days`, `18_months` or `1_years`"
        )
    return int(matched.group("count")) * _DAYS[matched.group("unit").rstrip("s")]


class AgentRecord(_Strict):
    """What is kept of what the agent did, and for how long."""

    keep_for: str = Field(
        default="1_years", description="How long: `90_days`, `18_months`, `1_years`"
    )
    include: List[RecordItem] = Field(
        default_factory=lambda: [
            RecordItem.CONVERSATIONS,
            RecordItem.ACTIONS,
            RecordItem.APPROVALS,
        ],
        description="What is kept",
    )
    suggest_tests: bool = Field(
        default=False,
        description=(
            "Whether its conversations may be used to suggest tests: a few, sampled from "
            "those kept while it is on, proposed to its builder; off unless said"
        ),
    )

    @field_validator("keep_for")
    @classmethod
    def _is_a_retention(cls, keep_for: str) -> str:
        retention_days(keep_for)
        return keep_for.strip()

    @property
    def retention_days(self) -> int:
        """The retention, as days."""
        return retention_days(self.keep_for)


#: What each item a Track includes keeps of an agent's record, in the
#: words of `record.include`. A Track's other items — the Op, the
#: Frames, the model versions, who read it — are not entries of an
#: agent's record: its session already says the agent, its
#: version and who opened it.
TRACK_KEEPS: Dict[str, Tuple[str, ...]] = {
    "input_data": ("conversations",),
    "actions_taken": ("actions",),
    "gate_decisions": ("checks", "decisions"),
    "guard_results": ("checks",),
    "human_approvals": ("approvals",),
    "source_documents": ("sources",),
    "final_output": ("outputs",),
}


class KeptRecord(BaseModel):
    """What an agent's record keeps, and for how long, as it is applied."""

    model_config = ConfigDict(frozen=True)

    days: int = Field(..., description="How many days each entry is kept")
    include: Tuple[str, ...] = Field(
        ..., description="What is kept, in the words of `record.include`"
    )
    track: str = Field(default="", description="The Track that decided it, when one did")


def kept_record(keep_for: str, include: Sequence[Any], track: str = "") -> KeptRecord:
    """What an agent's record keeps, and for how long.

    As its `record` says — or, when it names a Track under `checks`, as the
    Track says: the Track's retention in place of `keep_for`, and what its
    items keep (`TRACK_KEEPS`) besides what `include` names. A Track is an
    evidence policy: it never keeps less than the agent asked for.

    Raises `AgentError` for a Track the catalogue does not have.
    """
    kept = [str(getattr(item, "value", item)) for item in include]
    if not track.strip():
        return KeptRecord(days=retention_days(keep_for), include=tuple(dict.fromkeys(kept)))
    from ..tracks import get_track

    found = get_track(track.strip())
    if found is None:
        raise AgentError(f"There is no Track named {track.strip()!r}.")
    for item in found.include:
        kept += TRACK_KEEPS.get(item.value, ())
    return KeptRecord(days=found.retention_days, include=tuple(dict.fromkeys(kept)), track=found.id)


class CheckStage(str, Enum):
    """Where a check of its code runs, as the built-in checks do."""

    ANSWER = "answer"
    """On every answer, before it is given: one it refuses is asked again."""

    TOOL_CALL = "tool_call"
    """On every tool call the rules let through: one it refuses is stopped."""


class AgentCodeCheck(_Strict):
    """A check written in the agent's code: `@app.check`.

    Run at its stage beside the built-in checks and the catalogue's Guards;
    what it refuses is said in its own sentence. Without its file nothing
    runs it, and validation says so.
    """

    name: str = Field(
        ..., pattern=rf"^{CODE_NAME}$", description="The function of its code that checks, by name"
    )
    on: CheckStage = Field(..., description="`answer` or `tool_call`: where it runs")
    description: str = Field(
        ..., min_length=1, description="What it checks, in a sentence a person reads"
    )


class AgentChecks(_Strict):
    """Optional: checks from the catalogue, for a builder who wants them — and its code's own."""

    guards: List[str] = Field(default_factory=list, description="Guards, `id` or `id:version`")
    gates: List[str] = Field(default_factory=list, description="Gates, `id` or `id:version`")
    track: str = Field(default="", description="A Track, `id` or `id:version`")
    code: List[AgentCodeCheck] = Field(
        default_factory=list,
        description="Checks written in its code (`@app.check`), each run at its stage",
    )


class AgentCodeTool(_Strict):
    """A tool of the agent's own, written in its code: `@app.tool`.

    Its agent calls it as any tool; the rules decide each call by what it
    `does` — a rule may name it, by its name alone — and the Canvas lists it.
    Without its file the agent is not given it.
    """

    name: str = Field(
        ...,
        pattern=rf"^{CODE_NAME}$",
        description="Its name: what the agent calls, and a rule names",
    )
    description: str = Field(
        ..., min_length=1, description="What it does, for the agent: when to call it"
    )
    parameters: Dict[str, Any] = Field(
        default_factory=lambda: {"type": "object", "properties": {}},
        description="The JSON Schema of its arguments, an object; none when unsaid",
    )
    does: List[ActionClass] = Field(
        ...,
        min_length=1,
        description="What it does, by class of action (`read`, `write`, `send`…): what the rules decide",
    )

    @field_validator("parameters")
    @classmethod
    def _is_an_object(cls, parameters: Dict[str, Any]) -> Dict[str, Any]:
        if parameters.get("type") != "object" or not isinstance(
            parameters.get("properties", {}), dict
        ):
            raise ValueError(
                "a tool's `parameters` are the JSON Schema of an object, its arguments its properties"
            )
        return parameters

    @field_validator("does")
    @classmethod
    def _each_once(cls, does: List[ActionClass]) -> List[ActionClass]:
        if len(set(does)) != len(does):
            raise ValueError("a tool says each thing it does once")
        return does


# --- what else it may reach -------------------------------------------------------------


class AgentSpaceGrant(_Strict):
    """A Space the agent may reach."""

    space: str = Field(..., description="The Space, by its handle or its id")
    access: Access = Field(default=Access.READ, description="`read`, or `write`")


#: A full commit sha: a repository is lent at one revision, never at a branch that moves.
_FULL_SHA = re.compile(r"^[0-9a-f]{40}$")


class AgentRepository(_Strict):
    """A repository lent to its computer: checked out at one revision, as its workspace.

    The same git content an Environment brings (a public repository at a
    pinned commit): an agent that works in a workspace — a coding harness —
    finds it there when it starts. What it may do to it is its Rules'.
    """

    url: str = Field(..., description="The repository, an https:// git URL anyone may clone")
    revision: str = Field(..., description="The full commit sha it is checked out at")

    @field_validator("url")
    @classmethod
    def _https(cls, url: str) -> str:
        if not url.startswith("https://") or any(ch.isspace() for ch in url):
            raise ValueError("a lent repository is an https:// git URL")
        return url

    @field_validator("revision")
    @classmethod
    def _pinned(cls, revision: str) -> str:
        if not _FULL_SHA.match(revision):
            raise ValueError(
                "a lent repository is checked out at a full commit sha, never at a branch"
            )
        return revision


class AgentComputer(_Strict):
    """What the agent may do on its own computer. Each is off until it is turned on."""

    browse: bool = Field(default=False, description="Open pages in a browser")
    files: bool = Field(default=False, description="Read and write files")
    shell: bool = Field(default=False, description="Run commands")
    repository: Optional[AgentRepository] = Field(
        default=None, description="A repository lent to it, checked out as its workspace"
    )


class AgentPermissions(_Strict):
    """What the agent may reach beside its connections. Nothing, unless said."""

    spaces: List[AgentSpaceGrant] = Field(
        default_factory=list, description="The Spaces it reads or writes"
    )
    computer: AgentComputer = Field(
        default_factory=AgentComputer, description="Its computer: browse, files, shell"
    )

    @model_validator(mode="after")
    def _grants_a_space_once(self) -> "AgentPermissions":
        spaces = [grant.space for grant in self.spaces]
        if len(set(spaces)) != len(spaces):
            raise ValueError("the agent is granted the same Space twice")
        return self


# --- where it goes ----------------------------------------------------------------------


class Visibility(str, Enum):
    """Who can open a hosted agent."""

    PRIVATE = "private"
    INVITED = "invited"
    ORGANIZATION = "organization"
    LINK = "link"
    PUBLIC = "public"


class EmbedMode(str, Enum):
    """How an agent sits in another product's page."""

    INLINE = "inline"
    """The agent in the page."""

    BUBBLE = "bubble"
    """A floating button that opens it: the copilot pattern."""

    PANEL = "panel"
    """A side panel."""

    ASSISTANT = "assistant"
    """An avatar on the page that speaks in a balloon."""


class HostedDeployment(_Strict):
    """The agent at an address of its own."""

    visibility: Visibility = Field(default=Visibility.PRIVATE, description="Who can open it")
    slug: str = Field(default="", description="The readable part of its address")
    avatar_alone: bool = Field(
        default=False,
        description=(
            "At its address, only its avatar: the conversation opens in its balloon, "
            "as when it is shipped as `assistant`"
        ),
    )

    @field_validator("slug")
    @classmethod
    def _is_a_slug(cls, slug: str) -> str:
        if slug and not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?", slug):
            raise ValueError(
                f"cannot use {slug!r} in an address: lower-case letters, digits and hyphens"
            )
        return slug


_ORIGIN = re.compile(
    r"^https://[A-Za-z0-9.-]+(?::\d+)?$|^http://(?:localhost|127\.0\.0\.1)(?::\d+)?$"
)


_HOST_NAME = re.compile(r"^[a-z][a-z0-9_]{0,62}$")

#: The tool the agent reads what the host page passes it with.
HOST_CONTEXT_TOOL = "host_context"


def host_tool(function: str) -> str:
    """The tool the agent calls a host function with: ``host_`` and its name."""
    return f"host_{function}"


class HostFunction(_Strict):
    """A function of the host page the agent may call."""

    name: str = Field(..., description="Its name, lower-case words joined by `_`: `open_ticket`")
    description: str = Field(..., description="What it does, for the agent: when to call it")
    parameters: Dict[str, Any] = Field(
        default_factory=lambda: {"type": "object", "properties": {}},
        description="Its arguments, as a JSON Schema object",
    )

    @field_validator("name")
    @classmethod
    def _is_a_name(cls, name: str) -> str:
        if not _HOST_NAME.match(name):
            raise ValueError(
                f"cannot use {name!r} as a host function: lower-case letters, digits and `_`"
            )
        return name

    @field_validator("description")
    @classmethod
    def _says_what(cls, description: str) -> str:
        if not description.strip():
            raise ValueError("a host function says what it does")
        return description.strip()

    @field_validator("parameters")
    @classmethod
    def _is_an_object(cls, parameters: Dict[str, Any]) -> Dict[str, Any]:
        if parameters.get("type") != "object":
            raise ValueError("a host function's parameters are a JSON Schema of `type: object`")
        return parameters


class HostUser(str, Enum):
    """What the host page's word on its visitor is worth."""

    CLAIMED = "claimed"
    """What the page says, taken as it says it: anybody's page can say anything."""

    SIGNED = "signed"
    """Only a token the host's server signed with the deployment's secret: an
    unsigned or bad one is refused, and no session is opened."""


#: The longest a host's signed token naming its user may live, in seconds.
HOST_USER_TOKEN_MAX_SECONDS = 3600

#: The one algorithm a host signs its user's token with.
HOST_USER_TOKEN_ALGORITHM = "HS256"


class HostBridge(_Strict):
    """What the host page and the agent say to each other.

    The values of the host it reads (`context`: `user`, `page`, or a name of
    the host's own), through the tool `host_context`; the functions of the
    host it may call, each through `host_<name>`. Every one of these tools is
    decided by a rule that names it, as any tool is: one no rule names is
    left to the person.

    Who its user is (`user`): what the page says (`claimed`), or
    only what the host's server signed (`signed`) — a short token, HS256
    with the deployment's secret, naming `sub`, `name` and `exp` at most an
    hour away. An agent that acts in each user's name, or shows data
    that is theirs, says `signed`.
    """

    context: List[str] = Field(
        default_factory=list,
        description="The host's values it reads: `user`, `page`, or names of the host's own",
    )
    functions: List[HostFunction] = Field(
        default_factory=list, description="The host's functions it may call"
    )
    user: HostUser = Field(
        default=HostUser.CLAIMED,
        description=(
            "Who its user is: `claimed`, what the page says; `signed`, only a token the host's server "
            "signed with the deployment's secret, the unsigned one refused"
        ),
    )

    @field_validator("context")
    @classmethod
    def _are_names(cls, context: List[str]) -> List[str]:
        for name in context:
            if not _HOST_NAME.match(name):
                raise ValueError(
                    f"cannot use {name!r} as a value of the host: lower-case letters, digits and `_`"
                )
        if len(set(context)) != len(context):
            raise ValueError("the host's values are named once each")
        return context

    @model_validator(mode="after")
    def _functions_named_once(self) -> "HostBridge":
        names = [function.name for function in self.functions]
        if len(set(names)) != len(names):
            raise ValueError("the host's functions are named once each")
        return self

    @property
    def signed_user(self) -> bool:
        """Whether a session is opened only for a user the host's server signed."""
        return self.user is HostUser.SIGNED

    @property
    def tools(self) -> List[str]:
        """The tools the agent is given for the host."""
        return ([HOST_CONTEXT_TOOL] if self.context else []) + [
            host_tool(f.name) for f in self.functions
        ]


class EmbeddedDeployment(_Strict):
    """The agent inside another product's page."""

    mode: EmbedMode = Field(
        default=EmbedMode.INLINE, description="`inline`, `bubble`, `panel` or `assistant`"
    )
    origins: List[str] = Field(default_factory=list, description="The origins allowed to embed it")
    host: Optional[HostBridge] = Field(
        default=None,
        description="What the host page passes it and the functions of the host it may call",
    )

    @field_validator("origins")
    @classmethod
    def _are_origins(cls, origins: List[str]) -> List[str]:
        for origin in origins:
            if not _ORIGIN.match(origin):
                raise ValueError(
                    f"{origin!r} is not an origin: write `https://example.com`, without a path"
                )
        return origins


class AgentDeployment(_Strict):
    """Where the agent goes."""

    hosted: Optional[HostedDeployment] = Field(default=None, description="At an address of its own")
    embedded: Optional[EmbeddedDeployment] = Field(
        default=None, description="Inside another product"
    )


# --- a worker's own ---------------------------------------------------------------------


class TriggerType(str, Enum):
    """What starts a worker: the trigger kinds of the catalogue."""

    SCHEDULE = "schedule"
    EVENT = "event"
    ONCE = "once"


class AgentTrigger(_Strict):
    """What starts a worker's work."""

    type: TriggerType = Field(..., description="`schedule`, `event` or `once`")
    cron: str = Field(default="", description="For a schedule: a cron expression, `0 8 * * *`")
    event: str = Field(default="", description="For an event: its name, `email_received`")
    at: str = Field(default="", description="For once: when, as an ISO date")
    description: str = Field(default="", description="What it is, in words: `Every morning at 8`")
    prompt: str = Field(default="", description="What the worker is told when it fires")

    @model_validator(mode="after")
    def _says_when(self) -> "AgentTrigger":
        needs = {TriggerType.SCHEDULE: "cron", TriggerType.EVENT: "event", TriggerType.ONCE: "at"}[
            self.type
        ]
        if not getattr(self, needs).strip():
            raise ValueError(f"a {self.type.value} trigger says its `{needs}`")
        if self.type is TriggerType.SCHEDULE and len(self.cron.split()) != 5:
            raise ValueError(f"cannot read the schedule {self.cron!r}: five fields, `0 8 * * *`")
        return self


# --- a decision's own -------------------------------------------------------------------


class CriterionKind(str, Enum):
    """How a criterion is assessed."""

    METRIC = "metric"
    NOUL = "noul"
    CHOICE = "choice"
    SCORE = "score"


class AgentCriterion(_Strict):
    """What an alternative is weighed on."""

    name: str = Field(..., description="Its name")
    kind: CriterionKind = Field(
        default=CriterionKind.METRIC, description="`metric`, `noul`, `choice`, `score`"
    )
    weight: float = Field(default=1, ge=0, description="How much it counts")
    instructions: str = Field(
        default="", description="What a decision model is asked, or how a metric is computed"
    )
    options: List[str] = Field(
        default_factory=list, description="For a choice or a score: from the worst to the best"
    )
    direction: str = Field(
        default="higher",
        pattern="^(higher|lower)$",
        description="Whether more counts for, or against",
    )
    measure: str = Field(
        default="",
        pattern="^(|pass_rate|cost_per_task|seconds_per_task)$",
        description="For a metric: what a benchmark run fills it from",
    )

    @model_validator(mode="after")
    def _can_be_answered(self) -> "AgentCriterion":
        if self.kind in (CriterionKind.CHOICE, CriterionKind.SCORE) and len(self.options) < 2:
            raise ValueError(f"give {self.name!r} at least two options, from the worst to the best")
        if self.kind is not CriterionKind.METRIC and not self.instructions.strip():
            raise ValueError(f"say what is asked for {self.name!r}")
        return self


class AgentScenario(_Strict):
    """A named set of weights: one way of looking at the same findings."""

    name: str = Field(..., description="Its name")
    weights: Dict[str, float] = Field(default_factory=dict, description="By criterion name")


class AgentDecision(_Strict):
    """What a decision agent decides."""

    question: str = Field(..., description="The question it answers")
    alternatives: List[str] = Field(default_factory=list, description="What is chosen between")
    criteria: List[AgentCriterion] = Field(
        default_factory=list, description="What each is weighed on"
    )
    min_confidence: float = Field(
        default=0,
        ge=0,
        le=1,
        description="An answer less confident than this is put to the reader",
    )
    scenarios: List[AgentScenario] = Field(
        default_factory=list, description="Named sets of weights"
    )
    decision_model: str = Field(
        default="", description="The model that answers the decision's typed questions"
    )

    @model_validator(mode="after")
    def _can_rank(self) -> "AgentDecision":
        if not self.question.strip():
            raise ValueError("say the question the agent answers")
        names = [criterion.name.strip().lower() for criterion in self.criteria]
        if any(not name for name in names):
            raise ValueError("every criterion needs a name")
        if len(set(names)) != len(names):
            raise ValueError("two criteria have the same name")
        if self.criteria and all(criterion.weight == 0 for criterion in self.criteria):
            raise ValueError("at least one criterion needs a weight above zero")
        named = [name.strip().lower() for name in self.alternatives if name.strip()]
        if len(set(named)) != len(named):
            raise ValueError("two alternatives have the same name")
        return self


# --- what it is tried on, before it is anybody's -------------------------------------

#: A sample document's file, as a sandbox is given it: a name, no folder.
SAMPLE_FILE = r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}"


class AgentSampleDocument(_Strict):
    """A document it answers from, as Datalayer publishes it with the agent."""

    name: str = Field(..., description="The document, as its `contents` names it")
    file: str = Field(..., description="The file it is given as, in a sandbox: `price-list.csv`")
    text: str = Field(..., description="What it holds")

    @field_validator("file")
    @classmethod
    def _is_a_file(cls, file: str) -> str:
        if not re.fullmatch(SAMPLE_FILE, file):
            raise ValueError(
                f"a sample document's file is a name, without a folder: {file!r} is not one"
            )
        return file


class AgentSampleAlternative(_Strict):
    """An alternative a decision is tried on, and what is known about it."""

    name: str = Field(..., description="Its name")
    evidence: str = Field(
        ..., description="What is known about it: the text its typed questions are asked on"
    )
    metrics: Dict[str, float] = Field(
        default_factory=dict,
        description="What each metric criterion found for it, by the criterion's name",
    )


class AgentSamples(_Strict):
    """What it is tried on before it is anybody's.

    Published with it by Datalayer and read only: what a visitor without an
    account tries it on, in the browser.
    """

    documents: List[AgentSampleDocument] = Field(
        default_factory=list, description="Documents of its `contents`, as Datalayer publishes them"
    )
    alternatives: List[AgentSampleAlternative] = Field(
        default_factory=list, description="For a decision: alternatives with their evidence"
    )


# --- the agent ------------------------------------------------------------------


def _x_pap(document: Optional[Mapping[str, Any]]) -> List[Tuple[str, Dict[str, Any]]]:
    """Each operation of ``document`` carrying ``x-pap``, with it: ``(operationId, x-pap)``."""
    if not document:
        return []
    from ..openapi import openapi_operations  # noqa: PLC0415

    return [
        (operation.operation_id, operation.pap)
        for operation in openapi_operations(document)
        if operation.pap
    ]


#: What an operation's `x-pap` says: the Poppy operation, and the scope it needs.
X_PAP_KEYS = frozenset({"action", "tool", "summary", "scope"})


def pap_operations(document: Optional[Mapping[str, Any]]) -> List[AgentPapOperation]:
    """The Personal Agent Protocol operations of an agent's ``openapi``: one per
    operation carrying ``x-pap`` (``action``, ``tool``, ``summary``, and the ``scope``
    it needs when it names one), in the document's order."""
    found: List[AgentPapOperation] = []
    for operation_id, pap in _x_pap(document):
        unknown = sorted(set(pap) - X_PAP_KEYS)
        if unknown:
            raise ValueError(
                f"The `x-pap` of `{operation_id}` says {', '.join(f'`{key}`' for key in unknown)}: "
                "it says `action`, `tool`, `summary` and `scope`"
            )
        scope = pap.get("scope")
        if scope is not None:
            _pap_scope(str(scope))
        found.append(
            AgentPapOperation.model_validate(
                {key: pap[key] for key in ("action", "tool", "summary") if key in pap}
            )
        )
    return found


def operation_scope(document: Optional[Mapping[str, Any]], action: str) -> Optional[str]:
    """The scope the Poppy operation ``action`` of ``document`` needs, when its ``x-pap`` names one."""
    for _, pap in _x_pap(document):
        if pap.get("action") == action:
            return pap.get("scope")
    return None


def _is_directive(entry: Any) -> bool:
    """Whether a list entry is a directive of composition: `!replace`, or `!remove <ref>`."""
    return isinstance(entry, str) and (entry == REPLACE_MARKER or entry.startswith(REMOVE_PREFIX))


def _split_directives(
    data: Mapping[str, Any], at: str = ""
) -> Tuple[Dict[str, Any], Dict[str, List[str]]]:
    """A document without the directives of composition its lists open with,
    and those directives by where they are said: a field (`ui`), or the path of
    a list inside a block (`evals.cases`, `record.include`)."""
    kept: Dict[str, Any] = {}
    found: Dict[str, List[str]] = {}
    for key, value in data.items():
        where = f"{at}{key}"
        if isinstance(value, list) and any(_is_directive(entry) for entry in value):
            found[where] = [entry for entry in value if _is_directive(entry)]
            kept[key] = [entry for entry in value if not _is_directive(entry)]
        elif isinstance(value, Mapping) and key != "directives":
            inner, said = _split_directives(value, f"{where}.")
            kept[key] = inner
            found.update(said)
        else:
            kept[key] = value
    return kept, found


def _with_directives(data: Dict[str, Any], directives: Mapping[str, List[str]]) -> Dict[str, Any]:
    """A document with its directives written back, first in the list each is said of."""
    for where, entries in directives.items():
        *blocks, key = where.split(".")
        node = data
        for block in blocks:
            inner = node.get(block)
            if not isinstance(inner, dict):
                inner = {}
                node[block] = inner
            node = inner
        node[key] = [*entries, *(node.get(key) or [])]
    return data


class AgentOptional(_Strict):
    """What an agent starts without when its secrets are not set up: its own MCP servers,
    skills and backend tools, by id; `at_least_one`, groups of them of which one at least is."""

    mcp_servers: List[str] = Field(default_factory=list)
    skills: List[str] = Field(default_factory=list)
    backend_tools: List[str] = Field(default_factory=list)
    at_least_one: List[List[str]] = Field(default_factory=list)


class AgentSpec(_Strict):
    """Specification for an agent (`schema: agent/v1`)."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True, protected_namespaces=())

    schema_: str = Field(
        default=AGENT_SCHEMA, alias="schema", description="The version of the spec itself"
    )
    id: str = Field(..., description="Unique agent identifier")
    version: str = Field(default="0.0.1", description="Agent version")
    name: str = Field(..., description="Display name")
    kind: AgentKind = Field(
        default=AgentKind.CHAT, description="`chat` (when unsaid), `widget`, `decision` or `worker`"
    )
    description: str = Field(default="", description="What it does, in a sentence")
    tagline: str = Field(
        default="", description="What it does on its own, in one line: under its name in a list"
    )
    owner: str = Field(default="", description="Who answers for it")
    domain: str = Field(
        default="",
        description="The domain it is grouped under in the gallery (`earth-observation`)",
    )

    # --- what it builds on -------------------------------------------------------------
    extends: str = Field(
        default="",
        description=(
            "The agent it builds on, `id` or `id:version`: it is that agent with what it says "
            "over it (lists add, mappings merge, scalars override, an explicit `null` resets; "
            "`agentspecs.compose`)"
        ),
    )
    includes: List[str] = Field(
        default_factory=list,
        description="Fragments whose capability it takes (`fragments/`), `id:version`",
    )
    system_prompt: str = Field(default="", description="Its system prompt")
    system_prompt_prepend: str = Field(
        default="", description="Said before the system prompt of the agent it extends"
    )
    system_prompt_append: str = Field(
        default="",
        description=("Said after the system prompt of the agent it extends"),
    )
    system_prompt_codemode_addons: str = Field(
        default="", description="What its system prompt says besides when codemode is on"
    )
    model: str = Field(
        default="", description="The model, when it is not the organization's default"
    )
    model_additionals: List[str] = Field(
        default_factory=list, description="Other models of the catalogue it may be switched to"
    )
    model_configuration: Optional[Dict[str, Any]] = Field(
        default=None,
        alias="model_config",
        description="The model's configuration: `temperature`, `max_tokens`",
    )
    inference_provider: Literal["local", "datalayer"] = Field(
        default="local",
        description="`local` (the model provider, called directly) or `datalayer` (Datalayer's AI inference)",
    )
    goal: str = Field(default="", description="What it works toward; a worker's is said")

    # --- what it reaches ---------------------------------------------------------------
    mcp_servers: List[AgentConnection] = Field(
        default_factory=list,
        description=(
            "The MCP servers it reaches: each a ref (`tavily:0.0.1`, read, in the builder's name, every tool) "
            "or `{server, access, as, only, lent}`"
        ),
    )
    skills: List[str] = Field(
        default_factory=list, description="Skills of the catalogue, `id:version`"
    )
    backend_tools: List[str] = Field(
        default_factory=list,
        description="Backend tools of the catalogue (`backend-tools/`), `id:version`",
    )
    frontend_tools: List[str] = Field(
        default_factory=list,
        description="Frontend tools of the catalogue (`frontend-tools/`): run on the page",
    )
    frontend_render_tools: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Bindings of backend tools to the frontend renderers that draw them, by `tool`",
    )
    code_tools: List[AgentCodeTool] = Field(
        default_factory=list,
        description=(
            "Tools of its own, written in its code (`@app.tool`): the agent calls them, rules decide them"
        ),
    )
    mcp_server_tools: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Per-tool settings of its MCP servers' tools, their approvals",
    )
    disable_tool_approvals: bool = Field(
        default=False, description="Whether its tool calls need no approval"
    )
    envvars: List[str] = Field(
        default_factory=list,
        description="The secrets and variables it needs (`env-vars/`), `NAME:version`",
    )
    optional: Optional[AgentOptional] = Field(
        default=None,
        description=(
            "What it starts without when its secrets are not set up — MCP servers, skills, backend tools — "
            "and groups of which one at least must be"
        ),
    )
    openapi: Optional[Dict[str, Any]] = Field(
        default=None,
        description=(
            "What it answers when called, as an OpenAPI 3.1 document: each operation's `summary` and "
            "`description` its instruction to the agent, its JSON request body and parameters its inputs, its "
            "`200` JSON schema what the agent answers. Its MCP tools, its REST endpoints and its Personal Agent "
            "Protocol operations (`x-pap`) all come from it. Without it, the agent answers one operation, "
            "`ask`. In a file, a path relative to the spec"
        ),
    )
    context: List[str] = Field(
        default_factory=list,
        description="The Frames it works under: the catalogue's, or its organization's own (`org-…`)",
    )
    contents: List[str] = Field(
        default_factory=list, description="The documents and datasets it answers from"
    )
    transport: str = Field(
        default="",
        description=(
            "How a page reaches it: `vercel-ai`, `ag-ui`, `a2a` or `acp`; "
            "`protocols` says what it speaks to the world"
        ),
    )
    protocols: List[str] = Field(
        default_factory=list,
        description=(
            "The agent protocols it speaks, ids of the protocols catalogue: "
            "its `pap`, `pact`, `signed_fetch` and `a2a` blocks, and each merchant of `commerce`, are refused unless "
            "their protocol is listed, "
            "and a planned protocol only while it is not offered"
        ),
    )
    ui: List[UiChoice] = Field(
        default_factory=list,
        description=(
            "Its UI plugins, added to those of the agent it extends: that agent's `ui` first, then these, each plugin once, "
            "an entry here replacing that agent's for the same plugin. "
            "Each `{plugin, renderer}`: a plugin of `agentspecs/ui`, each once, "
            "and the renderer of `agentspecs/ui-renderers` it is exposed through, when it is — one the plugin "
            "may be exposed through, and one that is not enabled only while the agent is not offered. "
            "Its chat has the Composer button (`composer-portal`) in its toolbar besides, listed or not, unless "
            "`interface.composer_portal_disabled` leaves it out; and the plugins manager's button "
            "(`plugin-manager`) in its footer, listed or not, unless `interface.plugin_manager_disabled` leaves it out"
        ),
    )
    custom_ui: List[CustomUi] = Field(
        default_factory=list,
        max_length=12,
        description=(
            "The UI plugins its builder defined in the Studio, without code, at most 12: "
            "each a `message` card drawn with a tool's result (its `fields` and `actions`), "
            "a `button` sending a turn in the person's name, or an `indicator` showing a value "
            "of a tool's latest result. Data only: no HTML, no link, no address"
        ),
    )

    @field_validator("custom_ui", mode="before")
    @classmethod
    def _custom_ui_rules(cls, value: Any) -> Any:
        """The rules the page draws them by, in its sentences, before the models."""
        return checked_custom_ui(value)
    pap: AgentPap = Field(
        default_factory=AgentPap,
        description="Personal Agent Protocol: companies it works with, or being one",
    )
    pact: AgentPact = Field(
        default_factory=AgentPact, description="PACT: businesses it asks for each person"
    )
    commerce: AgentCommerce = Field(
        default_factory=AgentCommerce,
        description="UCP and ACP: merchants it shops at for each person",
    )
    signed_fetch: AgentSignedFetch = Field(
        default_factory=AgentSignedFetch,
        description="Web Bot Auth: the sites it reads pages of, GET only, each request signed with its key",
    )
    pair: Optional[AgentPair] = Field(
        default=None,
        description="One of a pair of examples: a PACT business, or the personal agent that asks it",
    )
    a2a: AgentA2A = Field(
        default_factory=AgentA2A, description="A2A: the extensions its Agent Card advertises"
    )
    rules: List[AgentRule] = Field(
        default_factory=list, description="When it acts alone, and when it asks"
    )
    permissions: AgentPermissions = Field(
        default_factory=AgentPermissions,
        description="What else it may reach: Spaces, its computer. Nothing, unless said",
    )

    welcome_message: str = Field(default="", description="What it says first")
    welcome_notebook: str = Field(
        default="", description="A Jupyter notebook shown when it is created"
    )
    welcome_document: str = Field(
        default="", description="A Lexical document shown when it is created"
    )
    suggestions: List[AgentSuggestion] = Field(
        default_factory=list,
        description="First messages offered to the user",
    )
    voice: AgentVoice = Field(
        default_factory=lambda: AgentVoice(),
        description=(
            "Its voice: whether it listens and speaks, with which voice, in which language "
            "(off unless said)"
        ),
    )
    interface: AgentInterface = Field(
        default_factory=AgentInterface, description="What the user sees"
    )
    evals: AgentEvals = Field(
        default_factory=AgentEvals,
        description="How it is verified: its test conversations and its suites",
    )
    record: AgentRecord = Field(
        default_factory=AgentRecord, description="What is kept of what it did"
    )
    checks: AgentChecks = Field(
        default_factory=AgentChecks, description="Optional checks from the catalogue"
    )
    deployment: AgentDeployment = Field(
        default_factory=AgentDeployment, description="Where it goes"
    )

    triggers: List[AgentTrigger] = Field(
        default_factory=list,
        description="What starts its work besides a person: a worker says one at least",
    )
    memory: str = Field(
        default="", description="A memory of the catalogue (`mem0`, `ephemeral`), when it remembers"
    )
    memory_config: Optional[Dict[str, Any]] = Field(
        default=None, description="Its memory backend's own configuration"
    )
    notifications: List[str] = Field(
        default_factory=list,
        description="Where an approval reaches a person: channels of `notifications/`",
    )
    notification_addresses: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Addresses its reports are sent to, `email` and `slack`",
    )

    decision: Optional[AgentDecision] = Field(
        default=None, description="For a decision: what it decides"
    )
    samples: AgentSamples = Field(
        default_factory=AgentSamples,
        description="What it is tried on before it is anybody's: published with it by Datalayer, read only",
    )

    decider: str = Field(
        default="",
        description=(
            "Who it asks to decide: a spec of the decisions catalogue, `id:version` (`jev:0.0.1`), which "
            "brings the `decide` backend tool"
        ),
    )

    # --- how it runs -------------------------------------------------------------------
    harness: str = Field(
        default="pydantic-ai", description="Which agent framework turns its loop (`harnesses/`)"
    )
    runtime_engine: str = Field(
        default="",
        description="What runs and hosts it (`runtime-engines/`); the catalogue's first when unsaid",
    )
    sandbox_variant: str = Field(
        default="", description="The sandbox its code runs in: `eval`, `jupyter-server`…"
    )
    environment_name: str = Field(
        default="", description="The runtime environment it is launched in"
    )
    identity: str = Field(
        default="", description="Who it acts as: an Identity of the catalogue (`identities/`)"
    )
    delegable: List[Dict[str, Any]] = Field(
        default_factory=list, description="The work it can be delegated, by capability id"
    )
    subagents: Optional[Dict[str, Any]] = Field(
        default=None, description="The specialists it may delegate to"
    )
    codemode: Optional[Dict[str, Any]] = Field(
        default=None, description="Codemode: `enabled` and its settings"
    )
    capabilities: Optional[List[Dict[str, Any]]] = Field(
        default=None, description="pydantic-ai capability configurations"
    )
    guardrails: Optional[List[Dict[str, Any]]] = Field(
        default=None, description="Its guardrails, budgets included"
    )
    output: Optional[Dict[str, Any]] = Field(
        default=None, description="What it delivers: formats, a template"
    )
    advanced: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Limits: `cost_limit`, `time_limit`, `max_iterations`, `validation`",
    )
    checkpoints: Optional[Dict[str, Any]] = Field(
        default=None, description="Conversation checkpoints"
    )
    authorization_policy: str = Field(default="", description="Its authorization policy")
    policy: Optional[Dict[str, Any]] = Field(
        default=None, description="Its own ask of the Shield: `shield.egress`, `shield.ingress`"
    )
    pre_hooks: Optional[Dict[str, Any]] = Field(
        default=None, description="Pre-launch hooks: `packages`, `sandbox`"
    )
    post_hooks: Optional[Dict[str, Any]] = Field(
        default=None, description="Post-stop hooks: `sandbox`"
    )
    tool_hooks: Optional[Dict[str, Any]] = Field(default=None, description="Per-tool-call hooks")
    parameters: Optional[Dict[str, Any]] = Field(
        default=None, description="The JSON Schema of its launch parameters"
    )

    # --- whether it is offered, and how it looks -----------------------------------------
    enabled: bool = Field(default=True, description="Whether it is offered today")
    listed: bool = Field(
        default=True,
        description="Whether the pickers offer it: an enabled agent that is not listed runs by id, without being offered",
    )
    unavailable_because: str = Field(
        default="",
        description="Why it is not offered today, in a sentence its page shows: said only when `enabled` is false",
    )
    example: bool = Field(
        default=False,
        description="Whether it is one of the examples the Studio lists to start from",
    )
    tags: List[str] = Field(default_factory=list)
    icon: str = Field(default="", description="Icon identifier, an Octicon's name")
    emoji: str = Field(
        default="\U0001f440",
        description="Its face: one emoji, shown wherever the agent appears",
    )
    color: str = Field(default="", description="Its theme colour, by name or hex code")
    avatar: str = Field(
        default="",
        description=(
            "Its avatar, as people keep theirs on their profile: `emoji:<emoji>`, or "
            "`@datalayer/icons-react:<Name>Icon` for a drawing of the set. "
            "Its emoji stands for it when unsaid, and where only text goes. "
            "Published as a company, it is served to personal agents as its logo (`organization.logo_uri`)"
        ),
        json_schema_extra=_AVATAR_SCHEMA,
    )
    banner: str = Field(
        default="",
        description=(
            "Its banner, by name, from the set people choose theirs from on their profile. "
            "The one its id seeds when unsaid"
        ),
        json_schema_extra=_DRAWING_SCHEMA,
    )
    presentation: str = Field(
        default="",
        max_length=PRESENTATION_MAX,
        description=(
            "What it is, as one Markdown document, for a page that presents it beside its conversation "
            "(a panel a host adds to the agent): a paragraph, a bullet list of what it does, "
            "a note wholly in emphasis, and a paragraph of links for its actions, the main one in bold. "
            "Its name and its emoji are the heading above it; raw HTML and headings are refused. "
            "Nothing is presented when unsaid"
        ),
    )
    resets: SkipJsonSchema[List[str]] = Field(
        default_factory=list,
        exclude=True,
        description=(
            "The attributes it says `null` (YAML `null`, `~`): what the agent it extends says of them is reset, "
            "not inherited (`resolve_agent`). Read from the document, written back as `null` (`dump_agent`)"
        ),
    )

    directives: SkipJsonSchema[Dict[str, List[str]]] = Field(
        default_factory=dict,
        exclude=True,
        description=(
            "What its lists say of the lists of the agent it extends, by field or by the path of a list "
            "inside a block (`evals.cases`): `!replace` (start from nothing) and `!remove <ref>` (drop "
            "one), read from the document and written back first in it (`agentspecs.compose.merge_onto`)"
        ),
    )

    @model_validator(mode="before")
    @classmethod
    def _resets_from_nulls(cls, data: Any) -> Any:
        # An attribute said `null` is kept apart from one left out: it resets
        # what the agent it extends says, and is otherwise at its default.
        if not isinstance(data, Mapping):
            return data
        # A list may open with them at the top of the document (`ui`) or
        # inside a block (`evals.cases`), kept by the path they are said at.
        stripped, directives = _split_directives(data)
        if directives:
            data = {
                **stripped,
                "directives": {**(data.get("directives") or {}), **directives},
            }
        nulls = [key for key, value in data.items() if value is None and key != "resets"]
        if not nulls:
            return data
        kept = {key: value for key, value in data.items() if value is not None}
        kept["resets"] = sorted({*(data.get("resets") or []), *nulls})
        return kept

    @field_validator("presentation")
    @classmethod
    def _is_a_presentation(cls, presentation: str) -> str:
        document = presentation.strip()
        problems = presentation_problems(document)
        if problems:
            raise ValueError("; ".join(problems))
        return document

    @field_validator("emoji")
    @classmethod
    def _is_a_face(cls, emoji: str) -> str:
        face = emoji.strip()
        if (
            not face
            or len(face) > 16
            or any(character.isalnum() or character.isspace() for character in face)
        ):
            raise ValueError("an agent's `emoji` is one emoji, its face")
        return face

    @field_validator("avatar")
    @classmethod
    def _is_an_avatar(cls, value: str) -> str:
        # The set is the interface's (core's PRINCIPAL_AVATAR_ICONS): this
        # says the value is an avatar's shape, the interface whether the
        # drawing is in the set.
        value = value.strip()
        if not value:
            return value
        if value.startswith(AVATAR_EMOJI_PREFIX):
            emoji = value[len(AVATAR_EMOJI_PREFIX) :]
            if emoji and len(emoji) <= 32 and not any(c.isalnum() or c.isspace() for c in emoji):
                return value
        elif value.startswith(AVATAR_ICON_PREFIX):
            if re.fullmatch(AVATAR_ICON_NAME, value[len(AVATAR_ICON_PREFIX) :]):
                return value
        raise ValueError(
            "an avatar is `emoji:<emoji>` or `@datalayer/icons-react:<Name>Icon`, as `emoji:👀`"
        )

    @field_validator("banner")
    @classmethod
    def _is_a_drawing(cls, name: str) -> str:
        # The sets are the interface's (core's PRINCIPAL_AVATAR_ICONS and
        # PRINCIPAL_BANNERS): this says a name is one, the interface whether
        # it is in them — and draws the emoji, or the seeded banner, if not.
        name = name.strip()
        if name and not re.fullmatch(DRAWING_NAME, name):
            raise ValueError("a banner is named as its drawing is, `SvgTutorialsHero`")
        return name

    @field_validator("schema_")
    @classmethod
    def _is_a_known_schema(cls, schema: str) -> str:
        if schema not in KNOWN_SCHEMAS:
            raise ValueError(
                f"this reads {', '.join(KNOWN_SCHEMAS)}; the agent is written in {schema!r}"
            )
        return schema

    @field_validator("id")
    @classmethod
    def _is_an_id(cls, identity: str) -> str:
        if not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?", identity):
            raise ValueError(
                f"cannot use {identity!r} as an id: lower-case letters, digits and hyphens"
            )
        return identity

    @model_validator(mode="before")
    @classmethod
    def _operations_from_openapi(cls, data: Any) -> Any:
        pap = data.get("pap") if isinstance(data, Mapping) else None
        company = pap.get("company") if isinstance(pap, Mapping) else None
        if isinstance(company, Mapping) and "operations" in company:
            raise ValueError(
                "`pap.company.operations` are not written: they come from `openapi`, "
                "each operation that a person approves carrying `x-pap` (`action`, `tool`, `summary`)"
            )
        return data

    @field_validator("openapi")
    @classmethod
    def _an_openapi_document(cls, value: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        if value is None:
            return value
        from ..openapi import openapi_problems  # noqa: PLC0415

        problems = openapi_problems(value)
        if problems:
            raise ValueError("; ".join(problems))
        return value

    @model_validator(mode="after")
    def _pap_operations_of_its_openapi(self) -> "AgentSpec":
        operations = pap_operations(self.openapi)
        if not operations:
            return self
        company = self.pap.company
        if not company.enabled:
            raise ValueError(
                "`x-pap` operations are a company's: enable `pap.company`, or remove `x-pap` from `openapi`"
            )
        if "operations" not in company.extensions:
            raise ValueError(
                "operations are offered with the `operations` extension: add it to `pap.company.extensions`"
            )
        offered = set(company.scope_names())
        for operation in operations:
            scope = (operation_scope(self.openapi, operation.action) or "").strip()
            if scope and scope not in offered:
                raise ValueError(
                    f"the operation {operation.action!r} needs {scope!r}, a scope the company does not offer"
                )
        # Through the company's own checks: one action each, one tool each.
        company.operations = list(operations)
        AgentPapCompany.model_validate(
            company.model_dump(mode="json", by_alias=True)
            | {"operations": [operation.model_dump(mode="json") for operation in operations]}
        )
        return self

    @model_validator(mode="after")
    def _publishes_skills_it_has(self) -> "AgentSpec":
        if (
            self.pap is not None
            and self.pap.company.enabled
            and self.pap.company.publish_skills
            and not self.skills
        ):
            raise ValueError(
                "a company that publishes its skills to personal agents names skills to publish"
            )
        return self

    @model_validator(mode="after")
    def _holds_together(self) -> "AgentSpec":
        if not self.extends and (
            self.system_prompt_append.strip() or self.system_prompt_prepend.strip()
        ):
            raise ValueError(
                "`system_prompt_append` and `system_prompt_prepend` are said over the agent it extends: "
                "say `extends`, or write its `system_prompt`"
            )
        if self.enabled and self.unavailable_because.strip():
            raise ValueError(
                "an agent offered today is available: remove `unavailable_because`, or set `enabled: false`"
            )
        self._speaks_its_protocols()
        self._pairs_as_it_says()
        if self.kind is AgentKind.DECISION and self.decision is None:
            raise ValueError("a decision agent says what it decides, under `decision`")
        if self.kind is not AgentKind.DECISION and self.decision is not None:
            raise ValueError(
                f"a {self.kind.value} agent decides nothing: remove `decision`, or make it a decision"
            )
        page = self.interface.page
        if page is not None:
            if self.kind is not AgentKind.WIDGET:
                raise ValueError(
                    f"a page of inputs and outputs is a widget's: a {self.kind.value} agent has none, "
                    "remove `interface.page` or make it a widget"
                )
            # Its inputs and its settings are both on the page at /inputs/<name>.
            settings = set(((self.interface.settings or {}).get("properties") or {}).keys())
            shared = sorted(settings & set(page.inputs["properties"]))
            if shared:
                raise ValueError(
                    f"{', '.join(repr(name) for name in shared)} is both a setting and an input of its page: "
                    "name one otherwise"
                )
        if self.kind is AgentKind.WORKER:
            if not self.goal.strip():
                raise ValueError("a worker says its `goal`")
            if not self.triggers:
                raise ValueError("a worker says what starts its work, under `triggers`")
        if RecordItem.AUDIO in self.record.include:
            hosted = self.deployment.hosted
            if hosted is not None and hosted.visibility is Visibility.PUBLIC:
                raise ValueError(
                    "a public agent keeps no audio: remove `audio` from `record.include`, "
                    "or open it to fewer people"
                )
            if not self.voice.enabled or self.voice.input is VoiceInput.OFF:
                raise ValueError("an agent keeps audio only when it listens: turn `voice` on")
            # What was said aloud is kept 30 days at most —
            # as long as the record keeps it: its `keep_for`, or the Track's retention.
            days, keeper = self.record.retention_days, f"`record.keep_for` ({self.record.keep_for})"
            from ..tracks import get_track  # noqa: PLC0415 - tracks import agents

            track = get_track(self.checks.track) if self.checks.track.strip() else None
            if track is not None:
                days, keeper = track.retention_days, f"its Track {track.id} ({track.retain_for})"
            if days > AUDIO_KEPT_DAYS_AT_MOST:
                raise ValueError(
                    f"audio is kept {AUDIO_KEPT_DAYS_AT_MOST} days at most, and {keeper} keeps the record "
                    f"{days} days: keep it `{AUDIO_KEPT_DAYS_AT_MOST}_days` or less, or remove `audio` "
                    "from `record.include`"
                )
        servers = [_id_of(connection.server) for connection in self.mcp_servers]
        if len(set(servers)) != len(servers):
            raise ValueError("the agent connects to the same server twice")
        problems = self.interface.suggestion_problems(self.suggestions)
        if problems:
            raise ValueError(" ".join(problems))
        actions = [rule.action.lower() for rule in self.rules]
        if len(set(actions)) != len(actions):
            raise ValueError("two rules have the same action")
        # What its code declares is known by name: each name once.
        tools = [tool.name for tool in self.code_tools]
        if len(set(tools)) != len(tools):
            raise ValueError("two of its tools have the same name")
        catalogued = sorted(set(tools) & {_id_of(ref) for ref in self.backend_tools})
        if catalogued:
            raise ValueError(
                f"its tool {catalogued[0]!r} has the name of a backend tool it names: call one of them otherwise"
            )
        checks = [check.name for check in self.checks.code]
        if len(set(checks)) != len(checks):
            raise ValueError("two checks of its code have the same name")
        decided = [case.code for case in self.evals.cases if case.code]
        if len(set(decided)) != len(decided):
            raise ValueError("two tests are decided by the same function of its code")
        seen: Dict[str, str] = {}
        for rule in self.rules:
            for target in (_normal(item) for item in rule.targets):
                if target in seen:
                    raise ValueError(
                        f"the rules {seen[target]!r} and {rule.action!r} both apply to {target!r}: keep one"
                    )
                seen[target] = rule.action
        self._samples_hold_together()
        return self

    def _speaks_its_protocols(self) -> None:
        """Its protocols are the catalogue's, each once, none planned while it is offered; a block
        configuring a protocol it does not list is refused: `protocols` is the one place it is said."""
        from ..protocols import protocol_of_block, protocols_problems

        problems = protocols_problems(self.protocols, to_ship=self.enabled)
        configured = {
            "pap": bool(self.pap.connections) or self.pap.company.enabled,
            "pact": bool(self.pact.connections) or self.pact.business.enabled,
            "a2a": bool(self.a2a.extensions),
            "signed_fetch": bool(self.signed_fetch.sites),
        }
        for block, used in configured.items():
            protocol = protocol_of_block(block)
            if used and protocol.id not in self.protocols:
                problems.append(
                    f"Its `{block}` block configures {protocol.name}, which it does not list: "
                    f"add {protocol.id!r} to `protocols`."
                )
        # The `commerce` block configures UCP and ACP, by each merchant's protocol.
        for protocol_id in dict.fromkeys(
            merchant.protocol.value for merchant in self.commerce.merchants
        ):
            if protocol_id not in self.protocols:
                problems.append(
                    f"Its `commerce` block shops over {protocol_id.upper()}, which it does not list: "
                    f"add {protocol_id!r} to `protocols`."
                )
        problems += ui_choices_problems(
            [choice.model_dump(exclude_none=True) for choice in self.ui], to_ship=self.enabled
        )
        # The Composer button is every chat's unless the agent leaves it out: never both.
        if self.interface.composer_portal_disabled and any(
            choice.plugin == COMPOSER_PORTAL for choice in self.ui
        ):
            problems.append(
                f"It lists the UI plugin {COMPOSER_PORTAL!r} and leaves it out "
                "(`interface.composer_portal_disabled`): say one."
            )
        # The plugins manager's button is every agent's unless it leaves it out: never both.
        if self.interface.plugin_manager_disabled and any(
            choice.plugin == PLUGIN_MANAGER for choice in self.ui
        ):
            problems.append(
                f"It lists the UI plugin {PLUGIN_MANAGER!r} and leaves it out "
                "(`interface.plugin_manager_disabled`): say one."
            )
        if problems:
            raise ValueError(" ".join(problems))

    def _pairs_as_it_says(self) -> None:
        """One of a pair speaks PACT, as the business it answers as or the personal agent that asks it."""
        if self.pair is None:
            return
        if "pact" not in self.protocols:
            raise ValueError(
                f"one of the pair {self.pair.id!r} speaks PACT: add 'pact' to `protocols`"
            )
        if self.pair.role is PairRole.BUSINESS and not self.pact.business.scopes:
            raise ValueError(
                f"the business of the pair {self.pair.id!r} says what a person may let its partner do: "
                "`pact.business.scopes`"
            )
        if self.pair.role is PairRole.PERSONAL_AGENT and self.pact.business.enabled:
            raise ValueError(
                f"the personal agent of the pair {self.pair.id!r} does not answer as a business"
            )

    def _samples_hold_together(self) -> None:
        """What it is tried on is its own: its documents, its decision's criteria."""
        documents = [document.name for document in self.samples.documents]
        if len(set(documents)) != len(documents):
            raise ValueError("two sample documents have the same name")
        files = [document.file for document in self.samples.documents]
        if len(set(files)) != len(files):
            raise ValueError("two sample documents are given as the same file")
        foreign = [name for name in documents if name not in self.contents]
        if foreign:
            raise ValueError(f"the sample document {foreign[0]!r} is not one of its `contents`")
        alternatives = self.samples.alternatives
        if not alternatives:
            return
        if self.decision is None:
            raise ValueError(
                f"a {self.kind.value} agent decides nothing: sample alternatives are a decision's"
            )
        if len(alternatives) < 2:
            raise ValueError("a decision is tried on two sample alternatives at least")
        names = [alternative.name.strip().lower() for alternative in alternatives]
        if any(not name for name in names) or len(set(names)) != len(names):
            raise ValueError("every sample alternative has a name of its own")
        metrics = {
            criterion.name
            for criterion in self.decision.criteria
            if criterion.kind is CriterionKind.METRIC
        }
        weighted = {
            criterion.name
            for criterion in self.decision.criteria
            if criterion.kind is CriterionKind.METRIC and criterion.weight > 0
        }
        for alternative in alternatives:
            if not alternative.evidence.strip():
                raise ValueError(
                    f"say what is known about the sample alternative {alternative.name!r}"
                )
            unknown = sorted(set(alternative.metrics) - metrics)
            if unknown:
                raise ValueError(
                    f"{unknown[0]!r} is no metric criterion of the decision ({alternative.name!r})"
                )
            missing = sorted(weighted - set(alternative.metrics))
            if missing:
                raise ValueError(
                    f"the sample alternative {alternative.name!r} says nothing of {missing[0]!r}"
                )

    @property
    def layout(self) -> Layout:
        """How it is laid out: what it says, or its kind's own."""
        return self.interface.layout or DEFAULT_LAYOUTS[self.kind]

    def translated(self, preferred: Sequence[str]) -> "AgentSpec":
        """The agent as a person who prefers these languages reads it:
        its name, description and interface in the first of them it is translated
        into, else in its own words: its welcome message and its suggestions too.
        What it does — its prompt, rules, ids — is the same.
        """
        interface = self.interface.translated(preferred)
        if interface is self.interface:
            return self
        words = self.interface.translations[interface.language]
        return self.model_copy(
            update={
                "name": words.name or self.name,
                "description": words.description or self.description,
                "welcome_message": words.welcome_message or self.welcome_message,
                "suggestions": [translated_suggestion(item, words) for item in self.suggestions],
                "interface": interface,
            }
        )

    @property
    def offered(self) -> bool:
        """Whether the pickers offer it: it is enabled and listed (of the agent flat, `resolve_agent`)."""
        return self.enabled and self.listed

    def suggestions_for(self, profile_id: Optional[str] = None) -> List[AgentSuggestion]:
        """The suggestions offered: the profile's, else the agent's."""
        profile = self.interface.profile_choice(profile_id)
        return (
            list(profile.suggestions)
            if profile is not None and profile.suggestions
            else list(self.suggestions)
        )

    def tool(self, name: str) -> Optional[AgentCodeTool]:
        """Its own tool of that name, or None."""
        for tool in self.code_tools:
            if tool.name == name:
                return tool
        return None

    def connection(self, server: str) -> Optional[AgentConnection]:
        """Its connection to a server (an entry of its `mcp_servers`), or None."""
        wanted = _id_of(server)
        for connection in self.mcp_servers:
            if _id_of(connection.server) == wanted:
                return connection
        return None


def _id_of(ref: str) -> str:
    """The id of a reference, `id` or `id:version`."""
    base, _, version = str(ref).rpartition(":")
    return base if base and "." in version else str(ref)


# --- what a rule decides ----------------------------------------------------------------

#: What an agent does about a class of action no rule of its own covers.
#: Reading needs no rule. Anything that acts waits for a person: never `do_it`.
DEFAULT_BEHAVIOURS = {
    ActionClass.READ: Behaviour.DO_IT,
    ActionClass.WRITE: Behaviour.ASK_FIRST,
    ActionClass.SEND: Behaviour.ASK_FIRST,
    ActionClass.BUY: Behaviour.ASK_FIRST,
    ActionClass.DELETE: Behaviour.ASK_FIRST,
    ActionClass.PUBLISH: Behaviour.ASK_FIRST,
}


def _normal(target: str) -> str:
    """What a rule applies to, versions aside: `send`, `server.tool`, or a tool id."""
    if target in _CLASS_NAMES:
        return target
    server, name = split_ref(target)
    return f"{_id_of(server)}.{name}" if server is not None else name


def behaviour_for(
    agent: AgentSpec,
    tool: str,
    *,
    arguments: Optional[Mapping[str, Any]] = None,
    classes: Optional[Sequence[ActionClass]] = None,
) -> Behaviour:
    """What an agent does when its model calls a tool.

    ``tool`` is ``server.tool`` for a tool of an MCP server, the id of a
    tool of the catalogue, or the name of one of its own tools.
    Its classes are the catalogue's — or, for its own, what it says it
    ``does`` — unless given.
    What a tool does can depend on what it is asked: with the ``arguments``
    of the call, the decision is for that call; without them, for the worst
    the tool can do.

    In order:

    1. a tool of a server the agent is not connected to, or that its
       connection leaves out (``only``), is left to the person: an
       agent reaches nothing it does not name;
    2. a tool that can act, on a connection that only reads, is left to the person;
    3. a rule that names the tool decides what the tool does of its own — and
       what the arguments make it do *besides* is still decided by its class:
       *label a message: do it* does not become *trash it: do it*;
    4. a tool nobody classed is left to the person: unknown is the most restricted;
    5. otherwise each of its classes is decided by the rule on that class, or
       by :data:`DEFAULT_BEHAVIOURS`, and the most restricted wins.
    """
    server, name = split_ref(tool)
    # Its own tool does what it says it does.
    own_tool = agent.tool(name) if server is None and classes is None else None
    if own_tool is not None:
        classes = own_tool.does
    if classes is not None:
        own, besides, possible = tuple(classes), (), tuple(classes)
    else:
        possible = classes_of(tool)
        own = classes_of(tool, {})
        now = possible if arguments is None else classes_of(tool, arguments)
        besides = tuple(item for item in now if item not in own)
    if server is not None:
        connection = agent.connection(server)
        if connection is None or not connection.reaches(name):
            return Behaviour.LEAVE_TO_ME
        if connection.access is Access.READ and any(
            item is not ActionClass.READ for item in possible
        ):
            return Behaviour.LEAVE_TO_ME
    by_class = {item: rule.behaviour for rule in agent.rules for item in rule.classes}

    def decided(items: Sequence[ActionClass]) -> List[Behaviour]:
        return [by_class.get(item, DEFAULT_BEHAVIOURS[item]) for item in items]

    wanted = f"{_id_of(server)}.{name}" if server is not None else name
    for rule in agent.rules:
        if any(_normal(named) == wanted for named in rule.tools):
            return strictest([rule.behaviour, *decided(besides)])
    if not own and not besides:
        return Behaviour.LEAVE_TO_ME
    return strictest(decided((*own, *besides)))


# --- the catalogues it draws from ---------------------------------------------------

_CATALOGUES: Dict[str, Dict[str, Dict[str, Any]]] = {}


def _catalogue(name: str) -> Dict[str, Dict[str, Any]]:
    """One of this package's catalogues, as plain data by id, read once."""
    if name not in _CATALOGUES:
        specs: Dict[str, Dict[str, Any]] = {}
        folder = _ROOT / name
        if folder.is_dir():
            for path in sorted(folder.rglob("*.yaml")):
                data = yaml.safe_load(path.read_text()) or {}
                if data.get("id"):
                    specs[str(data["id"])] = data
        _CATALOGUES[name] = specs
    return _CATALOGUES[name]


def output_media_types() -> List[str]:
    """Every media type the outputs catalogue gives (its `mime_types`), each once.

    What an agent's `interface.outputs` may name.
    """
    found: List[str] = []
    for spec in _catalogue("outputs").values():
        for media_type in spec.get("mime_types") or []:
            if media_type not in found:
                found.append(str(media_type))
    return found


def _is_off(spec: Mapping[str, Any]) -> bool:
    """Whether a spec of the catalogue says it is not offered today."""
    return spec.get("enabled") is False or spec.get("available") is False


def _refs(agent: AgentSpec) -> List[Tuple[str, str, str]]:
    """Every reference an agent makes: (what it is, the catalogue, the reference)."""
    refs: List[Tuple[str, str, str]] = []
    refs += [("Frame", "frames", ref) for ref in agent.context]
    refs += [("fragment", "fragments", ref) for ref in agent.includes]
    refs += [("MCP server", "mcp-servers", connection.server) for connection in agent.mcp_servers]
    refs += [("skill", "skills", ref) for ref in agent.skills]
    refs += [("backend tool", "backend-tools", ref) for ref in agent.backend_tools]
    refs += [("frontend tool", "frontend-tools", ref) for ref in agent.frontend_tools]
    refs += [("Guard", "guards", ref) for ref in agent.checks.guards]
    refs += [("Gate", "gates", ref) for ref in agent.checks.gates]
    if agent.checks.track:
        refs.append(("Track", "tracks", agent.checks.track))
    if agent.memory:
        refs.append(("memory", "memory", agent.memory))
    if agent.decider:
        refs.append(("decisions spec", "decisions", agent.decider))
    if agent.identity:
        refs.append(("Identity", "identities", agent.identity))
    refs += [("notification", "notifications", ref) for ref in agent.notifications]
    return refs


def _parents() -> Dict[str, Dict[str, Any]]:
    """What an agent may extend, as plain data by id: the agents of the catalogue, as written."""
    return _catalogue("agents")


def parent_of(agent: AgentSpec) -> Optional[Dict[str, Any]]:
    """The agent an agent extends, flat, as plain data; None when it extends none. One
    renamed since is the agent it is now (`current_agent_ref`).

    Raises
    ------
    AgentError
        When it extends an agent the catalogue does not have, under its id now or a former one.
    """
    if not agent.extends:
        return None
    parent = _parents()[_id_of(current_agent_ref(agent.extends))]
    if parent.get("extends") or parent.get("includes"):
        return resolve_spec(parent, _parents(), _catalogue("fragments"))
    return parent


def written(agent: AgentSpec) -> Dict[str, Any]:
    """What an agent's document says, as plain data: what was given, its resets as `null`."""
    data = agent.model_dump(mode="json", by_alias=True, exclude_unset=True)
    data.setdefault("schema", agent.schema_)
    for key in agent.resets:
        data[key] = None
    return _with_directives(data, agent.directives)


def resolve_agent(agent: Union[AgentSpec, Mapping[str, Any], str]) -> AgentSpec:
    """An agent, flat: what it says over the agent it `extends`, and over the
    fragments it `includes` (`agentspecs.compose.resolve_spec`): lists add, mappings merge,
    scalars override, an explicit `null` resets; its `system_prompt_append` said after the
    system prompt it extends. An agent that extends and includes nothing is itself.

    Raises
    ------
    AgentError
        When it extends or includes what the catalogue does not have, or the chain cannot be
        resolved; or, by id, when there is no such agent.
    """
    if isinstance(agent, str):
        found = get_agent(agent)
        if found is None:
            raise AgentError(f"There is no agent named {agent!r}.")
        agent = found
    spec = agent if isinstance(agent, AgentSpec) else parse_agent(agent)
    if not spec.extends and not spec.includes:
        return spec
    data = written(spec) if isinstance(agent, AgentSpec) else dict(agent)
    if data.get("extends"):
        # A stored spec may name an agent by a former id: the agent it is now.
        try:
            data["extends"] = current_agent_ref(str(data["extends"]))
        except AgentError as error:
            raise AgentError(f"{spec.id} extends {data['extends']}: {error}") from None
    try:
        flat = resolve_spec(data, _parents(), _catalogue("fragments"))
    except CompositionError as error:
        raise AgentError(f"{spec.id}: {error}") from None
    flat.pop("extends", None)
    flat.pop("includes", None)
    return parse_agent(flat)


def component_named(name: str) -> Optional[Dict[str, Any]]:
    """The component a layout names, from the catalogs of the UI
    plugins (`ui/*.yaml`, `components`), by the name a surface gives it. None
    when no UI plugin renders it."""
    for plugin in _catalogue("ui").values():
        for component in plugin.get("components") or []:
            if component["id"] == name:
                return component
    return None


def form_problems(node: Mapping[str, Any]) -> List[str]:
    """What stops a Form block from asking, in sentences.

    A form is what an agent asks of a person — a quote's parameters, an
    approval's reason — as the JSON Schema of its fields: an object whose
    fields are named, each required one among them, so that the page draws it
    and the runtime checks what it receives against the same schema. An
    agent's settings are one such form (``interface.settings``, checked
    as the form ``'settings'``): what a run is given, and a deployment set.
    """
    said = f"The form {node['id']!r}"
    schema = node.get("schema")
    if not isinstance(schema, Mapping):
        return [f"{said} has no fields: its schema is the JSON Schema of what it asks."]
    if (
        schema.get("type") != "object"
        or not isinstance(schema.get("properties"), Mapping)
        or not schema["properties"]
    ):
        return [f"{said} asks for no named field: its schema is an object with properties."]
    problems = []
    for name, field in schema["properties"].items():
        if not isinstance(field, Mapping):
            problems.append(f"{said}'s field {name!r} is not a schema.")
    missing = [name for name in schema.get("required") or [] if name not in schema["properties"]]
    if missing:
        problems.append(
            f"{said} requires {', '.join(repr(name) for name in missing)}, which it does not ask."
        )
    if node.get("ui") is not None:
        problems += form_ui_problems(said, schema, node["ui"])
    return problems


def agent_problems(
    agent: AgentSpec, organization_frames: Optional[Sequence[str]] = None
) -> List[str]:
    """What stops an agent from being used, in sentences; empty when nothing does.

    Every reference resolves, every rule applies to something the agent
    can reach, and what it asks of the catalogue's Gates is run by its Guards.

    A context of an organization's own (``org-…``) is not the
    catalogue's: it resolves among ``organization_frames``, the ids of the
    organization the agent belongs to, and is refused when they are not
    known — no organization was said.
    """
    from ..frames import is_organization_frame

    problems: List[str] = []
    if agent.extends and _id_of(agent.extends) not in _parents():
        return [f"There is no agent named {agent.extends!r} for it to extend."]
    if agent.extends or agent.includes:
        # What it is checked as is what it runs as: flat, over what it extends.
        try:
            agent = resolve_agent(agent)
        except (AgentError, ValueError) as error:
            return [str(error)]
    for what, catalogue, ref in _refs(agent):
        if catalogue == "frames" and is_organization_frame(ref):
            if organization_frames is None:
                problems.append(
                    f"{ref!r} is a context of an organization's own: "
                    "it is checked with the organization the agent belongs to, which was not said."
                )
            elif _id_of(ref) not in organization_frames:
                problems.append(f"Its organization has no context named {ref!r}.")
        elif _id_of(ref) not in _catalogue(catalogue):
            problems.append(f"There is no {what} named {ref!r}.")
    from ..models import get_model

    if agent.model and get_model(agent.model) is None:
        problems.append(f"There is no model named {agent.model!r}.")
    # The model a mode runs on is the catalogue's.
    for mode in agent.interface.modes:
        for option in mode.options:
            if option.model and get_model(option.model) is None:
                problems.append(
                    f"The mode {mode.id!r} runs {option.id!r} on {option.model!r}, which is no model."
                )
    for profile in agent.interface.profiles:
        if profile.model and get_model(profile.model) is None:
            problems.append(
                f"The profile {profile.id!r} runs on {profile.model!r}, which is no model."
            )
    if agent.decision is not None and agent.decision.decision_model:
        decider = get_model(agent.decision.decision_model)
        if decider is None:
            problems.append(
                f"There is no model named {agent.decision.decision_model!r} to decide with."
            )
        elif "decisions" not in decider.capabilities:
            problems.append(
                f"The model {agent.decision.decision_model!r} does not answer typed decisions."
            )
    # Its voice is one of the catalogue's, and speaks its language.
    voice = agent.voice
    if voice.enabled and voice.output is not VoiceOutput.OFF and voice.voice:
        from ..speech import voice_problems

        problems.extend(voice_problems(voice.voice, voice.language))
    # Its outputs are formats the outputs catalogue gives.
    known = output_media_types()
    for output in agent.interface.outputs:
        if output not in known:
            problems.append(
                f"Its output {output!r} is no format of the outputs catalogue: "
                f"{', '.join(sorted(known))}."
            )
    # The components it may use, and the ones its surface uses, are the catalog's.
    # Its own components are of the catalog for it alone.
    own = agent.interface.custom_component
    for name in agent.interface.components:
        if component_named(name) is None and own(name) is None:
            problems.append(f"There is no component named {name!r} in the catalog.")
    if agent.interface.surface is not None:
        for node in agent.interface.surface.components:
            custom = own(str(node["component"]))
            if custom is not None:
                skip = {*CUSTOM_RESERVED_NAMES, *custom.shows, *custom.sends}
                given = {key: value for key, value in node.items() if key not in skip}
                bound = [
                    key
                    for key, value in given.items()
                    if isinstance(value, Mapping) and "path" in value
                ]
                refused = custom_props_refused(custom, given, bound)
                if refused:
                    problems.append(
                        f"The surface's {node['id']!r} is a {custom.name} its schema refuses: {'; '.join(refused)}."
                    )
            elif component_named(str(node["component"])) is None:
                problems.append(
                    f"The surface's {node['id']!r} is a {node['component']!r}, which the catalog does not have."
                )
            elif node["component"] == "Form":
                problems += form_problems(node)
        # A `chat` layout is the conversation alone: a page composed for it is not drawn.
        if (
            agent.kind is not AgentKind.DECISION
            and agent.layout is Layout.CHAT
            and agent.interface.surface.components
        ):
            problems.append(
                "Its page is composed but its layout is chat, the conversation alone: "
                "choose page or split to show it."
            )
    run = {_id_of(guard) for guard in agent.checks.guards}
    for ref in agent.checks.gates:
        gate = _catalogue("gates").get(_id_of(ref))
        for guard in (gate or {}).get("guards") or []:
            if _id_of(guard) not in run:
                problems.append(
                    f"The Gate {ref!r} reads the Guard {guard!r}, which the agent does not run: "
                    "add it under `checks.guards`."
                )
    host = agent.deployment.embedded.host if agent.deployment.embedded else None
    host_tools = host.tools if host else []
    for rule in agent.rules:
        for tool in rule.tools:
            server, name = split_ref(tool)
            if server is None:
                if tool in host_tools or agent.tool(tool) is not None:
                    continue
                if _id_of(name) not in _catalogue("backend-tools"):
                    problems.append(
                        f"The rule {rule.action!r} names the tool {tool!r}, which the catalogue does not have."
                    )
            elif agent.connection(server) is None:
                problems.append(
                    f"The rule {rule.action!r} names {tool!r}, and the agent is not connected to {server!r}."
                )
            elif not agent.connection(server).reaches(name):  # type: ignore[union-attr]
                problems.append(
                    f"The rule {rule.action!r} names {tool!r}, which the connection to {server!r} leaves out (`only`)."
                )
    # What the host page offers is decided by a rule that names it.
    named = {tool for rule in agent.rules for tool in rule.tools}
    for tool in host_tools:
        if tool not in named:
            problems.append(
                f"No rule names {tool!r}, which the host page offers it: "
                "it is left to the person until a rule decides it."
            )
    for connection in agent.mcp_servers:
        if connection.access is Access.READ:
            continue
        spec = _catalogue("mcp-servers").get(_id_of(connection.server))
        if spec is not None and not (spec.get("actions") or {}).get("tools"):
            problems.append(
                f"The agent may write through {connection.server!r}, whose tools nobody has classed: "
                "every one of them is left to the person until they are."
            )
    return problems


def agent_setup(agent: AgentSpec) -> List[str]:
    """What an agent names that is not offered today, in sentences.

    Not a mistake in the spec: something to set up before it runs — an agent
    or a server that is disabled, a notification that is not available.
    """
    setup: List[str] = []
    parent = _parents().get(_id_of(agent.extends)) if agent.extends else None
    if parent is not None and _is_off(parent):
        setup.append(f"The agent {agent.extends!r} it extends is not enabled.")
    for what, catalogue, ref in _refs(agent):
        spec = _catalogue(catalogue).get(_id_of(ref))
        if spec is not None and _is_off(spec):
            setup.append(f"The {what} {ref!r} is not enabled.")
    return setup


def tool_behaviours(agent: AgentSpec) -> Dict[str, Behaviour]:
    """What the agent does about every classed tool of the servers it connects to.

    For each tool in its plain use — no argument that makes it do more; see
    :func:`tool_escalations` for those. A server that classes its tools by a
    pattern (``generate_*``) is reported by that pattern: the names it stands
    for are only known at run time, and each is decided then.
    """
    behaviours: Dict[str, Behaviour] = {}
    for connection in agent.mcp_servers:
        identity = _id_of(connection.server)
        spec = _catalogue("mcp-servers").get(identity) or {}
        for name, value in ((spec.get("actions") or {}).get("tools") or {}).items():
            ref = f"{identity}.{name}"
            if is_pattern(name):
                found = classes_from(value.get("class") if isinstance(value, dict) else value)
                behaviours[ref] = (
                    Behaviour.LEAVE_TO_ME
                    if connection.access is Access.READ
                    and any(item is not ActionClass.READ for item in found)
                    else _by_classes(agent, found)
                )
            else:
                behaviours[ref] = behaviour_for(agent, ref, arguments={})
    return behaviours


def _by_classes(agent: AgentSpec, found: Sequence[ActionClass]) -> Behaviour:
    """What the rules on classes decide for a tool of these classes."""
    if not found:
        return Behaviour.LEAVE_TO_ME
    by_class = {item: rule.behaviour for rule in agent.rules for item in rule.classes}
    return strictest([by_class.get(item, DEFAULT_BEHAVIOURS[item]) for item in found])


def tool_escalations(agent: AgentSpec) -> Dict[str, List[Dict[str, Any]]]:
    """Where what a tool is asked changes what the agent does about it.

    By tool: each condition that makes it do more than its plain use, and
    what the agent does then — *labels a message: do it; when the label
    is TRASH: left to the person*. Only the conditions that change the
    decision are listed.
    """
    escalations: Dict[str, List[Dict[str, Any]]] = {}
    for connection in agent.mcp_servers:
        identity = _id_of(connection.server)
        spec = _catalogue("mcp-servers").get(identity) or {}
        for name in (spec.get("actions") or {}).get("tools") or {}:
            if is_pattern(name):
                continue
            ref = f"{identity}.{name}"
            plain = behaviour_for(agent, ref, arguments={})
            for condition in server_tool_conditions(spec, name):
                values = condition.includes or condition.equals
                arguments = {condition.argument: [values[0]] if condition.includes else values[0]}
                then = behaviour_for(agent, ref, arguments=arguments)
                if then is not plain:
                    escalations.setdefault(ref, []).append(
                        {**condition.as_data(), "behaviour": then.value}
                    )
    return escalations


# --- reading, and the schema ------------------------------------------------------------


def parse_agent(data: Mapping[str, Any]) -> AgentSpec:
    """An agent from plain data; what is wrong is said in sentences."""
    try:
        return AgentSpec(**dict(data))
    except ValidationError as error:
        raise AgentError(_sentences(error, str(data.get("id", "the agent")))) from None
    except ActionError as error:
        raise AgentError(str(error)) from None


def _sentences(error: ValidationError, identity: str) -> str:
    """A validation error as sentences a person can act on."""
    lines = []
    for issue in error.errors():
        where = (
            ".".join(str(part) for part in issue["loc"])
            .replace("schema_", "schema")
            .replace("acts_as", "as")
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


def load_agent(path: Path) -> AgentSpec:
    """An agent from a YAML file; its ``openapi``, when a path, read relative to it."""
    data = yaml.safe_load(Path(path).read_text()) or {}
    if isinstance(data.get("openapi"), str):
        document = (Path(path).parent / data["openapi"]).resolve()
        if not document.is_file():
            raise AgentError(
                f"{data.get('id', path)}: openapi names {data['openapi']!r}, which is not a file beside it"
            )
        data = {**data, "openapi": yaml.safe_load(document.read_text())}
    return parse_agent(data)


def load_raw_agents(directory: Optional[Path] = None) -> Dict[str, Dict[str, Any]]:
    """Every agent YAML of a directory as plain data, by id; the file is named for the id."""
    raw: Dict[str, Dict[str, Any]] = {}
    for path in sorted((directory or Path(__file__).parent).glob("*.yaml")):
        data = yaml.safe_load(path.read_text()) or {}
        if data.get("id") != path.stem:
            raise AgentError(
                f"{path.name}: the file is named for id {path.stem!r}, the spec says {data.get('id')!r}"
            )
        raw[path.stem] = data
    return raw


def press_problems(agent: AgentSpec) -> List[str]:
    """What its tests press that its code does not declare, in sentences:
    each press an action of ``interface.actions``, with
    the fields its payload takes. Asked of a whole Agentspec — one built from
    its code, or the catalogue's — not of one its code is still declaring.
    """
    declared = {action.name: action for action in agent.interface.actions}
    problems: List[str] = []
    for case in agent.evals.cases:
        for turn in case.turns:
            if not turn.press.strip():
                continue
            action = declared.get(turn.press)
            if action is None:
                problems.append(
                    f"A test presses {turn.press!r}, which its code declares no action for "
                    "(`interface.actions`, `@app.action`)."
                )
                continue
            refused = action.payload_refused(turn.payload)
            if refused:
                problems.append(
                    f"A test presses {turn.press!r} with what it does not take: {refused}."
                )
    return problems


def ui_of(agent: AgentSpec) -> List[Dict[str, str]]:
    """The UI plugins an agent is drawn with, by what its spec says (:func:`ui_for`)."""
    return ui_for(
        agent.kind,
        agent.layout,
        agent.interface.outputs,
        signs_in=bool(agent.pap.connections),
        own_components=bool(agent.interface.custom_components),
    )


def load_agents(directory: Optional[Path] = None) -> Dict[str, AgentSpec]:
    """Every agent of a directory, as written, validated: each checked as it runs, flat over
    what it extends (`agent_problems`, `press_problems`)."""
    agents: Dict[str, AgentSpec] = {}
    for identity, data in load_raw_agents(directory).items():
        agent = parse_agent(data)
        problems = agent_problems(agent)
        if not problems:
            problems = press_problems(resolve_agent(agent))
        if problems:
            raise AgentError(f"{identity}: " + " ".join(problems))
        agents[identity] = agent
    return agents


def dump_agent(agent: AgentSpec) -> Dict[str, Any]:
    """An agent as the plain data its file holds.

    The spec's own keys, in the order the spec declares them, `schema`
    first; nothing written that is at its default — the layout of its kind
    included, since it says nothing its kind does not. Where the spec does
    not declare the keys — a scenario's weights, a component of a surface —
    they are written in alphabetical order, a component's `id` and what it
    is first. The same agent always writes the same document, whatever
    order it was read in.
    """
    data = json.loads(agent.model_dump_json(by_alias=True, exclude_defaults=True))
    if agent.extends:
        # Said over what it extends, a value at its default still says something:
        # `enabled: true` over an agent that is not enabled.
        said = agent.model_dump(mode="json", by_alias=True, exclude_unset=True)
        order = [field.alias or name for name, field in AgentSpec.model_fields.items()]
        data = {
            key: data.get(key, said.get(key))
            for key in sorted(
                {*data, *said}, key=lambda key: order.index(key) if key in order else len(order)
            )
        }
    # A server at its defaults is written as its ref alone.
    data["mcp_servers"] = [
        entry["server"] if isinstance(entry, dict) and set(entry) == {"server"} else entry
        for entry in data.get("mcp_servers") or []
    ]
    if not data["mcp_servers"]:
        del data["mcp_servers"]
    # One target is written alone when it is a class of action, as a person would.
    for rule in data.get("rules") or []:
        targets = rule["applies_to"]
        if isinstance(targets, list) and len(targets) == 1 and targets[0] in _CLASS_NAMES:
            rule["applies_to"] = targets[0]
    interface = data.get("interface") or {}
    if interface.get("layout") == DEFAULT_LAYOUTS[agent.kind].value:
        del interface["layout"]
        if not interface:
            del data["interface"]
    # What the spec does not declare the keys of is written in one order too.
    surface = interface.get("surface") or {}
    if "components" in surface:
        surface["components"] = [_component(component) for component in surface["components"]]
    for scenario in (data.get("decision") or {}).get("scenarios") or []:
        if "weights" in scenario:
            scenario["weights"] = _sorted(scenario["weights"])
    if agent.resets:
        # Said `null`, written `null`, where the spec declares it.
        order = [field.alias or name for name, field in AgentSpec.model_fields.items()]
        data = {
            key: (None if key in agent.resets else data[key])
            for key in sorted(
                {*data, *agent.resets},
                key=lambda key: order.index(key) if key in order else len(order),
            )
        }
    data = _with_directives(data, agent.directives)
    order = [field.alias or name for name, field in AgentSpec.model_fields.items()]
    data = {
        key: data[key]
        for key in sorted(data, key=lambda key: order.index(key) if key in order else len(order))
    }
    return {
        "schema": agent.schema_,
        **{key: value for key, value in data.items() if key != "schema"},
    }


def _sorted(value: Any) -> Any:
    """A value with the keys of every mapping in it in alphabetical order."""
    if isinstance(value, dict):
        return {key: _sorted(value[key]) for key in sorted(value)}
    if isinstance(value, list):
        return [_sorted(item) for item in value]
    return value


def _component(component: Mapping[str, Any]) -> Dict[str, Any]:
    """A component of a surface as it is written: its `id`, what it is, then the rest in alphabetical order."""
    rest = {key: value for key, value in component.items() if key not in ("id", "component")}
    return {"id": component.get("id"), "component": component.get("component"), **_sorted(rest)}


def json_schema() -> Dict[str, Any]:
    """The JSON Schema of the Agentspec, for editors and for validation outside Python."""
    schema = AgentSpec.model_json_schema(by_alias=True)
    # A validator outside Python refuses another version, as `parse_agent` does.
    schema["properties"]["schema"] = {
        "description": "The version of the spec itself",
        "title": "Schema",
        **({"const": AGENT_SCHEMA} if len(KNOWN_SCHEMAS) == 1 else {"enum": list(KNOWN_SCHEMAS)}),
        "default": AGENT_SCHEMA,
    }
    # A server is written as its ref alone, or as a connection.
    schema["properties"]["mcp_servers"]["items"] = {
        "anyOf": [{"type": "string"}, schema["properties"]["mcp_servers"]["items"]]
    }
    schema["$schema"] = "https://json-schema.org/draft/2020-12/schema"
    schema["$id"] = f"https://agentspecs.datalayer.tech/schemas/{AGENT_SCHEMA}.json"
    schema["title"] = "Agentspec"
    return schema


#: Where the published JSON Schema is kept, beside the specs.
SCHEMA_PATH = Path(__file__).parent / "agentspec.schema.json"


def schema_text() -> str:
    """The JSON Schema as it is written to :data:`SCHEMA_PATH`."""
    return json.dumps(json_schema(), indent=2, sort_keys=True) + "\n"


#: The id map agent_runtimes.migrations reads (`renamed_ids`).
RENAMED_IDS_PATH = Path(__file__).parent / "renamed_from_apps.json"


def renamed_ids() -> Dict[str, Dict[str, Dict[str, Any]]]:
    """The id map of `renamed_from_apps.json`, `apps` and `cogs`."""
    data = json.loads(RENAMED_IDS_PATH.read_text())
    return {"apps": data["apps"], "cogs": data["cogs"]}


def renamed_agents() -> Dict[str, Dict[str, Any]]:
    """Each former agent id the catalogue no longer has, and the agent it is now
    (`{id, version}`): its retired applications and Cogs (`renamed_from_apps.json`)."""
    if _RENAMED_AGENTS:
        return _RENAMED_AGENTS
    ids = renamed_ids()
    catalogue = _parents()
    _RENAMED_AGENTS.update(
        {
            old: {"id": new["id"], "version": new["version"]}
            for old, new in {**ids["apps"], **ids["cogs"]}.items()
            if old not in catalogue and new["id"] in catalogue
        }
    )
    return _RENAMED_AGENTS


#: `renamed_agents`, read once.
_RENAMED_AGENTS: Dict[str, Dict[str, Any]] = {}


def current_agent_ref(ref: str) -> str:
    """An agent reference (`id` or `id:version`) as the catalogue knows it now.

    An agent of the catalogue is itself, as given. A former id (one of
    `renamed_from_apps.json`) is the agent it is now, at the version the map
    names (`cog-crawler:0.0.9` is `crawler:0.0.1`). Every place that resolves
    an agent by id — `extends`, a deployment's spec — reads it through this,
    so a stored spec naming a former id still resolves.

    Raises
    ------
    AgentError
        For an id that is neither the catalogue's nor a former one: refused,
        never read as some default.
    """
    identity = _id_of(ref)
    if identity in _parents():
        return str(ref)
    renamed = renamed_agents().get(identity)
    if renamed is not None:
        return f"{renamed['id']}:{renamed['version']}"
    raise AgentError(
        f"There is no agent {identity!r}: the catalogue does not have it, and it is "
        "not a former id of one (renamed_from_apps.json)."
    )


#: Every agent of the catalogue, by id.
AGENT_CATALOGUE: Dict[str, AgentSpec] = load_agents()


def get_agent(agent_id: str) -> Optional[AgentSpec]:
    """An agent as it is written, by `id` or `id:version`, or None (`resolve_agent`: flat).
    A former id (`renamed_from_apps.json`) is the agent it is now (`current_agent_ref`)."""
    identity = _id_of(agent_id)
    if identity not in AGENT_CATALOGUE and identity in renamed_agents():
        identity = renamed_agents()[identity]["id"]
    return AGENT_CATALOGUE.get(identity)


def list_agents(kind: Optional[AgentKind] = None) -> List[AgentSpec]:
    """Every agent, or those of a kind."""
    return [agent for agent in AGENT_CATALOGUE.values() if kind is None or agent.kind is kind]


__all__ = [
    "A2UI_OUTPUT",
    "Accent",
    "Access",
    "ActsAs",
    "AGENT_CATALOGUE",
    "agent_problems",
    "AGENT_SCHEMA",
    "agent_setup",
    "AgentA2A",
    "AgentA2AExtension",
    "AgentAction",
    "AgentChecks",
    "AgentCodeCheck",
    "AgentCodeTool",
    "AgentCommand",
    "AgentComputer",
    "AgentConnection",
    "AgentCriterion",
    "AgentCustomComponent",
    "AgentDecision",
    "AgentDeployment",
    "AgentError",
    "AgentEvals",
    "AgentEvalSuite",
    "AgentFieldTranslation",
    "AgentInterface",
    "AgentKind",
    "AgentMode",
    "AgentModeOption",
    "AgentModeTranslation",
    "AgentOptional",
    "AgentOptionTranslation",
    "AgentPage",
    "AgentPageOutput",
    "AgentPermissions",
    "AgentProfile",
    "AgentProfileTranslation",
    "AgentRecord",
    "AgentRepository",
    "AgentRule",
    "AgentSampleAlternative",
    "AgentSampleDocument",
    "AgentSamples",
    "AgentScenario",
    "AgentSpaceGrant",
    "AgentSpec",
    "AgentSuggestion",
    "AgentSuggestionTranslation",
    "AgentSurface",
    "AgentTestCase",
    "AgentTestFile",
    "AgentTestTurn",
    "AgentTheme",
    "AgentTranslation",
    "AgentTrigger",
    "AgentUploadKind",
    "AgentUploads",
    "AgentVoice",
    "ASSISTANT_AVATAR_ID",
    "AVATAR_MODEL_URL",
    "AvatarKind",
    "BalloonDisplay",
    "Behaviour",
    "behaviour_for",
    "CheckStage",
    "CODE_NAME",
    "command_prompt",
    "COMPOSER_PORTAL",
    "CriterionKind",
    "CUSTOM_COMPONENT_NAME",
    "custom_props_refused",
    "DEFAULT_AVATAR_MODEL_URL",
    "DEFAULT_BEHAVIOURS",
    "DEFAULT_LAYOUTS",
    "DEFAULT_READY_AT",
    "dump_agent",
    "EmbeddedDeployment",
    "EmbedMode",
    "form_problems",
    "form_ui_problems",
    "FORM_WIDGETS",
    "get_agent",
    "HOST_USER_TOKEN_ALGORITHM",
    "HOST_USER_TOKEN_MAX_SECONDS",
    "HostedDeployment",
    "HostUser",
    "json_schema",
    "kept_record",
    "KeptRecord",
    "KNOWN_SCHEMAS",
    "LANGUAGE_TAG",
    "Layout",
    "list_agents",
    "load_agent",
    "load_agents",
    "load_raw_agents",
    "MAX_UPLOAD_MB",
    "MEDIA_TYPE",
    "Model3DAvatar",
    "operation_scope",
    "output_media_types",
    "PAGE_OUTPUT_COMPONENTS",
    "pap_operations",
    "parent_of",
    "parse_agent",
    "pick_language",
    "PLUGIN_MANAGER",
    "press_problems",
    "RecordItem",
    "RENAMED_IDS_PATH",
    "renamed_ids",
    "renamed_agents",
    "current_agent_ref",
    "resolve_agent",
    "retention_days",
    "SAMPLE_FILE",
    "SCHEMA_PATH",
    "schema_text",
    "SETTING_INPUTS",
    "strictest",
    "TEST_FILE_CHARACTERS",
    "TEXT_OUTPUTS",
    "ThemeMode",
    "ThemeVariant",
    "tool_behaviours",
    "tool_escalations",
    "TRACK_KEEPS",
    "translated_suggestion",
    "TriggerType",
    "ui_for",
    "ui_of",
    "UPLOAD_KIND",
    "upload_kind_takes",
    "Visibility",
    "VoiceInput",
    "VoiceOutput",
    "VoiceWhere",
    "written",
]
