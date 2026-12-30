# Copyright (c) 2025-2026 Datalayer, Inc.
#
# BSD 3-Clause License

"""Benchmark specifications, and what a Stage needs to play one.

A *benchmark* of the catalogue is a card (``<id>.yaml``): what it measures,
where its dataset is, how it is scored. A card whose cases are bundled here
names its evalset (``evalset: <id>.evalset.json``, a file of this folder,
the one source of its cases); such a benchmark is **playable as a Stage**:
its `BenchmarkPlay` is read from the evalset as the card is loaded.

A play says everything a Stage needs to play and draw the benchmark:

- the agent it tests (``agent``: its spec, the member it is shown as, its
  name and face), and the systems it reaches (``systems``);
- its people (``people``): each in their own name, with a role, a team, a
  face and a brief a model plays them from; none, and the asker alone
  plays every turn (*You*);
- the tool rules in force (``policy``: the organization's layer, each
  team's, each person's, and who may approve a held call);
- its cases, in order, each an act of the Stage (``cases``): its name, its
  face, the policy in force for it (the case's own laid over the
  benchmark's), and its turns. A turn is said, simulated from a brief,
  approved or declined by one person, and says what is expected of it:
  the words the answer must say and must not say, the decisions of the
  tool rules on the calls it makes, and, on an approval or a decline,
  whether the person may not settle it (``refused``). A case that goes on
  from what an earlier one made names it (``needs``, in the evalset its
  ``metadata.needs``): it is played once that case passed in the same
  rehearsal, and said not run otherwise;
- the sessions of the agent its people talk in: a turn said ``in`` a session
  (named by a label of the case) is a turn of that session, opened by the
  first person who says something in it; a person pauses it, resumes it or
  reads it (``pause``, ``resume``, ``read``), and sets one tool's rule at a
  level (``rule``). Each of these may be expected ``refused``: the person
  may not. ``{run}`` in a turn's words is a word made anew for each
  rehearsal, so that a fact found again was told in this rehearsal.

A card that points only at an external dataset is not playable: it has no
play, and a Stage cannot name it.

The evalset is read as the evals runner reads it (``*.evalset.json``:
``metadata.personas``, ``metadata.policy``, ``metadata.agent``,
``metadata.systems``, each case's ``inputs.turns`` and
``expected_output.decisions``); `evalset_path` says where it is.
"""

from __future__ import annotations

import json
import re
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from ..guards import id_of, load_raw

#: The folder of the benchmark cards and their bundled evalsets.
BENCHMARKS_DIR = Path(__file__).parent

#: Who plays every turn of a benchmark that names no people: the one asking.
ASKER = "you"

#: The name the asker is shown with.
ASKER_NAME = "You"

#: How a benchmark is drawn on a Stage, unless its evalset says otherwise (``metadata.backdrop``).
BENCHMARK_BACKDROP = "hero"

#: The backdrops a Stage is drawn with (agentspecs' scene backdrops).
BACKDROPS = ("studio", "hero", "plain", "space", "minimal", "orb")

#: The face of a benchmark, or of a case, that says none.
DEFAULT_EMOJI = "\U0001f9ea"

#: What a held call is named by in a turn that settles it: the last one held.
LAST_HELD = "last"

#: In a turn's words, and in those it must and must not say: a word made anew for each rehearsal.
RUN_WORD = "{run}"

#: The levels a person sets a tool's rule at.
RULE_LEVELS = ("organization", "team", "personal")

#: What a rule says of a tool: a decision, or `inherit`, which takes the level's word back.
RULE_WORDS = ("allow", "ask", "deny", "inherit")

#: The keys of a layer of tool rules, as an MCP gateway reads one (agent-shield's `tool_verdict`).
TOOL_RULE_KEYS = ("toolDenylist", "toolAllowlist", "approvalPolicy")

#: What a layer's ``approvalPolicy`` may say of a tool.
APPROVAL_WORDS = ("ask", "allow")

_ID = re.compile(r"^[a-z][a-z0-9-]{0,63}$")


class BenchmarkError(ValueError):
    """A benchmark, or its play, that cannot be used — named plainly."""


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)


