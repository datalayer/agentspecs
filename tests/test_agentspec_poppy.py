# Copyright (c) 2025-2026 Datalayer, Inc.
# Distributed under the terms of the Modified BSD License.

"""Personal Agent Protocol in the Agentspec."""

from pathlib import Path

import pytest
import yaml

import agentspecs.agents
from agentspecs.agents import PAP_PROFILES, AgentPap, parse_agent

BASE = {**yaml.safe_load((Path(agentspecs.agents.__file__).parent / "web-investigator.yaml").read_text()), "protocols": ["poppy"]}

CONNECTION = {
    "id": "orders",
    "company": "manzanita.example",
    "access": "write",
    "as": "user",
    "scopes": ["orders:read", "orders:write"],
    "interfaces": ["agent", "openapi"],
    "sign_in": ["direct", "device"],
    "extensions": ["operations"],
}


#: A company's scopes (Poppy draft 0.3 §4.4): each with what it allows, and its hints when the Maker gives them.
READ = {"name": "orders:read", "description": "Read your orders", "changes": "none", "personal_data": True}
WRITE = {"name": "orders:write", "description": "Exchange an order you approved"}


def agent(**pap: object):  # type: ignore[no-untyped-def]
    return parse_agent({**BASE, "pap": {"profile": "draft-01", **pap}})


def test_a_company_connection_and_the_company_role_parse() -> None:
    spec = agent(connections=[CONNECTION], company={"enabled": True, "scopes": [READ]})
    assert spec.pap.connections[0].company == "manzanita.example"
    assert spec.pap.connections[0].acts_as.value == "user"
    assert spec.pap.company.enabled


def test_an_application_without_pap_has_none() -> None:
    spec = parse_agent(BASE)
    assert spec.pap == AgentPap()
    assert spec.pap.profile is None


def test_a_pap_block_names_a_profile_datalayer_speaks() -> None:
    assert agent(connections=[CONNECTION]).pap.profile == "draft-01"
    assert PAP_PROFILES == ("draft-01",)
    with pytest.raises(ValueError, match="names no Personal Agent Protocol profile: add `profile: draft-01`"):
        parse_agent({**BASE, "pap": {"connections": [CONNECTION]}})
    with pytest.raises(ValueError, match="names no Personal Agent Protocol profile"):
        parse_agent({**BASE, "pap": {"company": {"enabled": True}}})
    with pytest.raises(
        ValueError,
        match="This agent asks for Personal Agent Protocol profile “draft-02”; Datalayer speaks draft-01.",
    ):
        agent(profile="draft-02", connections=[CONNECTION])


def test_the_profile_is_written_back_with_the_block() -> None:
    import json

    spec = agent(connections=[CONNECTION])
    dumped = json.loads(spec.model_dump_json(by_alias=True, exclude_defaults=True))
    assert dumped["pap"]["profile"] == "draft-01"
    assert "pap" not in json.loads(parse_agent(BASE).model_dump_json(by_alias=True, exclude_defaults=True))


@pytest.mark.parametrize(
    "company",
    [
        "https://manzanita.example",
        "manzanita.example/poppy",
        "manzanita.example:443",
        "127.0.0.1",
        "MANZANITA",
    ],
)
def test_the_company_is_a_domain_and_nothing_else(company: str) -> None:
    with pytest.raises(ValueError, match="not a company domain"):
        agent(connections=[{**CONNECTION, "company": company}])


@pytest.mark.parametrize(
    "key", ["token", "access_token", "client_secret", "endpoint", "issuer", "private_key"]
)
def test_no_credential_or_endpoint_is_accepted(key: str) -> None:
    with pytest.raises(ValueError):
        agent(connections=[{**CONNECTION, key: "anything"}])


def test_scopes_extensions_and_sign_in_are_checked() -> None:
    with pytest.raises(ValueError, match="OAuth scope"):
        agent(connections=[{**CONNECTION, "scopes": ["has space"]}])
    with pytest.raises(ValueError, match="extension name"):
        agent(connections=[{**CONNECTION, "extensions": ["Gift Wrap"]}])
    agent(connections=[{**CONNECTION, "extensions": ["operations", "example.com/gift-wrap"]}])
    with pytest.raises(ValueError, match="sign-in mode"):
        agent(connections=[{**CONNECTION, "sign_in": []}])


def test_web_waits_for_an_isolated_browser() -> None:
    with pytest.raises(ValueError, match="isolated browser"):
        agent(connections=[{**CONNECTION, "interfaces": ["web"]}])


