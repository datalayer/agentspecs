# Copyright (c) 2025-2026 Datalayer, Inc.
#
# BSD 3-Clause License

"""An agent's `enabled` and `listed`: whether it runs, and whether the pickers offer it.

`enabled: false` says an agent is not offered today: an application naming it has it to
set up. `listed: false` keeps an enabled agent out
of the pickers — the new agent page, the chats, the assign menu, `agent`'s local and cloud
pickers — while it stays runnable by id, the default of blank applications and quick
launches, and the agent of the applications that name it.
"""

from pathlib import Path

import yaml

AGENTS_DIR = Path(__file__).resolve().parent.parent / "agentspecs" / "agents"

#: The agents the pickers offer: the seed agents,
#: and blank, a model and nothing else, to start from.
LISTED = {
    "accountant",
    "belgian-federal",
    "blank",
    "data-analyst",
    "functional-analyst",
    # Jupyter: every panel the page draws, enabled and offered (7 December 2026).
    "jupyter",
    "marketer",
    "shopper",
    "clouder",
    # AI Cloud Operations, the security case: the auditor in the customer's AgentCore, its coordinator.
    "security-auditor",
    "security-coordinator",
    "terra",
    "traveller",
}


def _agents():
    for path in sorted(AGENTS_DIR.glob("*.yaml")):
        yield path.stem, yaml.safe_load(path.read_text()) or {}


def test_listed_is_a_boolean_said_only_to_keep_an_enabled_agent_out():
    """`listed` is said as false to keep an enabled agent out; as true only by an agent
    that extends an unlisted one, to be offered all the same."""
    agents = dict(_agents())
    for name, agent in agents.items():
        if "listed" not in agent:
            continue
        assert agent.get("enabled", True) is True, f"{name}: a disabled agent is not offered anyway"
        if agent["listed"] is True:
            parent = str(agent.get("extends") or "").split(":")[0]
            assert agents.get(parent, {}).get("listed") is False, f"{name}: true is the default, said only over an unlisted agent"
        else:
            assert agent["listed"] is False, name


def test_the_pickers_offer_the_seed_agents():
    from agentspecs.agents import AGENT_CATALOGUE, resolve_agent

    # Flat over what each extends: one that extends an unlisted agent is unlisted too.
    offered = {name for name, agent in AGENT_CATALOGUE.items() if resolve_agent(agent).offered}
    assert offered == LISTED


def test_the_neutral_default_runs_and_is_not_offered():
    agents = dict(_agents())
    for name in ("assistant",):
        assert agents[name]["enabled"] is True, name
        assert agents[name]["listed"] is False, name


def test_the_examples_are_the_former_applications():
    """`example: true`, said only as true, marks the agents that were applications,
    the demos and Clouder: the Studio lists them to start from."""
    import json

    former = json.loads((AGENTS_DIR / "renamed_from_apps.json").read_text())["apps"]
    examples = set()
    for name, agent in _agents():
        if "example" in agent:
            assert agent["example"] is True, name
            examples.add(name)
    demos = {"accountant-demo", "clouder-demo", "data-analyst-demo", "functional-analyst-demo",
             "marketer-demo", "online-shop-demo", "shopper-demo", "team-collaborator-demo", "terra-demo", "traveller-demo",
             "web-investigator-demo"}
    assert examples == {entry["id"] for entry in former.values()} | demos | {"clouder"}
    assert len(examples) == 50


def test_blank_and_clouder_are_offered_and_what_they_extend_or_are_extended_by_says_its_own():
    """blank and clouder are offered; online-shop-demo (over blank) keeps itself out with
    `listed: false`. Clouder is its own agent (0.0.2), and no former id names it."""
    import json

    from agentspecs.agents import AGENT_CATALOGUE, resolve_agent

    assert resolve_agent(AGENT_CATALOGUE["blank"]).offered
    assert resolve_agent(AGENT_CATALOGUE["clouder"]).offered
    assert not resolve_agent(AGENT_CATALOGUE["online-shop-demo"]).offered
    clouder = AGENT_CATALOGUE["clouder"]
    assert clouder.version == "0.0.2" and not clouder.extends
    former = json.loads((AGENTS_DIR / "renamed_from_apps.json").read_text())["apps"]
    assert not [old for old, now in former.items() if now["id"] in ("clouder", "clouder-demo") and old not in ("clouder", "clouder-demo")]
    assert AGENT_CATALOGUE["clouder-demo"].extends == "clouder:0.0.2"