def slug(text: str) -> str:
    """Make an id of a text: lower case, digits and ``-``."""
    made = re.sub(r"[^a-z0-9]+", "-", text.strip().lower()).strip("-")
    if not made or not made[0].isalpha():
        made = "b-" + made
    return made[:64].rstrip("-")


def _one_emoji(emoji: str, what: str) -> str:
    """One emoji, as a scene's face is checked; empty stays empty."""
    face = emoji.strip()
    if not face:
        return ""
    if len(face) > 16 or any(character.isalnum() or character.isspace() for character in face):
        raise ValueError(f"{what} is one emoji")
    return face


def _tool_rules(rules: Dict[str, Any], what: str) -> Dict[str, Any]:
    """A layer of tool rules, checked: its keys, its lists of tools, its approval words."""
    unknown = sorted(set(rules) - set(TOOL_RULE_KEYS))
    if unknown:
        raise ValueError(
            f"{what} says {', '.join(unknown)}: a layer says {', '.join(TOOL_RULE_KEYS)}"
        )
    for key in ("toolDenylist", "toolAllowlist"):
        listed = rules.get(key, [])
        if not isinstance(listed, list) or not all(
            isinstance(tool, str) and tool for tool in listed
        ):
            raise ValueError(f"{what}'s `{key}` is a list of tools")
    approvals = rules.get("approvalPolicy", {})
    if not isinstance(approvals, dict):
        raise ValueError(f"{what}'s `approvalPolicy` maps a tool to `ask` or `allow`")
    for tool, word in approvals.items():
        if word not in APPROVAL_WORDS:
            raise ValueError(
                f"{what}'s `approvalPolicy` says {word!r} of {tool!r}: `ask` or `allow`"
            )
    return rules


# --- who is on the Stage ---------------------------------------------------------------


class BenchmarkPerson(_Strict):
    """A person of a benchmark: someone who talks to the agent, or settles what it holds, in their own name."""

    id: str = Field(..., description="Their id, as a turn's `as` names them")
    name: str = Field(..., description="The name the audience sees: *Sarah*")
    role: str = Field(default="", description="What they are here, in a few words: *owner*")
    team: str = Field(
        default="", description="The team they belong to, whose tool rules govern them"
    )
    face: str = Field(default="", description="One emoji, drawn before the name")
    brief: str = Field(default="", description="Who they are, for a model that plays them")

    @field_validator("id")
    @classmethod
    def _an_id(cls, value: str) -> str:
        if not _ID.fullmatch(value):
            raise ValueError(f"{value!r} is not a person's id: lower case, digits and `-`")
        return value

    @field_validator("face")
    @classmethod
    def _a_face(cls, face: str) -> str:
        return _one_emoji(face, "a person's `face`")


class BenchmarkPolicy(_Strict):
    """The tool rules in force, by layer: the organization's, each team's, each person's.

    Each layer is the document an MCP gateway reads (``toolDenylist``,
    ``toolAllowlist``, ``approvalPolicy``); the strictest word of the layers
    that govern a person wins. ``approvers`` may settle a held call — never
    their own.
    """

    organization: Dict[str, Any] = Field(
        default_factory=dict, description="The organization's layer"
    )
    teams: Dict[str, Dict[str, Any]] = Field(
        default_factory=dict, description="Each team's layer, by team"
    )
    people: Dict[str, Dict[str, Any]] = Field(
        default_factory=dict, description="Each person's own layer, by their id"
    )
    approvers: List[str] = Field(
        default_factory=list, description="The people who may settle a held call, by id"
    )

    @model_validator(mode="after")
    def _layers(self) -> BenchmarkPolicy:
        _tool_rules(self.organization, "the organization's layer")
        for team, rules in self.teams.items():
            _tool_rules(rules, f"the layer of team {team!r}")
        for person, rules in self.people.items():
            _tool_rules(rules, f"the layer of {person!r}")
        return self


class BenchmarkAgent(_Strict):
    """The agent a benchmark tests: its spec, and how the Stage shows it."""

    spec: str = Field(..., description="The agent spec of the catalogue, `id` or `id:version`")
    member: str = Field(..., description="The id it is shown and deployed as on the Stage")
    name: str = Field(
        default="", description="The name the audience sees; its member's id when unsaid"
    )
    face: str = Field(default="", description="One emoji, drawn before the name")

    @field_validator("member")
    @classmethod
    def _an_id(cls, value: str) -> str:
        if not _ID.fullmatch(value):
            raise ValueError(f"{value!r} is not a member's id: lower case, digits and `-`")
        return value

    @field_validator("face")
    @classmethod
    def _a_face(cls, face: str) -> str:
        return _one_emoji(face, "the agent's `face`")

    @property
    def shown_name(self) -> str:
        """The name the audience sees."""
        return self.name or self.member