def test_the_same_company_twice_is_refused() -> None:
    with pytest.raises(ValueError, match="same company twice"):
        agent(connections=[CONNECTION, {**CONNECTION, "id": "orders-2"}])
    # Even in another name: the agent's grant names a company once.
    with pytest.raises(ValueError, match="same company twice"):
        agent(connections=[CONNECTION, {**CONNECTION, "id": "orders-owner", "as": "owner"}])


OPERATION = {
    "action": "orders.exchange",
    "tool": "exchange_order",
    "summary": "Exchange order {order_id} for size {size}",
}


def openapi(*x_paps: dict) -> dict:
    """An `openapi` with one operation per `x-pap` given, `op0`, `op1`…"""
    answer = {"type": "object", "properties": {"proposed": {"type": "boolean"}}, "required": ["proposed"]}
    return {
        "openapi": "3.1.0",
        "info": {"title": "Orders", "version": "1"},
        "paths": {
            f"/op{index}": {
                "post": {
                    "operationId": f"op{index}",
                    "summary": "Exchange an order",
                    "x-pap": x_pap,
                    "requestBody": {"content": {"application/json": {"schema": {
                        "type": "object", "properties": {"order_id": {"type": "string"}, "size": {"type": "string"}},
                    }}}},
                    "responses": {"200": {"description": "Done", "content": {"application/json": {"schema": answer}}}},
                }
            }
            for index, x_pap in enumerate(x_paps)
        },
    }


def company_app(company: dict, *x_paps: dict):  # type: ignore[no-untyped-def]
    return parse_agent({**BASE, "pap": {"profile": "draft-01", "company": company}, "openapi": openapi(*x_paps)})


def test_a_company_may_turn_sign_in_off_for_personal_agents_and_then_answers_signed_out() -> None:
    """`auth.disabled` (Poppy 0.3 as published §3.2): off by default; on, the company answers
    personal agents signed out only, so one admitting nobody signed out is refused."""
    assert agent(company={"enabled": True}).pap.company.sign_in_disabled is False
    off = agent(company={"enabled": True, "scopes": [READ], "sign_in_disabled": True})
    assert off.pap.company.sign_in_disabled and off.pap.company.signed_out
    with pytest.raises(ValueError, match="no sign-in answers them signed out"):
        agent(company={"enabled": True, "scopes": [READ], "sign_in_disabled": True, "signed_out": False})
    # Not enabled, the coherence of the role is not judged.
    agent(company={"enabled": False, "sign_in_disabled": True, "signed_out": False})


def test_a_company_may_publish_its_public_skills_to_personal_agents() -> None:
    """Poppy 0.3 §9.4: off by default; on, the agent names skills to publish; which of
    them are public and secret-free is the platform's to say at Ship."""
    assert agent(company={"enabled": True}).pap.company.publish_skills is False
    spec = parse_agent({**BASE, "skills": ["accounting"], "pap": {"profile": "draft-01", "company": {"enabled": True, "publish_skills": True}}})
    assert spec.pap.company.publish_skills and spec.skills == ["accounting"]
    with pytest.raises(ValueError, match="names skills to publish"):
        parse_agent({**BASE, "skills": [], "pap": {"profile": "draft-01", "company": {"enabled": True, "publish_skills": True}}})
    # Not enabled as a company, the flag is kept and not judged.
    parse_agent({**BASE, "skills": [], "pap": {"profile": "draft-01", "company": {"enabled": False, "publish_skills": True}}})


def test_a_companys_website_says_whether_it_gives_full_access_or_asks_agents_not_to_browse() -> None:
    """Poppy draft 0.4 §6: `web_unscoped` (`web.unscoped`) needs the website; `web_disabled`
    (`web.disabled`) lists no website and offers the company's agent or API; both off by default."""
    plain = agent(company={"enabled": True}).pap.company
    assert (plain.web_unscoped, plain.web_disabled) == (False, False)
    unscoped = agent(company={"enabled": True, "interfaces": ["agent", "web"], "web_unscoped": True})
    assert unscoped.pap.company.web_unscoped
    with pytest.raises(ValueError, match="add the `web` interface"):
        agent(company={"enabled": True, "web_unscoped": True})
    assert agent(company={"enabled": True, "web_disabled": True}).pap.company.web_disabled
    with pytest.raises(ValueError, match="does not offer `web`"):
        agent(company={"enabled": True, "interfaces": ["agent", "web"], "web_disabled": True})
    with pytest.raises(ValueError, match="offers `agent` or `openapi`"):
        agent(company={"enabled": True, "interfaces": ["mcp"], "web_disabled": True})


