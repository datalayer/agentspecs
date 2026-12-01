<!--
  ~ Copyright (c) 2025-2026 Datalayer, Inc.
  ~
  ~ BSD 3-Clause License
-->

[![Datalayer](https://assets.datalayer.tech/datalayer-25.svg)](https://datalayer.ai)

[![Become a Sponsor](https://img.shields.io/static/v1?label=Become%20a%20Sponsor&message=%E2%9D%A4&logo=GitHub&style=flat&color=1ABC9C)](https://github.com/sponsors/datalayer)

# 🧾 Agentspecs

YAML-based specifications for AI agents, MCP servers, skills and more...

## Overview

This repository is the source of truth for declarative specs consumed by Agent Runtimes code generation.

The YAML files in [agentspecs/agentspecs](agentspecs) are compiled into Python and TypeScript catalogs used by runtime and UI layers.

## Current Repository Structure

```text
agentspecs/
├── agents/           # Agentspecs (schema: agent/v1): an agent, with its interface, rules and tests
├── teams/            # Team orchestration specs
├── frames/           # Frame specs: owned, scoped context an agent works under
├── harnesses/        # Harness specs: an agent program driven over ACP, and its register
├── runtime-engines/  # Runtime engine specs: what runs and hosts an agent (Datalayer, Kagent, AWS AgentCore)
├── ops/              # Op specs: agents, orchestrated, with a validation strategy
├── guards/           # Guard specs: a check, extending a Policy
├── gates/            # Gate specs: what happens on what the Guards found
├── tracks/           # Track specs: the evidence kept, and for how long
├── battles/          # Battle specs: scenes composed against each other, a clock, a referee
├── identities/       # Identity specs: who acts, issued by whom, proven how
├── stages/           # Stage specs: a scene, an agent or a Battle on stage, and where it plays
├── fragments/        # Capability fragments an agent includes
├── mcp-servers/      # MCP server specs
├── skills/           # Skill specs
├── tools/            # Runtime tool specs
├── frontend-tools/   # Frontend tool specs
├── env-vars/          # Environment variable specs
├── models/           # Model specs
├── model-providers/  # Model provider specs
├── memory/           # Memory backend specs
├── decisions/        # Decisions specs: the model an agent asks typed decisions of
├── evals/            # Evaluator specs
├── benchmarks/       # Benchmark suite specs
├── strategies/       # Strategy specs (control-loop reasoning)
├── triggers/         # Trigger specs
├── events/           # Event specs
├── outputs/          # Output format specs
├── notifications/    # Notification channel specs
└── ui/       # UI specs
```

Current YAML file counts:

- Agents: 219
- Teams: 11
- Frames: 6
- Ops: 1
- Guards: 13
- Gates: 8
- Tracks: 4
- Battles: 5
- Stages: 13
- Identities: 12
- Fragments: 1
- MCP servers: 19
- Skills: 20
- Tools: 18
- Frontend tools: 6
- Env vars: 23
- Models: 40
- Model providers: 8
- Memory backends: 4
- Decisions: 1
- Evals: 9
- Benchmarks: 8
- Strategies: 4
- Triggers: 3
- Events: 6
- Outputs: 9
- Notifications: 5
- UI specs: 3

## Versioning

All specs are versioned.

### Required Version Field

Each spec includes:

- `id`: logical identifier
- `version`: semantic version string (currently `0.0.1` for all shipped specs)

Example:

```yaml
id: data-acquisition
version: 0.0.1
name: Data Acquisition Agent
```

### Versioned References

Cross-spec references should use `id:version` format.

Examples:

```yaml
mcp_servers:
  - tavily:0.0.1

skills:
  - github:0.0.1

envvars:
  - TAVILY_API_KEY:0.0.1

agent_spec_id: comprehensive-sales-analytics:0.0.1
```

### Runtime Catalog Aliases

Generated catalogs are keyed by unversioned id only (e.g. `data-acquisition`).

The `get_*` / `get*Spec` accessor functions accept both bare ids and versioned refs (`data-acquisition:0.0.1`), stripping the version suffix automatically.

Iterating catalog values (`.values()` / `Object.values()`) returns each spec exactly once — no deduplication is needed.

### Default Version During Codegen

Code generation enforces a default spec version of `0.0.1` if omitted (`scripts/codegen/versioning.py`).

In practice, specs in this repository should always declare `version` explicitly.

## Spec Types

### Agents (`agentspecs/agents`)

One spec, the **Agentspec** (`schema: agent/v1`), for an agent and everything
a person meets of it: a `chat` (the default `kind`), a `widget`, a `decision` and
a `worker`. The application spec (`agent.app/v1`) and the Cogs are gone: what
an application said, an agent says, and what an application said over its agent
(`agent: <id>:<version>`), an agent says over the agent it `extends` — lists
add, mappings merge, scalars override, an explicit `null` resets,
`system_prompt_append` follows the parent's prompt. A Cog was an agent equipped
with Frames: an agent names its Frames under `context`. A document in a former
shape is refused, saying what to write instead; the field mapping is in the
module's docstring and the [Agentspec page](https://agentspecs.datalayer.tech/agents/agentspec).
`agents/renamed_from_apps.json` (`renamed_ids()`) says what each former
application and Cog id is now.

Common fields:

- `schema`, `id`, `version`, `name`, `kind`, `description`, `enabled`, `listed`
- `extends`, `includes`, `system_prompt`, `system_prompt_append`, `model`, `goal`
- `mcp_servers` (a ref, or `{server, access, as, only}`), `skills`, `backend_tools`, `frontend_tools`, `code_tools`, `optional`
- `welcome_message`, `suggestions`, `voice`, `interface`, `ui`, `protocols`, `transport`
- `rules`, `evals`, `record`, `checks`, `deployment`, `triggers`, `decision`, `decider`
- `harness`, `runtime_engine`, `sandbox_variant`, `identity`, `policy`, `codemode`, hooks
- `icon`, `emoji`, `color`, `avatar`, `banner`, `presentation`

A rule is written in a person's words and enforced on what a tool does:
`applies_to` is an **action class** — `read`, `write`, `send`, `buy`, `delete`,
`publish` — or named tools, and `behaviour` is `do_it`, `if_asked`, `ask_first`
or `leave_to_me`. Every tool of `tools/` carries its class (`action:`), and
every MCP server says the class of each tool it serves (`actions:`); a tool
nobody classed is unknown, and unknown is the most restricted.

```python
from agentspecs.agents import behaviour_for, get_agent, resolve_agent

triage = resolve_agent(get_agent("inbox-triage"))   # flat, over the agent it extends
behaviour_for(triage, "google-workspace.send_gmail_message")   # ask_first
```

### Teams (`agentspecs/teams`)

Defines multi-agent orchestration over an underlying agent spec.

Common fields:

- `id`, `version`, `name`, `description`, `enabled`
- `agent_spec_id` (versioned)
- `orchestration_protocol`, `execution_mode`, `supervisor`
- `agents` (team members), `reaction_rules`, `health_monitoring`
- `notifications`, `output`

### Frames (`agentspecs/frames`)

Defines the context work happens in — the rules, the vocabulary, the goals, the
style and the norms of an organization, a department, a team, a project, a role
or a relationship — and the Guards an output has to pass. The concept is the
[Intelligence Hub whitepaper](https://github.com/openteams-ai/inthub-whitepaper/blob/main/whitepaper.md)'s.

Common fields:

- `id`, `version`, `name`, `description`, `enabled`
- `scope` (`organization`, `department`, `team`, `project`, `role`, `relationship`) and `owner` — both required
- `extends` (the parent Frame, versioned)
- `rules`, `terminology`, `goals`, `style`, `norms`, `process`, `architecture`, `prompts`
- `skills`, `backend_tools`, `mcp_servers` (versioned references)
- `guards` (`id`, `category`, `description`, `required`)

```python
from agentspecs.frames import compose_frames, render_frames

context = compose_frames(["sales-pipeline", "board-reporting"])
print(render_frames(context))
```

### Harnesses (`agentspecs/harnesses`)

Defines an agent program driven over the Agent Client Protocol — a coding agent such as Claude Code or Codex, or any agent a framework
exposes over ACP — and the terms it is served under. An agent spec names one
with `harness: claude-code` where it says `harness: pydantic-ai`; what the
harness cannot honour of the spec (`model:` it does not take, `subagents:`
when it has its own, `skills:` in a format it cannot read) is refused at load,
in a sentence. `register.yaml` is the register: every harness with its
adapter, the version pinned, its licence, the agent's terms, the credential it
takes and whether serving it to third parties is permitted, each with where it
was read; a harness without an entry does not load.

Common fields:

- `id`, `version`, `name`, `description`, `enabled`, `docs`
- `acp` (`command`, `args` with the version pinned, `protocol_version`, `load_session`, `mcp`: `lend`, `own` or `none`, `modes`, `env`) — absent only on `custom`
- `requires` (`secrets`, ids of `env-vars/`; `binaries`)
- `terms` (`served_to_third_parties`: `api_key_only`, `permitted`, `refused` or `organizations_own`; `licence`; `tier_restrictions`)
- `skills` (`format`: `skill-md` or `none`; `dir`), `honours` (`model`, `subagents`), `instructions_file`

```python
from agentspecs.harnesses import HARNESS_CATALOGUE, agent_harness_problems

print(HARNESS_CATALOGUE["claude-code"].acp.args)
print(agent_harness_problems({"harness": "claude-code", "subagents": [{"id": "x"}]}))
```

### Runtime engines (`agentspecs/runtime-engines`)

What runs and hosts an agent: `datalayer` (a Datalayer agent runtime, the
default), `kagent` (Kagent, a Kubernetes control plane for agents) and
`agentcore` (AWS AgentCore, in the AWS account of the organization that
launches the agent). An agent spec names one with `runtime_engine:`, on the
line after `harness:`; a spec that names none, or another, or asks an engine
for a harness it does not run, is refused at load, in a sentence.
`RUNTIME_ENGINES` and `ENGINE_HARNESSES` are read from these specs.

Common fields:

- `id`, `version`, `name`, `description`, `docs_url`, `enabled`
- `position` (where it is offered, 1 the default), `harnesses` (the harness ids it runs, null for any)

```python
from agentspecs.runtime_engines import RUNTIME_ENGINE_CATALOGUE, agent_runtime_engine_problems

print(RUNTIME_ENGINE_CATALOGUE["kagent"].name)
print(agent_runtime_engine_problems({"id": "a", "harness": "codex", "runtime_engine": "kagent"}))
```

### Ops, Guards, Gates and Tracks

The execution and accountability model of the whitepaper: *Frames guide the
work. Agents perform the work. Ops orchestrate the work. Guards verify the work.
Gates decide whether the work proceeds. Tracks make the work accountable.*

- **Ops** (`agentspecs/ops`): `owner`, `agents`, `frames`, `supervisor`, and a
  validation strategy — `guards` by stage (`preflight`, `in_flight`, `post_run`,
  `continuous`), `gates`, `track`. An Op without one is refused.
- **Guards** (`agentspecs/guards`): **a Guard `extends` a Policy** — the
  rules it verifies, named by `policy` once resolved and read with
  `policy_of` — and adds `category` (the seven of the whitepaper),
  `stages`, `method`, `check` and the `signals` it reports.
- **Gates** (`agentspecs/gates`): `guards`, `when` (a condition on their
  signals, or `always`), `then` and `otherwise` (proceed, pause, retry, human
  review or approval, expert review, stop), `reviewers`.
- **Tracks** (`agentspecs/tracks`): `retain_for`, `include`, `readers`,
  `redact`; never `exchangeable`.

- **Battles** (`agentspecs/battles`): scenes composed against each other —
  a `variant` (`race`, `game`, `challenge`), a `goal` said to every
  contestant, a `clock_seconds`, two or more `contestants` (a `scene` of the
  catalogue played whole, or an `agent`), a `referee` (`first_done`, `score`
  or the Guard that `measure`s), and for a game its `arena` (`pong`,
  `invaders`). A referee that does not decide as its variant does is refused.

- **Stages** (`agentspecs/stages`): something of the catalogue put on stage
  and where it plays — exactly one of a `scene` played whole, an `agent` or a
  `battle`; `deployments`, each member on a runtime to the slug of the
  deployment that answers for it (none for a scripted scene or a Battle);
  `public`, whether it has a page that needs no account. Its name, face and
  description are what it stages says unless it says otherwise.

`ops/op-sales-pipeline-board-report.yaml` is the comprehensive example: one
agent under three Frames, twelve Guards of all seven categories at all four stages,
eight Gates and a seven-year Track.

```python
from agentspecs.ops import get_resolved_op

op = get_resolved_op("op-sales-pipeline-board-report")
op["guards"]["post_run"]     # each Guard, naming the Policy it extends
op["gates"], op["track"]
```

### MCP Servers (`agentspecs/mcp-servers`)

Defines MCP integrations and process startup configuration.

Common fields:

- `id`, `version`, `name`, `description`
- `command`, `args`, `transport`; `url` and `headers` for a remote server
- `env`, `envvars` (usually versioned), `sandbox_envvars`; `optional_envvars`: given to the runtime when the account has them, never required (LinkedIn's `LINKEDIN_LI_AT`, the person's session pasted in Settings › LinkedIn, 15 November 2026)
- `documentation_url`, `signup_url`, `api_key_url`, `setup`: where to read about it, sign up and make the key it needs, and how, in a sentence of Markdown — its links render as links on the server's page (7 November 2026)
- `actions`: what each tool does to the world (`read`, `write`, …), when it was checked, and a note
- `tags`, `icon`, `emoji`

### Skills (`agentspecs/skills`)

Defines reusable skill modules.

Common fields:

- `id`, `version`, `name`, `description`, `module`
- `envvars` (each required), `optional_env_vars` (given when the account has them), `any_of_env_vars` (one at least, or the skill is not activated), `dependencies`
- `tags`, `icon`, `emoji`

### Backend Tools (`agentspecs/backend-tools`)

Defines the tools that run on the runtime, in Python: their metadata and implementation
binding. An agent names them under `backend_tools`, as it names the page's under
`frontend_tools`; the old `tools` field is refused.

Common fields:

- `id`, `version`, `name`, `description`, `enabled`
- `approval`
- `runtime.language`, `runtime.package`, `runtime.method`
- `tags`, `icon`, `emoji`

### Frontend Tools (`agentspecs/frontend-tools`)

Names tools that run on the page rather than on the runtime (`frontend_tools` of an agent), a set at a time: the
notebook's, the Lexical document's, the decks'.

Common fields:

- `id`, `version`, `name`, `description`, `enabled`
- `toolset` (the names of the tools of the set)
- `streams` (the tools of the set that stream: called once, each keeps pushing events the harness tells the model as turns it did not ask for — the Pong arena's `arena_watch`)
- `tags`, `icon`, `emoji`

### Marks: `icon` and `emoji`

An MCP server, a skill, a backend tool and a frontend tool set each have an icon and an emoji
(`agentspecs.marks`, its JSON Schema `MARKS_SCHEMA`, checked by `tests/test_marks.py`).
The icon says the package it is in: `<package>:<name>`, the package one of
`@datalayer/icons-react` and `@primer/octicons-react`, the name in kebab case as that
package names it — `@datalayer/icons-react:odoo`, `@primer/octicons-react:mark-github`.
A page draws the icon, the emoji where there is no icon, and nothing where there is
neither.

### Env Vars (`agentspecs/env-vars`)

Defines environment variable metadata.

Common fields:

- `id`, `version`, `name`, `description`
- `registrationUrl`, `tags`, `icon`, `emoji`

### Models (`agentspecs/models`)

Defines model options available to specs.

Common fields:

- `id`, `version`, `name`, `description`, `provider`
- `default`
- `required_env_vars`

### Other Catalogs

- `memory`: memory backend options
- `decisions`: how an agent decides (the model asked typed decisions, the question types, the limits); an agent decides only when its spec names one, which brings the `decide` backend tool
- `evals`: evaluator definitions
- `benchmarks`: benchmark suites (with evaluator dependencies)
- `triggers`: reusable trigger templates
- `outputs`: output format templates/capabilities
- `notifications`: notification channel templates

## Extension and Composition

A spec is built out of other specs rather than copied from them: `extends`
(one parent, at most three deep, cycles refused) and `includes` (fragments).
An agent extends an agent, a Frame extends a Frame, and a Guard extends a Policy. Lists append and are deduplicated, a child's scalar wins, and
`!remove` / `!replace` cover the rest. The rules are in
[the documentation](https://agentspecs.datalayer.tech/modularity/) and applied
by `agentspecs.compose`.

## Adding or Updating Specs

1. Add or edit YAML in the relevant folder under [agentspecs/agentspecs](agentspecs).
2. Always set `id` and `version`.
3. Use versioned cross-references (`name:version`) in fields that reference other specs.
4. Keep IDs stable; bump `version` when introducing breaking changes.
5. Regenerate catalogs in Agent Runtimes (`make specs`) and validate consumers.

## Parameters (Launch-Time Inputs)

Agentspecs support a `parameters` field using JSON Schema. This lets one spec
be reused across multiple launches while keeping runtime inputs validated and
explicit.

### What parameters provide

- **Validation**: enforce `type`, `enum`, `required`, and defaults.
- **Templating**: inject values into text fields using `{{parameter_name}}`.
- **Reusability**: same agent spec, different runtime contexts.

### Typical template targets

- `system_prompt`
- `welcome_message`
- `pre_hooks.sandbox`
- other template-aware text fields

### Example

```yaml
id: demo-parameters
version: 0.0.1

parameters:
  type: object
  properties:
    project:
      type: string
      default: Orbit
    role:
      type: string
      enum:
        - product analyst
        - engineering lead
        - support specialist
      default: product analyst
  required:
    - project

welcome_message: >
  This runtime was launched for project {{project}}.

system_prompt: >
  You are an assistant dedicated to {{project}}.

pre_hooks:
  sandbox:
    - |
      project_name = """{{project}}"""
```

### Validation notes

- Missing required parameters fail validation.
- Invalid enum values fail validation.
- Optional parameters use defaults when available.

## Best Practices

- Use kebab-case IDs for most specs (`analyze-support-tickets`).
- Use UPPER_SNAKE_CASE for env var IDs (`TAVILY_API_KEY`).
- Keep descriptions concise and action-oriented.
- Prefer explicit versioned references, even when alias lookup works.
- Maintain backward compatibility by preserving old versions when possible.

## License

Copyright (c) 2025-2026 Datalayer, Inc.

Distributed under the terms of the Modified BSD License.