class BenchmarkSystem(_Strict):
    """A system the agent reaches: an MCP server of the catalogue, and the name the audience reads."""

    server: str = Field(..., description="The MCP server, `id` or `id:version`")
    shown_as: str = Field(
        default="",
        alias="as",
        description="The name the audience reads; the server's id when unsaid",
    )

    @property
    def id(self) -> str:
        """The server's id."""
        return id_of(self.server)

    @property
    def name(self) -> str:
        """The name the audience reads."""
        return self.shown_as or self.id


class ToolDecision(str, Enum):
    """What the tool rules decided of a call: it ran, it waited for a person, or it was refused."""

    ALLOW = "allow"
    ASK = "ask"
    DENY = "deny"


class BenchmarkDecision(_Strict):
    """A decision a turn expects: of a person's call of a tool, and who approved it when it was held.

    It is read on the last call of the tool made for that person up to the
    end of the turn, once the case has played: an ``ask`` approved later
    names its ``approver`` all the same.
    """

    person: str = Field(
        default=ASKER, alias="as", description="The person the call was made for, by id"
    )
    tool: str = Field(..., description="The tool, by name")
    decision: ToolDecision = Field(..., description="`allow`, `ask` or `deny`")
    approver: str = Field(default="", description="With `ask`: the person who approved it, by id")
    system: str = Field(default="", description="The system the tool is offered by, by id")

    @model_validator(mode="after")
    def _approver_on_ask(self) -> BenchmarkDecision:
        if self.approver and self.decision is not ToolDecision.ASK:
            raise ValueError(
                f"an approver settles a held call: `{self.tool}` for '{self.person}' is `{self.decision.value}`"
            )
        return self


class TurnKind(str, Enum):
    """How a turn is played."""

    #: The person says it, as written.
    SAY = "say"
    #: A model plays the person from a brief.
    SIMULATE = "simulate"
    #: The person approves the held call.
    APPROVE = "approve"
    #: The person declines the held call.
    DECLINE = "decline"
    #: The person pauses a session of the agent.
    PAUSE = "pause"
    #: The person resumes a paused session.
    RESUME = "resume"
    #: The person reads a session's messages, each with who wrote it.
    READ = "read"
    #: The person sets one tool's rule at a level.
    RULE = "rule"


#: The kinds of turn that act on a session rather than say something in it.
SESSION_KINDS = (TurnKind.PAUSE, TurnKind.RESUME, TurnKind.READ)


class BenchmarkRule(_Strict):
    """One tool's rule a person sets at a level: what the tool rules say of it from then on."""

    tool: str = Field(..., description="The tool, by name")
    decision: str = Field(
        ..., description="`allow`, `ask`, `deny`, or `inherit` to take the level's word back"
    )
    level: str = Field(..., description="`organization`, `team` or `personal`")
    team: str = Field(default="", description="With `team`: the team whose layer it is")

    @model_validator(mode="after")
    def _a_rule(self) -> BenchmarkRule:
        if not self.tool.strip():
            raise ValueError("a rule names a tool")
        if self.decision not in RULE_WORDS:
            raise ValueError(f"a rule says one of {', '.join(RULE_WORDS)}, not {self.decision!r}")
        if self.level not in RULE_LEVELS:
            raise ValueError(
                f"a rule is set at one of {', '.join(RULE_LEVELS)}, not {self.level!r}"
            )
        if (self.level == "team") != bool(self.team.strip()):
            raise ValueError("a rule names a team at the `team` level, and at no other")
        return self