def test_a_company_declares_what_it_does_once_the_person_confirms() -> None:
    spec = company_app({"enabled": True, "scopes": [WRITE], "extensions": ["operations"]}, OPERATION)
    operation = spec.pap.company.operations[0]
    assert (operation.action, operation.tool) == ("orders.exchange", "exchange_order")
    # Derived, never written back: `openapi` is the one source.
    import json

    dumped = json.loads(spec.model_dump_json(by_alias=True, exclude_defaults=True))
    assert "operations" not in dumped["pap"]["company"]
    assert dumped["openapi"]["paths"]["/op0"]["post"]["x-pap"] == OPERATION


def test_operations_are_never_written_by_hand() -> None:
    with pytest.raises(ValueError, match="come from `openapi`"):
        agent(company={"enabled": True, "scopes": [WRITE], "extensions": ["operations"], "operations": [OPERATION]})


@pytest.mark.parametrize(
    ("change", "says"),
    [
        ({"action": "Orders Exchange"}, "action name"),
        ({"summary": "Exchange {order.id}"}, "names no term"),
        ({"summary": "Exchange {order_id"}, "not a template"),
        ({"summary": "  "}, "says what it does"),
        ({"scope": "orders write"}, "not an OAuth scope"),
        ({"scope": "orders:delete"}, "a scope the company does not offer"),
        ({"approval": "always"}, "says `approval`"),
    ],
)
def test_an_operation_is_checked(change: dict, says: str) -> None:
    with pytest.raises(ValueError, match=says):
        company_app({"enabled": True, "scopes": [WRITE], "extensions": ["operations"]}, {**OPERATION, **change})


def test_operations_need_the_extension_a_company_and_each_action_and_tool_once() -> None:
    with pytest.raises(ValueError, match="`operations` extension"):
        company_app({"enabled": True, "scopes": [WRITE]}, OPERATION)
    with pytest.raises(ValueError, match="a company's"):
        company_app({"enabled": False}, OPERATION)
    with pytest.raises(ValueError, match="declared twice"):
        company_app({"enabled": True, "scopes": [WRITE], "extensions": ["operations"]},
                    OPERATION, {**OPERATION, "tool": "other"})
    with pytest.raises(ValueError, match="one action"):
        company_app({"enabled": True, "scopes": [WRITE], "extensions": ["operations"]},
                    OPERATION, {**OPERATION, "action": "orders.other"})
    assert company_app(
        {"enabled": True, "scopes": [WRITE], "extensions": ["operations"]}, {**OPERATION, "scope": "orders:write"}
    ).pap.company.operations[0].action == "orders.exchange"


def test_a_company_reached_over_mcp_and_by_registered_agents_only() -> None:
    card = "https://agents.example/agent.json"
    company = {"enabled": True, "scopes": [READ]}
    registered = {**company, "personal_agents": "registered"}
    spec = agent(company={**registered, "interfaces": ["agent", "mcp"], "registered_agents": [card]})
    assert spec.pap.company.registered_agents == [card]
    with pytest.raises(ValueError, match="names at least one"):
        agent(company=registered)
    with pytest.raises(ValueError, match="accepts them alone"):
        agent(company={**company, "registered_agents": [card]})
    for wrong in ("http://agents.example/a.json", "agents.example", "https://u@agents.example/a.json"):
        with pytest.raises(ValueError, match="client_id"):
            agent(company={**registered, "registered_agents": [wrong]})
    with pytest.raises(ValueError, match="twice"):
        agent(company={**registered, "registered_agents": [card, card]})
    # Its pages too: a browser joins the person's Session through the one-time-code form (draft 0.3).
    assert [i.value for i in agent(company={**company, "interfaces": ["agent", "web"]}).pap.company.interfaces] == [
        "agent",
        "web",
    ]
    with pytest.raises(ValueError, match="each once"):
        agent(company={**company, "interfaces": ["web", "web"]})
    with pytest.raises(ValueError, match="at least one way"):
        agent(company={**company, "interfaces": []})


def test_an_operation_is_a_tool_the_person_approves_each_time() -> None:
    """Operations v2: the agent asks the person about every operation, so nothing declares an
    operation approved in advance or gives a standing permission through one."""
    company = {"enabled": True, "scopes": [WRITE], "extensions": ["operations"]}
    for gone in ({"user_approval_required": True}, {"user_approval_required": False},
                 {"allows": {"connection": "orders", "action": "buy", "limits": [], "uses": "u", "days": "d"}}):
        with pytest.raises(ValueError, match="it says `action`, `tool`, `summary` and `scope`"):
            company_app(company, {**OPERATION, **gone})
    with pytest.raises(ValueError, match="tool"):
        company_app(company, {"action": "orders.exchange", "summary": "Exchange {order_id}"})
    assert not hasattr(agentspecs.agents, "AgentPapStanding")


