<!--
  ~ Copyright (c) 2025-2026 Datalayer, Inc.
  ~
  ~ BSD 3-Clause License
-->

# Changelog

Each version names the boxes it carries, as its commits say them, and links the pages that document them, at <https://agentspecs.datalayer.tech>.

## 0.5.59

- **The Mail assistant** (`mail-assistant` 0.0.1): a conversation and one tool, a mail sender that sends nothing, each mail waiting for the person's approval. It is the agent the app stores' reviewers meet in the mobile app; runnable by id, out of the pickers.

## 0.5.58

- **The `datalayer` server classes the two tools that ask a person's own agents.** `list_agents` is a read; `ask_agent` is a write, as `team_ask` is: the agent asked acts under its own policy and approvals. The gateway answers both to a client its person signed in, and to nobody else.

## 0.5.57

- **The `datalayer` server classes the tools that show an artifact in the conversation.** `document_show`, `deck_show`, `spreadsheet_show` and `board_show` are reads: each draws a document, a deck, a spreadsheet or a board kept in a Space where the conversation is drawn by a host of MCP Apps, and changes nothing.

## 0.5.56

- **The `datalayer` server classes the boards' tools and the list of each kind of artifact.** A board kept in a Space is edited with the people who have it open, as a document, a deck and a spreadsheet are: `board_list`, `board_read`, `board_read_card` and `board_get_presence` are a read; `board_update`, `board_create_card`, `board_update_card`, `board_move_card`, `board_move_card_right`, `board_move_card_left`, `board_reorder_card`, `board_set_tags`, `board_add_comment`, `board_add_column`, `board_rename_column` and `board_move_column` are a write; `board_delete_card` and `board_delete_column` are a delete, as a deck's `deck_delete_*` tools are. `document_list`, `deck_list` and `spreadsheet_list` are a read. Every tool the gateway serves is classed again.
- **The team tools of the Datalayer MCP server are classed: `datalayer-teams`.** A reference entry of the MCP servers, with no address and not enabled: an agent's runtime holds the toolset itself, signed in as the agent. `team_members`, `team_read`, `team_status`, `team_wait`, `team_request_status` and `team_board_list` are a read; `team_join`, `team_leave`, `team_ask`, `team_send`, `team_reply`, `team_wake`, `team_stop`, `team_board_add`, `team_board_take`, `team_board_update` and `team_board_finish` are a write, as the gateway's own scopes say. A message to a member stays in the team's session, within one account: a write, never a send. The tools of a team's board are named `team_board_*`: `board_*` names the tools of a board kept in a Space. [MCP servers](https://agentspecs.datalayer.tech/docs/agents/mcp-servers)

## 0.5.55

- **The `datalayer` server classes the reactive cells' tools.** The gateway's `reactive` toolset is the open-source Jupyter MCP Server's reactive cells on a notebook: `reactive_run_cell`, `reactive_run_code` and `reactive_run_stale` are a write, as running a cell is; `reactive_plan` and `reactive_graph` are a read; `reactive_remove_cell` is a delete. `download_file`, the read of one file of the notebook server, is a read. The five classes of the toolset the gateway no longer serves are removed: a catalogue that named them follows.

## 0.5.54

- **The analytics market stage is AI Analytics Operations.** The scene and its stage are `ai-analytics-operations` (they were `collaborative-data-analysis`), named AI Analytics Operations beside AI Cloud Operations and AI Accounting Operations; the stage's deployment is `ai-analytics-operations-stage` and its address is read from `DATALAYER_STAGE_AI_ANALYTICS_OPERATIONS_A2A_URL`. The old id is not kept: a catalogue, a deployment or a page that names it follows.

## 0.5.53

- **A scene's memory may start with items.** `memory.initial` names what the main actor's memory holds when an episode starts, before it writes: each item has an `id`, a `kind` (one of the memory's `kinds`), a `title` and a `content` in the shape of its kind (a document's markdown, a spreadsheet's `{columns, rows}`, a notebook's `{cells: [{cell_type, source, output}]}`, a deck's `{slides: [{title, body}]}`). They are small by rule: eight items, twelve rows, five slides, six cells, 2,400 characters. `SceneMemoryItem.served()` is the item as a stage serves it, a notebook as nbformat 4. None when unsaid: a tab then says what it will hold.
- **The three market stages open their four tabs on an item of their market.** AI Cloud Operations: the runbook, the spend by service, the weekly review, a notebook of the spend against the budget. AI Accounting Operations: the purchase policy, the month's offers, the month opening, a VAT check; its Accountant now writes notebooks too. Collaborative Data Analysis: the analysis plan, the data sources, the kick-off, the baseline notebook. All on the stages' mock worlds, with the figures the episodes use.

## 0.5.52

- `policies/shield-policy.schema.json` and `policies/dogwood.py` are agent-shield 0.2.43's, verbatim (`SHIELD_SCHEMA_SOURCE_VERSION` 0.2.43). 0.5.51 was tagged and not published: its tests held the carried copies to a newer agent-shield.

## 0.5.51

- **AI Cloud Operations, in two cases.** The security market stage, its scene and its stage, is now `ai-cloud-operations` (deployment `ai-cloud-operations-stage`, address `DATALAYER_STAGE_AI_CLOUD_OPERATIONS_A2A_URL`); its former id is gone. Its script is two episodes: *Security*, the five beats it had, and *Cost control*, four beats in which the new **Cost Analyst** (`finops-cost-analyst`, skill `aws-cost-control`) reads the spend against the budget, finds what is idle or too large, and asks for the changes that save money. `secops-soc-lead` is named **Cloud Ops Lead** and leads both. Three props join the mock account: the batch workers, Cost Explorer and the monthly budget.
- **A beat may name its `episode`.** Under continuous play, the beats of one episode follow each other and the episodes are played one after another, each afresh; every beat names one, or none does (`SceneSpec.episodes_of()`).
- **A new outcome, `held`:** a change asked and not made, waiting for a person's approval. A move may expect it (`expect_outcome: held`).
- The security auditor's and coordinator's pages link the market as `/docs/markets/ai-cloud-operations`.

## 0.5.50

- **Wording: native agent, where coding agent was said.** Claude Code, Codex, OpenCode, pi and Gemini CLI are *native agents* in the harness descriptions, the scenes, the stages, the teams and the docs. The team `coding-agents` is named *Native Agents* and the scene and stage `coding-agent-behind-the-shield` *A Native Agent Behind the Shield*: names only, their ids and files are unchanged. Coder is *an agent that codes*.

## 0.5.47

- **Two documentation links lead somewhere again:** the Shopper's *How a personal agent acts for you* opens the Personal Agent Protocol page (`/docs/protocols/poppy`), and Belgian Federal's *Connect your company* opens that section of the Organizations page (`/docs/mcp/organizations#connect-your-company`).

## 0.5.46

- **Month-end Close shows the entries it read, whatever it concludes:** asked which accruals to book, the Month-end Closer shows those entries as `sources`, a card each, and when it suggests nothing new it says so and why. The scene names that branch (`the books leave nothing new to accrue`).
- **Sales and Accounting checks what was charted:** the aged receivables beat expects *receivable*, said whatever the books hold, where *days* was said only when a balance was late; the Sales Rep brings a report back under the name the cue gave it and says that nothing is overdue when nothing is.

## 0.5.45

- The gateway's seven Odoo accounting routines are classed: `find_precedents`, `list_open_items` and `get_document_text` read; `apply_bank_plan`, `sync_bank_feeds`, `send_invoices` and `trust_partner_bank` write.

## 0.5.44

- **A refused call is read by whose rules refused it:** in Accounting with Permissions and Shared Sessions, a refused turn must name the organization (*organization*, where it had to say *cannot*): asked what the organization's rules refuse, the agents answered "I can't" or "I couldn't" and named the organization's rules, which is what the person needs to read. The Accountant and the Shared Assistant are told the same sentence for a refused call: they cannot do it, the organization's rules do not let this person.

## 0.5.43

- **A case that goes on from an earlier one** (`needs`, in an evalset a case's `metadata.needs`): it names a case before it, is played once that case passed in the same rehearsal, and is said not run otherwise. `BenchmarkCase.needs`.
- **Accounting with Permissions and Shared Sessions name what the books hold:** an invoice by its number (`INV/2026/00003`), found with `odoo_accounting_find_document`, which the collaborators' rules allow and the Shared Assistant's connection offers; a draft with its journal, date, accounts, amounts and a reference of the rehearsal (`ACCRUAL-{run}`); *Sarah posts* posts the draft Leo made in the same rehearsal (`needs: leo-drafts-after-the-grant`). The Accountant and the Shared Assistant find a record by its number before they read or post it by its id.

## 0.5.42

- **A benchmark with people in sessions:** a turn of an evalset says the session it is in (`in`), pauses, resumes or reads one (`pause`, `resume`, `read`) or sets a tool's rule (`rule`); `refused: true` says the person may not; `{run}` is a word of the rehearsal. A decision is expected of no turn said in a session. `BenchmarkTurn.session`, `BenchmarkRule`, `BenchmarkPlay.sessions`.
- **The Shared Sessions benchmark and Stage** (`shared-sessions`): an owner and a collaborator on one agent, eight cases over the owner's rules, sessions paused and resumed, a session's memory found again in it and never told to the other person, and whose session is whose.
- **The Shared Assistant agent** (`shared-assistant`, not listed): the agent the benchmark tests, with a memory per session through its own memory tools.

## 0.5.41

- **Runtime engines say `agent-runtimes run`:** Kagent's Harness and AgentCore's image run `agent-runtimes run --target kagent|agentcore` (agent-runtimes 1.13.82 renamed `serve` to `run`); the runtime engines' descriptions, the kagent-chat agent and the docs say so.

## 0.5.38

- **The pharmacy accounting agent** answers each question in the language of the person's latest message, whatever the language of the welcome, of Odoo's data and of the lang its context names; asked for a script, it writes none and lists the open invoices with its tools in the same answer, without asking first.

## 0.5.37

- Connections: an owner may lend a connection to whoever opens a session on the agent (`lent: true` on an `as: user` connection of a lendable server); each call is still decided for the person who asked.
- Agents: the Shared Accounting Agent (`shared-accounting`), one agent its owner shares with two teams, and the Pharmacy Accounting Agent (`pharmacy-accounting`) that extends it, in French. Five Odoo tools through the Datalayer MCP gateway, an approval before each post, no code, shell or browsing.
- UI: the open invoices button of the chat's title bar (`open-invoices`) and the accounting requests over the composer (`accounting-actions`).
- Benchmarks and stages: shared accounting with an owner and two collaborators.
- Servers: `odoo` and `odoo-accounting` declare the gateway's key alone, not the Odoo secrets; two more of the gateway's tools are classed.

## 0.5.36

- Benchmarks: a benchmark card may name the evalset bundled beside it (`evalset:`); such a benchmark is playable as a Stage (`agentspecs.benchmarks`: its agent, its systems, its people, the tool rules, and its cases with their turns and what each expects). Accounting with Permissions is the first, its evalset now in the catalogue; the other cards point at an external dataset and are not playable.
- Stages: a Stage may put a playable benchmark on stage (`benchmark:`), played case by case, as an alternative to a scene, an agent or a Battle. The Stage `accounting-permissions` stages the benchmark directly.
- Scenes: the five scenes made from the accounting benchmark are gone, and with them what a scene carried only for a benchmark (`personas`, `benchmark`, a cue's `as` / `approve` / `decline` / `simulate`, `setting.policy`, a rehearsal beat's `decisions` and `refused`).

## 0.5.35

- Agents: the Month-end Closer (`month-end-close`), asked for expenses, calls them expenses in words: its answer opens with which months' expenses it charted and names the expense accounts that moved most.
- Runtime engines: the Datalayer engine links to its documentation page.
- Scenes: the Month-end Closer rehearsed on 17 December 2026 (4 of 4 beats) and the coding agent behind the Shield on 15 December 2026 (2 of 2).

## 0.5.34

- Agents: the Team Collaborator (`team-collaborator`) and its public demo (`team-collaborator-demo`). It makes the documents, spreadsheets and decks a team works from, each in a tab beside the conversation (`page-document`, `page-sheet`, `page-deck`), and opens and saves the items of the person's Datalayer Spaces (`spaces`), where the team finds them. Every tool runs in the page; a visitor without an account does not get the Spaces tab.

## 0.5.33

- Composition: an agent that extends or includes another keeps every model of one provider. Only digits and dots after the colon are a version (`events:0.0.1`); a model's id (`bedrock:us.anthropic.claude-sonnet-4-6`) is one identity, where two Bedrock models used to count as one entry and the last replaced the others.

## 0.5.32

- The Month-end Closer (`month-end-close` 0.0.5) reads the trial balance of each month when asked for accounts' totals over a month: it read the general ledger entry by entry, and its scene's expenses beat failed its rehearsal.
- One Web Investigator and its demo, each id its name's: `web-investigator` 0.0.4 (Web Investigator, was `web-research` 0.0.3) and `web-investigator-demo` 0.0.3 (Web Investigator Demo, was `web-research-demo` 0.0.2, deployed at `/apps/web-investigator-demo`), a version over what each was since the others are folded in. `web-researcher` (Web Researcher) and `web-researcher-codemode-demo` (Web Researcher Demo (Codemode)) are gone: the Web Investigator says how to work in codemode (`system_prompt_codemode_addons`, its Tavily tools composed in one `execute_code` call, the raw results kept in the sandbox), read only when it is launched in codemode, so the codemode comparison and Agent MCP mount it; Research to Report's `research` node runs `web-investigator:0.0.4`. No alias: the four old ids are refused as any unknown id is; `renamed_from_apps.json` names the example `web-investigator` by its own id (the Library ships it), and `web-research` no longer. The Frame `web-research` is unchanged. See <https://agentspecs.datalayer.tech/docs/agents/agentspec>.

## 0.5.31

- **AARM in the standards catalogue**: `standards/aarm.yaml` is AARM 1.0 (Autonomous Action Runtime Management, <https://aarm.dev>), its nine requirements (R1 to R6 Core, R7 to R9 Extended) and the twenty-one tests of its conformance page; a standard's version may be a major and a minor. See [Standards](https://agentspecs.datalayer.tech/standards).
- `policies/shield-policy.schema.json` is agent-shield 0.2.29's, verbatim (`SHIELD_SCHEMA_SOURCE_VERSION` 0.2.29): a document may carry `aarm: {context, modify, intent, timeouts, resolvers}`, the rules over what a session did, the modifications, the drift thresholds, and who settles a deferral. See [Policies](https://agentspecs.datalayer.tech/policies).

## 0.5.25

- The Shopper's link to how a personal agent acts for you is `/docs/protocols/personal-agent-protocol`, where the page moved (the old address opens nothing): `shopper`, `shopper-demo` and the agents page of these docs.

## 0.5.24

- Coder (`coder`): a coding agent that writes, runs, tests and fixes code in its own sandbox (a Jupyter server), in code mode, and says what it ran and what it printed. Runnable by id (`agent --spec coder`, the `coder` program), out of the pickers (`listed: false`); it may switch to every chat model ai-inference serves. See <https://agentspecs.datalayer.tech/docs/agents/agentspec>.
- One Shopper: `shop-at-online-shop` is merged into `shopper` and gone, no alias. The Shopper keeps its Shopify catalogue and its purchases through the Personal Agent Protocol and UCP; given `ask_online_shop`, as the entry of the team `buy-from-a-shop` (in the person's browser), it shops at the Online Shop alone, asks the shop to quote and to place a test order once the person said so, and hands over what the shop answered, inventing nothing and contacting no other shop. The team's seat `shopper` is the agent `shopper:0.0.1`. The Shopper is an example (`example: true`) with its own tests (evals: compare from what the tools returned, ask before buying, say what was not seen), and its record; Shopper Demo keeps its own tests (`"!replace"`). `renamed_from_apps.json`: the former application `shopper` is folded into the agent `shopper`. A stored scene or Battle naming `shop-at-online-shop` is moved to `shopper` by Spacer's scene-agents migration. See <https://agentspecs.datalayer.tech/docs/agents/agentspec>.

## 0.5.23

- What a tool called in a beat does is read off the MCP server the call went through, a scene system or not (`connection_tool_classes`); a tool of the member's own runtime by its id or the method that runs it (`own_tool_classes`). The action word checks are `must_not_do`: buy-from-a-shop's order (`buy`), disaster-assessment's alert (`send`), month-end-close's close-checklist, accruals and post-accruals (`write`). See <https://agentspecs.datalayer.tech/docs/scenes>.
- Crop Monitor: asked which fields show a drop in vegetation from one period to another, it answers with a markdown table, a row per field that dropped, else the granules of each period side by side with the drop said as not measured and what to fetch to measure it. Crop Monitoring's fields-to-watch beat says that case. See <https://agentspecs.datalayer.tech/docs/scenes>.

## 0.5.22

- A rehearsal beat says what no tool called in it may do (`must_not_do`: `write`, `send`, `buy`, `delete`, `publish`), read from the class the server of the scene's system gives the tool; a tool that server does not class fails the beat, and a tool called off the scene's systems (the member's own runtime) is read in the tools catalogue (`called_tool_classes`). Sales & Accounting's payment-reminders refuses a write or a send, no longer the words *reminders sent*. See <https://agentspecs.datalayer.tech/docs/scenes>.

## 0.5.21

- The CLI group is `agent specs` (was `agent agentspecs`): the docs, and the header of every spec an example's `app.py` builds (`# Built from app.py by \`agent specs build\``). See <https://agentspecs.datalayer.tech>.
- Web Investigator Demo says its UI as every demo does: the chat, after `"!replace"`.
- Assistant: its skills are events and jokes.

## 0.5.20

- Four Bedrock models, each by its US cross-region profile at AWS's US price: Amazon Ergo 1.0 (`bedrock:us.amazon.ergo-1.0`, $1.10 / $3.30 per million tokens) and Claude Haiku 5.5 (`bedrock:us.anthropic.claude-haiku-5-5`, $0.11 / $0.55, a 100,000-token window) offered; Z.AI GLM 5.4 (`bedrock:us.zai.glm-5.4`, Bedrock refuses the account) and Moonshot AI Kimi K3.1 (`bedrock:us.moonshotai.kimi-k3.1`, its price not confirmed) known and not offered. See <https://agentspecs.datalayer.tech/docs/agents/models>.
- Every enabled agent may switch to Ergo 1.0 and Haiku 5.5 (`model_additionals`).

## 0.5.19

- The neutral default agent is `assistant` (Assistant), was `conversationalist` (Conversationalist): Decide extends it. No alias: a spec naming `conversationalist` is refused.

## 0.5.18

- Every agent of the demo category is a demo by name and id: `online-shop-demo` (Online Shop Demo, its address and company online-shop-demo.agent.datalayer.ai), `jupyter-output-presenter-demo`, `text-normalizer-demo`, `text-normalizer-no-codemode-demo` (Text Normalizer Demo (No Codemode)) and `web-researcher-codemode-demo` (Web Researcher Demo (Codemode)). Shopper Demo 0.0.17 buys from the Online Shop Demo.
- No agent is named "<X> Agent": `checkpointer` (Checkpointer), `crawler` (Crawler), `github-maintainer` (GitHub Maintainer), `conversationalist` (Conversationalist, the neutral default that Decide extends), `hooks-reporter` (Hooks Reporter), `memory-keeper` (Memory Keeper), `project-manager` (Project Manager), `skill-runner` (Skill Runner), `weather-forecaster` (Weather Forecaster). The old ids are no alias: a spec naming one is refused.

## 0.5.17

- Web Investigator Demo 0.0.2: it says it has no GitHub tools (its inherited prompt said it had some), and drops the github tag.

## 0.5.16

- Web Investigator Demo (`web-research-demo` 0.0.1): the Web Investigator's public demo, without the github skill its agent inherits from the crawler, remembering nothing of its visitors.

## 0.5.15

- AgentCore identities: IAM's client is `datalayer-demo` (was `datalayer-platform`).

## 0.5.14

- The demos, Clouder and the Marketer are named by their own ids alone: the former ids `<agent>-anonymous-shared`, `steward-aws`, `aws-steward-agent` and `marketer-campaigns` leave `renamed_from_apps.json`, so a spec still naming one is refused as any unknown id is.

## 0.5.13

- A list inside a block takes the markers a top-level list does: `"!replace"` first starts it from nothing and `"!remove <ref>"` drops one entry (evals.cases, record.include, ui), while the rest of the block still merges. Clouder Demo (0.0.17) and Marketer Demo (0.0.13) replace their agent's tests, record items and UI with a public demo's.
- A former id resolves or is refused: an id of `renamed_from_apps.json` is read as the agent it is now, at the map's version; an id that is neither the catalogue's nor a former one is refused.
- Clouder is its own agent: steward-aws is folded into clouder (0.0.2), and Clouder Demo extends it.
- Data Analyst Demo (0.0.12) says where it works when asked without its notebook. Disaster Assessment (0.0.5): the wildfire beat is the Change Detector's alone.
- The month-end report challenge (a Battle) asks what a Month-end Closer can draft in its clock, five minutes.
- `agent_skills>=1.6.0`: `run_skill_script` answers what a script printed once, as stdout.

## 0.5.12

- The agents are named as who does the work, not the work: Bookkeeper (accounting), Change Detector, Crop Monitor, Disaster Assessor, Month-end Closer, Data Cleaner, Inbox Triager, and the others, each a patch version up; ship-or-fix is the Ship-or-Fix Judge, document-qa the Document Librarian.
- The Marketer is its own example: marketer-campaigns is folded into marketer (0.0.2).
- ai-analyst is named AI Analyst (was Workers AI Analyst).

## 0.5.11

- The anonymous shared agents are the demos: "<Agent> Demo", ids `<agent>-demo` (accountant-demo, clouder-demo, data-analyst-demo, …; were `<agent>-anonymous-shared`).
- Change detection answers what changed with a table: a markdown table in its words, one row per finding (the Disaster Assessment stage's flood beat).

## 0.5.10

- The anonymous shared agents are titled "Anonymous <Agent>" (was "<Agent> (Anonymous Shared)"), each a patch version up. The Guards page says what holds when the Guard is itself an agent.

## 0.5.9

- The agents' sources and docs name the agent CLI's `agentspecs` commands (`agent agentspecs run`, `build`, `validate`, `eject`; was `agent specs …`).

## 0.5.8

- The eight anonymous shared agents are named and described as such: "<Agent> (Anonymous Shared)", their descriptions saying so, each a patch version up.

## 0.5.7

- The Earthdata agents (Crop Monitoring, Disaster Assessment, Change detection) are told in so many words how to say what they did — "I searched", "I found", never "I downloaded" for imagery they only looked up. Crop Monitoring's imagery-available beat failed on "I downloaded".

## 0.5.6

- Change detection shows the granules it found as sources: asked which imagery shows a change, it gives them with `show_components`, one card per granule (dataset and granule id, date, cloud cover, its Earthdata page), before its words and even when it cannot measure the change. The Disaster Assessment stage's wildfire beat, which expects sources, was answered in words alone.

## 0.5.5

- The pickers (/agents/new's specs, the chats, `agent`) offer Blank (a model and nothing else) and Clouder in place of steward-aws: `blank` listed (the default), `clouder` says `listed: true` over steward-aws, `steward-aws` and `online-shop` (over blank) say `listed: false`. `listed: true` is said only by an agent that extends an unlisted one.

## 0.5.4

- 0.5.3 republished (its tag's tests still named `aws-steward-agent`): Clouder's id is `clouder` (was `aws-steward-agent`), its spec `agents/clouder.yaml`, no alias; the former application `aws-steward-agent` is the agent `clouder` (`renamed_from_apps.json`).

## 0.5.3

- Clouder's id is `clouder`; its release stopped at its tests.

## 0.5.2

- An agent says `example: true` to be one of the examples the Studio lists to start from (default false).
- A key `interface` or `deployment.hosted` does not know is refused, said as `interface.<key>` / `deployment.hosted.<key>`.
- The three agents written in Python (customer-interview, exchange-desk, report-from-a-file): their specs rebuilt from `app.py` (`agent specs build`); the Python Runner specs as the scaffold writes them.
- Cloud Steward is Clouder: its name, label and description.
- The Claude Code harness's capabilities comment says what holds, without versions.

## 0.5.1

- A saved spec may extend the catalogue spec whose id it carries (`id: accountant`, `extends: accountant`): a cycle is a catalogue spec met twice on the way up.

## 0.5.0

- **One Agent spec.** The application spec and the Cogs are merged into the agent's (`schema: agent/v1`, `extends`): an application is an agent. The five applications that carried a seed agent fold into it; the shopper's and the marketer's are `shop-at-online-shop` and `marketer-campaigns`; `renamed_from_apps.json` says each former id. The Cog specs are gone, duplicates of agent specs.
- The three agents written in Python import agent-runtimes' `Agent` (`agent_runtimes.agents`, was `Application` of `agent_runtimes.apps`); their specs are rebuilt with `agent specs build`.
- The UI plugins' modules are under `lib/agents/plugins` and export their Agent names (`defineAgentActivityPlugin`, `defineAgentComponentsPlugin`, `defineAgentComputerPlugin`, `AgentElementsPlugin`, `defineAgentPagePlugin`, `defineAgentRulesPlugin`).
- A session file's first line names the agent it is a session of under `agentspec {id, version}` (`SessionAgentspec`, was `app`, `SessionApp`); a UI plugin is registered `per: agent` (was `application`); the Poppy personal agent's identity is of subject `agent`.
- Anonymous Shared Runtime, capitalized as a name, in the comments and docs.

## 0.4.8

- The eight seed agents a signed-out visitor tries are **anonymous shared** applications: `apps/<agent>-anonymous-shared.yaml`, each `id` equal to its address (`marketer-anonymous-shared`, `shopper-anonymous-shared`, `accountant-anonymous-shared`, `traveller-anonymous-shared`, `terra-anonymous-shared`, `aws-steward-anonymous-shared`, `data-analyst-anonymous-shared`, `functional-analyst-anonymous-shared`); the `*-tryout` ids are gone. Their comments say the anonymous shared runtime and the platform account (`datalayer-platform`).

## 0.4.7

- The Code Explainer looks with its read, list, glob and grep tools rather than the shell. Event Response opens its report with the event, the place and the dates in the person's words.

## 0.4.6

- Accounting, asked to act (post, reconcile, send reminders), shows what it concerns as a choice to approve and never says it was done; a rule that asks first before a customer reminder. Crop Monitoring never says it downloaded, opened or saved a granule.

## 0.4.5

- Exchange Desk reads its turn through agent-runtimes' renamed module, `agent_runtimes.apps.poppy_company` (agent-runtimes 1.10.8 names its PAP files poppy).

## 0.4.4

- **`null` resets, every list adds up**: an Appspec attribute said `null` (`~`) is not inherited from its agent
  (`AppSpec.resets`, written back as `null` by `dump_app`), while one left out is; an empty list adds nothing. An
  application inherits its agent's `memory`, `goal`, `description` and `presentation` when it says none, and adds to
  its `tags` and `protocols`; the four public demos whose agent remembers say `memory: null`. Agent `extends`, Cogs
  and fragments follow the same rule: every list is cumulative (`ui` included, `!replace` and `!remove x` kept),
  mappings merge, an empty text inherits, `null` resets (`compose.merge_spec`).
- **An application said over its agent** (`docs/apps`, *Said over its agent*): what an Appspec and the agent it
  names both say under the same name is cumulative — a list the agent's entries and then the application's, each
  once (a reference known without its version, an object by its `id`, `plugin`, `name`, `tool` or `server`, the
  application's replacing the agent's in place), a mapping merged by the same rule, a scalar the application's,
  the agent's when it says nothing. An application's `ui` adds to its agent's UI plugins. One function,
  `compose.merge_app_onto_agent`; `apps.effective_app` applies it over `apps.resolved_agent_of` (a Cog, or an
  agent that extends, resolved first).
- **The Belgian Federal Assistant** (`belgian-federal`, listed): companies and VAT numbers (VIES), official
  addresses, Statbel, data.gov.be and the regional portals, transport now, and the tax files checked before they
  are filed, through `belgium-minfin`, `belgium-open-data`, `belgium-transport` and `belgium-regional-data` (each
  optional), with ten suggestions, one per case, and an exact Shield egress (the gateway, run1, core1). Its
  frontend tool set `belgian-federal` (`listOrganizations`, `pickOrganization`, `showBelgianServices`) and its UI
  `belgian-federal`: the person's organizations with their enterprise number, the company picker proposing the
  one with a valid number, the services by task, the company chosen in the chat's title bar.
- **belgium-tax checks**: `datalayer.yaml` and `belgium-minfin` class the three new checks as reads —
  `intervat_validate_listing` (the annual customer listing, the intra-Community statement),
  `intervat_validate_declaration` (the special declaration, EU VAT refund, prorata adjustment, new means of
  transport) and `ac4_validate_declaration` (an AC4 excise declaration); nothing is filed or sent.

## 0.4.3

- **The Belgian Federal Assistant** (`belgian-federal`): companies, tax checks, open data and transport in Belgium, through the belgium-minfin, belgium-open-data, belgium-transport and belgium-regional-data MCP servers; its frontend tools list your organizations and pick the one with a valid Business ID (enterprise number); ten suggestions, one per case.

## 0.4.2

- **The belgium-tax checks**: `intervat_validate_listing` (annual customer listing, intra-Community statement), `intervat_validate_declaration` (special declaration, EU VAT refund, prorata, new vehicles) and `ac4_validate_declaration` (excise declarations) classed as reads in `datalayer.yaml`, listed on `belgium-minfin`.

## 0.4.1

- **core1 and run1**: Datalayer's planes are served at `core1.datalayer.run` (IAM, Library, Spaces) and
  `run1.datalayer.run` (runtimes, inference, agents); `prod1.datalayer.run` and `r1.datalayer.run` are no longer
  served. The Shield egress allowlists of the Accountant, Steward (AWS) and Terra name the new hosts, and every
  identity's OAuth `issuer` and `discovery_url` read from `core1.datalayer.run`.

## 0.4.0

- **PAP is Poppy**: the protocol `pap` is `poppy` (named Poppy), with its protocol tools; the identities `poppy-company`,
  `poppy-person` and `poppy-personal-agent` (provider `poppy`); the stages and scenes `poppy-…`; the UI plugins
  `poppy-sign-in` and `poppy-purchase`; the tag `poppy`. The Appspec's `pap:` block, `x-pap` and the `pap:<domain>`
  connections keep their names. No alias: a spec listing `pap` under `protocols` is refused.
- **Belgian MCP servers**: `belgium-regional-data` (ODWB, Infrabel and City of Brussels, Opendatasoft queries), optional
  on the Data Analyst and the Functional Analyst; `belgium-minfin` adds the `belgium-tax` toolset
  (`intervat_validate_return`); the open data and transport servers list their new tools, and `datalayer.yaml`
  classes them all (`open_data_stats`, `shared_mobility_near`, `parking_availability`, `regional_data_search`,
  `regional_data_query`, `intervat_validate_return`).

## 0.3.0

- **Agents by their plain names**: the `worker-` prefix is gone from every agent spec's file and id
  (`worker-accountant` is `accountant`, `workers-ai-analyst` is `ai-analyst`), every reference in apps, teams, scenes
  and stages with it. `worker-approved-automation` is folded into `approved-automation`, its newer twin. No alias:
  a spec naming an old id no longer resolves.
- Change Detection takes 16384 output tokens; Crop Monitoring says the four steps of its crop-vigour scene, the chart
  among them.

## 0.2.1

- The Belgian MCP servers, through the Datalayer gateway: `belgium-minfin` (a VAT number checked in VIES; MyMinfin
  and Intervat once Datalayer's registration is granted), `belgium-open-data` (data.gov.be, transportdata.be, Statbel,
  BeSt Address) and `belgium-transport` (SNCB, De Lijn and TEC disruptions, Brussels road events, Blue-bike), each
  documented at <https://datalayer.ai/docs/mcp/toolsets>.
- The Accountant brings `belgium-minfin`; the Data Analyst and the Functional Analyst open data and transport; the
  Traveller transport — each optional, so the agent starts without a key.
- `datalayer` classes the twelve Belgian tools of its gateway, all reads.

## 0.2.0

27 November 2026.

- **No more `example-` and `demo-` specs: every agent and application is a plain spec for one work** (the user, 27 November 2026: "no more demo, example, just plain usable specs tailored for a well defined work"). The seed agents are unchanged. Old ids are gone, with no alias: a reference to one fails. Agents renamed: `example-simple` → `chat-agent`, `example-blank` → `blank`, `example-a2a` → `research-writer-a2a`, `example-a2a-researcher` → `researcher-a2a`, `example-a2a-writer` → `writer-a2a`, `example-subagents` → `research-writer`, `example-a2ui-agent` → `form-builder`, `example-a2ui-jupyter-output` → `jupyter-output-presenter`, `example-a2ui-restaurant` → `restaurant-finder`, `example-a2ui-viewer` → `ui-surface-designer`, `example-agentic-chat` → `world-clock`, `example-agentic-generative-ui` → `plan-tracker`, `example-human-in-the-loop` → `task-planner`, `example-backend-tool-rendering` → `weather-agent`, `example-haiku-generative-ui` → `haiku-writer`, `example-shared-state` → `recipe-builder`, `example-checkpoints` → `checkpoints-agent`, `example-compaction` → `story-writer`, `example-hooks` → `hooks-agent`, `example-parameters` → `project-agent`, `example-otel` → `telemetry-explorer`, `example-monitoring` → `usage-monitor`, `example-notifications` → `notifier`, `example-memory` → `memory-agent`, `example-inference` → `provider-switcher`, `example-guardrails` → `budget-guard`, `example-output` → `output-formatter`, `example-skills` → `skills-agent`, `example-mcp` → `web-researcher`, `example-codemode` → `web-researcher-codemode`, `example-evals` → `text-normalizer`, `example-evals-nocodemode` → `text-normalizer-direct`, `example-code-sandbox` → `python-runner`, `example-run-python-safely-in-the-cloud` → `worker-cloud-python`, `example-sandbox-colab` → `python-runner-colab`, `example-sandbox-datalayer` → `python-runner-datalayer`, `example-sandbox-docker` → `python-runner-docker`, `example-sandbox-eval` → `python-runner-eval`, `example-sandbox-jupyter` → `python-runner-jupyter`, `example-sandbox-kaggle` → `python-runner-kaggle`, `example-sandbox-modal` → `python-runner-modal`, `example-sandbox-monty` → `python-runner-monty`, `example-tool-approvals` → `approved-automation`, `example-human-approved-automation` → `worker-approved-automation`, `example-one-trigger-approval` → `one-shot-approved-task`, `example-one-trigger` → `one-shot-task`, `example-cloudflare` → `workers-ai-analyst`, `example-kagent` → `kagent-chat`, `example-github-repositories` → `github-repositories`, `example-decks` → `deck-writer`, `example-player` → `arena-player`, `example-document-agent` → `document-writer`, `example-harness-claude-code` → `coding-agent-claude-code`, `example-harness-codex` → `coding-agent-codex`, `example-harness-fast-agent` → `coding-agent-fast-agent`, `example-harness-gemini-cli` → `coding-agent-gemini-cli`, `example-harness-goose` → `coding-agent-goose`, `example-harness-opencode` → `coding-agent-opencode`, `example-harness-openhands` → `coding-agent-openhands`, `example-harness-pi` → `coding-agent-pi`, `example-agent-critic-loop-for-analysis` → `worker-analysis-critic`, `example-ai-creates-dashboards` → `worker-dashboard-builder`, `example-ai-explains-notebook-output` → `worker-notebook-explainer`, `example-ai-writes-pandas-code` → `worker-pandas-coder`, `example-analyze-excel-spreadsheet` → `worker-spreadsheet-analyst`, `example-build-notebook-with-one-prompt` → `worker-notebook-builder`, `example-cost-comparison-report` → `worker-cost-comparison`, `example-explore-sql-database` → `worker-sql-explorer`, `example-five-ai-agents-analyze-csv` → `worker-data-cleaning`, `example-five-notebooks-in-parallel` → `worker-parallel-analyses`, `example-resumable-etl-with-checkpoints` → `worker-resumable-etl`, `example-multi-agent-root-cause-analysis` → `worker-root-cause-analysis`, `worker-agent-reviews-sql` → `worker-sql-reviewer`. Agents merged, with their openers, tags, servers, tools and settings carried into the spec they join (a merge that would lose a trigger, an identity, a server, a tool or a skill is kept as its own spec instead): `plan-tracker` takes `example-tool-based-generative-ui`; `skills-agent` takes `example-full`; `web-researcher` takes `example-no-codemode`; `document-writer` takes `example-document-agent-sidebar`; `worker-analysis-critic` takes `example-gpt-and-claude-collaborate`; `worker-spreadsheet-analyst` takes `example-compare-two-spreadsheets`, `example-replace-excel-pivot-work`; `worker-data-cleaning` takes `example-multi-agent-data-cleaning`; `worker-resumable-etl` takes `example-long-running-agent-overnight`; `worker-sql-reviewer` takes `worker-optimize-sql-query-performance`; `worker-social-marketer` takes `worker-social-listening`. No id says `assistant` (the site says application for that word). Applications renamed: `demo-shop` → `online-shop`, `demo-marketer` → `marketer-tryout`, `demo-shopper` → `shopper-tryout`, `demo-accountant` → `accountant-tryout`, `demo-traveller` → `traveller-tryout`, `demo-terra` → `terra-tryout`, `demo-aws-steward` → `aws-steward-tryout`, `demo-data-analyst` → `data-analyst-tryout`, `demo-functional-analyst` → `functional-analyst-tryout`; the visitors' try-outs of the seed agents are `<agent>-tryout`, at their versions. The shop's backend tools are `online-shop-*` (`agent_runtimes.tools.online_shop`) and its catalogue `apps/online-shop/catalog.json`; the Stages name the deployments `accounting-stage`, `month-end-close-stage`, `crop-monitoring-stage`, `disaster-assessment-stage`, `change-detection-stage` and `code-explainer-stage` (a deployment's slug is a public address, and a bare one would be taken from the Stage that ships under its scene's name). Docs: Agents, Applications, Scenes, Stages. Tests: the whole suite (1388).

## 0.1.24

26 November 2026.

- **Tavily is a local process again, and optional for every agent that names it** (the user, 26 November 2026: "Put back tavily as local process but make it optional, so agent can launch on kagent without tavily"). Tavily's hosted server (0.1.22) left every codemode agent without its tools: codemode's registry reaches local servers and plain HTTP ones only, so a codemode agent saw Tavily with no tool. The `tavily` entry is `npx -y tavily-mcp` over stdio again, as in 0.1.21, with `TAVILY_API_KEY` in its environment, and the same five tools. `TAVILY_API_KEY` says no `egress` any more: it is read in that process and travels in no header; `GITHUB_TOKEN` keeps its own. The 37 agents that name `tavily` list it in their `optional` servers: it is started whenever the key is there, as before, and without it, or on an engine whose sandbox holds no secret (Kagent), the agent starts without search and says so, instead of being refused. Docs: MCP servers, Env vars, Agents. Tests: test_env_vars_egress, test_agents_optional (+1), the whole suite (1399).

## 0.1.23

26 November 2026.

- **Cloud Steward** (the user, 26 November 2026: rename AWS Steward to Cloud Steward): the agent, its application and its public demo are named Cloud Steward, and the agent and the demo introduce themselves so; the docs and the Dogwood example say it. What it reads is still AWS, and its descriptions say so. The ids stay: `worker-steward-aws`, `aws-steward-agent`, `demo-aws-steward`, the `steward` tag and the `aws-header` UI. `demo-aws-steward` is 0.0.12. Docs: Agents, Frontend tools, UI, Policies. Tests: test_apps.

## 0.1.22

25 November 2026.

- **Tavily is its hosted MCP server** (the user, 25 November 2026: "Switch Tavily to remote"): the `tavily` entry is Tavily's own server, `https://mcp.tavily.com/mcp/` over Streamable HTTP with `Authorization: Bearer ${TAVILY_API_KEY}`, no longer the `npx tavily-mcp` process that read the key in its environment. The key goes in the header so that it is in no address; the five tools keep their names (`tavily_search`, `tavily_extract`, `tavily_crawl`, `tavily_map`, `tavily_research`). The key is asked for as before, and a runtime that has none refuses the server before anything is sent. No Node.js is needed for it. Docs: MCP servers, Agents. Tests: test_env_vars_egress.
- **Where a credential is sent, on its env-var** (`egress`: `hosts`, `header`, `prefix`): a runtime engine whose sandbox may hold no secret (Kagent) gives the sandbox a placeholder under the variable's name and has the value put in at egress for those hosts alone. Declared for `GITHUB_TOKEN` (`api.github.com`) and `TAVILY_API_KEY` (`mcp.tavily.com`), both `Authorization: Bearer`. A key sent in an address or a body (`PIXABAY_API_KEY`) cannot be put in at egress and has none. Docs: Env vars. Tests: test_env_vars_egress (6).
- **The crawl skill asks no key** (the user, 25 November 2026: "Drop it"): its scripts fetch pages themselves and read no variable, yet the catalogue listed `TAVILY_API_KEY` on it, so an agent carrying crawl was told the skill was missing its key. `crawl` declares no variable and leaves the optional skills of the Marketer, the Shopper and the Traveller; web search is the `tavily` server's, which declares the key itself. Docs: Env vars. Tests: test_agents_optional (+2), the whole suite (1398).

## 0.1.21

25 November 2026.

- **The Bedrock models, cleaned** (the user, 25 November 2026: "remove retired, disable fable, use latest sonnet version"). Measured that day on the production Bedrock account, one small `converse` call each. **Removed**: Claude Opus 4 (`bedrock:us.anthropic.claude-opus-4-20250514-v1:0`) and Claude Sonnet 4 (`bedrock:us.anthropic.claude-sonnet-4-20250514-v1:0`), which Bedrock retired ("This model version has reached the end of its life"). They leave the catalogue with no alias; `RETIRED_MODELS` and `retired_successor()` (`agentspecs.models`) name the model that takes the place of each (Claude Opus 5, Claude Sonnet 5.5), for a service to refuse a saved spec that still names one in a sentence that says which model to use. **Disabled**: Claude Fable 5 stays known and not offered (`available: false`), its note saying what Bedrock answers now (`ValidationException`: "data retention mode 'default' is not available for this model"). **Added, and the default**: Claude Sonnet 5.5 (`bedrock:us.anthropic.claude-sonnet-5-5`), the latest Sonnet Bedrock lists, at AWS's list price for the US cross-region profile ($2.20 and $11.00 per million tokens, AWS price list published 23 November 2026). Every agent, team, op and example that named Sonnet 4.6 names Sonnet 5.5; Sonnet 4.6 stays offered, and the enabled agents list it among the models they may be switched to. Claude Opus 4.6, 4.8 and 5 answer on the account now; their notes say so, and they stay not offered until that is decided. Docs: Agents, Models. Tests: test_models, test_agent_models, the whole suite.
- **A disabled runtime engine is not one an agent may name** (review of this release): `RUNTIME_ENGINES` took every engine of the catalogue, so an engine with `enabled: false` stayed selectable and could be the default. It is the enabled ones alone now (`enabled_engines`), the default the first of them; a disabled engine stays in `RUNTIME_ENGINE_CATALOGUE`, an agent naming one is refused in a sentence of its own ("is not enabled"), and a catalogue with no enabled engine is refused as it loads. The three engines are enabled: nothing changes for a spec today. `runtime-engine.schema.json` says the rules the loader holds a spec to (the id's pattern, an https documentation address, harnesses listed once and not empty), and a test holds the schema to refuse what the loader refuses. The check that a versioned skill reference names the catalogue's version reads `optional.skills` too. Tests: test_runtime_engines (+13), test_skills_catalogue (+1).
- **The skills that act as the account say how**: `datalayer-whoami` and `events` ask the agent runtime they run beside for the identity (agent-runtimes 1.8.7, datalayer-skills 0.7.10) and read no key from the sandbox; `events` depends on datalayer-skills alone. The four skills that act as the account (`datalayer-whoami`, `events`, `datalayer-email`, `datalayer-library-publish`) list no variable, as before: their readiness is the runtime's to say.
- **Every Datalayer skill in the catalogue, with a name, a description and its marks**: the four memory skills and the identity skill of datalayer-skills get their spec (`datalayer-memory-add` *Remember Skill*, `datalayer-memory-search` *Recall Skill*, `datalayer-memory-list` *List Memories Skill*, `datalayer-memory-delete` *Forget Skill*, `datalayer-whoami` *Who Am I Skill*), each with its module, icon and emoji: a page that lists an agent's skills showed their bare ids. One naming pattern (*Image Skill*, *Video Skill*, *Library Publish Skill*), descriptions a person reads in a menu for `accounting`, `crawl`, `events`, `github`, `pdf` and `text-summarizer`, and an icon of their own for `datalayer-library-publish` (`upload`) and `image-stock` (`device-camera`). A new test holds every skill an agent or a cog names to a spec in the catalogue, with a name that is not its id and a description. Tests: test_skills_catalogue, the whole suite.
- **The runtime engines, as specs**: a new kind, `runtime-engines/`, one YAML each for `datalayer` (*Datalayer*, the default), `kagent` (*Kagent*) and `agentcore` (*AWS AgentCore*): its name, what it is, its documentation, its place where the engines are offered (`position`), the harnesses it runs (`harnesses`, null for any) and whether it is `enabled`. `RUNTIME_ENGINES`, `DEFAULT_RUNTIME_ENGINE` and `ENGINE_HARNESSES` are read from them, no list kept beside; `agent_runtime_engine_problems` refuses as before. `runtime-engine.schema.json` and the reference page are written by `python -m agentspecs.runtime_engines`. Tests: test_runtime_engines, the whole suite.

## 0.1.20

- **The person's Datalayer Spaces beside the conversation**: the UI spec and frontend tool set `spaces` (*Datalayer Spaces*: `spacesList`, `spacesListItems`, `spacesListItemsOfType`, `spacesOpenItem`, `spacesSaveItem`), run in the page with the person's own sign-in. An item opens in a tab of its own in the Spaces side panel, a document in a Lexical editor, a notebook in a notebook view, and is saved back to its space; signed out, each tool answers in a sentence. The Data Analyst, the Functional Analyst, Terra and the Steward for AWS carry it in a Spaces tab of the right panel, with the Document tab (`page-document`, new for Terra and the Steward; Terra gets `side-panels` with them), their demos too (`demo-data-analyst` 0.0.8, `demo-functional-analyst` 0.0.3, `demo-terra` 0.0.9, `demo-aws-steward` 0.0.11), and are told when to open and save. The frontend tools and UI catalogue pages follow. Tests: test_ui_side_panels, test_ui_page_tools, the whole suite.

## 0.1.19

- **The kernel tools under their editor's domain** (review of 0.1.18): the Data Analyst, Agent Shell and the two document examples say `notebookExecuteCodeInNotebook` and `documentExecuteCodeInDocument`, the names the notebook and Lexical adapters hand the model, no longer the bare `executeCodeInNotebook` and `executeCodeInDocument`. The frontend tool name check refuses a bare camel-case name whose notebook- or document-prefixed form is a tool, reads the tools of the sets declared `toolset: all` from a vendored inventory, and holds that inventory to agent-runtimes' export whether agentspecs is nested in agent-runtimes or beside it. Tests: test_frontend_tool_names, the whole suite.
- **The page notebook and document go in a side panel only** (`page-notebook`, `page-document`: placements `right` and `left`, right by default): their message placement drew a card with no editor and no kernel.

## 0.1.18

- **Every spec names the frontend tools as the page hands them**, which 0.1.17 left undone outside the seed agents (review of 0.1.17): the Pong and Space Invaders battles' goals and rubrics, the Player agent and application (`arenaWatch`, `arenaRead`, `arenaPongMove`, `arenaPongServe`, `arenaInvadersMove`, `arenaInvadersFire`), the Output example's sheet chart (`cellsReadRange`, `cellsInsertChart`), the Decks example and the Pitcher (`decksCreateDeck`, `decksUpdateSlide`, `decksPresent`...), the arena tool sets' and the notices' descriptions, and the docs (frontend tools, UI, battles). A new test refuses a spec in `agents`, `apps`, `battles`, `teams` or `scenes` that says the old name of a frontend tool (one whose normalized form is a tool while it is not). Tests: test_frontend_tool_names, the whole suite.

## 0.1.17

- **The Data Analyst fills its Notebook and Document tabs, also in its public demo**: `worker-data-analyst` 0.0.2 and `demo-data-analyst` 0.0.7 say the two tabs need no account and no filesystem; a new or blank document gets `documentInsertBlock` at once, an existing one is read first (`documentReadAllBlocks`). The notebook is the right panel's Notebook tab (`page-notebook`, the demo's layout `chat`), beside the Spreadsheet and Document tabs. The applications on the Data Analyst (`data-quality`, `model-choice`, `quote-calculator`, `report-from-a-file`, `ship-or-fix`, `supplier-comparison`), the Jupyter team and the notebook benchmark name `worker-data-analyst:0.0.2`. The notebook header's description follows.
- **The Functional Analyst wears 🔀**, the agent and its demo.
- **The notebook, deck, diagram and document surfaces**: the new UI specs `page-notebook` (*Notebook in the page*) and `page-document` (*Document in the page*, with its frontend tool set), and `page-react-flow` (*React Flow in the page*) with its tool set; a UI choice may name the `tab` it takes in the left or right panel (`UiChoice.tab`, refused anywhere else; in the Appspec's JSON Schema). The Data Analyst, the Functional Analyst and the Marketer place their surfaces in named right-panel tabs (Notebook, Spreadsheet, Document; Excalidraw, Mermaid, React Flow, Document; Deck, Document), their demos too. A new skill, `datalayer-library-publish`.
- **The frontend tools are normalized**: every frontend tool set names its tools in camel case under its domain, as the page hands them to the model: `deckCreate`, `sheetWriteRange`, `excalidrawAddElements` (was `datalayer_excalidrawAddElements`), `mermaidSetDiagram`, `reactFlowInsertShape`, `cellsReadRange`, `decksCreateDeck`, `notebookInsertCell` (was `insertCell`), `noticeShow` (was `show_notice`), `sidePanelOpen` and `sidePanelClose`, `arenaRead`. The seed agents' and the demos' instructions say the new names, the header tools too (`setBooksHeader`, `notebookSetHeader`...); a header UI's spec keeps `set_<its id>`, which agent-runtimes renames.
- **The public Library tools**: the frontend tool set and UI spec `public-library` (`publicLibrarySearch`, `publicLibraryList`, `publicLibraryPublishItem`, the last after the page asks the person to confirm), given to the eight seed agents.
- The UI catalogue and renderers pages are regenerated. Tests: the whole suite, held to the normalized names, the tabbed panels and the page notebook.

## 0.1.16

- **The Data Analyst** (the user, 23 November 2026: "rename 'Jupyter Data Analyst' to 'Data Analyst'"). A breaking change, with no alias: the agent `jupyter-data-analyst` is `worker-data-analyst` (*Data Analyst*), like the other seed agents, and its public demo `demo-jupyter-data-analyst` is `demo-data-analyst`; a spec, a team or an application still naming the old ids is refused. The applications on it (`data-quality`, `model-choice`, `quote-calculator`, `report-from-a-file`, `ship-or-fix`, `supplier-comparison`), the Jupyter team and the notebook benchmark name `worker-data-analyst:0.0.1`. Its description says it works in the Jupyter notebook you have open. Tests: the whole suite.

## 0.1.15

- The Traveller starts without Overture Maps (the user, 22 November 2026: "make the overture mcp server optional for traveller, we need to show traveller for anonymous visitors"): `overture:0.0.1` is among worker-traveller's optional servers and demo-traveller's connection to it is optional (demo-traveller 0.0.9); without the gateway's key it says once that it could not check restaurants and sights, and plans the rest.

## 0.1.14

- The plugins manager stands in the chat's footer row under the prompt (`agent.promptStatus`), not in a row of its own below it; its test reads the slot from the spec.
- The Composer portal's UI spec wears the pencil octicon.
- `example-a2ui-restaurant`: the agent behind the A2UI Restaurant example's Search, its model from the spec.
- **Loop is Agent** (the user, 22 November 2026: "Rename Loop to Agent all over the place ... We don't want to use loop naming anymore"). A breaking change, with no alias and no fallback, released with agent-runtimes 1.8.0:
  - the Appspec's schema is `agent.app/v1` (was `loop.app/v1`), the scene spec's `agent.scene/v1` (was `loop.scene/v1`), its JSON Schema `scenes/agent.scene.schema.json`; a spec still saying `loop.*/v1` is refused;
  - every UI spec and plugin manifest names its slots `agent.<slot>` (`agent.app`, `agent.chatHeader`, `agent.promptStatus`, `agent.chat.extras`, `agent.command`...; `loop.agent.available` is `agent.available`) and its plugin `@datalayer/agent-plugin-<id>` (was `@datalayer/loop-plugin-<id>`);
  - the theme `loop` is `agent` (`ThemeVariant.AGENT`);
  - the agent `loop-shell` is `agent-shell` (*Agent Shell*), the base agent named in the extension docs `agent-base`;
  - the docs and the specs' comments say the `agent` command (`agent apps validate`, `agent scenes rehearse`...).
  The generic loops (an agent's loop, the control-loop strategies, human-in-the-loop) keep their names. Tests: the whole suite.

## 0.1.13

- The protocol JSON Schema says what the catalogue checks on `roles`: each item matches the id pattern (lower-case letters, digits, hyphens) and `uniqueItems`, so a JSON Schema reader refuses `["Client"]` and `["client", "client"]` as the catalogue does.

## 0.1.12

- A protocol says the roles a runtime takes in it (the user, 21 November 2026: the protocols and harness engines pages driven by Reactor manifests): the new required `roles` of a protocol spec, lower-case ids each said once (`client`, `server`, `signer`, `verifier`, `directory`, `personal-agent`, `company`, `provider`, `buyer`, `shopper`, `agent`, `renderer`), on the ten protocols; agent-runtimes' protocol plugins describe these roles and carry them, with the rest of the spec, in their Reactor manifests. The reference page has a Roles line per protocol. Docs: Protocols. Tests: test_protocols
- The plugins manager on every application (the user, 21 November 2026): the new UI spec `plugin-manager` (`@datalayer/loop-plugin-plugin-manager`), a plug button in the chat's footer that opens Reactor's plugins manager, unless the application's spec leaves it out with `interface.plugin_manager_disabled: true`; listing it and leaving it out is refused; `agentspecs.apps.PLUGIN_MANAGER`. 74 UI specs. Docs: Appspec reference, the components page. Tests: test_ui, test_apps

## 0.1.11

- A UI spec's backend `entry_point` refuses empty dotted segments on either side of the colon (`a..b:c`, `a:b.`, `.a:b`): each side is dotted identifiers, as a Python object reference is.

## 0.1.10

- A UI spec says where its plugin is (the user, 21 November 2026: "make sure the specs has a way to identify the package and plugins class"): the new required `implementation` — the npm `package`, the `module` of the package that exports the plugin, the `export`, its `kind` (`plugin`, `plugins` for one per instance, `factory`), and an optional `backend` (`package`, `entry_point`) for a UI with a server side. A plugin registered per application is exported as a factory, one per source or UI spec as a list; anything else is refused. Every UI spec of the catalogue names its export in `@datalayer/agent-runtimes`. Docs: UI (`implementation`). Tests: test_ui

## 0.1.9

- The Composer on every application (the user, 21 November 2026): every application's chat has the Composer button (`composer-portal`) in its toolbar, listed in its `ui` or not, unless its spec leaves it out with the new `interface.composer_portal_disabled: true` (default `false`); an application that both lists `composer-portal` and leaves it out is refused. `agentspecs.apps.COMPOSER_PORTAL` names the plugin. The seed agents and their demos keep listing it. Docs: Appspec reference (`ui`, `interface.composer_portal_disabled`). Tests: test_ui

## 0.1.4

- The Analyst, the eighth seed agent (the user, 19 November 2026: "a seed agent in the technology family called Analyst, which will have mermaid and excalidraw frontend tools"): `worker-analyst`, enabled and offered by the pickers, works out how a system, a process or a plan fits together and draws it. Its frontend tools are two new page sets, `page-excalidraw` (the eleven tools of `@datalayer/reactor-excalidraw`) and `page-mermaid` (the six of `@datalayer/reactor-mermaid`: a source checked by Mermaid's parser before it is shown, refused with the line), with their UIs placed in the chat's right panel, one above the other; its title bar is the new `analysis-header` (subject, whether the diagrams parse, Draw on the canvas). Its public demo `demo-analyst` 0.0.1 draws what a visitor describes, or an example coffee shop's order flow, connecting to no server. Docs: the UI components page.

## 0.1.3

- Overture Maps for the Traveller (the user, 19 November 2026: "for traveller add also maps with https://overturemaps.org/"): the `overture` MCP server, Datalayer's gateway with its `overture` toolset (`https://mcp.datalayer.run/mcp?only=overture`, the person's Datalayer key, no other), Overture Maps' open places with no key — `overture_search_places`, `overture_place_details` and `overture_place_categories`, classed `read` under it and under `datalayer` (the gateway's table); it brings the `trip-map` plugin. worker-traveller holds it always and shows its options' places on a map with the new `show-trip-map` backend tool (agent_runtimes.tools.cards.show_trip_map, drawn by `trip-map` over Overture's open basemap); Overture for places, Google Maps for travel times when the person has a key. demo-traveller 0.0.7 connects `overture` read only in its owner's account and finds real restaurants and sights in any city, attributed (flights from Kiwi.com, stays still the example), on a map. Docs: UI components (trip-map). Tests: test_overture (4), test_apps (the demos' connections; the Traveller's Overture places), test_agents_optional, test_ui

## 0.1.2

- A sheet built a step a response (the user, 19 November 2026): the agents and demos that build a sheet with the `page-sheet` tools make all the calls of a step together in one response, `sheet_create` and `sheet_write_range` in one, then `sheet_format_range`, `open_side_panel` if the panel is closed and the title bar's header tool in the next, and keep single calls for later edits. One page call a response took more rounds than a person's message has. worker-accountant, jupyter-data-analyst, worker-steward-aws; demo-accountant (already 0.0.8 above), demo-jupyter-data-analyst 0.0.5, demo-aws-steward 0.0.9. Tests: test_ui_page_tools (every sheet builder listed, each told to build a step a response)

- The home page's demos start the MCP servers they can, read only: demo-shopper 0.0.12 searches Shopify's Global Catalog (`shopify`, anonymous) beside its test orders at the Demo Shop; demo-accountant 0.0.8 reads the demo Odoo books through the gateway's `odoo-accounting` toolset, in the demo account; demo-terra 0.0.7 searches NASA Earthdata (`earthdata`); demo-traveller 0.0.6 searches real flights on Kiwi.com (`kiwi`, its search alone). The Marketer's Discord and LinkedIn, and the Traveller's Booking.com and Google Maps, stay out: a person's own account, or a key the demo account does not hold.

- The Traveller's demo may use Google Maps (the user, 19 November 2026): demo-traveller (already 0.0.6 above) connects to `google-maps`, read only in its owner's account and optional, so it starts only with GOOGLE_MAPS_API_KEY among the demo account's own secrets (a billed key); without it the demo runs with Kiwi.com alone and says nothing of Maps. Its instructions name Maps' tools only as ones it may have. Tests: test_apps (the demos' connections; the Traveller's google-maps optional on GOOGLE_MAPS_API_KEY)

## 0.1.1

- A deck's outline in one call: `deck_add_slides` in the `page-deck` set, several slides at once, refused whole on one bad slide. The Marketer (worker-marketer, and demo-marketer 0.0.7) lays a deck out in one or two such calls and keeps `deck_add_slide` for a single slide added later.

## 0.1.0

- 0.0.220's content, released as 0.1.0: the chat's side panels and the agent's notices, teams on models the platform serves, the seven demo applications' new versions. 0.0.220 is superseded.

## 0.0.220

- The chat's side panels, left and right, and the agent's notices: page UIs and frontend-tool sets placed `left` or `right`; the deck and the sheet placeable in a side panel (the Marketer's deck, and the sheets of the Accountant, the Jupyter Data Analyst and the Steward for AWS, in the right panel).
- Teams: every member on a model the platform's inference serves.
- The seven demo applications' new versions: demo-marketer 0.0.6, demo-shopper 0.0.11, demo-accountant 0.0.7, demo-traveller 0.0.5, demo-terra 0.0.6, demo-aws-steward 0.0.8, demo-jupyter-data-analyst 0.0.4.

## 0.0.219

- Header UIs: buttons, drop-downs and indicators in the chat's title bar, set by the agent; the seven demo applications carry theirs (demo-marketer 0.0.5, demo-shopper 0.0.10, demo-accountant 0.0.6, demo-traveller 0.0.4, demo-terra 0.0.5, demo-aws-steward 0.0.6, demo-jupyter-data-analyst 0.0.2).
- A deck and a sheet the agent builds in the conversation: the `page-deck` and `page-sheet` frontend tools (the Marketer's and the Accountant's demos).

## 0.0.218

- **`image-stock`, a skill with optional keys** (the user, 18 November 2026): the skill spec of datalayer-skills' stock image skill (0.7.0, `datalayer_skills.skills.image_stock`) — stock photos searched on Unsplash, Pexels, Pixabay and Freepik, the credit line each provider asks for, a photo downloaded into the workspace. A skill takes `any_of_env_vars`, its activation rule: one at least of the variables it names, each also under `optional_env_vars`, must be set; with none the skill is not activated and the agent starts without it. `image-stock` names its four keys there (`UNSPLASH_ACCESS_KEY`, `PEXELS_API_KEY`, `PIXABAY_API_KEY`, `FREEPIK_API_KEY`), requires none, and takes `UNSPLASH_TIER` as an optional setting; the five are new env vars. `worker-marketer` carries the skill, optional, and its instructions say to show where a picture comes from and to put its credit line where it is used. Docs: [Skills](https://agentspecs.datalayer.tech/agents/skills), [Environment variables](https://agentspecs.datalayer.tech/agents/env-vars). Tests: test_agents_optional

## 0.0.217

- **`demo-shopper` 0.0.9 orders again, through an approval** (18 November 2026), with agent-runtimes 1.6.90, where a company's API answers an order a person approves with `403 approval_required` and the operation, for every caller. Its `write` and `buy` rules say `do_it` again, as before 0.0.8; its instructions say that a proposed order comes back as an operation with nothing done, that `pap_confirm` places it once, and that an operation's reference is no order number. The gateway approves the test order as the agent, as its owner lets it, and records it. Tests: test_apps, test_apps_pap, test_presentation

## 0.0.216

- **`demo-shopper` 0.0.8 browses and does not order** (the user, 18 November 2026). The Demo Shop's API placed a proposed order at once, with no approval asked, so a visitor's test order was approved by nobody. Until the shop's API holds an order to an approval, the demo's `write` and `buy` rules are `ask_first`: on the visitors' runtime nobody is there to ask, so a visitor's proposal (the shop's quote and its orders alike) is refused before it reaches the shop. It reads the catalogue, compares, adds up a basket from the listed prices and says that ordering needs an account for now. Tests: test_apps, test_presentation

## 0.0.215

- **The Jupyter Data Analyst is the seventh seed agent** (the user, 18 November 2026). `jupyter-data-analyst` says its `tagline` and its `presentation` as the six do, and the pickers offer it (`listed: false` is gone): the new agent page, the chats, the assign menu and loop offer seven. Its public demo, `demo-jupyter-data-analyst` 0.0.1, is a chat on the visitors' runtime, which has no notebook and runs no code: it answers from an example file of orders (Harbor & Pine Roasters, January to June 2026) whose profile, totals and three flaws were computed beforehand, shows the cell the agent would write for each answer, and says that nothing ran. It brings no card to the chat: its results land in the notebook's cells. Its firewall rule stays `["*"]`. Docs: agents (the firewall), agents' UI. Tests: test_agents_listed, test_presentation, test_apps, test_ui
- **`demo-shopper` 0.0.7 reaches the Demo Shop with read, propose and confirm alone** (18 November 2026). On the visitors' runtime a visitor's run is offered three tools of the one company it is let into (`pap_read`, `pap_propose`, `pap_confirm`), so its instructions name the shop's API paths for them — `/products`, `/products/find`, `/quote`, `/orders` — and no longer the shop's own MCP tools, which a visitor's call could not make: a test order is proposed, then confirmed, the approval the gateway records. Tests: test_apps, test_apps_pap

## 0.0.214

- **A presentation, in Markdown** (the user, 18 November 2026): the Appspec takes `presentation`, what the application is as one Markdown document, for a page that presents it beside its conversation (a panel its host adds, closed until opened); an agent takes `presentation` too, and `tagline`, what it does on its own in one line. Plain Markdown with four blocks a page draws in a way of its own: a paragraph, a bullet list (a check mark before each item), a note wholly in emphasis, and a paragraph holding only links, its actions, the one in bold the main button; the name and the emoji are the heading, so headings and raw HTML are refused, and a document is 4,000 characters at most (`agentspecs.presentation`: `presentation_blocks`, `presentation_problems`, `tagline_problems`). The six seed agents say theirs (`worker-marketer`, `worker-shopper`, `worker-accountant`, `worker-traveller`, `worker-terra`, `worker-steward-aws`) and their public demos repeat their agent's paragraph and list word for word, then say what the demo is and where to go next: `demo-marketer` 0.0.3, `demo-shopper` 0.0.6, `demo-accountant` 0.0.4, `demo-traveller` 0.0.3, `demo-terra` 0.0.4, `demo-aws-steward` 0.0.5. The reference writes an example of several lines as a block. Docs: [apps](https://agentspecs.datalayer.tech/docs/apps) (Its presentation), agents (`tagline`, `presentation`), the Appspec reference. Tests: test_presentation (new)

## 0.0.213

- **The Voyager is the Traveller, ids included**: `worker-voyager` is `worker-traveller` and the home page's demo `demo-voyager` is `demo-traveller`, with the names, descriptions, prompts, the `traveller` tag on the trip cards' backend tools and the seed-agent lists (🧭 kept). Tests: all

## 0.0.212

- **`demo-shopper` 0.0.5 confirms its test orders**: a `buy` rule with `do_it`, its one company being the Demo Shop, whose orders are test orders the gateway approves as the agent only when they move no money. Tests: test_apps, test_apps_pap, test_ui

## 0.0.211

- **The Shopper's public demo buys from the Demo Shop over the Personal Agent Protocol** (17 November 2026). `demo-shopper` 0.0.5 lists `pap` and connects to `demo-shop.agent.datalayer.ai` in its owner's account (`as: owner`, `access: write`, scopes `catalog:read` and `orders:write`, its API alone, Device Sign-In, the operations extension), reads and quotes with `do_it` rules, and places test orders the owner lets the gateway approve as the agent; its in-process `demo-shop-*` tools are gone. Datalayer's Demo Shop joins the hosted counterparts an example may reach. Tests: test_apps, test_apps_pap, test_ui

## 0.0.210

- **0.0.208 and 0.0.209 as published**: those two tags never reached PyPI (the Dogwood parser carried verbatim no longer matched agent-shield 0.2.21's); this version carries both, with the Shield's policy schema and its Dogwood parser as datalayer-agent-shield 0.2.22 publishes them. Tests: all

## 0.0.209

- **The Exchange desk's builder says its permissions as its spec does**: `exchange-desk/app.py` carries the scope descriptions 0.0.208 gave `exchange-desk.yaml`, and the spec is the builder's output again. Tests: all; agent-runtimes' example builds

## 0.0.208

- **Permissions said as the protocol's guide asks**: the catalogue companies' `pap.company.scopes` descriptions say what each unlocks, when a personal agent should ask for it and whether the task works without it (Demo Shop, Exchange desk, Bookkeeping desk). Docs: Applications › What it answers when called › Calling it (its API and MCP addresses, the errors, the scope descriptions). Tests: all

## 0.0.207

- **A gallery on an application's web page**: an operation of its `openapi` may carry `x-datalayer-gallery` (`true`, or its `title`) — a `get` that needs no input and answers `products`, items each with a `title` and an `image` — whose answer the web page shows as product cards (`OpenApiOperation.gallery`, `gallery_operation`); one per document. The Demo Shop's `listProducts` carries it. Docs: Applications › What it answers when called. Tests: test_apps_openapi
- **Buy from a shop**: the order beat's cue says its basket (*Place a test order of two tennis balls and the tennis racket.*) — each beat of a rehearsal is a conversation of its own, and *that basket* was none: the Shopper asked for *the basket we discussed* and the shop had no basket to order, so no `TEST-` number came back. The team's suggestion and the Shopper's starter say the same; the Demo Shop and the Shopper give the test order's number (`TEST-…`) as the tool answered it. Docs: the scenes reference. Tests: test_scenes, test_teams, test_stages

## 0.0.206

- **Buy from a shop**: the shop's member is `demo-shop`, its application's id, as the demo account's kept deployment names it and the nightly rehearsals reach it; the Shopper's link is `ask_demo_shop` (`shopper` 0.0.2). Docs: the scenes reference. Tests: all

## 0.0.205

- **Buy from a shop** (the user, 16 November 2026): a demo Stage — the team `buy-from-a-shop`, a person's Shopper in the browser (`shopper` 0.0.1, its one tool `ask_shop`) and the Demo Shop on a runtime, over A2A; its scene in three rehearsed beats (find the tennis gear, quote the basket, place the test order: nothing charged, nothing ships); the Stage kept running under the demo account (`shop`: `demo-shop`). Docs: the scenes reference. Tests: test_scenes, test_stages, test_apps

## 0.0.204

- **The Demo Shop** (the user, 16 November 2026): `demo-shop`, a company application for people's own agents and at its four addresses (`pap.company`: agent, openapi, mcp, web; `catalog:read`, `orders:write`), public at `demo-shop`, selling nothing. Its catalogue is a snapshot bundled beside it (`apps/demo-shop/catalog.json`): 24 products in five categories, their texts from DummyJSON, their photos from Shopify's Burst (Burst Some Rights Reserved) served from `images.datalayer.io`, each photo's source and licence recorded. Its `openapi`: `listProducts`, `findProducts`, `getProduct`, `quote` and `placeOrder` — a test order, nothing charged and nothing shipped — the one `x-pap` operation (`orders.place`). Its agent answers from five backend tools reading the snapshot (`demo-shop-list-products`, `-find-products`, `-get-product`, `-quote-basket`, `-place-test-order`), each bringing the new `product-cards` UI plugin. `demo-shopper` 0.0.4 shops there with the same tools. `show-comparison` and `show-basket` carry each product's photo. Docs: the Appspec reference, the UI components page. Tests: test_apps, test_ui

## 0.0.203

- **The Appspec's `openapi`** (the user, 16 November 2026): a top-level OpenAPI 3.1 document, inline or a path beside the spec, checked by `openapi-spec-validator` (a new dependency) — each operation named by its `operationId` (an MCP tool's name), said in its `summary`/`description` (its instruction to the agent), taking JSON (an object body, path and query parameters) and answering `200` with a JSON schema (what the agent answers); `agentspecs.openapi` (`openapi_operations`, `openapi_problems`, `ask_document`: an application without `openapi` answers one operation, `ask`). One source: `pap.company.operations` are derived from the operations carrying `x-pap` (`action`, `tool`, `summary`, `scope`), never written by hand (refused), never dumped; exchange-desk moved to `openapi`. Docs: [apps](https://agentspecs.datalayer.tech/docs/apps) (What it answers when called), the Appspec reference. Tests: test_apps_openapi, test_apps_pap

## 0.0.202

- **The tokenizer host for the exact-egress agents** (the user, 15 November 2026): every runtime downloads a tokenizer file from `openaipublic.blob.core.windows.net` (tiktoken's encodings); the Marketer reached it under `*:443`, the Accountant, Terra and the Steward for AWS were refused. Their `policy.shield.egress` names `openaipublic.blob.core.windows.net:443`. Tests: test_agent_policy

## 0.0.201

- **LinkedIn's session from Settings** (the user, 15 November 2026: LinkedIn's reCAPTCHA loops forever on the sign-in made from a runtime's browser on an AWS address; "Keep it in Vault per person — paste once in Settings › LinkedIn"): a new env var, `LINKEDIN_LI_AT` — "LinkedIn session cookie (li_at)", the value of the cookie named `li_at` on `www.linkedin.com` (not `JSESSIONID`, `bcookie`, `bscookie`, `liap` or `lidc`), with the steps for Chrome or Edge, Firefox and Safari, how long it lives (until a LinkedIn sign-out, about a year) and that it is a password. MCP servers take `optional_envvars`: given to the runtime when the account has them, never required. The `linkedin` server declares `LINKEDIN_LI_AT` there (the runtime writes it as the server's session, never in its env), its `setup` says Settings › LinkedIn first, and the Marketer's instructions name it beside Sign in to LinkedIn, which stays. Tests: test_agents_optional

## 0.0.200

- **The seed agents' egress** (the user, 15 November 2026): the Marketer, the Shopper and the Voyager reach the web only, `policy.shield.egress: ["*:80", "*:443"]` — any public address on ports 80 and 443, never another port nor a private, link-local, metadata, loopback, CGNAT or cluster address. The Accountant and Terra name each host, as the AWS Steward does: the Accountant Datalayer's gateway (its Odoo is the gateway's odoo and odoo-accounting toolsets; the gateway, not the pod, calls the person's Odoo), r1 and prod1; Terra the gateway, Earthdata Login, the CMR, LP DAAC's distribution and its CloudFront host (measured on an HLS granule), PyPI for earthaccess, r1 and prod1. `*:port` is agent-shield 0.2.21's; the carried schemas (`policies/shield-firewall.schema.json`, `policies/shield-policy.schema.json`) are 0.2.21's and `agent_policy_problems` takes it. [Agents](https://agentspecs.datalayer.tech/agents). Tests: test_agent_policy

## 0.0.199

- **datalayer-email**: a skill spec for datalayer-skills' email skill (0.6.0, `datalayer_skills.skills.email`): one email to the person whose agent this is, through Datalayer's mailer (the runtime's social token, IAM's `/social/mail`), never an address the agent names, a few a day, no mail credential (the user, 15 November 2026: "for email, you can create a skill in the datalayer-skill repo and use it"). `worker-marketer` carries it, optional, and its instructions say to send the person what they ask to get by email, to them alone. Its `x-api-budget` guardrail says when support is mailed: `alerts.at: [0.8, 1.0]`, once a month at 80% of the platform's month and once at its cap.

## 0.0.198

- worker-marketer: a Bluesky linked before its reads now fails hard (IAM 1.1.123: every Bluesky tool refuses with "Connect it again in Settings › Bluesky"), so its instructions say: if a Bluesky tool says to connect Bluesky again, tell the person to reconnect it in Settings › Bluesky; nothing on Bluesky works until then.

## 0.0.197

- **Where a UI goes in the chat** (the user, 15 November 2026: "make sure ui can be used to be injected in the chat itself (toolbar, header...) or as chat message (a2ui)"): a UI spec says its `placements`, its default first — `header`, `toolbar`, `footer`, `banner`, `panel` (the chat's own chrome) or `message` (a card in the conversation) — and a `ui` entry picks one with `placement`; `ui_choices_problems` refuses a placement the spec does not list. `browser-session`, `social-accounts`, `x-budget` in the header, `linkedin-link` in the banner (`loop.chatBanner`), the cards in messages.
- **Each of the six seed agents has UI in the chat and an A2UI message** (the user: "for the 6 agents, have such ui: for the chat itself, for the chat message (a2ui)"): five new header chips read from the conversation — `basket-total` (show-basket), `odoo-context` (odoo, odoo-accounting), `trip-summary` (travel-planning), `earth-area` (earthdata), `aws-savings-badge` (the recommendation tools) — and the post previews, the comparison, the basket, the reconciliation, the trip options, the scenes, the index and the savings drawn with the A2UI renderer (`renderer: a2ui`). Tests: test_ui (each seed agent collects a chrome UI and an A2UI message).
- Docs: agents/ui (`placements`), the components, renderers and Appspec pages regenerated.

## 0.0.196

- **An MCP server, a skill and a backend tool bring their own UI** (the user, 15 November 2026: "Add the ability for the mcp and skills to define a list of ui that will also be injected by the agent-runtime chat component so mcp and skill bring their own ui"): each takes `ui`, the same `{plugin, renderer}` list an agent says; `agentspecs.ui.brought_ui_problems` says what is wrong and `check_mcp_servers` refuses a server naming a plugin `ui/` does not have. The chat's UI is the agent's, then its running servers', its skills', its tools', each once.
- **The seed agents' UI comes from what they use**, each plugin one job (17 new UI specs): `shopify` brings `product-comparison` and `shopping-basket`; `odoo`, `odoo-accounting`, the `accounting` skill and Datalayer's gateway `bank-reconciliation`, `trial-balance` and `vat-summary`; `earthdata` (and the gateway) `earth-scenes` and `earth-index`; `kiwi`, `booking-com`, `google-maps`, `travel-planning` and `fare-and-stay-comparison` `trip-options`, `trip-itinerary` and `trip-budget`; `linkedin` its `browser-session` sign-in; `bluesky` `bluesky-post-preview`; the gateway `pap-sign-in`; datalayer-social's tools `social-accounts`, `x-post-preview`, `bluesky-post-preview`, `linkedin-post-preview` and `linkedin-link` (Link LinkedIn in Settings); `list-recommendations` `aws-savings`. The agents keep their own: the Marketer `x-budget` (its X budget guardrail), the Shopper `pap-sign-in` and `pap-purchase`.
- **The `show_*` backend tools** (`agent_runtimes.tools.cards`): `show-comparison`, `show-basket` (the Shopper), `show-reconciliation`, `show-trial-balance`, `show-vat-summary` (the Accountant), `show-trip-options`, `show-itinerary`, `show-trip-budget` (the Voyager), `show-scenes`, `show-index-result` (Terra) — read, approval auto, each bringing its card; the agents' instructions say when to call them.
- **`stripe`**, Stripe's official MCP server (https://mcp.stripe.com, Streamable HTTP, a sandbox agent API key as the Bearer, `STRIPE_TEST_AGENT_API_KEY`), **test mode only**, bringing `stripe-checkout` through the A2UI renderer: a Checkout Session's lines, total and currency, Checkout opening Stripe's page, its status on return; a live session refused.
- Docs: the field (agents/ui), the components and renderers pages regenerated, the server and the variable listed.

## 0.0.195

- **The Voyager** (the user, 15 November 2026: "Implement a new agentspec and add it after Account[ant] in the personal sidebar and the home page tabs"): `worker-voyager`, a travel companion that finds flights, stays, restaurants and things to do and puts them together into three trip options, each with a map link, a daily schedule, a budget with its total and the booking links; it books and pays nothing in this release, and says every price is a quote that can change. 🧭, enabled and listed (the pickers offer six agents). MCP servers `kiwi` (Kiwi.com's flight search, `https://mcp.kiwi.com`, anonymous, required), `booking-com` (Booking.com's partner server, `BOOKING_AFFILIATE_ID` and `BOOKING_DEMAND_API_KEY`, optional) and `google-maps` (Google's Maps Experience agent tools, `GOOGLE_MAPS_API_KEY`, optional); skills `travel-planning`, `fare-and-stay-comparison` and `dining` (implemented in datalayer-skills 0.5.0) and `crawl` (optional). The three env vars are new. Its demo, `demo-voyager`: a long weekend in Lisbon on example flights, stays and restaurants, no tool, nothing booked. Docs: [MCP servers](https://agentspecs.datalayer.tech/agents/mcp-servers), [Env vars](https://agentspecs.datalayer.tech/agents/env-vars).

## 0.0.194

- **X read and acted on through the linked account, within a budget** (the user, 15 November 2026: "move X read/write to iam but create a guardrail to cap the usage to a limited amount to avoid paying too much", then "we want to use a agent guardrail, not a iam cap"): datalayer-social's `social-read-x` (the person's own profile, someone's, a post, the person's timeline, posts and mentions, the replies to a post, a search of recent posts; read, approval auto), `social-reply-x`, `social-repost-x` (publish) and `social-like-x` (write), approval manual, each `linked_accounts: [x]`, through Datalayer's IAM with the runtime's social token. `worker-marketer` carries the four, optional, and drops the `x` MCP server (its `X_BEARER_TOKEN`) from its servers, optional servers and one-network group; the `marketer` application drops its X connection; the `x` server spec stays in the catalogue. A new `guardrails` section, `api_budget`: what a paid API costs, priced from its table kept as data, held to budgets per person per day and per month and for the platform per month, a read bounded in results; the Marketer declares `x-api-budget` (X's prices, USD 0.50 a day and USD 5 a month a person, USD 100 a month for the platform, 20 posts a read at most). Docs: [Agents](https://agentspecs.datalayer.tech/agents).

## 0.0.193

- **Bluesky, everything through the linked account** (the user, 15 November 2026: "for Bluesky, make it clear we can do everything"): datalayer-social's `social-read-bluesky` (the timeline, someone's posts, a thread and its replies, who liked or reposted a post, a profile, search of posts and people, the notifications, follows and followers; read, approval auto), `social-reply-bluesky`, `social-like-bluesky`, `social-repost-bluesky` and `social-follow-bluesky` (approval manual), each `linked_accounts: [bluesky]`, through Datalayer's IAM with the runtime's social token. `worker-marketer` carries the five, optional, and drops the `bluesky` MCP server (its app password) from its servers, its optional servers and its one-network group; the `marketer` application drops its Bluesky connection. The `bluesky` server spec stays in the catalogue. Docs: [Agents](https://agentspecs.datalayer.tech/agents).

## 0.0.192

- **ui/browser-session**: the UI spec of agent-runtimes' browser-session plugin (`@datalayer/loop-plugin-browser-session`): *Sign in to LinkedIn* in the chat's title bar (`loop.chatHeader`), opening the runtime's own browser at LinkedIn's login, so that the linkedin server reads and acts through the person's session.

## 0.0.191

- **LinkedIn with full access, on a browser session** (the user, 15 November 2026: "for linkedin, we need to use the embedded browser with the mcp server to allow full access"). worker-marketer carries the catalogue's `linkedin` server again, optional and counted in its one-network group beside the `datalayer-social` LinkedIn posting: the person signs in to LinkedIn from the chat, in their runtime's own browser (agent-runtimes' browser-session plugin), and the server reads and acts through that session — feed, posts and comments, profiles, companies, the inbox — sending a message or a connection request only once approved. Its instructions say so, and that without it LinkedIn lets it read nothing back. `linkedin.yaml` runs headless and says how its session is made and kept (that runtime's alone, gone with it). Tests: test_agents_optional

## 0.0.190

14 November 2026.

- **LinkedIn comes back to the Marketer, through IAM** (the user: "post through IAM for linkedin - try to have the full feature, reading also"). Two `datalayer-social` backend tools post as the person on the LinkedIn account they linked in Settings, through Datalayer's IAM with the runtime's social token: `social-post-linkedin` (one post, one image and its alt text) and `social-comment-linkedin` (a comment under a post the person names by its address). Both `action: publish`, `approval: manual`, `linked_accounts: [linkedin]`. `worker-marketer` carries them, both optional, and counts `social-post-linkedin` in its one-network group; its description, goal and instructions name LinkedIn again. The catalogue's `linkedin` MCP server, which needs a signed-in browser session, stays out.
- **What LinkedIn lets it read: nothing back.** Datalayer's LinkedIn application holds Sign In with OpenID Connect and Share on LinkedIn alone; reading posts, comments, reactions or a company page needs LinkedIn's Community Management API, not granted. No tool pretends to read LinkedIn, and the Marketer says so when asked how a LinkedIn post did. `social-accounts` says whether LinkedIn's posting grant holds.
- **The `marketer` application** names LinkedIn (no connection: the linked account alone) and follows its agent's group; `demo-marketer` drafts for LinkedIn too and has no LinkedIn numbers.

## 0.0.189

14 November 2026.

- **`datalayer-social`: the Marketer posts on the person's linked accounts, through IAM.** Three backend tools post to X and Bluesky as the person through Datalayer's IAM with the runtime's social token — the person's own token, narrowed to IAM's social routes and to that runtime while it runs — so the accounts' tokens never leave IAM and nothing is pasted: `social-accounts` (read) says which of X and Bluesky are linked in Settings; `social-post-x` and `social-post-bluesky` (publish, `approval: manual`) publish one post with up to four images, each waiting for the person's word. `worker-marketer` carries them.
- **A backend tool set up by a linked account** (`linked_accounts`), optional in an agent's `optional.backend_tools` and counted in its groups: the Marketer's one network at least is now one of X, Bluesky and Discord with their secrets, or an X or Bluesky account linked in Settings. The X and Bluesky MCP servers stay, optional, for reading.
- **An application's connection may be optional** (`optional: true`), when its agent says that server optional; an application follows its agent's groups through its own connections. The `marketer` application's three connections are optional — one network at least, as its agent — and its Bluesky connection reads (posting goes through the linked account). `demo-marketer`, which connects to none, needs none.

## 0.0.188

14 November 2026.

- **`optional`: what an agent starts without.** An agent's spec names the MCP servers and skills of its own it can do without (`optional.mcp_servers`, `optional.skills`), and groups of which at least one must be set up (`optional.at_least_one`). One without its secrets is left out, and the agent is told which, instead of holding the start back. The Marketer starts with one network at least of X, Bluesky and Discord, and without web search (`crawl`, `TAVILY_API_KEY`) or the repositories (`github`, `GITHUB_TOKEN`); the Shopper without web search. Terra's Earthdata login was never required (`sandbox_envvars`).
- **The Marketer drops LinkedIn.** `worker-marketer` no longer names the `linkedin` MCP server, nor do its description and instructions, the `marketer` application's connections and words, or the `demo-marketer` demo. The `linkedin` server stays in the catalogue.

## 0.0.187

14 November 2026.

- **`listed`: an enabled agent kept out of the pickers.** `listed: false` on an agent's spec (true unless said) keeps it off the new agent page, the chats, the assign menu and loop's pickers, which offer the agents that are enabled and listed: the home page's five. `example-simple`, the neutral default of blank applications and quick launches, `example-blank`, `example-kagent`, `example-one-trigger`, `worker-crawler`, `jupyter-data-analyst` and `jupyter-notebook-compactor` are enabled again and not listed, so the applications that name one (Decide, Quote calculator, Report from a file, Data quality, Model choice, Ship or fix, Supplier comparison) have nothing left to set up.

## 0.0.186

14 November 2026.

- **Five agents enabled: the home page's.** `worker-marketer`, `worker-shopper`, `worker-terra`, `worker-accountant` and `worker-steward-aws` are the catalogue's enabled agents, so the new agent page and loop's pickers offer these five. `example-blank`, `example-simple`, `example-kagent`, `example-one-trigger`, `worker-crawler`, `jupyter-data-analyst` and `jupyter-notebook-compactor` are disabled: still runnable by id, and an application naming one still runs, its page saying the agent is not enabled as setup.
- **The home page's live demos are applications of the catalogue**: `demo-marketer`, `demo-shopper`, `demo-terra`, `demo-accountant` and `demo-aws-steward`, chats on example data with no connection that a visitor signed out may talk to, each on its own agent (`demo-shopper` on `worker-shopper`, `demo-terra` on `worker-terra`, version 0.0.3). Tagged `demo`, they keep the face the home page shows.

## 0.0.185

14 November 2026.

- **0.0.185 is 0.0.184, released.** 0.0.184 was tagged but never published: its tests failed on four expectations the day's commits had left behind. `worker-accountant`, enabled, may switch to what ai-inference serves (`model_additionals: alibaba:qwen-max`), as every enabled agent; the `accounting` application has nothing left to set up; the protocols reference says PAP draft 1.0.

## 0.0.184

14 November 2026, tagged, not published.

- **`shopify`, the Shopify Global Catalog MCP server**: anonymous UCP catalogue reads (search and lookup with the Global Catalog extension, no cart, checkout or payment). Every catalogue call names Datalayer's UCP agent profile, <https://datalayer.ai/ucp/profile.json>.
- **`worker-shopper`**, the Shopper: finds and compares products on Shopify, and buys only through PAP and UCP with the person's approval.
- **`worker-terra`**, Terra: satellite imagery through the Earthdata MCP server.
- **`worker-accountant`** is enabled, in the galleries; **Datalayer's own MCP server** is enabled in the catalogue for everyone signed in.
- **PAP**: the catalogue entry says the version spoken, draft 1.0 (personal-agent-protocol 0.35); the PAP Stages put the domain beside a company's name on the sign-in and approval cards.

## 0.0.183

13 November 2026.

- **`runtime_engine: agentcore`**, the third engine: Amazon Bedrock AgentCore Runtime in the AWS account of the organization that launches the agent, the agent-runtimes image serving the spec as an AgentCore agent runtime. Like `kagent`, it takes the `pydantic-ai` harness only (`agentspecs.runtime_engines`). The spec's engine is the default a launch may override. `worker-steward-aws`, the Datalayer Steward for AWS, says `agentcore`. See [Agents](https://agentspecs.datalayer.tech/agents#runtime_engine-string-required).

## 0.0.182

13 November 2026.

- **`runtime_engine`: what runs and hosts an agent.** Every agent spec says it on the line after `harness`: `datalayer` (a Datalayer agent runtime, from the platform's pools or on your own machine) or `kagent` (a kagent Agent whose Harness is agent-runtimes, reached through kagent's A2A gateway at `/agents/{namespace}/{name}`, each conversation a session actor of Agent Substrate, suspended when idle and resumed on the next message). A spec without one, or naming another, is refused in a sentence, and `kagent` takes the `pydantic-ai` harness only (`agentspecs.runtime_engines`). Every agent of the catalogue says `datalayer`, the sandbox variant scaffolds included. See [Agents](https://agentspecs.datalayer.tech/agents#runtime_engine-string-required).
- **`example-kagent`**, a simple conversational agent with `runtime_engine: kagent`: the agent that kagent's `Harness`, `AgentTemplate` and `Agent` serve, with no MCP servers of its own (the template's remote MCP servers are added at start), the `eval` sandbox and no frontend tools.

## 0.0.181

12 November 2026.

- **The Steward's application is `aws-steward-agent`.** The application spec `steward-aws` (0.0.179) takes the id `aws-steward-agent`, with no alias, so its example is addressed `/studio/examples/aws-steward-agent`. Nothing else of the 12 November rename changes: its agent is `worker-steward-aws`, the tag `steward`, the name Datalayer Steward for AWS. A deployment of `steward-aws` is launched again under the new id.
- **The catalogue's skills load from datalayer-skills.** `accounting`, `crawl`, `events`, `github`, `image`, `pdf`, `text-summarizer` and `video` name `datalayer_skills.skills.<name>` (datalayer-skills 0.3.0), where their code moved from agent-skills, which is the framework alone from 1.4.0; their `install.command` is `pip install "datalayer-skills[skills]"`. The skill ids do not change, so no agentspec changes. `jokes` stays in agent-skills. The `video` skill says it zooms in and out on a point (`zoom_video`).

## 0.0.180

12 November 2026.

- **The odoo-accounting quarter-close tools, second round.** The `datalayer` and `odoo-accounting` servers class the twelve tools the Datalayer MCP server adds: `odoo_accounting_find_duplicate_bank_lines`, `odoo_accounting_check_vendor_payments`, `odoo_accounting_get_attachment` and `odoo_accounting_list_documents` read; `odoo_accounting_recode_bill`, `odoo_accounting_defer_expense`, `odoo_accounting_unlink_bank_feed`, `odoo_accounting_update_vendor_payment`, `odoo_accounting_cancel_vendor_payment` and `odoo_accounting_attach_existing_document` write; `odoo_accounting_remove_bank_line_twins` and `odoo_accounting_delete_bank_connection` delete. `odoo-accounting` now lists 73 tools. The gateway image refuses to build while a tool it serves has no class.

- **The Steward's week is a document.** The backend tool `recommendations-report` now writes the report as a document of the Datalayer editor, a page of the Space its application is granted to write (`permissions.spaces`, `write`), and sends the page's link through the application's channels; it says that it writes (`action: [read, write]`), so an application does it alone only when a rule of its own names the tool, as `steward-aws` does, and is asked first otherwise. A Space grant names one Space of its owner's, which a catalogue cannot know: `steward-aws` says where its owner adds it, and without it the report stays text and says so. `worker-steward-aws` says where the document is.

## 0.0.179

12 November 2026.

- **The AWS Account Agent is now Datalayer Steward for AWS** ("the Steward" in running text), as AWS's trademark guidelines put a third party's name before "for AWS". The ids change with it, with no alias: the application `aws-account-agent` is `steward-aws`, the agentspec `worker-aws-account` is `worker-steward-aws`, and the tag `account-agent` on its agent and its backend tools is `steward`. The read role the specs name is agent-runtimes' `aws/steward-read-role.yaml`. A deployment of the old application or agent is launched again under the new ids. The backend tools and the Dogwood example keep their names: they say what they read or enforce. See [Applications](https://agentspecs.datalayer.tech/apps/reference).

## 0.0.178

11 November 2026.

- **The AWS Account Agent's week and its urgent findings.** The backend tool `recommendations-report` reads a deployment's recommendations of the last days from its record and sends their report through the application's channels; `aws-account-agent` runs it every Monday at 8:00 and names `email` as its channel, which also carries a recommendation recorded with `severity: high`. See [Applications](https://agentspecs.datalayer.tech/apps/reference).

## 0.0.177

11 November 2026.

- **The AWS Account Agent's recommendation card.** `worker-aws-account` binds `record_recommendation` to the `a2ui-surface` renderer: each recommendation recorded is drawn as a card with its evidence, estimate, change and rollback, and *Approve* and *Dismiss*. Approve means the person accepts it and is handed the change to apply; the agent applies nothing. The application `aws-account-agent` keeps `approvals` in its record. See [Applications](https://agentspecs.datalayer.tech/apps/reference).

## 0.0.176

11 November 2026. Carries 0.0.175, which was bumped and never tagged.

- **The AWS Account Agent.** The agentspec `worker-aws-account` reads an AWS account's cost recommendations, right-sizing findings and spend with a read-only role, and records each saving with its evidence, its estimate and a fix to review. Its backend tools are `aws-cost-optimization-hub`, `aws-compute-optimizer`, `aws-cost-explorer`, `record-recommendation` and `list-recommendations`. The application `aws-account-agent` runs it as a worker every day at 7:00: it reads and records on its own, asks before any change, and leaves deleting and buying to the person. Its tests plant findings and check the safety cases. A Dogwood example allows an account change only after the same recommendation was approved within the hour. Its egress names each host it reaches instead of `*`: Cost Explorer and Cost Optimization Hub in us-east-1, STS and Compute Optimizer in each commercial region enabled by default, and Datalayer's inference and IAM, all on 443. A test fails on a wildcard in its egress. See [Applications](https://agentspecs.datalayer.tech/apps/reference) and [Policies](https://agentspecs.datalayer.tech/policies).
- **AgentCore Memory.** The memory spec `agentcore` is Amazon Bedrock AgentCore Memory in the person's own AWS account. Its turns are kept as events of the person in the agent's session, and its long-term records are searched in namespaces that name `{actorId}`. An agentspec names the memory with `memory_config.memory_id` and `region`. See [Memory](https://agentspecs.datalayer.tech/agents/memory).

## 0.0.175

11 November 2026.

- **Decisions, a kind of the catalogue and a capability an agent names.** `agentspecs/decisions` says how an agent decides: the `model` asked typed decisions (a model of the catalogue whose capabilities say `decisions`), the `questions` it answers (`noul`, `choice`, `score`), and the limits of one call (`max_questions`, `max_text_length`). One spec, `jev` (Jev at Cloudflare Workers AI). An agent decides only when its spec says `decisions: jev:0.0.1`, written as `memory` is; the capability brings the `decide` backend tool, asked of that spec's model. `agentspecs.decisions` refuses, in sentences: a decisions spec whose model is not of the catalogue or answers no typed decisions; an agent naming a spec that is unknown, of another version or not enabled; an agent listing `decide` under `backend_tools` without naming `decisions`. `example-simple` names `decisions: jev:0.0.1` and no longer lists `decide`. See [Decisions](https://agentspecs.datalayer.tech/agents/decisions).

## 0.0.172

10 November 2026.

- **A game's contestant played by a decision model.** A Battle's contestant may say `decision_model`, a model of the catalogue that answers typed decisions: the page asks it a choice on what the arena shows its side and makes the move it chooses. Only on an application in the browser of a game, never with `overrides`; a model that is not of the catalogue, or answers no typed decisions, is refused. In `pong` and `invaders`, Red is played by Jev (`cloudflare:wrk/typesafe/jev`); Blue stays a Player. See [Battles](https://agentspecs.datalayer.tech/battles).

## 0.0.171

10 November 2026.

- **Gateway rate limits in the policies spec**. `policies/shield-policy.schema.json` is agent-shield 0.2.19's, verbatim (`SHIELD_SCHEMA_SOURCE_VERSION` 0.2.19). An organization document may carry `rate_limits: {requests, tokens, connections}`, each `{rate, per: second | minute}`. These are what each person may use, across tools, models and agents, through the organization's AgentCore Gateways, and they are pushed to the Gateways as Gateway rate limits when the organization runs on AgentCore. A team or session document that carries them is refused, and so is an empty section. See [Policies](https://agentspecs.datalayer.tech/policies).

## 0.0.170

9 November 2026.

- **An AgentCore Gateway as an MCP server**. A remote MCP server may say how its bearer is minted for the run with `auth`: `kind: agentcore-gateway` and the `identity` its inbound authorizer trusts, an Identity of the catalogue issued by `aws-agentcore` that speaks `mcp` (`aws-agentcore-gateway`). The runtime sends the inbound token its identity provider obtains as the bearer; the spec writes no `Authorization` header. `agentspecs.mcp_servers` refuses, in sentences, an `auth` on a local server, on one not reached over Streamable HTTP at an https URL, beside an `Authorization` header, or naming an identity that is not in the catalogue or not AgentCore's. One example, `agentcore-gateway-example`, off by default. See [MCP Servers](https://agentspecs.datalayer.tech/agents/mcp-servers).
- **Dogwood temporal policies in the policies spec**. `policies/shield-policy.schema.json` is agent-shield 0.2.18's, verbatim (`SHIELD_SCHEMA_SOURCE_VERSION` 0.2.18): a document may carry `dogwood: {policies, mode}`, a Dogwood policy set — Cedar, and `when temporal { … }` over the session's request, response and error events, AgentCore Policy's language — in `enforce` or `log_only` mode. It is validated as it is read: the temporal clauses by agent-shield's parser, carried verbatim as `policies/dogwood.py` (a test holds it to the package's own), AgentCore's quotas (20 temporal policies, 3 temporal operators in one, a 24-hour window at most), and the Cedar by `cedarpy` when it is installed (the new `cedar` extra); without it, `PolicySpec.dogwood_notes` says the Cedar was not checked. Five catalogue examples, organization documents off by default: an approval before a payment, at most five transfers an hour, at most three payees a day, a running total of payments, and spend per session in `log_only`. The policies page gains an Enabled and a Dogwood column, each example's set, and a section on Dogwood. See [Policies](https://agentspecs.datalayer.tech/policies).

## 0.0.169

9 November 2026.

- **The organization's ceiling on the firewall**: `policies/shield-policy.schema.json` is agent-shield 0.2.16's, verbatim — an organization document may carry `firewall: {egress, ingress}`, the most any of its agents' `policy.shield` is granted (a team or session document may not). `SHIELD_SCHEMA_SOURCE_VERSION` is 0.2.16, so the test holding the copy skips an older agent-shield.
- **Every agent says who it acts as.** `identity` is required on every agent of the catalogue: the 156 that act for the person they answer to are `datalayer-acting-agent`, the 19 that run unattended on a schedule, an event or once are `datalayer-service-agent`; the Marketer, the Crawler, the nightly data checks and the GitHub agent keep theirs. See [Agents](https://agentspecs.datalayer.tech/agents) and [Identities](https://agentspecs.datalayer.tech/identities).

## 0.0.168

9 November 2026.

- **Identities, a new kind.** [`agentspecs/identities`](https://agentspecs.datalayer.tech/identities): who is acting when an agent acts — a person, an agent, an application, an organization, a visitor or a service — issued by Datalayer IAM, the Personal Agent Protocol, Amazon Bedrock AgentCore Identity or an organization's OIDC provider; how a caller proves it (`inbound`), the token the agent holds (`workload`), where third-party credentials are kept and for which providers (`credentials`), key `custody` and `consent`, and for PAP what the protocol binds. Twelve in the catalogue; refusals for a PAP identity without its block, an AgentCore authorizer without a discovery URL of its form or any claim to check, a shared secret verified outside Datalayer, a workload token by user id, a vault for a visitor. An agent says who it acts as with `identity:` — the Marketer, the Crawler, the nightly data checks and the GitHub agent do.

## 0.0.167

The Marketer lists and forgets what it remembers — worker-marketer (memory: mem0 already) gains datalayer-memory-add, -search, -list and -delete, as the Crawler; its system prompt says to use them and never to delete everything without the person's confirmation of how many

## 0.0.166

8 November 2026.

- **The Crawler Agent remembers.** [`worker-crawler`](https://agentspecs.datalayer.tech/agents) declares `memory: mem0` (it was `ephemeral`): what the person asks it to keep outlives the runtime, under their account and the agent (user, agent), as every mem0 agent of the catalogue. Its skills gain `datalayer-memory-add`, `datalayer-memory-search`, `datalayer-memory-list` and `datalayer-memory-delete`, the memory skills of [datalayer-skills](https://github.com/datalayer/skills), which the runtime finds through the `agent_skills.skills` entry points of the installed package, with no skill spec of their own in this catalogue. Its system prompt says to use them when the person asks to remember, recall, list or forget, and never to delete everything without their confirmation of how many.

## 0.0.165

8 November 2026.

- **An agent's network rule, in its spec.** An agent takes a [`policy`](https://agentspecs.datalayer.tech/agents) mapping, its own ask of the Shield beside the policies catalogue, with one section, `shield`: agent-shield's firewall rules. `egress` is what the runtime may reach beyond the platform's own endpoints: `*` alone (any public address, any TCP port), or exact hosts, `host:port`, IPv4 addresses and CIDRs with an optional port. `ingress` is who may reach the agent's ports: `platform` (the default), `*`, or addresses and CIDRs with the agent's port. The section is validated against agent-shield 0.2.14's schema, carried verbatim as `policies/shield-firewall.schema.json`, and held to what the firewall takes (`agent_policy_problems`): no private or reserved address in egress, no wildcard host (a firewall sees addresses, not names), `*` alone, each entry once; `policy` takes `shield` only.
- **Every catalogue agent declares `policy.shield.egress: ["*"]`**: the MCP servers and tools they run call out (`npx tavily-mcp`, a package registry), and the runtime's boundary refused them. A test holds every catalogue agent to it.

## 0.0.164

8 November 2026.

- **Three agents out of the picker.** [Customer Interviewer](https://agentspecs.datalayer.tech/agents), Document Q&A and Mail Triage Assistant are `enabled: false`, so the new-agent page no longer offers them. The applications built on them keep running them and name the agent as setup: Support Desk (Document Q&A) and Inbox triage (Mail Triage Assistant). Customer interview runs the Customer Interviewer Cog, which stays enabled.

## 0.0.163

8 November 2026.

- **The Titan embedding models priced.** [`bedrock:amazon.titan-embed-text-v1`](https://agentspecs.datalayer.tech/agents/models) (1536 dimensions, what an agent's memories are embedded with) and `bedrock:amazon.titan-embed-text-v2:0` (1024, 512, 256) are in the models catalogue, by the ids ai-inference's `POST /api/ai-inference/v1/embeddings` meters them under, with AWS's on-demand price in US East (N. Virginia): $0.10 and $0.02 per million input tokens, no output (AWS's price list of 2026-11-06, read 2026-11-08; the same as genai-prices). ai-inference charges an embedding call by it instead of recording it as not priced. The capability vocabulary gains `embeddings`: an embedding model runs no chat, and a chat picker leaves it out.

## 0.0.162

8 November 2026.

- **Two Odoo servers on the Datalayer MCP server, both on.** [`odoo`](https://agentspecs.datalayer.tech/agents/mcp-servers) no longer runs `uvx mcp-server-odoo` (a third-party server given the Odoo key, off): it is the gateway's generic `odoo` toolset at `https://mcp.datalayer.run/mcp?only=odoo` — context, companies, models, fields, searches, grouped aggregates and record writes, 13 tools. `odoo-accounting` (`?only=odoo-accounting`, 61 tools) is on too. Both take the bearer `${DATALAYER_API_KEY}`; the gateway reaches Odoo with the person's `DATALAYER_ODOO_URL` and `DATALAYER_ODOO_API_KEY`, in one company per session (`&odoo-company=<name or id>`, else the person's default). Each spec lists exactly the tools the gateway's code registers for its toolset, with the gateway's description of each; the two share no tool. The seven accounting workers reach both servers. The MCP servers page names every tool.

## 0.0.161

8 November 2026.

- **The odoo-accounting quarter-close tools classed.** The `datalayer` and `odoo-accounting` MCP servers class the twelve tools datalayer-mcp-server 0.0.104 adds (services 97c856123, 7c55984cd, ba2039b47): `odoo_accounting_find_document`, `list_attachments`, `list_vendor_payments`, `vat_close_check` and `intervat_xml` read; `import_ubl_bill`, `attach_document`, `reset_to_draft`, `book_bank_line_split`, `prepare_vendor_payments` and `record_return_submission` write; `delete_draft` deletes. The gateway's image refuses to build while a tool it serves has no class here.

## 0.0.160

8 November 2026.

- **PAP at draft 0.4 in the protocols catalogue.** [`pap`](https://agentspecs.datalayer.tech/agents/protocols) says `spec_version` *draft 0.4*, the version the runtimes' PAP plugin speaks since `personal-agent-protocol` 0.32.0.

## 0.0.159

8 November 2026.

- **A company's website at PAP draft 0.4**. The [company role](https://agentspecs.datalayer.tech/apps/reference#apppapcompany) gains `web_unscoped` (a browser signed in for the person has everything the account can do on its website, `web.unscoped`; needs the `web` interface) and `web_disabled` (personal agents are asked to use its agent and APIs, not its website, `web.disabled`; it then lists no `web` interface and offers `agent` or `openapi`); both off by default. The protocol versions a company serves are the platform's, never an Appspec's.

## 0.0.158

8 November 2026.

- **Mem0 says where an agent's memories are kept.** The [mem0 memory](https://agentspecs.datalayer.tech/agents/memory) is kept in PostgreSQL (pgvector) on a Datalayer runtime, under the user and the agent's id, so a paused agent resumed on a new runtime reads its memories back; it embeds through ai-inference (`bedrock:amazon.titan-embed-text-v1`, 1536 dimensions) and keeps what the agent said as it said it, with no extraction LLM, and so declares no secret (`required_env_vars: []`); a local run keeps mem0's defaults and the person's own `OPENAI_API_KEY`.

## 0.0.157

8 November 2026.

- **Battle rubrics judge what the judge sees** (B5). The judge now reads a contestant's tool calls, its members' answers and surfaces, and the arena after the play, so each catalogue [Battle](https://agentspecs.datalayer.tech/battles)'s `llm-judge` rubric names that evidence: the sheet and the deck *in the arena* (no longer what the contestant "reports"), a player's `arena_watch` or `arena_read` and a cannon not hit by a bomb it was warned of (Space Invaders), a paddle's calls and moves (Pong), figures read from the books as the tool calls show (the invoice race, the month-end challenge), and "what it could not check" said only where a figure could not be checked.

## 0.0.156

7 November 2026.

- **A company publishes its public skills** (decided by the user). The [company role](https://agentspecs.datalayer.tech/apps/reference#apppapcompany) gains `publish_skills`: off by default; on, the application's `skills` are published to personal agents as a `skill_index` (PAP 0.3 §9.4) — only those whose SKILL.md says it is public and that need no secret, which the platform decides at Ship; a company publishing skills names skills.

## 0.0.155

7 November 2026.

- **A company at PAP 0.3 as published**. The [company role](https://agentspecs.datalayer.tech/apps/reference#apppapcompany) gains `sign_in_disabled` (`auth.disabled`: the company offers personal agents no sign-in and answers them signed out only; one admitting nobody signed out is refused), and the application's `avatar` is served to personal agents as the company's logo (`organization.logo_uri`). Nothing of draft 0.4 (`web.unscoped`, `web.disabled`, `supported_versions`) and no `skill_index` yet.

## 0.0.154

7 November 2026.

- **The Social Marketer's skills** (the user: web crawl, events, GitHub, image, video and PDF for the marketer agents). [`worker-social-marketer`](https://agentspecs.datalayer.tech/agents) carries `github`, `image`, `video` and `pdf` beside `crawl`, `events` and `text-summarizer`; the Marketer application's agent, `worker-marketer`, has carried all nine since 0.0.149.

## 0.0.153

7 November 2026.

- **How a call reaches a provider** (the user). Every [model provider](https://agentspecs.datalayer.tech/agents/model-providers) says `via`: `ai-inference` — Datalayer holds the account and a runtime's call goes through its inference service, metered in credits (Bedrock, Azure OpenAI, Alibaba, Cloudflare) — or `direct` — the agent calls the provider itself with the person's own key, the models' `required_env_vars`, nothing through ai-inference (OpenRouter, Anthropic, OpenAI, Ollama). Required; a provider saying neither is refused. `openrouter:anthropic/claude-opus-5.5` is on, called directly with `OPENROUTER_API_KEY`.

## 0.0.152

7 November 2026.

- **OpenRouter, and Claude Opus 5.5 through it** (the user). An eighth [model provider](https://agentspecs.datalayer.tech/agents/model-providers), `openrouter`: one OpenAI-compatible API and one key in front of the models of many vendors, a model named `openrouter:<vendor>/<model>` as OpenRouter lists it; the [model](https://agentspecs.datalayer.tech/agents/models) `openrouter:anthropic/claude-opus-5.5` — the current frontier Opus, 1M of context, OpenRouter's list price of $4 and $20 a million tokens — needing `OPENROUTER_API_KEY`, a new env var; switched off in the catalogue as the other direct-vendor models are, since a Datalayer runtime's model calls go through ai-inference.

## 0.0.151

7 November 2026.

- **Jokes loads from its module** (the user: every skill enabled). `jokes` was the one path-based skill, `path: jokes` relative to a skills folder the pod never configures, so it could not load there; agent-skills 1.2.1 ships `agent_skills.skills.jokes` (and `agent_skills.skills.accounting`, which `accounting` already named), and the spec names the module like the eight others.

## 0.0.150

7 November 2026.

- **Published as 0.0.150**: 0.0.149 was tagged and never published — its docs build refused two relative links, to the evals and models catalogues, which now point where they are published, on datalayer.ai. The content is 0.0.149's, below.

## 0.0.149

7 November 2026.

- **Image and Video Skills, every skill enabled** (the user): two skills of agent-skills 1.2.0, [`image`](https://agentspecs.datalayer.tech/agents/skills) — snapshots of pages and video frames; images resized, cropped, converted, optimized, thumbnailed — and [`video`](https://agentspecs.datalayer.tech/agents/skills) — recordings of pages; videos trimmed, transcoded, optimized, framed, turned to GIF; the seven others turned on, now that the runtime image installs `agent-skills[skills]` with Chromium and ffmpeg; the Marketer's agent carries all nine.
- **Stages** (the user: the Stages moved out of the landing's code into the catalogue, so that a Stage is made from a scene, an application or a Battle). A new kind, [`stages`](https://agentspecs.datalayer.tech/stages): something of the catalogue put on stage, and where it plays — exactly one of a `scene` played whole, an `app` or a `battle`; `deployments`, each member on a runtime to the slug of the deployment that answers for it, checked against the scene's cast or its team's members, refused on a scripted scene and on a Battle; `public`, whether it has a page that needs no account. A Stage wears what it stages — its name, face and description — unless it says otherwise. Thirteen in the catalogue: the five demo Stages Datalayer keeps running (`sales-and-accounting`, `month-end-close`, `crop-monitoring`, `disaster-assessment`, `coding-agent-behind-the-shield`, with their demo deployments), the six scripted protocol Stages (PAP's four, UCP's, PACT's), one application on its own (`accounting`) and one Battle (`pong`).
- **Evals confirm a Battle's result** (the user): a Battle names `evals` of the catalogue — `eval`, `config`, `says` — run on every contestant once the referee has a verdict; the winner is declared only when its evals all pass, else the result shows what failed and no winner. Every catalogue Battle carries a `max-duration` against its clock and an `llm-judge` with a rubric on its goal. An eval not in the catalogue, or one the platform cannot run, is refused.
- **Space Invaders**: the second arena, `frontend-tools/arena-invaders.yaml` (`arena_read`, `arena_invaders_move`, `arena_invaders_fire`, `arena_watch` streaming) and the `invaders` Battle, two Players at one wave, a cannon each; the Player's agent carries both arenas' tools.
- **Bluesky, LinkedIn and Discord enabled** (the user): the three servers are offered in the catalogue; what each needs to run — the runtime image's node and the built Bluesky server, a signed-in LinkedIn session, Docker for Discord — is said on each server's page.
- **Discord MCP server** (the user): `discord`, SaseQ's discord-mcp — a Discord server through a bot, 81 tools classed off its README (reads; sends; writes; deletes), run in Docker over stdio with `DISCORD_BOT_TOKEN` and `DISCORD_GUILD_ID`; off on the platform until a runtime can run it. The Marketer speaks on Discord too: its application, its agent and its Frame name the server, and the Frame says it never moderates on the brand's behalf.
- **The Marketer** (the user): an application, [`marketer`](https://agentspecs.datalayer.tech/apps), that plans a campaign and drafts the posts for X, Bluesky and LinkedIn in the brand's voice over the three new MCP servers, remembers the voice and what worked through `mem0`, and publishes, messages or connects only once the person has approved that exact text (its rules: reads done, publishing and sending asked first, deleting and buying left to the person); its agent, `worker-marketer`, and its Frame, `marketing` — honest claims, one voice fitted to each network, approval before anything goes out, what the audience said read back.
- **X, Bluesky and LinkedIn MCP servers** (the user): `x`, X's own remote server at https://api.x.com/mcp read with an app's bearer token (`X_BEARER_TOKEN`, enabled); `bluesky`, brianellin's bsky-mcp-server run with node from the runtime image, signed in with a handle and an app password (`BLUESKY_IDENTIFIER`, `BLUESKY_APP_PASSWORD`, `BLUESKY_SERVICE_URL`); `linkedin`, stickerdaniel's mcp-server-linkedin run with uvx through a signed-in browser session (no key). Each with its documentation, sign-up and key links, its setup sentence and its tools classed; the two that need a local process or a browser session stay off until the runtime image carries them.
- **An MCP server says where to read about it and get its key** (the user: a detail page for each MCP server): `documentation_url`, `signup_url`, `api_key_url` and `setup`, a sentence on how it is set up, on every server of the catalogue; the generated catalogues carry them with the tags, the env, the sandbox env vars and the tools' action classes.
- **Overriding an application on stage** (the user: as agent specs override through [extension](https://agentspecs.datalayer.tech/modularity/extension), a Battle's contestant and a scene's cast member override some of their application with `overrides`): `model`, `instructions`, `skills`, `context`, nothing else; a model that is not in the catalogue is refused; on a contestant that plays a scene, every member played in the page. In the four races and challenges, Red now plays with Alibaba Qwen-Max (`alibaba:qwen-max`), Blue with its application's own model. Documented on the [extension page](https://agentspecs.datalayer.tech/modularity/extension#overriding-an-application-on-stage), the Battles and the Scenes pages, and the scene reference.

## 0.0.148

6 November 2026.

- **A Player** (the user: a generic player application with the orb as avatar, for the Pong battle). [`player`](https://agentspecs.datalayer.tech/apps), an application that plays at an arena drawn in the page — reads it, moves, serves, and is told where the ball is — over a new browser agent, `example-player`, whose frontend tools are the Pong arena's (`arena-pong`); its avatar is the orb. The `pong` battle's two contestants are Players, Left and Right, in place of two coding agents. The ball is served at a random angle; the arena says where it arrives on each side, and the Player moves to that height at once. The Sheet Maker wears the cat (the user: the cat for the spreadsheet; no owl exists among the characters, so the Deck Maker wears the paper clip, as the user then asked).

## 0.0.147

6 November 2026.

- **A frontend tool set may say which of its tools stream** (`streams`): called once, each keeps pushing events the harness tells the model as turns it did not ask for. The first such set is the Pong arena's, `arena-pong`: `arena_read`, `arena_pong_move`, `arena_pong_serve` and `arena_watch`, which streams — the arena drawn in the page by Datalayer's Battles tells each contestant where the ball is as it moves. The `pong` battle's goal names them.

## 0.0.146

6 November 2026.

- **Battles in a deck or a sheet** (the user: battles on the home page using the decks and cells visuals). A race or a challenge may name an `arena` too, the visual its contestants work in: a `deck` each builds slide by slide, a `sheet` each fills cell by cell; a game still needs an arena that keeps a score (`pong`, `invaders`), and a game in a `deck` is refused. Two applications of the catalogue play them in the browser, [`deck-maker`](https://agentspecs.datalayer.tech/apps) and [`sheet-maker`](https://agentspecs.datalayer.tech/apps), and two races: [`deck-race`](https://agentspecs.datalayer.tech/battles), *Create a deck*, and `sheet-race`, *Create a spreadsheet*, the first to finish winning. The catalogue holds five battles.

## 0.0.145

6 November 2026.

- **Battles: a new spec, under `agentspecs/battles/`** — scenes composed against each other. A Battle is two or more `contestants`, each a scene of the catalogue played whole or one application, given the same `goal` at the same instant under one clock (`clock_seconds`, ten at least), and a `referee`: three variants, one referee contract — a `race` is decided by `first_done`, a `game` by the `score` of its `arena` (`pong`, `invaders`, drawn in the page as UI plugins with frontend tools), a `challenge` by the `measure` of a Guard with a number signal. Refused as it is read: fewer than two contestants or two with one id, a contestant naming a scene and an app or neither, a game without an arena or an arena elsewhere, a referee deciding otherwise than its variant, a challenge without its Guard, a clock under ten seconds, an empty goal; and, checked against the catalogue, a scene, an app or a Guard it does not hold, at the version named. Three to start: [`invoice-race`](https://agentspecs.datalayer.tech/battles), two Sales & Accounting pairs on the same Odoo books; `pong`, two coding agents at the arena; `report-challenge`, two Month-end Close agents scored by the new [`report-quality-guard`](https://agentspecs.datalayer.tech/guards), an `outcome` Guard a Cog judges for completeness and grounding (`quality` between 0 and 1, `ungrounded_figures`). The catalogue holds thirteen Guards.
- **Two more Tracks, for the ends of the whitepaper's risk range** (section 5.4): [`drafting`](https://agentspecs.datalayer.tech/tracks), ninety days of what ran, what was found and decided and what was produced, for the Op's owner only, nothing fed to Organizational Memory — a low-risk drafting Op; and [`regulated`](https://agentspecs.datalayer.tech/tracks), ten years of everything, readable by Compliance and Legal and produced to an external auditor on request, personal data kept out — a clinical, legal or public-sector Op. The catalogue holds four: `drafting`, `standard`, `financial-reporting`, `regulated`.
- **Guards extend a Policy; the Guardrails kind is gone.** A Guard's `extends` names a [Policy](https://agentspecs.datalayer.tech/policies) of the catalogue (`default:0.0.1`; `organization-baseline:0.0.1`, the strictest, for the Sensitive Data Guard), and a Guard naming a Policy the catalogue does not hold is refused as it is read. The resolved Guard carries `policy`, the Policy's `id:version`, and nothing of its document; `policy_of(guard)` gives the `PolicySpec`, `policy_ref` the catalogue's `id:version` of a reference, `guards_extending` takes a Policy. The six guardrail profiles under `agentspecs/guardrails/` (permissions, token limits, data scope and handling, approval policy, tool limits, audit, content safety) and their page are removed: what may be done is the Policy's rules. The [Guards page](https://agentspecs.datalayer.tech/guards) says the new contract; the Permission Guard checks the launching identity against the Policy's rules.
- **Personal Agent Protocol:** a `poppy:` scope name is accepted like any other, on a company and on a connection: draft 0.3 no longer reserves the prefix.
- **Personal Agent Protocol:** a company's operations are version 2 of the extension: the personal agent asks the person about every one, so `pap.company.operations[].allows` and `user_approval_required` are gone with the standing permissions they gave, refused as unknown fields, and each operation names its `tool`. `pap_propose` is a `write`: a company may do a POST at once. Bookkeeping Desk 0.0.3 and the two-companies scene say each payment is approved every time.

## 0.0.140

30 October 2026. Two more scene backdrops. `minimal`: each member a glowing circle in its own colour, no name and no emoji, thin luminous lines between them, on a dark ground in every theme. `orb`: each member Datalayer's orb in its own colour, swirling as it works, with luminous lines and a light that flows with each message. `coding-agent-behind-the-shield` rehearsed on Datalayer and recorded: OpenCode read README.md and explained the repository; its edit was refused by the Shield under *Change a file*, README.md unchanged. exchange-desk's `app.py` and its spec say the same again.

## 0.0.139

30 October 2026. A spec's `color` is a palette name — a role (`primary`, `accent`, `glow`…) or a hue (`red` … `rose`, `slate`, `gray`, `stone`) — or a `#RGB`/`#RRGGBB` hex; any other value is refused in a sentence that lists the names, which follow primer-addons' palette (`agentspecs.colors`, checked against it). Every colour of the catalogue is a name, so it follows the theme. code-explainer, asked to change a file, tries the edit and the Shield refuses it. The catalogue's verified sentences in a builder's words; the references with an anchor per choice.

The documentation brought up to the specs: the Appspec page says the repository lent to a computer, the avatar and the voice, tests and what was verified, what is kept and where it goes, and lists the whole catalogue; the scenes page the scripted scenes and the real recording; a Frontend Tools page (the `cells` set, the example-output modes); the agents page the `harness` field; the models and outputs pages the current catalogue. The schema descriptions, and so the generated references, no longer cite planning ids; Gemini CLI's reason for not being offered and OpenCode's description say it in plain words. The references' choices are headings, so their links resolve (no broken anchors). The catalogue's verified sentences say where an application was tried in a builder's words (live on Datalayer, on its date), without cluster names or planning ids; so do the scenes' unverified lines, the speech register's notes and the pap protocol tools' note.

## 0.0.138

29 October 2026. An Appspec may lend its computer one repository, `permissions.computer.repository` (an `https://` URL at a full commit sha, never a branch), checked out as a harness's workspace when it starts; `code-explainer` is lent Jupyter Kernel Client at `69a6f13`, its commands decided by its Rules. A fourth scene backdrop, `space`: glowing round marks with a halo, on a ground of dots, grid, triangle mesh and rings, luminous lines and a light that flows with each message. `example-harness-opencode`: on Datalayer its model calls go through ai-inference, on the platform's models and paid in credits, with no `ANTHROPIC_API_KEY` of the account's.

## 0.0.137

29 October 2026. A sixth demo stage, `coding-agent-behind-the-shield`: a coding agent lent one repository to read, asked to explain a file, on the `hero` backdrop, with its script and its rehearsal. Its one member, written inline, is a new application, `code-explainer`, whose agent is OpenCode (`example-harness-opencode`) behind the Shield: *Read the repository* is done, *Change a file* (write, delete) is left to a person, so the edit it is asked for is refused under that rule. A member whose agent runs a coding harness acts in **its workspace**: `WORKSPACE` (*its workspace*) is a name a rehearsal line may use for such a member's steps — `Code Explainer → its workspace: *README*` — and `harness_of` says which harness a member runs; a step in the workspace of a member that runs none is refused in a sentence. A scene's recording has its place and its reader: `recording_path` (`<id>/recording.json`, beside the specs) and `scene_recording`, which reads the transcript a stage exports (version 1) and refuses anything else in a sentence. The demo scenes are held whole by a test — a cue said and a narration per beat, every member placed, every beat rehearsed with words it must say and its time — and every one says `backdrop: hero`. The [scenes page](https://agentspecs.datalayer.tech/scenes) says the backdrops, the workspace lines and the recording.

## 0.0.136

29 October 2026. A scene's stage says its `backdrop`: how the stage is drawn, here and wherever the scene plays — `studio` (characters with speech balloons, each message flowing along its line: the drawing every scene had), `hero` (round faces on a deep tint, thin lines, a dot that flies with each message) or `plain` (boxes and arrows that do not move, for a printout or a slide); `studio` when unsaid, so every scene written before draws as before. `Backdrop` is an enum of the spec and `SceneStage.backdrop` its field, with its default; the [scene spec reference](https://agentspecs.datalayer.tech/scenes/reference) and the [scenes page](https://agentspecs.datalayer.tech/scenes) say it.

## 0.0.135

28 October 2026. The five hosted MCP servers are remote servers, reached by the runtime itself: `datalayer`, `odoo-accounting` and `earthdata` (the Datalayer gateway, `https://mcp.datalayer.run/mcp`, the toolset chosen with `only=`), `huggingface` and `kaggle` (their own hosts) name `transport: streamable-http`, a `url` and `headers: {Authorization: "Bearer ${…}"}`, no `command` and no `args`; the `npx -y mcp-remote` bridge they went through stops existing (a Datalayer runtime's pod reaches the gateway and no package registry, and its image carries no `mcp-remote`: the home page's demo scenes on r1 answered that their tools could not be reached). Their envvars, actions tables and everything else kept. The [MCP servers reference](https://agentspecs.datalayer.tech/agents/mcp-servers) says the two shapes: a remote server names a url and headers, a local one a command (and, listening over HTTP, the url its command listens at). agent-runtimes 1.5.89 connects to a remote server with these fields.

## 0.0.134

28 October 2026. A `cells` frontend toolset (`frontend-tools/cells.yaml`, 0.0.1): the Cells plugin's `AgentTools` bundle — `cells_read_range`, `cells_write_range`, `cells_insert_chart`, `cells_list_charts`, `cells_select_range` — run on the page, on the grid the person sees. `example-output` names it (`frontend_tools: - cells:0.0.1`) and gains a SHEET CHART mode: asked to chart the spreadsheet already shown, it reads the grid's used range and inserts the chart over it, below the data, instead of writing a block; the *Chart the spreadsheet* suggestion asks for a column chart of the three regions by month.

## 0.0.133

28 October 2026. `example-output` gains a SPREADSHEET mode: one fenced \`\`\`csv block named by its first line (`# filename: <name>.csv`), drawn with Datalayer Cells in the agent-runtimes outputs example's Sheet tab; the *Sales spreadsheet* suggestion asks for twelve months of sales by region; the FILE mode now takes any extension but csv and tsv, and its suggestion asks for a YAML file.

## 0.0.132

28 October 2026. The fourth harness is pi, not Gemini CLI (the user's decision): `pi` is offered — Earendil's pi coding agent 1.4.0 as published, driven through the pi-acp 0.0.34 adapter (MIT), which speaks ACP over stdio and spawns the `pi` executable; `session/load` through pi's own session files (`resume: load`); `AGENTS.md`, `.pi/skills`; the register says why pi-acp over @automatalabs/pi-acp (in-process, an older pi). Gemini CLI is described and not offered (`enabled: false`, `unavailable_because`: its API host is outside a Datalayer runtime's boundary, unrouted and unfunded); the three other sentences name the four as Claude Code, Codex, OpenCode and pi. `example-harness-pi` beside the other harness agents. Reference page regenerated.

## 0.0.131

28 October 2026. The catalogue's three applications written in Python — `customer-interview`, `exchange-desk`, `report-from-a-file` — import the application API from `agent_runtimes.apps`, where agent-runtimes 1.5.88 moved it from `agent_runtimes.loop.apps` (no compatibility alias, so an older runtime does not load them and a newer one loads nothing from the old path).

## 0.0.130

28 October 2026 (0.0.129 was tagged with the same content and never published: its release tests failed on pytest-asyncio 1.4.1's new warning under `filterwarnings = error`; the loop scope is now set). The catalogue offers four harnesses — Claude Code, Codex, OpenCode and Gemini CLI — and says why the others are not offered.

- **`unavailable_because` on a harness** (the restriction to four): a harness with `enabled: false` says why in a sentence, and an offered one says nothing — refused at load otherwise, as an application's is. `offered_refusal(id)` is the sentence the runtime, `loop --harness` and the Studio say when a harness that is not offered is named; `custom` keeps its own sentence.

- **fast-agent, goose and OpenHands are not offered today**: described as before (their specs, register entries and capabilities tables stay), each with its reason — not drilled on Datalayer, and the runtime image carries no adapter for them. The reference page lists them under *Not offered today*, apart from the offered four and the listed tier.

- 0.0.128 (27 October 2026). **Inbox triage is offered**: the `google-workspace` MCP server, the `worker-mail-triage` agent and the `inbox-triage` example are enabled — Gmail of the person the application acts for, connected in Google's own consent screen through Datalayer's IAM, the server in its external OAuth provider mode reached with an access token minted per call. The worker may be switched to the models ai-inference serves (`model_additionals`), as every enabled agent. `inbox-triage` no longer says `unavailable_because`; what it was tried on says no real mail has been read yet. Tests: 666 passed.

- 0.0.127 (27 October 2026). A company application may offer the `web` interface (PAP draft 0.3): its pages, a person's browser joining their Session through the one-time-code form; `pap.company.interfaces` lists at least one way, each once. The `pap` protocol-tools table classes `pap_feedback` — reporting a task the company does not offer (§8.3: its domain, the task, a description without personal data) — as `send`. Schema and reference regenerated. Tests: 666 passed.

- 0.0.126 (27 October 2026). **Personal Agent Protocol draft 0.3** in the `pap` block. A company's `scopes` are objects: `name` (an OAuth scope, never under the reserved `poppy:` prefix), `description` (what it allows, published as the company's `auth.scopes`), and, when the Maker says so, the hints `changes` (`none`, `reversible`, `irreversible`) and `personal_data`, published as `auth.scope_hints` — left out, they are derived from the Rules classes of the tools behind the scope. New: `company.excluded_tasks`, the tasks it does not offer through the protocol, each `task` (at most 200 characters) with an optional `alternative` — `instructions` (at most 2000 characters), `references` (`web` with its `url`, `openapi` with its `url` and `operation_id`, `mcp` with its `url` and `tool`), or both. A connection's scopes are never `poppy:` either, and its `sign_in` stays the order of preference, what the company offers now read from its issuer's `grant_types_supported`. The list-of-strings form of a company's scopes is refused. The Exchange Desk and Bookkeeping Desk examples say their scopes so. Schema and reference regenerated. Docs: apps (`pap`), protocols (draft 0.3). Tests: 666 passed (19 new).

- 0.0.125 (25 October 2026). `interface.avatar`'s words name the avatars agent-runtimes now contributes beside Datalayer's drawings: the orb of `@datalayer/design`, `orb` (iridescent) and `orb-theme` (the theme's colours), thinking while a turn runs, and the ten characters clippy.js publishes, `clippy-js-clippy` to `clippy-js-bonzi` — Microsoft's, fetched from jsDelivr when shown, never kept. Ids, so the shape is unchanged. Schema and reference regenerated.

- 0.0.124 (22 October 2026). An application may run in the `vscode` theme: `ThemeVariant` gains `vscode`, as Appearance lists it since primer-addons 1.0.41 added the VS Code theme.

- 0.0.123 (21 October 2026). The harness capabilities table gains `auto_run`: the commands a harness runs without asking its client, as data — one anchored regular expression per family, read from the harness's own source for the version the register pins, never guessed; a pattern that does not compile or is not anchored is refused. Claude Code's is its read-only command allowlist (Claude Code 2.1.300, the Claude Agent SDK 0.3.300 that `@agentclientprotocol/claude-agent-acp@0.91.0` pins): `cat`, `wc`, `echo`, `ls`, `git status`, `gh pr view`… in eight families; every other catalogue harness lists nothing. The reference page says how many families each harness runs unasked. The platform reads it so that its *ask me first* on a command knowingly excludes them and a run of one is never an action against an application's rules.

- 0.0.122 (21 October 2026). The session file's entry kinds gain `rule`: a rule the person added to or took back from a session (`{rule: {...}}` or `{removed: name}`), kept in the record so a session resumed from it has its Rules again.

- 0.0.121 (21 October 2026). The session file's `lineage.imported_from.exported_by` is the exporter's uid, a string, as the record's `imported` entry and the platform's session listing say it; the line's own `owner` and `exported_by` stay `{uid}`.

- 0.0.120 (21 October 2026). The session file's JSON Schema says the entry kinds as an enum (an entry's `kind`, the session line's `kinds`), so a reader validating against the schema alone refuses `kind: shell` as `parse_line` does.

- 0.0.119 (21 October 2026). **The session file and the harness capabilities table**. A new kind, `sessions/`: `datalayer-session-1.yaml` says the `datalayer-session/1` JSONL format — the session line first (or the team line, then each seat's session line), one entry line per record entry after it, redacted — its caps (20 000 entries, 64 MB), the three states (`open`, `paused`, `ended`), the entry kinds a file may carry (the record's, and the session's audit rows `paused`, `ended`, `swapped`, `cloned`, `imported`, `exported`, `titled`), the redaction rules by name and the refusal sentences every reader says word for word; `agentspecs.sessions.parse_line` validates a line (an unversioned first line, another version, an unknown kind, an entry without `at`, a team line without its seats, each refused in the spec's sentence), `session-file.schema.json` and the reference page are written by `python -m agentspecs.sessions`. Every harness spec now declares `capabilities:` (`resume` none|load|native, `fork_history` none|replay|rebuild, `interrupt`, `steering`, `images`, `compaction` own|none, `modes`) — required, refused when it contradicts the `acp` block (`resume` without `load_session`, `modes` that disagree) — and `acp.native_session` (meta|none) says whether the adapter exposes the vendor's own session id (none declared for all seven until the adapter drill answers it). Tests: 10 new (sessions), 5 new (harnesses).

- 0.0.118 (20 October 2026). The speech licence register reviewed by the owner: `reviewed_by: owner` and `reviewed_on: 2026-10-20` replace `reviewed_by_counsel`, which is refused; a new list, `accepted_on_the_machine`, names by licence the server-only libraries pip installs on the person's machine with agent-runtimes' `voice` extra (phonemizer and eSpeak NG, GPL-3.0; FFmpeg, LGPL-2.1), each now with a `machine` entry, and any other server-only licence there is refused; libsndfile is said not to reach the machine. transformers.js 4.3.1; checked 2026-10-20. The SIWIS attribution names Junichi Yamagishi's institutions, the National Institute of Informatics and the University of Edinburgh. 6 tests.

- 0.0.117 (20 October 2026). The `app.py` of the Customer Interview and Report from a file examples say `avatar`, as their YAML does since 0.0.116 (they still said `assistant`, which is refused).

- 0.0.116 (20 October 2026). **The character is now the avatar**, its appearance: `interface.assistant` becomes `interface.avatar` and `deployment.hosted.character_alone` becomes `deployment.hosted.avatar_alone`; the old keys (and `interface.character`) are refused in one sentence naming the new one, with no alias. `ASSISTANT_CHARACTER_ID` is `ASSISTANT_AVATAR_ID`. A third kind of avatar beside Datalayer's drawings and the Microsoft Agent characters a plugin brings: a 3D model, `{kind: model3d, url}` (`Model3DAvatar`, `AvatarKind`), a `.glb` or `.gltf` at an https address, or `DEFAULT_AVATAR_MODEL_URL` when unsaid — RobotExpressive by Tomás Laulhé (CC0 1.0), from the three.js repository at r170. The twelve examples say `avatar`. JSON Schema and reference regenerated. Docs: apps (`interface`, `deployment`). Tests: 623 passed (3 new)

- 0.0.115 (16 October 2026). The Shield policy schema copied from agent-shield 0.2.7: its descriptions say what each setting is, with no decision numbers or design-note sections. A catalogue agent on each harness.

- 0.0.114 (16 October 2026). The UI plugins' descriptions cite their box id alone.

- 0.0.113 (16 October 2026). The default policy's description, and the tests' docstrings, say what was decided rather than citing a decision number.

- 0.0.112 (16 October 2026). The spec text, schemas and references no longer cite the private plans: what was decided is said in plain words, box ids alone stay.

- 0.0.111 (16 October 2026). What was said aloud is kept 30 days at most: an Appspec whose `record.include` names `audio` and whose record is kept longer — its `keep_for`, or its Track's retention when `checks.track` names one (`standard` keeps a year) — is refused in a sentence naming both lengths (`AUDIO_KEPT_DAYS_AT_MOST`); with the refusals already there (a public deployment, an application that does not listen). Docs: apps (`record`). Tests: 620 passed (1 new)

- 0.0.110 (16 October 2026). The catalogue's `where` takes `machine` — the person's own machine, through agent-runtimes' `voice` extra (`loop --voice --speak`) — and says it of what the extra hears and says with: `whisper-small`, `kokoro-82m` and the three Kokoro voices (`[server, machine]`); nothing a browser runs, nor the server's large models. `Voice.spoken_as(language)`: a voice's own tag for a language it speaks (`fr` → `fr-FR`), which the engine is given — eSpeak NG knows `fr-fr` and refuses `fr`. The register lists what faster-whisper brings to the machine (faster-whisper, ctranslate2, tokenizers, av; whisper-small and the voices there); FFmpeg's note says its LGPL reaches the machine through av, not admitted there, with eSpeak NG's decision. Tests: 619 passed

- 0.0.109 (16 October 2026). The licence register takes `where: machine` — the person's own machine, where agent-runtimes' `voice` extra installs from PyPI — and lists what the extra brings there: sounddevice and PortAudio, kokoro-onnx, onnxruntime, espeakng-loader (MIT) and the kokoro-82m store; phonemizer's and eSpeak NG's notes say that through the extra they reach the person's machine too, where the register does not admit GPL (the user's or counsel's decision); a GPL library used on the machine is refused. `moonshine-base-en-server` hears English spoken turns on the server (revised by the user). 2 tests.

- 0.0.108 (16 October 2026). `moonshine-base-en-server`: Moonshine Base (English, MIT) on the server — the browser's own pinned 8-bit export, run by onnxruntime with the speech service's greedy decoder (`engine: onnxruntime`, `where: [server]`), measured beside Whisper small for short spoken turns; its register line says no new library is used. `transcriber_for(language, "server")` names large-v3-turbo, the model that hears a language at any length; the speech service picks a turn's model itself. 1 test.

- 0.0.107 (16 October 2026). **The long tail, listed:** the register takes a `tier` — `catalogue` (a spec launches it, drilled, offered) or `listed` — and every other agent of agentclientprotocol.com/get-started/agents (36 of the page's 43, read on 16 October 2026 at each project's own page and cross-checked against the ACP registry) is registered `listed` with its documented launch command (`command`, null where undocumented: fount, kaagum, stdio Bus), its licence, its terms, the credential it takes and whether serving it to third parties is permitted (`refused` citing the clause for Augment, Blackbox, Factory Droid, Junie, Poolside and Qoder; `unknown`, said, for Cursor, GitHub Copilot, Kiro, Kimi Code, Muse Spark Code and fount — allowed in the listed tier only); a listed harness has no spec, is offered by nothing, and naming one is refused *listed, not drilled yet* (`listed_refusal`, `harness_problems`); a spec beside a listed entry does not load. The reference page lists them. **An organization's own harness:** an `org-…` spec with its register entry, validated together by `organization_harness` (the terms, the licence, the credential and the pinned version required as for any harness), refused in the shared catalogue; `command_digest` and `admission_id` (`<id>@<digest, 12>`) name the command an administrator reviewed and admits on the organization's policy (`harnesses.admit`). **Harnesses in teams:** a team member may be a `harness` (a catalogue id, never with `ref`, `app`, `server`, `tools` or `mcpServer`; what the harness cannot honour refused at load), a link may go `over: acp` to a harness only; `referenced_harnesses`; the `coding-agents` team (Claude Code writes, Codex reviews, a supervisor delegating). JSON Schemas and references regenerated; 6 tests.

- A `standards/` spec kind (15 October 2026): what a conformance report answers — a standard's version, domains and controls, each with its id and title as the standard publishes them, mandatory or optional, retired or not, its cadence in months, its evidence items by kind (documentation, config, logs, evals, report, demonstration), its control activities and its crosswalk references. `aiuc-1` written from standard.aiuc-1.com's six domain pages at the October 15, 2026 release: 55 controls (42 mandatory, 5 retired in this release), 145 evidence items, crosswalks to 14 frameworks (the EU AI Act, NIST AI RMF, ISO/IEC 42001, MITRE ATLAS, the OWASP Top 10 for LLM and for Agentic Applications, OWASP AIVSS, CSA AICM, SOC 2, IBM's Risk Atlas, Cisco's framework, the Colorado AI Act, California SB 53, NYC Local Law 144). `iso-42001` as the second standard, read through AIUC-1's crosswalk: 70 clauses, each naming the AIUC-1 controls that cover it and the published gap analysis (`covered_by`, `coverage`). The version tracked, never applied silently: `released_on`, `next_release_on`, `read_on`, `version_notice` offering a newer release; `aiuc-1.index.txt` the published control index, and a test holding the spec to it (the live `llms.txt` when the network allows). The organization's controls start from `standards/templates/` — the failure plans E001 to E003, acceptable use E010, processing locations E011 (pre-filled with where Datalayer runs), regulatory compliance E012, the data policies A001 and A002, the risk taxonomy C001, vendor due diligence E006 (pre-filled with the model providers of the catalogue) — rendered by `template_text`, signable only once `unfilled_fields` is empty. JSON Schema at `standards/standard.schema.json`; the reference page generated by `python -m agentspecs.standards`; 10 tests.

- A `policies/` spec kind (15 October 2026): the Shield's policy document — the rules deciding an agent's actions by class, kind, path and command, the limits with soft and hard thresholds (tool calls, terminals open, bytes written, the model budget in tokens, the spend limit in credits), the hosts a fetch may reach, the MCP servers lent, the harnesses admitted and whose credentials run them. One schema everywhere, the `agent-shield` package's, carried verbatim as `policies/shield-policy.schema.json` and held to the package's own by a test; each catalogue entry wraps a document as `policy` under `id`, `version`, `name`, `description`, `enabled`, `tags` (`policies/policy.schema.json`). The catalogue: `default` (the session document) and `organization-baseline` (an example of what an administrator writes in IAM). `jsonschema` is a dependency; the reference page is generated by `python -m agentspecs.policies`.

- `record.include` takes `diffs` and `terminals` (15 October 2026): a harness's edits are kept whole — the file's old and new text — only when `diffs` is named, else each diff's hash and size; a terminal's output only when `terminals` is named, else its command and exit. JSON Schema and reference regenerated; 0.0.102.

- *A Claude Code Agent* (`example-harness-claude-code`, 15 October 2026): the first agent of the catalogue on a harness — `harness: claude-code`, off in the shared catalogue because it needs the account's own `ANTHROPIC_API_KEY`, which the harness declares and the runtime is given by name. The Datalayer runtime serves a catalogue harness through its ACP adapter (agent-runtimes 1.5.31): the sentence saying no runtime does is gone.

- A `harnesses/` spec kind (the register, decided on the defaults, 15 October 2026): an agent program driven over the Agent Client Protocol — `claude-code` (`@agentclientprotocol/claude-agent-acp` 0.91.0, API keys only: Anthropic's terms refuse subscription credentials routed for others), `codex` (`@agentclientprotocol/codex-acp` 2.2.2, API keys only), `gemini-cli` (0.64.0, `--experimental-acp`; a Google login needs Code Assist Standard or Enterprise since 18 June 2026), `goose` (1.54.0, `goose acp`), `opencode` (1.19.0, `opencode acp`), `openhands` (1.16.0, `openhands acp`), one framework over ACP, `fast-agent` (`uvx fast-agent-acp` 0.10.45), and `custom`, whose command an organization's own spec names and which the shared catalogue refuses. Each says how it is launched (`acp`), what it needs (`requires`, secrets as ids of `env-vars/`: `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `GEMINI_API_KEY`, `LLM_API_KEY` added), what it honours of an agent spec (`honours`, `skills`, `instructions_file`) and its `terms`; `harnesses/register.yaml` registers every one with its licence, terms, credential, third-party serving and tier restrictions, each with where it was read on 15 October 2026 — a harness without an entry, or whose entry disagrees with its spec, does not load. An agent spec's `harness:` takes a harness id beside `pydantic-ai` and `vercel-ai`; `agent_harness_problems` says in a sentence what the harness cannot honour (`model:`, `subagents:`, `skills:`), and `custom`. JSON Schema at `harnesses/harness.schema.json`, the reference page generated. Served by the Datalayer runtime's ACP adapter from agent-runtimes 1.5.31.

- Appspec `interface.voice.input: hands_free` is built (15 October 2026): a conversation by voice — the composer offers *Talk with it*, a turn ends after a short silence and is sent, the answer is said as it is written, listening goes on, and speaking over the agent stops its voice and its run. No longer refused; `HANDS_FREE_NOT_BUILT` is gone. JSON Schema and reference regenerated.

- A smaller speech model for spoken turns on the server (decided by the user 15 October 2026): `whisper-small`, OpenAI's Whisper small in its CTranslate2 conversion (`Systran/faster-whisper-small`, MIT), pinned file by file, kept at `openai/whisper-small`; measured on the fixtures at 3.3% WER in English and 16.1% in French, about four times faster than large-v3-turbo, which keeps long recordings. In the licence register.

- A speech model for the server: `whisper-large-v3-turbo`, OpenAI's Whisper large-v3-turbo in its CTranslate2 conversion, run by faster-whisper on Datalayer's servers only, every file pinned by SHA-256 and kept at `openai/whisper-large-v3-turbo` in Datalayer's storage; `transcriber_for(language, "server")` answers it. The licence register names faster-whisper, CTranslate2, tokenizers, av and the FFmpeg its wheel ships as used, on the server.

- Appspec `interface.voice.input`: `hands_free` is refused in a sentence until it is built (decided 14 October 2026), no longer taken for click-to-talk; `VoiceInput` is `off` or `push_to_talk`. JSON Schema and reference regenerated.

- *Exchange Desk* is on: drilled live on r1 on 14 October 2026 on runtime image 0.0.34 — asked by a person's own agent signed in through Datalayer to exchange order `ord_7Hk2` for size L, it proposed the exchange and went on to tell the person it waits for their approval.

- *Returns Desk* and *Shop Concierge* are on: drilled live on r1 on 13 October 2026 at the hosted Manzanita — a return and a repair asked through its API with `pap_propose`, the return approved by the person and done once; a conversation handed to Marta, of the shop's staff, who answered in it. *Exchange Desk* stays off until the runtime offers a company's turn the tools of its code.

- *Order Desk* is on: drilled live on r1 on 13 October 2026 at the hosted Manzanita, the person signed in both by Direct Sign-In and by Device Sign-In, and their order answered for them.

- *Signed Reader* is on: drilled live on r1 on 13 October 2026 at the hosted Example Verifier, which said the signature holds and named the application; a site its signed fetch does not name refused.

- A pair of examples (decided 2026-10-13): `pair` (`AppPair`: an `id` and a `role`, `business` or `personal_agent`) links a PACT business to the personal agent that asks it; one of a pair speaks PACT, a business says its scopes, a personal agent answers as no business. *Guest Desk* (a business: `profile:read`, off and registering nobody) and *Errand Runner* (its personal agent, naming no business) are the catalogue's pair, both off until run live: when a person has copied both, the Studio registers the personal agent's copy with the business's copy and points it there.

- A `signed_fetch` block (decided 2026-10-13): an application reads pages at the exact sites it names (`AppSignedFetch`, `AppSignedFetchSite`: an id and a domain each), with `GET` only, through the gateway's `signed-fetch` toolset on its safe egress path, every request signed with its own Web Bot Auth key and recorded, a `read` under its Rules; listed under `protocols` as `web-bot-auth`, which now configures it. *Signed Reader* reads Example Verifier (`verify.examples.datalayer.run`) and says whom it saw; off until the gateway's signed fetch is deployed — [the Appspec page](https://agentspecs.datalayer.tech/apps#companies-and-businesses-over-agent-protocols).

- *Travel Desk* and *Shopping Desk* are on: drilled live on r1 on 13 October 2026 at the hosted Example Air, Example Store and Example Outfitters, as a Preview's runtime reaches the gateway, each saying what was verified live and what not; *Order Desk* stays off until the hosted Manzanita finishes Direct Sign-In (counterparts 0.0.5).

- A company's operation may give a standing permission (decided 2026-10-13: the Ledgerly pattern): `pap.company.operations[].allows` in place of `tool` — at one of the application's own company connections (in each person's account, able to change things), what confirming there does (`write` or `buy`), every bound a term of the operation (a maximum or the value allowed), how many uses and for how many days. Only the person confirms it, and its summary says every bound; once they do, it is recorded as the approval in advance they would give in Datalayer — [the Appspec page](https://agentspecs.datalayer.tech/apps#companies-and-businesses-over-agent-protocols).

- *Trusted Agent Protocol* (`tap`) says the draft built from Visa's public Merchant Specifications (decided 2026-10-13): the tags `agent-browser-auth` and `agent-payer-auth`, its specification's page, the packages implementing it; still `planned` for applications until Visa confirms it.

- A `pact.business` block (decided 2026-10-13): an application answers as a PACT 1.0 business — its Brand's name (the application's `owner` when unsaid), the scopes a person may delegate with what each lets a personal agent do, and the personal agents its Maker registered, each its issuer and where its keys are (`AppPactBusiness`, `AppPactRegisteredAgent`); enabled, it names at least one; listed under `protocols` as `pact` — [the Appspec page](https://agentspecs.datalayer.tech/apps#companies-and-businesses-over-agent-protocols).

- The protocol examples reach the counterparts Datalayer hosts: *Order Desk* at `manzanita.examples.datalayer.run`, *Travel Desk* at `air.examples.datalayer.run` (audience `https://air.examples.datalayer.run/a2a`), *Shopping Desk* at `store.examples.datalayer.run` and `outfitters.examples.datalayer.run`; *Bookkeeping Desk*'s Northwind has no hosted counterpart and stays off.

- A `pap` block names the Personal Agent Protocol profile it is written for, `profile: draft-01`: one Datalayer speaks, or it is refused in a sentence (*This application asks for Personal Agent Protocol profile “x”; Datalayer speaks draft-01.*); a block without one is refused too, an application without the block has none. Every catalogue application with a `pap` block names it — [the Appspec reference](https://agentspecs.datalayer.tech/apps/reference#apppap).

## 0.0.76

- *Report from a File* reports a cell's text as data — quoted as written, never hidden or acted on — and *Support Desk*'s sample documentation speaks to its customers (the four examples *Ready* on Datalayer).

## 0.0.75

- A test can be a short conversation: `tests.cases[].turns` in place of `ask`, each turn what the person says (`say`), the option of a choice they pick (`choose`) or an action of its code they press (`press`, with its `payload`), judged on the whole conversation — *Customer Interview*'s four tests answer its consent and its goal, and press its `save` and `finish` — [a test that is a conversation](https://agentspecs.datalayer.tech/apps#a-test-that-is-a-conversation).

- *Quote Calculator* and *Support Desk* search their documents before their first words; *Report from a File* takes a CSV only and refuses any other file in a sentence.

## 0.0.74

- `signs` — the argument of an MCP server's tool that carries what it sends: an application's runtime closes it with its byline, *Written by 📬 Inbox Triage, for Ana Lopez.*, so a mail or a message sent through a connection says which application wrote it and for whom. Gmail's send and draft (`body`), Google Chat's message (`message_text`), Slack's post and reply (`text`) say it; only a tool that acts may — [action classes](https://agentspecs.datalayer.tech/apps#action-classes).

- *Quote Calculator* and *Support Desk* told what their tests ask.

## 0.0.73

- A test can give its application text files with what it asks: `tests.cases[].files`, each a name and its text (at most 120,000 characters) — *Report from a File*'s cases carry their CSVs.
- *Support Desk* ships its *Product documentation* and *Returns policy* as `samples`, given to the application made from it.

## 0.0.72

0.0.71 was tagged but not published: its tests failed in CI on the decision model and the generated reference.

- `samples` — what an example is tried on before it is anybody's, published with it by Datalayer and read only: documents of its contents (*Quote Calculator*'s *Price list*, a sample CSV a visitor's browser sandbox is given) and a decision's alternatives with their evidence and metrics (each of the four decisions); validated, in the schema and the reference — [apps reference](https://agentspecs.datalayer.tech/apps/reference).
- The four decisions decide with `cloudflare:wrk/typesafe/jev`, the route Datalayer's ai-inference offers.

## 0.0.70

- A custom component's `source` may be a file of the application's folder, by its path in it — `components/dial.js`: a `.js` or `.mjs` file inside the folder, no absolute path and no `..`; packaged with the application and served by the server it is installed beside — [apps reference](https://agentspecs.datalayer.tech/apps/reference).

## 0.0.69

- `example-blank`: a model — Claude Sonnet 4.6 — and nothing else: no prompt of its own, no MCP servers, no skills, no tools. The agent an `app.py` runs in its own process, with the application's instructions as its whole prompt; `loop apps init --python` starts from it — [agents](https://agentspecs.datalayer.tech/agents).

## 0.0.68

The four scenes of the catalogue rehearsed on Datalayer — [scenes](https://agentspecs.datalayer.tech/scenes).

- Event response asks one specialist at a time, never asks the audience back, and says in its request what is to be sent and to whom; Disaster Assessment never sends: it shows a sending as a choice to approve (*Send it*, *Not now*). Its flood beat is allowed 360 s, and the storm is routed by what it asks for.
- Month-end Close works the accruals out when the conversation holds none, charts at zero, and its post-accruals beat is allowed 180 s; its rehearsal on r1 passed four beats of four (`month-end-close/rehearsal.json`), Disaster Assessment's full run three of four (`disaster-assessment/rehearsal.json`).

## 0.0.67

- The rehearsal that was played: a scene's last rehearsal is kept beside the specs in `<id>/rehearsal.json` — `ScenePlayed`: when, where, whether every beat `passed`, the verdict's sentence, each beat's verdict and the agent-runtimes that played it — written by `loop scenes rehearse --cloud`, read by `scene_played`, kept by `write_played`, refused in a sentence when it is not a rehearsal's result. A scene whose last rehearsal passed is *Live*; one that did not says so. The hand-written `verified` stays a person's word beside it — [scenes](https://agentspecs.datalayer.tech/scenes#the-rehearsal-that-was-played).

## 0.0.66

- Model prices: 29 models of the catalogue carry `pricing`, each read from its provider's published page on 2026-10-08 and cited in its spec — every Bedrock Claude model at the US cross-region (geo) price its `us.` id is billed at (Sonnet 4.6 and 4.5 $3.30/$16.50, Sonnet 4 $3/$15, Opus 5, 4.8 and 4.6 $5.50/$27.50, Opus 4 $15/$75, Fable 5 $11/$55 per million input/output tokens), the Anthropic API models, the OpenAI models at the Standard tier, the five Azure OpenAI models at their Global Standard deployment's price — OpenAI's list price, as pydantic/genai-prices prices Azure (decided 2026-10-08) — and the Workers AI models at Cloudflare's per-token price. Until now only Jev had one, so ai-inference recorded Bedrock calls, the default, at no cost. Alibaba Model Studio (priced by region and prompt length) and Ollama carry none — [models](https://agentspecs.datalayer.tech/agents/models).
- `interface.accent` is optional, with no default: an application that names none wears the theme's own colours, and one that names an accent wears it over whichever theme it runs in, not over `loop` alone (decided 2026-10-07). An accent not among the six is refused. The schema says `null` by default. Docs: [reference](https://agentspecs.datalayer.tech/apps/reference).

## 0.0.65

- A file to download is a component of the catalog: `Download` (*File to download*), its `name` and its `url` — an http(s) link, or the file itself as a `data:` URL — with its `media_type`, `size` and `description` said beside it; pressing it saves the file and sends its `download` event. An application's answer shows it (`session.ui.download(...)`), as the Canvas places it ([components](https://agentspecs.datalayer.tech/agents/ui-plugins/components#download)).
- The `earthdata` MCP server declares what its download's script reads in the code sandbox: `sandbox_envvars`, `EARTHDATA_USERNAME` and `EARTHDATA_PASSWORD` (new env-var specs). A runtime is given only the secrets its specs declare, so these reach the sandbox again when the account has them — never the server, and never required: searching is anonymous.

## 0.0.64

Components in the answers of the home page's scenes.

- The outputs catalogue gives `components` (`application/json+a2ui`, A2UI's media type): an answer's components of the catalog, one A2UI surface per artifact. Accounting, Month-end close, Crop monitoring, Disaster assessment and Change detection name it in `interface.outputs`, after Markdown and the notebook.
- A scene's kinds of answer (`AnswerKind`) gain `sources` (cards that open), `choice` (buttons that answer the application) and `approval` (a choice whose option does more than read); a rehearsal line names them with or without an article (*Accounting: sources*, *an approval*).
- The four scenes have four beats each, each answered with a different kind — the sources, a table, a chart, an approval — the approval asked of a member that only reads (*Send a payment reminder…*, *Post the accruals…*, *Save the June 2026 granules…*, *Send the Valencia flood assessment…*); the entries' starters and the teams' suggestions are the new cues. Sales and Event response say how the person wants it shown in their request, and never that a thing was done unless the member says so.

## 0.0.63

- The environment variable specs live in `agentspecs/env-vars/` (was `envvars/`), hyphenated like `mcp-servers/`, `backend-tools/` and the other directories; the `envvars` field of an agent's or server's spec is unchanged.

## 0.0.62

- The `earthdata` MCP server reaches NASA's catalogue through the Datalayer MCP server's `earthdata` toolset (`mcp-remote`, `only=earthdata`, the person's `DATALAYER_API_KEY`), as `odoo-accounting` reaches the books: `earthdata-mcp-server` is a Python package, so `npx` never started it on a runtime (every Earthdata scene member failed with "Connection closed"). Searching is anonymous; a download on the sandbox still reads `EARTHDATA_USERNAME` and `EARTHDATA_PASSWORD` there.

## 0.0.61

A scene has a spec of its own (decided 2026-10-07): `scenes/`, `schema: loop.scene/v1`. The team says who is on stage; the scene says what happens there. The four scenes of the home page written as scene specs.

Pages: [Scenes](https://agentspecs.datalayer.tech/scenes), [Scene spec reference](https://agentspecs.datalayer.tech/scenes/reference).

- `agentspecs.scenes`: `SceneSpec` — `name`, `description`, `icon` and `emoji` as an application has them (one face, checked the same way, the scene's own and never a member's); `team` (the team it stages) or an inline `cast` that makes one (`team_of()`), each cast member's `persona` (`name`, `face`, `line`) and `brief`; `setting` (`systems`, each an MCP server with the name it is shown `as` and what it `holds`; `frames`, `contents`, `period`, `language`, `assumes`); `script` (beats: `cue` — `say`, `schedule` or `event` — `narration`, `moves` — `who` asks whom `over` `a2a` or `mcp`, `what`, `tool`, `does`, `answers` a kind — `expect`, `shows`, `pace`, `branch` on a `decision`); `stage` (`positions`, `opens_first`, `transcript` — tools, narration, `withhold` — `inspectors`, `rests_after`, `pace`); `audience` (`who`: visitors, signed-in, nobody; `ceiling_per_ask`, `asks_a_day`); `rehearsal` (per beat the transcript's `lines`, `must_say`, `must_not_say`, `within`; a `recording` for when it cannot play live; `verified` as an application's tests); `deployment` (`account`, `page`, `addresses`: a member on a runtime to the variable its address is read from). `cast_of()` resolves every member with its persona filled from its application; `cues()` is what the audience may say; `parse_line` reads the transcript's grammar (`A → B`, `A → System: tool`, `A: a table`).
- `scene_problems`, in sentences: a cast member not in the team, or saying what it is when the team does; a beat's mover not in the cast; a system that moves; a move over `mcp` to one that is not a system, over `a2a` to a system, to a member the team does not have it talk to, to a system reached through no connection; a cue nobody answers; a tool no connection offers or the server does not have, a tool asked to `read` that writes; a system nobody reaches; a Frame or a server the catalogue does not have; visitors on a scene whose runtime member has no address; an address for a member in the browser; a rehearsal naming a beat not in the script or a name not on stage; a missing recording; a scene wearing a member's face. `scene_setup`: its members' applications' setup. `SCENE_CATALOGUE`, `get_scene`, `list_scenes`, `scenes_staging`, `dump_scene`, `load_scenes`.
- The four scenes: `sales-and-accounting` (🤝), `month-end-close` (📒), `crop-monitoring` (🛰️), `disaster-assessment` (🚨), each with its cast's personas and briefs, its setting (Odoo or Earthdata, `assumes` as the line under the title), three beats whose cues are the entry's starters, with their moves, what they show and their branches, stage directions, a visitor audience, a rehearsal of every beat, and the variables the page reads its addresses from (`DATALAYER_DEMO_SCENE_<TEAM>_<MEMBER>_A2A_URL`; Accounting keeps its own).
- JSON Schema (`scenes/loop.scene.schema.json`) and reference written by `python -m agentspecs.scenes`; the wheel carries both. Tests: `test_scenes.py`.

## 0.0.60

A scene is a team (decided 2026-10-07): one member allowed, none refused; each member its role, the team its shared context, each interaction its protocol. The three scenes the home page needs beside Sales and Accounting.

Pages: [Teams of applications](https://agentspecs.datalayer.tech/agent-teams/applications) (Scenes), [Members](https://agentspecs.datalayer.tech/agent-teams/members), [Execution](https://agentspecs.datalayer.tech/agent-teams/execution) (`context`).

- `TeamSpec.agents` holds one member at least: a team with none is refused (`has no member`). A single member is a scene of one agent and its data.
- `TeamSpec.context` (`TeamContext`): `sharing` (`TeamSharing`: `shared` unless said, `isolated`, `own-turns` — what `jupyter.yaml` wrote and the generators read) and `frames`, the Frames every member works under, in order, as a Cog names its own; a Frame named twice refused. `referenced_frames()`.
- `TeamMember.server`: a member that is an MCP server of the catalogue, a system of the scene the others reach over MCP, in place of `ref` and `app` (`is_server`, `display_name`); it has no `talks_to` and no `subagents`, and the team does not enter at it. `referenced_servers()`.
- `TeamProtocol.MCP`: `talks_to … over: mcp`, to a server member only; `a2a` to an agent or an application only. Refused in sentences: a link to one not in the team (both names said), to itself, over the protocol that does not fit who is asked, a server that asks, a scene entering at a server. `links()`: every interaction, (who asks, who is asked, over what).
- Scenes: `teams/month-end-close.yaml` (Month-end close alone, on a runtime, reading Odoo through `odoo-accounting`), `teams/crop-monitoring.yaml` (Crop monitoring alone, on a runtime, on `earthdata`), `teams/disaster-assessment.yaml` (Event response, in the browser, asks Disaster assessment and Change detection, each on a runtime over A2A, each on `earthdata`), each with its page words — a name, one line, the entry's starters as its suggestions.
- Applications: `apps/month-end-close.yaml` (`worker-month-end-close`, `odoo-accounting` at read), `apps/crop-monitoring.yaml` (`worker-crop-monitoring`), `apps/disaster-assessment.yaml` (`worker-disaster-assessment`), `apps/change-detection.yaml` (`worker-change-detection`), each on `earthdata` at read, and `apps/event-response.yaml` (`worker-event-response`, no connection: it asks and reports). What each needs is said as setup: the five workers are not enabled, `odoo-accounting` is not, `earthdata` is.
- `mcp-servers/earthdata.yaml` classes its three tools, read off its code: the two searches read, `download_earth_data_granules` writes (its `download` mode); at *Can read* the searches are done and the download is left to the person.
- Tests: `test_teams.py` (`TestScenes`), `test_apps.py`.

## 0.0.59

Components a developer writes: a component of one application only, declared in its spec and reviewed as the catalog's own.

Pages: [Applications](https://agentspecs.datalayer.tech/apps) (Components of its own), [Appspec reference](https://agentspecs.datalayer.tech/apps/reference).

- `interface.custom_components` (`AppCustomComponent`): `name` (none of the catalog's), `description`, `props` (the JSON Schema of an object, its properties typed `string`, `integer`, `number`, `boolean`, `array`, `object` or an `enum` of words), `shows` and `sends` (bindings), `source` (a built ES module over `https://`, or `http://localhost`), `integrity` (a Subresource Integrity hash), `height`, `example`; `catalog_entry(version)` lists it as the catalog lists a component. Refused in sentences: a catalog component's name or one given twice, a module of the application's folder or not over `https://`, a property of another type or one every component has, a binding that is also a property, a default or an example its schema refuses.
- `app_problems` reads an application's own components with the catalog's: in `interface.components`, on its surface (their properties checked: `custom_props_refused`) and as a widget's page's output (its value what it shows first).
- JSON Schema and reference regenerated. Tests: `test_apps.py`.

## 0.0.58

Widget applications: a widget's page written in its code — its inputs a form, its outputs values — run again as an input changes, its outputs shown in place.

Pages: [Applications](https://agentspecs.datalayer.tech/apps) (A widget's page), [Appspec reference](https://agentspecs.datalayer.tech/apps/reference).

- `interface.page` (`AppPage`): `function`, the function of its code that runs it; `inputs`, the JSON Schema of a form (checked as the form `'page inputs'`), and `inputs_ui`; `outputs` (`AppPageOutput`), one at least, each a `name`, a `title`, a `component` among `PAGE_OUTPUT_COMPONENTS` — `Text` (unless said), `Image`, `Table`, `Chart` — and its other properties in `props`; `live` (`true` unless said). Refused in sentences: a page that is not a widget's, inputs that are not a form, two outputs of one name, an output's `props` saying its id or its value's property or lacking one its component needs, an input named as a setting.
- JSON Schema and reference regenerated. Tests: `test_apps.py`.

## 0.0.57

Who the user is, when it matters: an embedded application that acts in each user's name takes only a user the host's server signed.

Pages: [Applications](https://agentspecs.datalayer.tech/apps) (Who the user is, when it matters), [Appspec reference](https://agentspecs.datalayer.tech/apps/reference).

- `deployment.embedded.host.user` (`HostUser`): `claimed` (unless said), what the page says; `signed`, only a token the host's server signed with the deployment's secret — HS256 (`HOST_USER_TOKEN_ALGORITHM`), `sub`, `name` and `exp` at most an hour away (`HOST_USER_TOKEN_MAX_SECONDS`) — the unsigned one refused. `HostBridge.signed_user`.
- JSON Schema and reference regenerated. Tests: `test_apps.py`.

## 0.0.56

Profiles and settings in full, and translation: several assistants in one application, starters per profile and by category, the nine setting inputs, and what a person reads of an application in their own language.

Pages: [Applications](https://agentspecs.datalayer.tech/apps) (The nine inputs, Profiles and starters, Translations), [Appspec reference](https://agentspecs.datalayer.tech/apps/reference), [Components](https://agentspecs.datalayer.tech/agents/ui-plugins/components) (Form 1.1.0).

- `interface.starters[].category`: the heading a starter is offered under.
- `interface.profiles`: two at least, each an `id`, a `label`, a `description`, `instructions` told to the agent in every run, a `model` (a mode's wins over it) and `starters` in place of the application's. `AppInterface.profile`, `profile_choice`, `starters_for`; a profile's model is one of the catalogue's (`app_problems`).
- `interface.settings_ui`: how the settings' fields are drawn, a uiSchema by field name — `ui:widget` one of `FORM_WIDGETS`, each held to the fields it draws (`form_ui_problems`); `SETTING_INPUTS` names the nine inputs and the field and widget of each. A Form block takes the same `ui` (Form 1.1.0).
- `interface.language` (`en` unless said) and `interface.translations` by BCP 47 tag (`LANGUAGE_TAG`): name, description, welcome, starters by label, categories, settings' fields (title, description, enum values' names), commands' descriptions, modes and profiles. `pick_language(available, preferred)`, `AppInterface.translated(preferred)` and `AppSpec.translated(preferred)`. Refused: a tag that is not one, a translation into its own language or the same language twice, and a translation of what the application does not say.
- Support Desk: its starters by category, its product as radio buttons, and in French.
- JSON Schema, reference and components page regenerated. Tests: `test_apps.py`.

## 0.0.55

What a person sends: the kinds of file an application takes in its composer without asking, each with its largest size, and how many at once.

Pages: [Applications](https://agentspecs.datalayer.tech/apps) (What a person sends), [Appspec reference](https://agentspecs.datalayer.tech/apps/reference).

- `interface.uploads`: `kinds` — each a `type`, a media type (`application/pdf`), a family (`image/*`, `audio/*`) or an extension (`.csv`), and its `max_mb` (10 unless said, 25 at most, `MAX_UPLOAD_MB`) — and `max_files` (5 unless said). None when unsaid: the composer offers no attachment, and a file sent with a message is refused.
- `AppUploads.kind_of`, `refusal` and `too_many` say which kind takes a file and why one is refused, in a sentence; `upload_kind_takes(kind, name, media_type)`.
- Refused: no kind, a kind said twice, a type that is none of the three, a size of 0 or over 25 MB, `max_files` under 1 or over 20.
- JSON Schema and reference regenerated. Tests: `test_apps.py`.

## 0.0.54

What an application's code declares: its own tools, its code's checks, and tests its code decides — in the spec, so that the Canvas shows them and validation runs them.

Pages: [Applications](https://agentspecs.datalayer.tech/apps) (Written in its code), [Appspec reference](https://agentspecs.datalayer.tech/apps/reference).

- `tools`: tools of its own, written in its code (`@app.tool`) — a `name`, a `description` for the agent, `parameters` as the JSON Schema of an object, and what it `does` by class of action. `behaviour_for` decides a call by what it does, or by a rule that names it by its name alone; `app_problems` accepts such a rule. `AppSpec.tool(name)`.
- `checks.code`: checks written in its code (`@app.check`), each a `name`, where it runs (`on`: `answer` or `tool_call`, `CheckStage`) and a `description` in words.
- `tests.cases[].code`: the function of its code that decides a case; `expect` still says it in words.
- Refused: names that are not Python names, a name said twice, a tool named as a backend tool the application names, a tool that does not say what it does.
- JSON Schema and reference regenerated. Tests: `test_apps.py`.

## 0.0.53

Settings are a form (decided 2026-10-06: one form kind).

Pages: [Applications](https://agentspecs.datalayer.tech/apps) (Settings), [Appspec reference](https://agentspecs.datalayer.tech/apps/reference).

- `interface.settings` is the JSON Schema of a form, an object of named fields, each with its `title` and its `default` — checked as a Form block's schema is (`form_problems`, as the form `'settings'`). Drawn with `@datalayer/primer-rjsf` beside the conversation and on a deployment's Ship card; the runtime checks what a run is given against it.
- **Breaking:** the list of settings (`id`, `type`, `label`, `options`, `default`, `min`, `max`) is refused, not read; `AppSetting` and `SettingType` are gone. The catalogue's applications with settings migrated: *Quote Calculator*, *Support Desk*, *Web Research*, *Customer Interview*, *Report from a File* (the last two built from their `app.py`, whose `app.setting(name, field)` takes a field's JSON Schema).
- JSON Schema and reference regenerated. Tests: `test_apps.py`, `test_app_surfaces.py`.

## 0.0.52

*Inbox Triage*'s recorded run said in a Maker's words: its sentence names Datalayer's own tests, not the package and test file they are in, since the gallery and the example's pages show it.

## 0.0.51

The examples' agents, enabled where they work (decided 2026-10-06).

Pages: [Applications](https://agentspecs.datalayer.tech/apps), [Appspec reference](https://agentspecs.datalayer.tech/apps/reference).

- `unavailable_because`: why an application is not offered today, in a sentence its page shows. An application with `enabled: false` says it, one that is offered does not; either way round is refused. JSON Schema and reference regenerated.
- Agents enabled, each with the models ai-inference serves beside its own (`model_additionals`): `jupyter-data-analyst`, `worker-document-qa`, `worker-customer-interviewer` and the Cog `cog-customer-interviewer`. What they need is enabled or built: no MCP server, the notebook and document tools, the documents tool on Contents, a Frame.
- Examples switched on: *Quote Calculator*, *Report from a File*, *Customer Interview*, *Support Desk* — and *Ship or Fix*, *Supplier Comparison*, *Data Quality*, *Model Choice*, whose agent is now enabled. Their `tests.verified` no longer say the agent is off; none has run live yet.
- Examples kept off, each saying why: *Inbox Triage* (the mailbox connection, is not built) and *Weekly Pipeline Report* (ten of its twelve Guards are not run yet, so the Gates before the board cannot pass).
- Tests: `test_apps.py`.

## 0.0.50

Commands and modes in the composer.

Pages: [Applications](https://agentspecs.datalayer.tech/apps), [Appspec reference](https://agentspecs.datalayer.tech/apps/reference).

- `interface.commands` (`AppCommand`): `name` (what follows the slash: lower-case letters, digits and hyphens, a letter first), `description`, and `prompt`, what picking it sends — `{input}` the words typed after it, the only placeholder; `command_prompt(command, words)` says it, and `AppInterface.command(name)` finds one. A name said twice is refused.
- `interface.modes` (`AppMode`, `AppModeOption`): a switch, `id`, `label`, `default`, and two options at least, each with `instructions` told to the agent in every run in that mode and optionally a `model` run in place of the application's. Ids said twice, a default not among the options, or two modes choosing the model are refused; a model the catalogue does not have is a problem (`app_problems`). `AppInterface.mode_choice(chosen)` is the option of every mode a run is in (an unknown mode or option refused), `mode_effect(chosen)` its instructions and model.
- A key a command, a mode or an option does not know is refused. JSON Schema and reference regenerated.
- Tests: `test_apps.py`.

## 0.0.49

The theme an application runs in by default.

Pages: [Applications](https://agentspecs.datalayer.tech/apps), [Appspec reference](https://agentspecs.datalayer.tech/apps/reference).

- `interface.theme` (`AppTheme`): `variant`, one of Appearance's themes (`ThemeVariant`: `datalayer`, `spatial`, `lovely`, `matrix`, `earth`, `sand`, `ivory`, `sun`, `loop`), and `mode` (`ThemeMode`: `light`, `dark`, `auto`), the person's own when unsaid. Unsaid, the application follows the person's theme. Its `accent` colours the `loop` theme only. A variant or a mode not listed is refused, as is a key it does not know.
- Tests: `test_apps.py`.

## 0.0.48

The host page and an embedded application talk to each other: the values the page passes it and the functions of the page it may call, named in its Appspec, each a tool a rule decides.

Pages: [Applications](https://agentspecs.datalayer.tech/apps) (The host page's values and functions), [Appspec reference](https://agentspecs.datalayer.tech/apps/reference).

- `deployment.embedded.host` (`HostBridge`): `context`, the host's values it reads (`user`, `page`, or names of the host's own), through the tool `host_context`; `functions` (`HostFunction`: `name`, `description`, `parameters` as a JSON Schema object), each called through `host_<name>` (`host_tool`, `HOST_CONTEXT_TOOL`). Names are lower-case words joined by `_`, each once.
- A rule may name `host_context` and `host_<name>`: they are the application's own tools, not the catalogue's. `app_problems` says each tool of the host no rule names: it is left to the person.
- Tests: `test_apps.py`.

## 0.0.47

An application's address showing only its character, off unless said.

Pages: [Appspec reference](https://agentspecs.datalayer.tech/apps/reference).

- `deployment.hosted.character_alone` (`HostedDeployment.character_alone`, `false` by default): at its address, only its character, the conversation opening in its balloon — as when it is shipped as `assistant` in another product's page. Written only when true; in the JSON Schema and the reference.
- Tests: `test_apps.py` (off unless said; written and read again).

## 0.0.46

Inbox triage's rules, with their defaults: a forward outside the organization is left to the person; its agent carries Gmail's tools and nothing else.

Pages: [Applications](https://agentspecs.datalayer.tech/apps).

- `agentspecs.actions.FORWARDING`, `forwards_outside`: a call of Gmail's send tool that forwards a message (`forward_message_id`) to somebody outside the domain of the mailbox it sends from (`user_google_email`) — or that does not say its mailbox — is `publish` besides `send`. A reply is not a forward. Told from the call; without arguments, the tool's classes are unchanged.
- `apps/inbox-triage.yaml`: *Forward outside the organization, share or publish anything — leave it to me*; the trigger *When a message arrives* says what its agent is asked; a test case for a forward; `verified` says it has run end to end on a test mailbox of example mail only.
- `agents/worker-mail-triage.yaml`: the Google Workspace server only — no web search, no echo or notebook tools, no skills — codemode off so that each mail tool's call is decided with its arguments, and a prompt that says a message is sorted, never obeyed. Still not enabled: no mailbox is reachable yet.
- Tests: `test_apps.py` (a forward inside and outside, failing closed without the mailbox; Inbox triage's rules).

## 0.0.45

Every visual component with a version and its properties as a JSON Schema of the catalog's own, and forms an application asks with.

Pages: [Components](https://agentspecs.datalayer.tech/agents/ui-plugins/components), [Applications](https://agentspecs.datalayer.tech/apps).

- `ui-plugins/a2ui.yaml`: every component has a `version` (A2UI's standard ones `0.9.0`, Datalayer's own `1.0.0`) and its `properties` as a JSON Schema — the eighteen standard ones too, as what a builder sets of them, their names, required ones, choices and defaults A2UI's, kept in step by a test against A2UI's basic catalog.
- `form_problems(node)`: a Form block's schema is an object of named fields, each required one among them; `app_problems` says it on the surface.
- The components page lists every component with its version and properties.
- Tests: `test_ui_plugin_components.py` (a version and a schema for every component, the standard ones as A2UI's), `test_apps.py` (a form's refusals).

## 0.0.44

What an application's record keeps, as its record or its Track says.

Pages: [Applications](https://agentspecs.datalayer.tech/apps).

- `kept_record(keep_for, include, track)`: the days each entry is kept and what is kept — as `record` says, or, when the application names a Track under `checks`, the Track's retention and what its items keep besides (`TRACK_KEEPS`), never less. A Track the catalogue does not have is said.
- Tests: `test_apps.py` (the record alone, a Track's retention and items, *Weekly pipeline report* kept seven years, an unknown Track).

## 0.0.43

What the two team examples say was tried, in a Maker's words.

Pages: [Applications](https://agentspecs.datalayer.tech/apps), [Appspec reference](https://agentspecs.datalayer.tech/apps/reference).

- *Accounting*: answered live over A2A on a developer's machine (2026-10-06), from the Odoo books, read only — and said what did not pass: the list of invoices failed, and one column total was wrong.
- *Sales*: its sentence of what is not tried yet names no builder's word.
- The reference written again from *Accounting*.

## 0.0.42

The floating assistant's balloon: the whole conversation, or only what it says or does now.

Pages: [Applications](https://agentspecs.datalayer.tech/apps), [Appspec reference](https://agentspecs.datalayer.tech/apps/reference).

- Appspec: `interface.balloon` — `history` (every message, scrolled, the composer last) or `current` (only what it says or does now: the answer being written, or the tool it calls). The page's own when unsaid: `history` for the floating chat, `current` for a team's members. `BalloonDisplay` in the JSON Schema.
- Refused: any other word (`interface.balloon`).
- Tests: `test_apps.py` (both displays round-tripped, the schema's enum, the refusals).

## 0.0.41

Output formats: what an application's answers come in, by media type.

Pages: [Applications, Outputs](https://agentspecs.datalayer.tech/apps#outputs), [Appspec reference](https://agentspecs.datalayer.tech/apps/reference).

- Appspec: `interface.outputs` — the media types its answers come in, words first (`text/plain` or `text/markdown`), then any other format, such as `application/x-ipynb+json` for a Jupyter notebook. Plain text alone when unsaid. Served over A2A, they are its agent card's output modes, and a caller accepts some of them with each request (`acceptedOutputModes`).
- Refused: an output that is not a media type (`type/subtype`, lowercase, no parameters), one named twice, outputs that do not start with words; and, among `app_problems`, an output the outputs catalogue does not give (`output_media_types()`, the catalogue's `mime_types`). The JSON Schema carries the pattern.
- Accounting answers in Markdown and in a Jupyter notebook (`text/markdown`, `application/x-ipynb+json`).
- Tests: `test_apps.py` (Accounting's outputs round-tripped, every refusal).

## 0.0.40

- The speech service is named `datalayer-speech` (on r1) in the voice catalogue and the licence register; nothing else changes.

## 0.0.39

- `agentspecs.speech.transcriber_for` prefers `moonshine-tiny-en` to `moonshine-base-en` for English: on the recorded fixtures it heard better (WER 3.3% against 4.9%, agent-runtimes `tests/voice`, 2026-10-05) at half the download.

## 0.0.38

Voice, its foundations (Phase V0): the voice catalogue, the licence register, and an application's voice.

Pages: [Appspec reference](https://agentspecs.datalayer.tech/apps/reference).

- `agentspecs/voices`: three Kokoro voices for the first languages, English and French — `kokoro-af-heart` (en-US), `kokoro-bf-emma` (en-GB), `kokoro-ff-siwis` (fr-FR, with the SIWIS database's CC BY 4.0 attribution). Each names its engine, its model, the engine's own name for it, its languages (BCP 47), where it may run, the licence of its weights and of its data, and a sample.
- `agentspecs/speech-models`: `moonshine-tiny-en`, `moonshine-base-en` (MIT, the browser's English), `whisper-base` (MIT, the browser's French), `silero-vad` (MIT, as `@ricky0123/vad-web` 0.0.31 ships it) and `kokoro-82m` (Apache-2.0, on ai-agents). Every file pinned by its SHA-256 and its size, with the revision it was copied from, so that nothing is fetched from a third party's hub at run time.
- `agentspecs/speech-licences.yaml`: the register — every library, model, voice and dataset weighed, the browser packages' dependencies among them, with its licence and source; `allowed` (MIT, Apache-2.0, BSD, 0BSD, ISC, CC0, CC BY 4.0) and `server_only` (GPL and LGPL, run on Datalayer's servers and never sent to a browser). Not yet reviewed by counsel.
- `agentspecs.speech`: the catalogue, typed and checked when it loads — a voice or a model whose weights, data or code carry a licence on neither list is refused with a sentence; `list_voices`, `get_voice`, `list_speech_models`, `transcriber_for` (Moonshine where it hears the language, Whisper otherwise), `voice_problems`. Imports only pydantic and yaml, so the speech service reads it alone.
- Appspec: `interface.voice` — `enabled` (off unless said), `input` (`off`, `push_to_talk`, `hands_free`), `output` (`off`, `on_request`, `always`), `voice`, `language` (BCP 47) and `where` (`auto`, `device`, `server`); a voice not in the catalogue, or not speaking the language, is one of `app_problems`. `audio` as a record item, kept only by an application that listens and refused for a public one.
- Tests: `test_speech.py` (non-commercial voices and models refused, GPL kept off the browser, every file pinned, English and French heard and spoken, the register naming everything used, the Appspec's voice round-tripped and checked).

## 0.0.37

A team of two applications working over A2A: *Sales*, in the person's browser, asks *Accounting*, on a runtime, for financial reports read from Odoo.

Pages: [Teams of applications](https://agentspecs.datalayer.tech/agent-teams/applications), [Members](https://agentspecs.datalayer.tech/agent-teams/members), [Execution](https://agentspecs.datalayer.tech/agent-teams/execution), [Appspec reference](https://agentspecs.datalayer.tech/apps/reference).

- Apps: `sales` (chat) takes a request for a financial report, asks Accounting with its `ask_accounting` tool (the team's A2A link) and hands over what Accounting answered. Its instructions say it never invents, estimates or completes a figure. It has no connection and no rule, and its assistant is the paper clip. `accounting` (chat) answers report requests from the Odoo books through `odoo-accounting` at *Can read*, in its owner's name, so no tool that writes is reached. Its rules read the books without asking (*Read the books*) and ask first before anything that would change them (*Change the books*: write, delete). Its instructions say it never writes to Odoo, and its assistant is the wizard.
- Teams: a member may be an application (`app`, in place of `ref`; not both), say where its loop turns (`runs_in`: `browser` or `runtime`) and whom it asks while it works (`talks_to`: `{member, over: a2a}`). A team says the member a person talks to (`entry`), and a supervisor may be an application (`app`). Links and the entry name members, and a member does not talk to itself; all of this is checked at load. `TeamSpec.referenced_apps()` lists the applications a team names. New enums and models: `TeamPlace`, `TeamProtocol`, `TeamLink`.
- Teams: `sales-and-accounting`, with Sales as its entry and supervisor (in the browser) and Accounting on a runtime, linked over A2A.
- The Appspec reference is written again; its examples now come from `accounting`, the first application in alphabetical order.

## 0.0.36

The `tools` catalogue is `backend-tools`, beside `frontend-tools`: the tools that run on the runtime, named as such.

Pages: [Backend Tools](https://agentspecs.datalayer.tech/agents/backend-tools), [Agents](https://agentspecs.datalayer.tech/agents), [Frames](https://agentspecs.datalayer.tech/frames), [Appspec reference](https://agentspecs.datalayer.tech/apps/reference).

- `agentspecs/tools` is `agentspecs/backend-tools`. Every one of its nineteen tools runs on the runtime, in Python (`runtime.package`, `runtime.method`) — `display-recipe`, `generate-haiku` and the other `example-*` tools too, whose results the page draws but which the runtime runs — so none moved to `frontend-tools`.
- The field that names them is `backend_tools`, as `frontend_tools` names the page's: on an agent (146 agents), an application (`AppSpec.backend_tools`; *Decide*), a Frame (`FrameSpec.backend_tools`, `FrameContext.backend_tools`) and in composition (`LIST_FIELDS`, a Cog's Frames). No alias: `tools` is refused — by `resolve_spec` for an agent, a Cog or a fragment, by `FrameSpec`, and by the Appspec, which forbids an unknown field. A rule naming a tool by id looks it up in `backend-tools`; `agentspecs.actions` reads its classes there; the marks cover `backend-tools`. A team member's `tools` (the names of the tools a member is drawn with) is unchanged.
- The Appspec JSON Schema and reference written again; the README and the docs say `backend_tools`.

## 0.0.35

*Decide*, an example application that answers by asking Jev typed decisions.

Docs: [Applications](https://agentspecs.datalayer.tech/apps).

- Apps: `decide` (chat): `example-simple` with the `decide` tool — yes or no (`noul`) with its probability, one of named options (`choice`) or a step on a scale (`score`), each with its confidence, asked of `cloudflare:wrk/typesafe/jev` through datalayer-ai-inference. Its instructions say it answers by asking a typed decision; its starters are decision questions; its one rule says deciding is a read, done without asking. The reference's `tools` example is now its own.

## 0.0.34

The `loops` catalogue is now `strategies`: its control-loop reasoning strategies (human-in-the-loop, OODA, plan → execute → critic, data analysis) no longer share a name with Loop and its applications.

- `agentspecs.loops` → `agentspecs.strategies`: `StrategySpec`, `StrategyHuman`, `StrategyTermination`, `STRATEGY_CATALOGUE`, `Strategies`, `get_strategy`, `list_strategies`. The ids stay. No alias: `agentspecs.loops` is gone.

## 0.0.33

The examples' `tests.verified` sentences without a builder's word: *the past orders*, *a run already recorded*, *nothing has stopped for an approval*, *measured for it*.

Docs: [Applications](https://agentspecs.datalayer.tech/apps).

## 0.0.32

What the examples say they verified, in a Maker's words.

Docs: [Applications](https://agentspecs.datalayer.tech/apps).

- Apps: the `tests.verified` sentences of *Web Research*, *Customer Interview*, *Report from a File* and *Weekly Pipeline Report* say what a person reads on the Studio's examples — an agent, not a Cog; what it suggests you ask, not its starters; Datalayer's own tests.

## 0.0.31

Marks: every MCP server, skill, tool and frontend tool set has an icon that names its package, and an emoji; an Odoo accounting server through the Datalayer MCP server.

Pages: [MCP servers](https://agentspecs.datalayer.tech/agents/mcp-servers), [Skills](https://agentspecs.datalayer.tech/agents/skills), [Tools](https://agentspecs.datalayer.tech/agents/tools).

- Marks (`agentspecs.marks`): an `icon` is `<package>:<name>` — the package one of `@datalayer/icons-react` and `@primer/octicons-react`, the name in kebab case as that package names it (`@datalayer/icons-react:odoo`, `@primer/octicons-react:mark-github`) — so a page loads the icon from the right package. `MARKS_SCHEMA` (JSON Schema), `icon_problem`, `emoji_problem`, `marks_problems` and `parse_icon` say it; a bare name is refused. The 47 entries of `mcp-servers`, `skills`, `tools` and `frontend-tools` say theirs: the brands from the Datalayer icons (Datalayer, GitHub, Google, Kaggle, Slack, Odoo, Jupyter for the notebook tool sets), the rest octicons. `notebook` and `brain` were never octicons and are gone. A page draws the icon, the emoji where there is no icon, and nothing where there is neither.
- MCP servers: `odoo-accounting` is the Datalayer MCP server with its `odoo-accounting` toolset alone (`https://mcp.datalayer.run/mcp?only=odoo-accounting`, through `mcp-remote`, with `DATALAYER_API_KEY`): invoices, bills, journal entries, reconciliations, bank lines and tax returns. Its 49 tools classed as `datalayer` classes them; off by default; icon `@datalayer/icons-react:odoo`.
- Tools: every entry of `tools` runs on the runtime, in Python; the ones that run on the page are `frontend-tools`. The README and the Tools page say so.

## 0.0.30

Each example says what was verified, and how; *Report from a File* takes its file on its page.

Docs: [Applications](https://agentspecs.datalayer.tech/apps), [Appspec reference](https://agentspecs.datalayer.tech/apps/reference).

- Apps: `tests.verified` (`AppVerified`) says what was tried live, what runs on recorded data, and what is not verified yet, each in a sentence (`live`, `recorded`, `unverified`); empty unless said. The eleven examples say it — what their header comments said, now in the spec where the Studio's cards and pages read it. The Appspec JSON Schema and the reference are written again.
- Apps: *Report from a File*'s page has a File upload (`file`, a CSV, at `/files`): the file chosen goes to its session with the run and answers what its code asks.

## 0.0.29

The Datalayer MCP server's tools, classed: what an application's connection to Datalayer reaches through the gateway.

Docs: [Applications](https://agentspecs.datalayer.tech/apps).

- MCP servers: `datalayer` classes each of the 144 tools the Datalayer MCP gateway serves (`checked: 2026-10-05`), read off the gateway's own table of what it serves, every toolset included: reading notebooks, Spaces, the library, Contents, Earthdata and Odoo is `read`; editing a notebook, running code, Odoo's records and the books are `write`; removing a cell, a record or a sandbox `delete`; launching a sandbox `buy`, a snapshot of one `write` and `buy`; sharing one `publish`. The gateway grants an application's connection to Datalayer the tools these classes allow at its level — a connection that reads, only the tools that only read — as the runtime gives them (`gives`).

## 0.0.28

An organization's Frames: its version of a catalogue Frame, and Frames of its own.

Docs: [Frames](https://agentspecs.datalayer.tech/frames), [Applications](https://agentspecs.datalayer.tech/apps), [Appspec reference](https://agentspecs.datalayer.tech/apps/reference).

- Frames: `frames_with_organization(versions, owner=...)` gives the catalogue as an organization reads it — the versions it keeps (Datalayer IAM's `frames`) — for `compose_frames`: its rules, terminology and style in place of a Frame's three as resolved, the Frame then standing alone (one that builds on it keeps the catalogue's version of what it inherits); and its own Frames, with an id starting with `org-` (`ORGANIZATION_FRAME_PREFIX`, `is_organization_frame`), a name and a description, for the whole organization. A version of the wrong shape, or an own Frame with no name, is refused; a version of a Frame the catalogue no longer has is left out.
- Frames: a catalogue Frame whose id starts with `org-` is refused when the catalogue loads.
- Apps: `app_problems(app, organization_frames=[...])` checks an `org-…` context against the Frames of the organization the application belongs to: one it does not have is refused (*Its organization has no context named …*), and so is any when no organization is said. The `context` field says so; the Appspec JSON Schema and the reference are written again.

## 0.0.27

An application's floating assistant may show a character a plugin contributes.

Docs: [Applications](https://agentspecs.datalayer.tech/apps), [Appspec reference](https://agentspecs.datalayer.tech/apps/reference).

- `interface.assistant` takes any character id of the right shape — lowercase letters and digits, words joined by a hyphen, at most 64 characters — not only Datalayer's four: which characters exist is what the enabled plugins contribute to `loop.assistant.character`, known by the runtime and the page, which refuse an id no enabled plugin gives with a sentence. The `AssistantCharacter` enum is gone; `ASSISTANT_CHARACTER_ID` is the shape. The Appspec JSON Schema and the reference are written again.
- Said in the spec, the character wins over the one a person chose in their settings.

## 0.0.26

"Decision", never "judgment": the typed questions Jev answers are decisions, in the catalogue's words and on the wire; and *A Simple Agent* decides with Jev.

- Models: the capability `judgments` is `decisions` (Jev, `cloudflare:gtw/typesafe/jev` and `cloudflare:wrk/typesafe/jev`), and `judge` is `decider` (a chat model that may be asked the same typed questions: `gpt-oss-120b`, Claude Sonnet 4.6). A spec naming `judgments` or `judge` is refused when the catalogue loads: no alias is kept.
- Apps: a decision's `judgment_model` is `decision_model`; the four decision applications say it so. `app_problems` says "… to decide with" and "… does not answer typed decisions". The Appspec JSON Schema is written again.
- Apps: `record.suggest_tests`, off unless said: whether an application's conversations may be used to suggest tests to its builder — only those kept while it is on are sampled. Documented under Applications and in the reference.
- datalayer-ai-inference's typed-decision endpoint is `POST /api/ai-inference/v1/decisions`, as the Jev specs say.
- Tools: `decide` (`action: read`), which asks Jev typed questions — `noul`, `choice`, `score` — through datalayer-ai-inference's `POST /decisions` with the runtime's ai-inference token, bound to `agent_runtimes.tools.decisions.decide`. Documented under Tools.
- Agents: *A Simple Agent* (`example-simple`) lists `decide`, says so in its description, welcome message and system prompt, and suggests three decisions: is a ticket urgent, which team handles a request, how positive a review is.

## 0.0.25

An agent may be switched to other models than its own.

- `model_additionals`, optional on an agent: the other models of the catalogue it may be switched to, beside its `model`, each a catalogue `id` (not an alias) and a chat model, never a typed-judgment one. agent-runtimes offers those its inference serves, as datalayer-ai-inference lists them at startup.
- The four enabled agents (*A Simple Agent*, *Example Once Trigger Agent*, *Jupyter Notebook Compactor*, *Crawler Agent*) list `alibaba:qwen-max`: with their own `bedrock:us.anthropic.claude-sonnet-4-6`, the chat models datalayer-ai-inference serves from the catalogue.
- Tests: an additional model is a chat model of the catalogue, not the agent's own, listed once; every enabled agent lists what datalayer-ai-inference serves. Documented with the agent fields.

## 0.0.24

A composed page is shown, and a rule is written one way.

Docs: [Applications](https://agentspecs.datalayer.tech/apps), [Appspec reference](https://agentspecs.datalayer.tech/apps/reference).

- *Support desk*'s layout is `page`, the page with the composer over it: agent-runtimes draws a `chat` layout as the conversation alone, so its page composed on the Canvas was no longer shown.
- `app_problems` says when a chat, a widget or a worker composes a page its layout does not show: "Its page is composed but its layout is chat, the conversation alone: choose page or split to show it." — agent-runtimes' `surfaceUnshown` sentence. No catalogue application does.
- `dump_app` writes a rule on one class of action alone (`applies_to: send`), as a person writes it and as agent-runtimes' TypeScript writer does; *Customer interview* and *Report from a file* are rebuilt from their `app.py` so.
- Tests: the problem is said for a chat layout and not for `page` or `split`; a lone class is written alone, named tools and several classes as a list.

## 0.0.23

How an example was built is in the catalogue.

Docs: [Applications](https://agentspecs.datalayer.tech/apps).

- A surface's `composed_by` takes `canvas`: its page was composed by a person on the Canvas. *Support desk*, the Canvas example, says it; it said `developer`, as the two examples written in Python do.
- An example written in Python is the one with an `app.py` in the folder named for it; one composed on the Canvas says `composed_by: canvas`; any other was written as a spec.
- Tests: *Support desk* is the one example composed on the Canvas, and it has no `app.py`.

## 0.0.22

The eleven examples are in the catalogue: four more applications.

Docs: [Applications](https://agentspecs.datalayer.tech/apps), [Appspec reference](https://agentspecs.datalayer.tech/apps/reference).

- *Support desk* (`support-desk`), a chat on the document Q&A agent: starters, a product setting, answers from the documents it was given with the passage cited, and a page composed on the Canvas bound to what a chat publishes (`/question`, `/answer`, `/status`, `/inputs/product`) with a button that sends a question and one that starts over.
- *Customer interview* (`customer-interview`), a chat written in Python: `apps/customer-interview/app.py` asks for consent first, then what to learn, answers each message in a step, saves an insight from a button and records a structured result. Its spec is the one `loop apps build` writes from it.
- *Report from a file* (`report-from-a-file`), a widget written in Python: `apps/report-from-a-file/app.py` asks for a CSV, has the Jupyter data analyst report on it in the sandbox and keeps the report as an output; its page binds the report's kind and question at `/inputs/<id>`, the report at `/output`.
- *Weekly pipeline report* (`pipeline-report`), the rigorous worker: every Monday, the Sales Pipeline Board Report Cog under the twelve Guards, eight Gates and the Financial Reporting Track of `op-sales-pipeline-board-report`, with a rule that asks before anything is sent; its page binds a worker's `/goal`, `/activity`, `/report`, `/status` and `/draft`.
- Each of the four says at its top what was verified and what was not: all pass the instant checks and their pages are valid A2UI v0.9; none has run live, since each names an agent that is not enabled.
- Tests: the catalogue holds the eleven, each of its kind, with faces of their own; the Python examples sit beside a built spec; the weekly report runs the Op's checks and asks before sending. The reference's examples now come from *Customer interview*, the first application by id.

## 0.0.21

The *Quote Calculator* is valid A2UI v0.9 and bound to what a widget's page publishes.

The documentation of UI plugins and the catalog of visual components — [UI Plugins](https://agentspecs.datalayer.tech/agents/ui-plugins), [Components](https://agentspecs.datalayer.tech/agents/ui-plugins/components).

- Its `ChoicePicker` options are `{label, value}`, as A2UI v0.9 requires, not plain strings.
- Its seats, plan and term are its settings (`interface.settings`), written at `/inputs/<id>`; its answer is read at `/output` and where it stands at `/status`, the paths the runtime publishes a widget's page at. It bound `/outputs/total` and `/outputs/lines`, which nothing publishes.
- A test validates every block of every catalogue application's surface that is an A2UI basic component against A2UI v0.9's basic catalog and common types (kept beside it, as `@a2ui/web_core` ships them), and that a block writing under `/inputs` writes one of the application's settings.

## 0.0.20

The landing's four decision templates, each an application of the catalogue, and the floating assistant in the Appspec.

Docs: [Applications](https://agentspecs.datalayer.tech/apps), [Appspec reference](https://agentspecs.datalayer.tech/apps/reference).

- Three decision applications beside *Ship or fix*: *Supplier comparison* (`supplier-comparison`), *Data quality investigation* (`data-quality`) and *Model choice* (`model-choice`), each on the Jupyter data analyst with the decision's ten components, typed judgments by `cloudflare:gtw/typesafe/jev`, and the question, contents, criteria, confidence and scenarios of its template.
- `deployment.embedded.mode` takes a fourth mode, `assistant`: a character on the page that speaks in a balloon.
- `interface.assistant` names the character the application's floating assistant shows: `paperclip`, `wizard`, `cat` or `eyes`, the characters Datalayer's plugin contributes. Another name is refused; when unsaid, the paper clip.

## 0.0.19

The catalog of visual components.

Docs: [UI Plugins](https://agentspecs.datalayer.tech/agents/ui-plugins), [Components](https://agentspecs.datalayer.tech/agents/ui-plugins/components).

- Every component a UI plugin renders, with its properties as a JSON Schema, its bindings and its events: A2UI's basic catalog by its names, Datalayer's own as its custom catalog, hosted by the UI plugins rather than in a place of its own.
- An Appspec's components and its surface are checked against the catalog: `app_problems` refuses a component the catalog does not have.
- UI plugins by that name only: nothing mentions or checks what they were called before.

## 0.0.18

Docs: [Appspec reference](https://agentspecs.datalayer.tech/apps/reference).

- The Appspec reference, generated from its JSON Schema (`agentspecs.apps.reference`): every field, what it means, its default, the parts and the choices, and an example of each field taken from an application of the catalogue. `python -m agentspecs.apps` writes it to the documentation beside the schema, and a test keeps the two the same.

## 0.0.17

An application's face, chosen as a person's is on their profile.

Docs: [Appspec reference](https://agentspecs.datalayer.tech/apps/reference).

- `avatar` and `banner` on the Appspec: each the name of a drawing (`AstronautIcon`, `SvgTutorialsHero`) from the sets people choose theirs from. Neither is required: the `emoji` stands for the avatar, and where only text goes; the id seeds the banner. A name must be written as a drawing's name is — a capital letter, then letters and digits (`AstronautIcon`) — or it is refused; the JSON Schema carries the same pattern.

## 0.0.16

What three implementations of the same decision need in order to agree.

Docs: [Applications](https://agentspecs.datalayer.tech/apps).

- A pattern (`*gmail*`, `generate_*`) means the same thing wherever it is read: `*` is any
  run of characters, `?` any one, and nothing else is special — no bracket expressions,
  which Python and JavaScript read differently. `agentspecs.actions.matches`, `is_pattern`.
- A condition compares an argument with a word, a number, true or false; a list or a
  mapping is refused, since equality of those is not the same in every language.
  A whole number beyond 2\*\*53 - 1, and a number that is not finite, are refused too, and
  an argument beyond that range equals nothing: JavaScript holds no such integer exactly.
- `dump_app` writes an application the same way every time: `schema` first, then the keys
  in the order the spec declares them, and not the layout when it is its kind's own. A
  scenario's weights and the components of a surface, whose keys the spec does not
  declare, are written in alphabetical order, a component's `id` and what it is first.

## 0.0.15

Applications, and what a tool does to the world.

Docs: [Applications](https://agentspecs.datalayer.tech/apps), [Appspec reference](https://agentspecs.datalayer.tech/apps/reference).

- Applications: a new spec, the **Appspec**, under `agentspecs/apps/` (`schema: loop.app/v1`).
  An application is an agent with an interface, rules, tests and a place to run; four
  kinds — `chat`, `widget`, `decision`, `worker` — and one spec. It stands alone: it is not
  an Op, and Guards, Gates and a Track are optional, under `checks`.
- Rules in four behaviours — `do_it`, `if_asked`, `ask_first`, `leave_to_me` — written in a
  person's words (`action`) and applied to a class of action or to named tools
  (`applies_to`). `behaviour_for` says what an application does when its agent calls a
  tool: with no rule, reading is done and anything that acts waits for a person.
- Identity and permissions: an application has a face (`emoji`, 👀 until one is chosen) and
  `permissions` — the Spaces it reads or writes, and its computer (browse, files, shell),
  each off until it is turned on.
- Connections: an application reaches nothing it does not name. Each says how far (`read`,
  `write`), in whose name (`owner`, `user`), and optionally which tools (`only`).
- **Action classes** (`agentspecs.actions`): `read`, `write`, `send`, `buy`, `delete`,
  `publish`. Every tool of `tools/` now carries `action`; every MCP server carries
  `actions`. Five servers were read off the running server and classed — Tavily, the
  filesystem, charts, Slack and Google Workspace's 120 tools; the nine others say
  `checked: null` and class nothing. A tool with no class is unknown, and unknown is the
  most restricted; a server's own `readOnlyHint` is not read.
- What a tool does can depend on what it is asked: a tool says its class, and `when` an
  argument makes it another (`add_label_ids` including `TRASH`, `action: delete`).
  `classes_of` and `behaviour_for` take the `arguments` of a call; without them they
  answer for the worst the tool can do. A rule that names a tool decides what the tool
  does of its own, and what its arguments make it do besides is still decided by its
  class. `tool_escalations` lists where that changes the decision.
- What is wrong is said in a sentence (`AppError`), by the name of the field; a key the
  spec does not know is refused. `app_problems` for references that do not resolve,
  `app_setup` for what is named and not enabled.
- The JSON Schema of the Appspec is published at `agentspecs/apps/appspec.schema.json`,
  and a test keeps it current.
- Four applications, one of each kind: `web-research`, `quote-calculator`, `ship-or-fix`,
  `inbox-triage`.
- `agentspecs.apps`, `agentspecs.actions`. Documentation: a section for applications,
  with the action classes and a page on when a rule is enough and when a Gate is needed.

## 0.0.14

The rest of the whitepaper's execution and accountability model (#20).

- Guards: a new spec, under `agentspecs/guards/`. **A Guard extends a guardrail** — the
  policy it verifies — by the extension mechanism, and adds its `category` (the seven of
  the whitepaper), the `stages` of an Op it runs at (pre-flight, in-flight, post-run,
  continuous), its `method` (code, a Cog, a person), what it `check`s and the `signals` it
  reports. Resolved, it carries the guardrail's permissions, data scope and handling, and
  limits. Twelve Guards, of every category and stage.
- Gates: a new spec, under `agentspecs/gates/`. A Gate reads `guards`, and decides: `when`
  a condition on their signals holds (or `always`), `then` one of nine actions — proceed,
  pause, retry, more validation, human review, human approval, expert review, stop, stop
  and escalate. A condition that cannot be read, or reads a signal no Guard reports, is
  refused; a Gate that hands over to a person names its `reviewers`. Eight Gates.
- Tracks: a new spec, under `agentspecs/tracks/`: what a record has to `include`, how long
  it is retained (`retain_for`), who may read it. Never exchangeable. `standard` (one year)
  and `financial-reporting` (everything, seven years).
- Ops: a new spec, under `agentspecs/ops/`: an owner, the Cogs that do the work, workflow
  Frames, a supervisor, and a **validation strategy** — Guards by stage, Gates, a Track. An
  Op with no post-run Guard, no Gate or no Track is refused, as is one whose Gate reads a
  Guard it does not run or decides before that Guard has run.
- `op-sales-pipeline-board-report` is the comprehensive example: one Cog with its Frames,
  twelve Guards, eight Gates and a seven-year Track.
- `agentspecs.ops`, `agentspecs.guards`, `agentspecs.gates`, `agentspecs.tracks`.
- Documentation: a section for each, the example walked through under Ops, and what a
  Guard adds to a guardrail on the guardrails page.

## 0.0.13

What the review of 0.0.12 asked.

- Frames: composing several Frames merges every contributor **once**, from the root down.
  0.0.12 merged each named Frame already resolved, so a parent two Frames share was replayed
  for the second, and its copy of a term or a Guard undid what the first had said about it.
- Frames: a resolved Frame carries its `lineage` (`get_resolved_frame(...).lineage`), as the
  documentation said. `lineage` is computed; a spec that writes one is refused.
- Cogs: a Cog of kind `model` or `combined` is refused when resolved. 0.0.12 resolved it as a
  `context` Cog, which is not what it says it is.
- Cogs: the agent, fragment and Frame catalogues are read once. 0.0.12 parsed every agent
  YAML again for each `resolve_cog` and each `get_resolved_cog`. What is returned is a copy.
- Extension: a parent's `!replace` and `!remove` reach what the child's fragments brought in
  — the documented order, fragments first and the parent second — whether the parent says
  them itself or brings them in through a fragment of its own. Before, the parent's
  markers were consumed when the parent was resolved, and a fragment's entries survived a
  parent that replaced the list.

## 0.0.12

- Frames: a new spec, under `agentspecs/frames/`. A Frame is the context work happens in,
  written down — rules, terminology, goals, style, norms, process, architecture, prompts —
  with the skills, tools and MCP servers the work depends on and the **Guards** its output
  has to pass, in the whitepaper's seven categories. It names its `scope` (organization,
  department, team, project, role or relationship) and its `owner`, both required. The
  concept is the Intelligence Hub whitepaper's.
- Frames inherit with `extends`, by the extension mechanism agents use — one parent, three
  deep at most, a cycle refused by name — and several compose in order. Five Frames:
  `datalayer` (the company Frame, the root), `web-research`, `sales-pipeline`,
  `board-reporting` and `customer-research`.
- Cogs: a new spec, under `agentspecs/cogs/`. A Cog **extends an agent spec** and is
  **equipped with Frames**. Resolved, it is the agent with the Cog's changes, the Frames'
  skills, tools and MCP servers added to the agent's and their context rendered onto its
  system prompt, plus `agent`, `frames`, `kind` and `frame_context` (the lineage, the
  owners and the Guards). Three Cogs: `cog-crawler` (extends `worker-crawler`, enabled),
  `cog-sales-pipeline-board-report` and `cog-customer-interviewer`.
- `agentspecs.frames` and `agentspecs.cogs` load, validate and resolve the two catalogues;
  `agentspecs.compose` is the `extends` / `includes` resolution, which lived only in
  agent-runtimes' code generation.
- Documentation: Frames and Cogs each have a section; Extension says how both use it; the
  README lists every catalogue with its current count.

## 0.0.11

- UI plugins: what was called a *UI extension* is a **UI plugin**. One spec per plugin
  under `agentspecs/ui-plugins/` (`a2ui`, `mcp-apps`, `mcp-ui`) — its name, what it renders,
  the protocol's documentation and whether it is enabled.
- Agents: the field `ui_extension` is renamed `ui_plugin` in every agent spec. **A rename
  of a field**: a consumer that reads `ui_extension` reads nothing from 0.0.11 on.
- Agents: four agent specs are enabled — `example-simple` (A Simple Agent), `worker-crawler`
  (Crawler Agent), `jupyter-notebook-compactor` (Jupyter Notebook Compactor) and
  `example-one-trigger` (Example Once Trigger Agent). Every other agent spec stays in the
  catalogue with `enabled: false`: listed, and not offered.
- Models: of the Cloudflare models, only Jev is offered — `cloudflare:gtw/typesafe/jev` and
  `cloudflare:wrk/typesafe/jev`. The six Workers AI chat models stay in the catalogue with
  `available: false`.
- MCP servers: `tavily` (Tavily Search) and `earthdata` (Earthdata MCP) are enabled; the
  others stay listed and not offered.
- Events: specs for the kinds agent-runtimes emits and had none for — `agent-output` (a
  triggered run or a chat turn produced its output), `agent-assigned` (a runtime was given
  its agent) and `generic` (the kind of an event created with none).
- Outputs: `csv` and `json` are enabled; the others stay listed and not offered.
- Skills: `crawl` (Web Crawl Skill) is enabled; the others stay listed and not offered.
- Memory: a spec says whether it is `enabled`. `mem0` is; `ephemeral`, `memu` and `simplemem`
  stay listed and not offered.

## 0.0.10

- Model providers: one spec per provider under `agentspecs/model-providers/` (Anthropic,
  Amazon Bedrock, OpenAI, Azure OpenAI, Alibaba Cloud Model Studio, Cloudflare, Ollama) —
  its site, its documentation, its terms of service, its privacy policy, what it says
  about the data a request carries, and whether it runs the model or the user's machine
  does. `agentspecs.model_providers`; a model naming a provider with no spec is refused.
- Models: `provider_url`, the page on the provider's site that describes the model, on
  every spec.
- Models: the six Cloudflare chat models renamed in 0.0.9 (`cloudflare:<vendor>/<model>` →
  `cloudflare:wrk/<vendor>/<model>`) keep their older id as an `aliases` entry: `get_model`
  answers it and the `AIModels` enum keeps the older member with the older value, so a
  consumer that named a model before its id moved still finds it. 0.0.9 was a catalogue
  migration and should have said so.
- Models: `zero_data_retention` is the model provider's retention and nothing else;
  `request_logging` (`none` or `gateway`) says where the route keeps a log of the
  request. Jev through AI Gateway is ZDR at Typesafe and logged at the gateway; Jev at
  Workers AI's endpoint is ZDR and unlogged. A route for sensitive data is chosen on both.
- Models: a `route` is Cloudflare's endpoint, not a kind of model — `workers-ai` is Workers
  AI's own endpoint, which serves the `@cf/` models and the third-party ones it fronts
  alike; `ai-gateway` is through the gateway. The catalogue refuses, when it loads, a
  Cloudflare model whose id, file name and `route` disagree, a Cloudflare id with no
  flavour, and a route on any other provider's model. `pricing` requires both prices,
  non-negative and finite.

## 0.0.9

- Models: Jev, Typesafe's typed-judgment model, in the catalogue once per Cloudflare route —
  `cloudflare:gtw/typesafe/jev` and `cloudflare:wrk/typesafe/jev` — with the
  capability `judgments`; `gpt-oss-120b` and Claude Sonnet 4.6 carry `judge`, a chat model
  that may be asked the same questions.
- Models: `route` (`workers-ai` or `ai-gateway`) says which Cloudflare product a model is
  reached through; `context_window`, `zero_data_retention` and `pricing` (dollars per
  million tokens) are typed fields a service can meter and choose by. The capability
  vocabulary and the routes are checked when the catalogue loads.
- The Cloudflare ids and spec files carry the flavour: `cloudflare:wrk/<vendor>/<model>`
  in `cloudflare-wrk-*.yaml` (Workers AI) and `cloudflare:gtw/<vendor>/<model>` in
  `cloudflare-gtw-*.yaml` (AI Gateway). The six chat models were `cloudflare:<vendor>/<model>`;
  datalayer-ai-inference still accepts that spelling as the Workers AI flavour.

## 0.0.8

- Models: Cloudflare Workers AI as a provider — six models (`gpt-oss-120b`, Llama 3.3 70B,
  Qwen3.8 27B, Gemma 4 26B, GLM-5.2, Kimi K2.6), asked for as `cloudflare:<vendor>/<model>`
  and hosted through datalayer-ai-inference; the docs page says how they are billed.
- An id with a vendor segment (`cloudflare:openai/gpt-oss-120b`) gets an enum name of its own
  (`CLOUDFLARE_OPENAI_GPT_OSS_120B`): the slash is replaced like the colon.