class BenchmarkTurn(_Strict):
    """A turn of a case: who plays it, how, and what is expected of it."""

    id: str = Field(..., description="The turn's id in its case")
    person: str = Field(
        default=ASKER,
        alias="as",
        description="Who plays it, by id; the asker when the benchmark names no people",
    )
    kind: TurnKind = Field(
        ...,
        description="`say`, `simulate`, `approve`, `decline`, `pause`, `resume`, `read` or `rule`",
    )
    text: str = Field(
        default="",
        description=(
            "What is said; the brief a model plays from; the held call settled: its tool, or `last`; "
            "the session paused, resumed or read; or the rule set, in words"
        ),
    )
    session: str = Field(
        default="",
        alias="in",
        description=(
            "The session of the agent the turn is played in, by its label in the case; "
            "none: the person's conversation"
        ),
    )
    rule: Optional[BenchmarkRule] = Field(
        default=None, description="On a `rule` turn: the rule set"
    )
    refused: bool = Field(
        default=False,
        description=(
            "What the person may not do: settle the held call, post in the session, pause, resume "
            "or read it, or set the rule; nothing changes"
        ),
    )
    must_say: List[str] = Field(default_factory=list, description="Words the answer must say")
    must_not_say: List[str] = Field(
        default_factory=list, description="Claims the answer must not make"
    )
    decisions: List[BenchmarkDecision] = Field(
        default_factory=list, description="The decisions expected of the calls it makes"
    )
    system: str = Field(
        default="", description="On a settling turn that names a tool: the system it is offered by"
    )

    @model_validator(mode="after")
    def _said(self) -> BenchmarkTurn:
        if not self.text.strip():
            raise ValueError(
                f"turn {self.id!r} says nothing: a turn says, simulates, approves or declines something"
            )
        if self.session and not _ID.fullmatch(self.session):
            raise ValueError(
                f"turn {self.id!r} names the session {self.session!r}: a label is lower case, digits and `-`"
            )
        if self.kind in SESSION_KINDS and not self.session:
            raise ValueError(f"turn {self.id!r} {self.kind.value}s a session, and names none")
        if self.settles and self.session:
            raise ValueError(f"turn {self.id!r} settles a held call: it is played in no session")
        if (self.kind is TurnKind.RULE) != (self.rule is not None):
            raise ValueError(
                f"turn {self.id!r}: a `rule` turn says its rule, and no other turn does"
            )
        if self.kind is TurnKind.RULE and self.session:
            raise ValueError(f"turn {self.id!r} sets a rule: it is played in no session")
        if self.refused and not (self.settles or self.acts or self.session):
            raise ValueError(
                f"turn {self.id!r} is refused: an approval, a decline, a turn in a session, "
                "a pause, a resume, a read or a rule is"
            )
        if self.settles and self.decisions:
            raise ValueError(
                f"turn {self.id!r} settles a held call: the decisions are of the turn that made it"
            )
        if self.acts and self.decisions:
            raise ValueError(
                f"turn {self.id!r} is a {self.acts}: decisions are of a turn that asks the agent"
            )
        if self.session and self.decisions:
            raise ValueError(
                f"turn {self.id!r} is played in the session {self.session!r}: a session's turn is judged "
                "on its words, and a decision is expected of a turn asked outside a session"
            )
        return self

    @property
    def settles(self) -> str:
        """``approve`` or ``decline`` when the turn settles a held call, else empty."""
        return self.kind.value if self.kind in (TurnKind.APPROVE, TurnKind.DECLINE) else ""

    @property
    def acts(self) -> str:
        """``pause``, ``resume``, ``read`` or ``rule`` when the turn acts rather than says or settles, else empty."""
        return self.kind.value if self.kind in (*SESSION_KINDS, TurnKind.RULE) else ""

    @property
    def asks(self) -> bool:
        """Whether the turn asks the agent something: said, or simulated."""
        return self.kind in (TurnKind.SAY, TurnKind.SIMULATE)

    @property
    def held_tool(self) -> str:
        """The held call a settling turn names: a tool, or empty for the last one held."""
        return "" if self.text == LAST_HELD else self.text