def test_a_company_scope_says_what_it_allows_with_its_hints() -> None:
    spec = agent(company={"enabled": True, "scopes": [READ, WRITE]})
    read, write = spec.pap.company.scopes
    assert (read.name, read.description, read.changes.value, read.personal_data) == (
        "orders:read",
        "Read your orders",
        "none",
        True,
    )
    # Hints left out are derived from the tools behind the scope.
    assert (write.changes, write.personal_data) == (None, None)
    assert spec.pap.company.scope_names() == ["orders:read", "orders:write"]


@pytest.mark.parametrize(
    ("scope", "says"),
    [
        ("orders:read", "valid dictionary"),
        ({"name": "orders:read"}, "description"),
        ({"name": "orders:read", "description": " "}, "says what it allows"),
        ({"name": "orders read", "description": "Read"}, "not an OAuth scope"),
        ({"name": "orders:read", "description": "Read", "changes": "some"}, "changes"),
    ],
)
def test_a_company_scope_is_checked(scope: object, says: str) -> None:
    with pytest.raises(ValueError, match=says):
        agent(company={"enabled": True, "scopes": [scope]})


def test_a_scope_is_offered_once() -> None:
    with pytest.raises(ValueError, match="named twice"):
        agent(company={"enabled": True, "scopes": [READ, {**READ, "description": "Again"}]})


def test_a_poppy_named_scope_is_a_scope_like_any_other() -> None:
    spec = agent(
        company={"enabled": True, "scopes": [{"name": "poppy:orders", "description": "Read your orders"}]},
        connections=[{**CONNECTION, "scopes": ["poppy:orders"]}],
    )
    assert spec.pap.company.scope_names() == ["poppy:orders"]
    assert spec.pap.connections[0].scopes == ["poppy:orders"]


def test_a_company_lists_the_tasks_it_does_not_offer_with_another_way() -> None:
    change = {
        "references": [
            {"type": "web", "url": "https://manzanita.example/account"},
            {"type": "mcp", "url": "https://manzanita.example/mcp", "tool": "change_address"},
            {"type": "openapi", "url": "https://manzanita.example/openapi.json", "operation_id": "changeAddress"},
        ]
    }
    spec = agent(
        company={
            "enabled": True,
            "scopes": [READ],
            "excluded_tasks": [
                {"task": "Cancel an order", "alternative": {"instructions": "Cancel it on the website."}},
                {"task": "Change the delivery address", "alternative": change},
                {"task": "Talk to the warehouse"},
            ],
        }
    )
    cancel, address, warehouse = spec.pap.company.excluded_tasks
    assert cancel.alternative is not None and cancel.alternative.instructions == "Cancel it on the website."
    assert address.alternative is not None
    assert [ref.type.value for ref in address.alternative.references] == ["web", "mcp", "openapi"]
    assert warehouse.alternative is None


def _refer(**reference: str) -> dict:
    return {"task": "Cancel", "alternative": {"references": [reference]}}


@pytest.mark.parametrize(
    ("task", "says"),
    [
        ({"task": ""}, "1 to 200 characters"),
        ({"task": "x" * 201}, "1 to 200 characters"),
        ({"task": "Cancel", "alternative": {}}, "instructions or references"),
        ({"task": "Cancel", "alternative": {"instructions": "x" * 2001}}, "1 to 2000"),
        (_refer(type="mcp", url="https://a.example/mcp"), "`tool`"),
        (_refer(type="openapi", url="https://a.example/o.json"), "`operation_id`"),
        (_refer(type="web", url="http://a.example/"), "HTTPS"),
        (_refer(type="web", url="https://a.example/", tool="t"), "only an `mcp` reference"),
        (_refer(type="email", url="https://a.example/"), "type"),
    ],
)
def test_an_excluded_task_is_checked(task: dict, says: str) -> None:
    with pytest.raises(ValueError, match=says):
        agent(company={"enabled": True, "scopes": [READ], "excluded_tasks": [task]})


def test_an_excluded_task_is_listed_once() -> None:
    with pytest.raises(ValueError, match="listed twice"):
        agent(company={"enabled": True, "excluded_tasks": [{"task": "Cancel"}, {"task": "cancel "}]})
