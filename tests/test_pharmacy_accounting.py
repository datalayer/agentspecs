# Copyright (c) 2025-2026 Datalayer, Inc.
#
# BSD 3-Clause License

"""The pharmacy accounting agent: the shared accounting agent in French, and able to do no more.

Its resolved spec is compared with ``shared-accounting``'s on everything that
says what it may do, and its own file declares what it lends.
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

import agentspecs.agents as agents
from agentspecs.agents import resolve_agent

#: What says who it acts for, what it reaches and what it may do.
SAME = [
    "mcp_servers",
    "backend_tools",
    "frontend_tools",
    "skills",
    "permissions",
    "codemode",
    "rules",
    "identity",
    "memory",
    "model",
    "harness",
    "runtime_engine",
    "deployment",
    "policy",
    "record",
    "listed",
    "enabled",
]


def both():
    """Both agents as they run: flat over what they extend."""
    return (
        resolve_agent("pharmacy-accounting").model_dump(mode="json"),
        resolve_agent("shared-accounting").model_dump(mode="json"),
    )


def own() -> dict:
    path = Path(agents.__file__).parent / "pharmacy-accounting.yaml"
    return yaml.safe_load(path.read_text())


@pytest.mark.parametrize("field", SAME)
def test_it_may_do_what_the_shared_accounting_agent_may_and_no_more(field):
    pharmacy, shared = both()
    assert pharmacy[field] == shared[field]


def test_what_is_the_same_is_what_is_meant():
    pharmacy, _ = both()
    assert [(c["server"], c["only"]) for c in pharmacy["mcp_servers"]] == [
        ("odoo:0.0.1", ["odoo_list_companies", "odoo_get_context"]),
        (
            "odoo-accounting:0.0.1",
            [
                "odoo_accounting_list_invoices",
                "odoo_accounting_get_invoice",
                "odoo_accounting_show_invoices",
                "odoo_accounting_post_invoice",
            ],
        ),
    ]
    assert {c["lent"] for c in pharmacy["mcp_servers"]} == {True}
    assert pharmacy["codemode"]["enabled"] is False
    computer = pharmacy["permissions"]["computer"]
    assert not (computer["browse"] or computer["files"] or computer["shell"])
    assert [rule["behaviour"] for rule in pharmacy["rules"]] == ["do_it", "ask_first"]
    assert pharmacy["deployment"]["hosted"]["visibility"] == "private"
    assert pharmacy["policy"]["shield"]["egress"] == [
        "mcp.datalayer.run:443",
        "run1.datalayer.run:443",
        "core1.datalayer.run:443",
        "openaipublic.blob.core.windows.net:443",
    ]
    assert pharmacy["listed"] is False


def test_its_own_file_says_what_it_lends():
    # Who may change what an agent lends is read from its own connections.
    connections = [entry for entry in own()["mcp_servers"] if isinstance(entry, dict)]
    assert [(c["server"], c["as"], c["lent"]) for c in connections] == [
        ("odoo:0.0.1", "user", True),
        ("odoo-accounting:0.0.1", "user", True),
    ]


def test_it_answers_in_french_and_asks_for_the_open_invoices():
    pharmacy, shared = both()
    assert pharmacy["system_prompt"].startswith(shared["system_prompt"].strip())
    assert "write every answer in French" in pharmacy["system_prompt"]
    assert "even when asked in English" in pharmacy["system_prompt"]
    assert "call it with which drafts, Approve" in pharmacy["system_prompt"]
    assert "never copy its rows into your text" in pharmacy["system_prompt"]
    assert "il répond en français" in pharmacy["description"]
    assert "Asked for a script, code or a direct connection" in pharmacy["system_prompt"]
    assert [each["summary"] for each in pharmacy["suggestions"]] == [
        "Factures ouvertes",
        "Factures en retard",
        "Brouillons à approuver",
        "Sociétés disponibles",
    ]
    assert pharmacy["welcome_message"].startswith("Bonjour")
    assert [choice["plugin"] for choice in pharmacy["ui"]] == [
        "chat",
        "odoo-context",
        "open-invoices",
    ]
    cases = pharmacy["evals"]["cases"]
    assert len(cases) == 6
    assert cases[0]["ask"] == "Montrez-moi les factures ouvertes de ma pharmacie."