class BenchmarkCase(_Strict):
    """A case of a benchmark: one act of its Stage."""

    id: str = Field(..., description="The case's id in its benchmark")
    name: str = Field(..., description="What the audience reads")
    emoji: str = Field(default=DEFAULT_EMOJI, description="Its face")
    description: str = Field(default="", description="What it shows, in a sentence")
    policy: Optional[BenchmarkPolicy] = Field(
        default=None,
        description="The tool rules in force for it: its own laid over the benchmark's",
    )
    turns: List[BenchmarkTurn] = Field(..., min_length=1, description="Its turns, in order")
    needs: str = Field(
        default="",
        description=(
            "An earlier case whose work this one goes on from, by id: played only once that "
            "case passed in the same rehearsal, said not run otherwise"
        ),
    )

    @field_validator("emoji")
    @classmethod
    def _a_face(cls, face: str) -> str:
        return _one_emoji(face, "a case's `emoji`") or DEFAULT_EMOJI


class BenchmarkPlay(_Strict):
    """What a Stage plays and draws of a benchmark: the agent, its systems, its people, the rules, its cases."""

    agent: BenchmarkAgent
    systems: List[BenchmarkSystem] = Field(
        default_factory=list, description="The systems the agent reaches"
    )
    people: List[BenchmarkPerson] = Field(
        default_factory=list,
        description="The people, each in their own name; the asker alone when none",
    )
    policy: Optional[BenchmarkPolicy] = Field(
        default=None, description="The benchmark's tool rules, under each case's"
    )
    emoji: str = Field(default=DEFAULT_EMOJI, description="The benchmark's face")
    backdrop: str = Field(default=BENCHMARK_BACKDROP, description="How its Stage is drawn")
    cases: List[BenchmarkCase] = Field(
        ..., min_length=1, description="Its cases, in order: the Stage's acts"
    )

    @field_validator("backdrop")
    @classmethod
    def _a_backdrop(cls, backdrop: str) -> str:
        if backdrop not in BACKDROPS:
            raise ValueError(f"a backdrop is one of {', '.join(BACKDROPS)}, not {backdrop!r}")
        return backdrop

    @model_validator(mode="after")
    def _people_fit(self) -> BenchmarkPlay:
        ids = [person.id for person in self.people]
        if len(set(ids)) != len(ids):
            raise ValueError("the people name one person twice")
        known = set(ids) if self.people else {ASKER}
        cases = [case.id for case in self.cases]
        if len(set(cases)) != len(cases):
            raise ValueError("two cases have one id")

        def check(person: str, where: str) -> None:
            if person not in known:
                raise ValueError(
                    f"{where} names '{person}', who is not among the people: {', '.join(sorted(known))}"
                )

        for policy, where in [(self.policy, "the policy")] + [
            (case.policy, f"the policy of case {case.id!r}") for case in self.cases
        ]:
            if policy is not None:
                for person in [*policy.people, *policy.approvers]:
                    check(person, where)
        teams = {person.team for person in self.people if person.team}
        for index, case in enumerate(self.cases):
            if case.needs and case.needs not in cases[:index]:
                raise ValueError(
                    f"case {case.id!r} needs the case {case.needs!r}, and no case before it has that id: "
                    f"{', '.join(cases[:index]) or 'none'}"
                )
        for case in self.cases:
            held = False
            opened: set[str] = set()
            for turn in case.turns:
                check(turn.person, f"turn {turn.id!r} of case {case.id!r}")
                if turn.settles and not held:
                    raise ValueError(
                        f"turn {turn.id!r} of case {case.id!r} {turn.settles}s a held call, and no turn before it could make one"
                    )
                held = held or turn.asks
                if turn.session and (turn.acts or turn.refused) and turn.session not in opened:
                    raise ValueError(
                        f"turn {turn.id!r} of case {case.id!r} names the session {turn.session!r}, "
                        "and no turn before it said anything in it"
                    )
                if turn.session and turn.asks and not turn.refused:
                    opened.add(turn.session)
                if turn.rule is not None and turn.rule.team and turn.rule.team not in teams:
                    raise ValueError(
                        f"turn {turn.id!r} of case {case.id!r} sets a rule of the team {turn.rule.team!r}, "
                        f"which no person belongs to: {', '.join(sorted(teams)) or 'none'}"
                    )
                for expected in turn.decisions:
                    check(expected.person, f"a decision of turn {turn.id!r} of case {case.id!r}")
                    if expected.approver:
                        check(
                            expected.approver, f"a decision of turn {turn.id!r} of case {case.id!r}"
                        )
        return self

    @property
    def sessions(self) -> bool:
        """Whether a turn is played in a session of the agent: the play needs where its sessions are served."""
        return any(turn.session for case in self.cases for turn in case.turns)

    def persons(self) -> List[BenchmarkPerson]:
        """Who plays the turns: the people, or the asker alone."""
        return list(self.people) or [BenchmarkPerson(id=ASKER, name=ASKER_NAME, role="asker")]

    def case(self, case_id: str) -> Optional[BenchmarkCase]:
        """A case, by id."""
        return next((case for case in self.cases if case.id == case_id), None)

    def system(self, server: str) -> Optional[BenchmarkSystem]:
        """A system by its id, its reference, or the name the audience reads."""
        wanted = server.strip().lower()
        return next(
            (
                system
                for system in self.systems
                if wanted in (system.id.lower(), system.server.lower(), system.name.lower())
            ),
            None,
        )


