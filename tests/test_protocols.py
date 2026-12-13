# Copyright (c) 2025-2026 Datalayer, Inc.
#
# BSD 3-Clause License

"""The protocols catalogue and what speaks them."""

from __future__ import annotations

import pathlib

import pytest
import yaml
from pydantic import ValidationError

from agentspecs import protocols
from agentspecs.agents import AGENT_CATALOGUE, AgentSpec

ROOT = pathlib.Path(__file__).resolve().parent.parent / "agentspecs"


def test_the_catalogue_holds_the_protocols_the_plan_targets_as_they_stand():
    catalogue = protocols.PROTOCOL_CATALOGUE
    # UCP and ACP in agents at test merchants only; TAP too, a draft profile signing their
    # purchases there. One protocol is planned and not implemented: x402, payment over HTTP 402.
    shipped = {"mcp", "a2a", "a2ui", "ag-ui", "poppy", "pact", "web-bot-auth", "ucp", "acp", "tap"}
    assert set(catalogue) == shipped | {"x402"}
    assert catalogue["x402"].status.value == "planned"
    assert {p for p, spec in catalogue.items() if spec.status.value == "shipped"} == shipped
    assert {p.id: p.agentspec_block.value for p in catalogue.values() if p.agentspec_block} == {
        "poppy": "pap",
        "pact": "pact",
        "a2a": "a2a",
        "web-bot-auth": "signed_fetch",
    }
    assert {p.layer.value for p in catalogue.values()} == {
        "transport",
        "consent",
        "identity",
        "commerce",
        "ui",
    }


def test_the_schema_and_the_reference_are_the_specs():
    assert protocols.SCHEMA_PATH.read_text() == protocols.schema_text()
    if protocols.REFERENCE_PATH.is_file():
        assert protocols.REFERENCE_PATH.read_text() == protocols.reference_text()


def test_each_protocol_says_the_roles_a_runtime_takes_in_it():
    assert {p.id: p.roles for p in protocols.PROTOCOL_CATALOGUE.values()} == {
        "a2a": ["client", "server"],
        "a2ui": ["agent", "renderer"],
        "acp": ["buyer"],
        "ag-ui": ["server", "client"],
        "mcp": ["client", "server"],
        "pact": ["personal-agent", "provider"],
        "poppy": ["personal-agent", "company"],
        "tap": ["signer", "verifier"],
        "ucp": ["shopper"],
        "x402": ["payer"],
        "web-bot-auth": ["signer", "verifier", "directory"],
    }


@pytest.mark.parametrize(
    "change,why",
    [
        ({"id": "Not An Id"}, "not a protocol id"),
        ({"spec_url": "http://x.example"}, "https"),
        ({"status": "soon"}, "status"),
        ({"protocol_tools": ["nothing"]}, "no protocol-tools table"),
        ({"token": "x"}, "Extra inputs"),
        ({"roles": []}, "at least 1"),
        ({"roles": ["Client"]}, "not a role"),
        ({"roles": ["client", "client"]}, "said once"),
    ],
)
def test_a_spec_refuses(change, why):
    good = yaml.safe_load((ROOT / "protocols" / "poppy.yaml").read_text())
    with pytest.raises(ValidationError, match=why):
        protocols.ProtocolSpec.model_validate({**good, **change})


def test_an_agent_lists_only_protocols_of_the_catalogue():
    for path in sorted((ROOT / "agents").rglob("*.yaml")):
        spec = yaml.safe_load(path.read_text()) or {}
        assert (
            protocols.protocols_problems(list(spec.get("protocols") or []), to_ship=False) == []
        ), path.name


BASE = {"id": "shop", "name": "Shop", "kind": "chat", "extends": "a"}
POPPY = {"profile": "draft-01", "connections": [{"id": "orders", "company": "manzanita.example"}]}


def test_an_application_lists_what_it_speaks():
    assert AgentSpec.model_validate(
        {**BASE, "protocols": ["mcp", "poppy"], "pap": POPPY}
    ).protocols == ["mcp", "poppy"]
    assert AGENT_CATALOGUE["order-desk"].protocols == ["poppy"]
    assert AGENT_CATALOGUE["travel-desk"].protocols == ["pact"]


@pytest.mark.parametrize(
    "spec,why",
    [
        ({"pap": POPPY}, "add 'poppy' to `protocols`"),
        (
            {
                "pact": {
                    "connections": [
                        {"id": "air", "brand": "air.example", "audience": "https://p.example/a2a"}
                    ]
                }
            },
            "add 'pact' to `protocols`",
        ),
        ({"a2a": {"extensions": [{"uri": "https://ext.example/v1"}]}}, "add 'a2a' to `protocols`"),
        ({"protocols": ["smtp"]}, "no protocol named 'smtp'"),
        ({"protocols": ["mcp", "mcp"]}, "twice"),
    ],
)
def test_an_application_is_refused(spec, why):
    with pytest.raises(ValidationError, match=why):
        AgentSpec.model_validate({**BASE, **spec})


def test_an_application_speaks_tap_now_it_is_shipped():
    assert AgentSpec.model_validate({**BASE, "protocols": ["ucp", "tap"]}).protocols == [
        "ucp",
        "tap",
    ]


@pytest.fixture
def planned_tap(monkeypatch):
    """No protocol of the catalogue is planned: the rule is held on TAP as it was."""
    spec = protocols.PROTOCOL_CATALOGUE["tap"]
    monkeypatch.setitem(
        protocols.PROTOCOL_CATALOGUE,
        "tap",
        spec.model_copy(update={"status": protocols.ProtocolStatus.PLANNED}),
    )


def test_a_planned_protocol_is_refused_to_an_application_offered(planned_tap):
    with pytest.raises(ValidationError, match="planned, not shipped"):
        AgentSpec.model_validate({**BASE, "protocols": ["tap"]})


def test_a_planned_protocol_is_listed_only_while_the_application_is_not_offered(planned_tap):
    off = {
        **BASE,
        "protocols": ["tap"],
        "enabled": False,
        "unavailable_because": "Card networks wait on TAP.",
    }
    assert AgentSpec.model_validate(off).protocols == ["tap"]


@pytest.mark.parametrize(
    "roles", [["Client"], ["client", "client"], ["has space"], [], ["client\n"]]
)
def test_the_json_schema_refuses_the_roles_the_catalogue_refuses(roles):
    """The schema says what ``_roles`` checks: its readers refuse what the catalogue cannot load."""
    jsonschema = pytest.importorskip("jsonschema")
    good = yaml.safe_load((protocols.PROTOCOLS_DIR / "a2a.yaml").read_text())
    jsonschema.validate(good, protocols.json_schema())
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate({**good, "roles": roles}, protocols.json_schema())
    with pytest.raises(ValidationError):
        protocols.ProtocolSpec.model_validate({**good, "roles": roles})