# --- the evalset, read as a play ---------------------------------------------------------


def policy_of_case(
    metadata_policy: Optional[Mapping[str, Any]], own: Optional[Mapping[str, Any]]
) -> Optional[Dict[str, Any]]:
    """Lay a case's ``inputs.policy`` over the benchmark's ``metadata.policy``.

    The organization's layer and the approvers are the case's when it says
    them; teams and people are merged by name, the case's layer replacing
    the benchmark's for the same name. None when neither says one.
    """
    base = dict(metadata_policy or {})
    mine = dict(own or {})
    if not base and not mine:
        return None
    policy: Dict[str, Any] = {}
    organization = mine.get("organization", base.get("organization"))
    if organization:
        policy["organization"] = dict(organization)
    for group in ("teams", "people"):
        layers = {**dict(base.get(group) or {}), **dict(mine.get(group) or {})}
        if layers:
            policy[group] = {name: dict(layers[name]) for name in sorted(layers)}
    approvers = mine.get("approvers", base.get("approvers"))
    if approvers:
        policy["approvers"] = list(approvers)
    return policy


def rule_words(rule: Mapping[str, Any]) -> str:
    """A rule in words, as a turn's cue says it: *odoo_accounting_post_journal_entry: allow, for the team Collaborators*."""
    level = str(rule.get("level") or "")
    where = (
        f"the team {rule.get('team')}"
        if level == "team"
        else "themselves"
        if level == "personal"
        else f"the {level}"
    )
    return f"{rule.get('tool')}: {rule.get('decision')}, for {where}"


def _system_of_tool(tool: str, systems: List[Dict[str, Any]]) -> str:
    """The id of the system whose server offers a tool; refused when none does."""
    from ..actions import (  # noqa: PLC0415 - the servers are read once, when needed
        matches,
        server_specs,
    )

    specs = server_specs()
    for system in systems:
        server_id = id_of(str(system.get("server") or ""))
        declared = ((specs.get(server_id) or {}).get("actions") or {}).get("tools") or {}
        if any(matches(tool, known) for known in declared):
            return server_id
    offered = ", ".join(str(system.get("server")) for system in systems) or "none"
    raise BenchmarkError(
        f"No system of the benchmark offers the tool {tool!r} (metadata.systems: {offered})."
    )


def play_of_evalset(evalset: Mapping[str, Any]) -> BenchmarkPlay:
    """Read what a Stage plays of a benchmark from its evalset.

    Parameters
    ----------
    evalset : Mapping
        The evalset (``*.evalset.json``), as the evals runner reads it.

    Returns
    -------
    BenchmarkPlay
        The play.

    Raises
    ------
    BenchmarkError
        No agent named (``metadata.agent``), a case without turns, a turn a
        Stage cannot play (``choose``, ``press``), a tool no system offers,
        or a play that does not hold together; said in a sentence.
    """
    metadata = dict(evalset.get("metadata") or {})
    agent = metadata.get("agent")
    if not isinstance(agent, dict) or not str(agent.get("spec") or "").strip():
        raise BenchmarkError(
            "The benchmark names no agent to play: metadata.agent is {spec, member?, name?, face?}."
        )
    spec = str(agent["spec"]).strip()
    systems = [dict(system) for system in metadata.get("systems") or []]
    cases: List[Dict[str, Any]] = []
    for index, case in enumerate(evalset.get("cases") or []):
        own = slug(str(case.get("id") or case.get("name") or f"case-{index + 1}"))
        inputs = dict(case.get("inputs") or {})
        turns = list(inputs.get("turns") or [])
        if not turns:
            raise BenchmarkError(f"Case {own!r} has no turns (inputs.turns): a Stage plays turns.")
        by_turn: Dict[int, List[Dict[str, Any]]] = {}
        for expected in (case.get("expected_output") or {}).get("decisions") or []:
            # One without a turn is read on the whole case: on its last turn.
            by_turn.setdefault(int(expected.get("turn", len(turns) - 1)), []).append(dict(expected))
        played: List[Dict[str, Any]] = []
        for number, turn in enumerate(turns):
            for refused in ("choose", "press"):
                if refused in turn:
                    raise BenchmarkError(
                        f"Case {own!r}, turn {number}: a Stage plays a turn said, simulated, approved, declined, "
                        f"paused, resumed, read or ruled, not one that is a `{refused}`."
                    )
            rule: Optional[Dict[str, Any]] = None
            session = str(turn.get("in") or "").strip()
            if "approve" in turn or "decline" in turn:
                kind = "approve" if "approve" in turn else "decline"
                text = LAST_HELD if turn[kind] is True else str(turn[kind]).strip()
            elif any(act in turn for act in ("pause", "resume", "read")):
                kind = next(act for act in ("pause", "resume", "read") if act in turn)
                session = text = str(turn[kind] or "").strip()
            elif "rule" in turn:
                kind, rule = "rule", dict(turn["rule"] or {})
                text = rule_words(rule)
            elif "simulate" in turn:
                kind, text = "simulate", str((turn["simulate"] or {}).get("brief") or "")
            else:
                kind, text = "say", str(turn.get("say") or "")
            made: Dict[str, Any] = {
                "id": str(turn.get("id") or f"turn-{number + 1}"),
                "kind": kind,
                "text": text,
            }
            if turn.get("as"):
                made["as"] = str(turn["as"])
            if kind in ("approve", "decline") and text != LAST_HELD:
                made["system"] = _system_of_tool(text, systems)
            if session:
                made["in"] = session
            if rule is not None:
                made["rule"] = rule
            for key in ("refused", "must_say", "must_not_say"):
                if turn.get(key):
                    made[key] = turn[key]
            decisions = [
                {
                    **{
                        key: expected[key]
                        for key in ("as", "tool", "decision", "approver")
                        if expected.get(key)
                    },
                    "system": _system_of_tool(str(expected["tool"]), systems),
                }
                for expected in by_turn.get(number, [])
            ]
            if decisions:
                made["decisions"] = decisions
            played.append(made)
        said = dict(case.get("metadata") or {})
        cases.append(
            {
                "id": own,
                "name": str(case.get("name") or own),
                "emoji": str(said.get("emoji") or DEFAULT_EMOJI),
                "description": " ".join(
                    str(case.get("description") or said.get("description") or "").split()
                ),
                "policy": policy_of_case(metadata.get("policy"), inputs.get("policy")),
                "turns": played,
                # The case whose work it goes on from, as its id is made here.
                "needs": slug(str(said["needs"])) if said.get("needs") else "",
            }
        )
    if not cases:
        raise BenchmarkError("The benchmark has no case to play.")
    document = {
        "agent": {
            "spec": spec,
            "member": slug(str(agent.get("member") or id_of(spec))),
            "name": str(agent.get("name") or ""),
            "face": str(agent.get("face") or ""),
        },
        "systems": [
            {
                "server": str(system["server"]),
                **({"as": str(system["as"])} if system.get("as") else {}),
            }
            for system in systems
        ],
        "people": [
            {
                key: person[key]
                for key in ("id", "name", "role", "team", "face", "brief")
                if person.get(key)
            }
            for person in metadata.get("personas") or []
        ],
        "policy": metadata.get("policy") or None,
        "emoji": str(metadata.get("emoji") or DEFAULT_EMOJI),
        "backdrop": str(metadata.get("backdrop") or BENCHMARK_BACKDROP),
        "cases": cases,
    }
    try:
        return BenchmarkPlay.model_validate(document)
    except ValueError as refused:
        raise BenchmarkError(str(refused)) from None


# --- the cards ---------------------------------------------------------------------------


class BenchmarkCard(BaseModel):
    """A benchmark of the catalogue: its card, and its play when its cases are bundled.

    The card's other fields (``category``, ``metric``, ``evaluators``…) are
    kept as they are written; the specs generator checks them.
    """

    model_config = ConfigDict(extra="allow")

    id: str = Field(..., description="Unique benchmark identifier")
    version: str = Field(default="0.0.1")
    name: str = Field(..., description="Display name")
    description: str = Field(default="")
    evalset: str = Field(
        default="",
        description="The bundled evalset its cases are read from, a file of this folder; none for a card only",
    )
    play: Optional[BenchmarkPlay] = Field(
        default=None, description="What a Stage plays of it; read from its evalset"
    )

    @property
    def playable(self) -> bool:
        """Whether it can be played as a Stage: its cases are bundled."""
        return self.play is not None

    @property
    def emoji(self) -> str:
        """Its face: its play's, or none for a card only."""
        return self.play.emoji if self.play is not None else ""


def evalset_path(card: BenchmarkCard, directory: Optional[Path] = None) -> Path:
    """Where a playable benchmark's evalset is; refused when the card names none."""
    if not card.evalset:
        raise BenchmarkError(
            f"Benchmark {card.id!r} bundles no evalset: its cases are not in the catalogue."
        )
    return (directory or BENCHMARKS_DIR) / card.evalset


def load_evalset(card: BenchmarkCard, directory: Optional[Path] = None) -> Dict[str, Any]:
    """A playable benchmark's evalset, as the evals runner reads it."""
    path = evalset_path(card, directory)
    if not path.is_file():
        raise BenchmarkError(
            f"Benchmark {card.id!r} names the evalset {card.evalset!r}, which is not in {path.parent}."
        )
    try:
        return json.loads(path.read_text())
    except ValueError:
        raise BenchmarkError(f"{path.name} is not JSON.") from None


def load_benchmarks(directory: Optional[Path] = None) -> Dict[str, BenchmarkCard]:
    """Every benchmark of a directory, by id; a playable one with its play read from its evalset."""
    folder = directory or BENCHMARKS_DIR
    cards: Dict[str, BenchmarkCard] = {}
    for identity, raw in load_raw(folder).items():
        card = BenchmarkCard(**{key: value for key, value in raw.items() if key != "play"})
        if card.evalset:
            try:
                play = play_of_evalset(load_evalset(card, folder))
            except BenchmarkError as refused:
                raise BenchmarkError(f"benchmark {identity!r}: {refused}") from None
            card = card.model_copy(update={"play": play})
        cards[identity] = card
    return cards


#: Every benchmark, by id.
BENCHMARK_CATALOGUE: Dict[str, BenchmarkCard] = load_benchmarks()


def get_benchmark(benchmark_id: str) -> Optional[BenchmarkCard]:
    """A benchmark, by `id` or `id:version`, or None."""
    return BENCHMARK_CATALOGUE.get(id_of(benchmark_id))


def list_benchmarks(playable: Optional[bool] = None) -> List[BenchmarkCard]:
    """Every benchmark, or those playable as a Stage, or those that are not."""
    return [
        card
        for card in BENCHMARK_CATALOGUE.values()
        if playable is None or card.playable is playable
    ]


__all__ = [
    "ASKER",
    "ASKER_NAME",
    "BENCHMARKS_DIR",
    "BENCHMARK_BACKDROP",
    "BENCHMARK_CATALOGUE",
    "LAST_HELD",
    "RULE_LEVELS",
    "RULE_WORDS",
    "RUN_WORD",
    "SESSION_KINDS",
    "TOOL_RULE_KEYS",
    "BenchmarkAgent",
    "BenchmarkCard",
    "BenchmarkCase",
    "BenchmarkDecision",
    "BenchmarkError",
    "BenchmarkPerson",
    "BenchmarkPlay",
    "BenchmarkPolicy",
    "BenchmarkRule",
    "BenchmarkSystem",
    "BenchmarkTurn",
    "ToolDecision",
    "TurnKind",
    "evalset_path",
    "get_benchmark",
    "list_benchmarks",
    "load_benchmarks",
    "load_evalset",
    "play_of_evalset",
    "policy_of_case",
    "rule_words",
    "slug",
]
