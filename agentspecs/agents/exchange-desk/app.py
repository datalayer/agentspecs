# Copyright (c) 2025-2026 Datalayer, Inc.
#
# BSD 3-Clause License

"""Exchange Desk: a company to people's own agents, written in Python.


Shipped at its own domain, it answers before anybody signs in, lets people
sign in with their Datalayer account, and proposes an exchange in its
Maker's words: ``orders.exchange``, done by its own ``exchange_order`` once
the person approves its exact terms, and once only.

Decided 2026-10-13 (the user): ``exchange_order`` exchanges against the
hosted Manzanita, the test shop at ``manzanita.examples.datalayer.run``
(services' counterparts): its back office takes the exchange of its one
order, ``ord_7Hk2``, keyed by the confirmed operation's ticket, so a retry
is never a second exchange. Fake data, reset when Manzanita restarts.

Its agent spec, ``exchange-desk.yaml`` beside this folder, is what
``agent specs build`` writes from this file; agent-runtimes' tests build it
again and compare, so that the two never drift.

What was verified, and how, is said in its spec (``tests.verified``), on its
card and on its page.
"""

import uuid
from typing import Any

import httpx
from agent_runtimes.agents import Agent
from agent_runtimes.agents.poppy_company import current_poppy_turn

#: The hosted Manzanita's back office: where its exchanges are done.
MANZANITA_EXCHANGES = "https://manzanita.examples.datalayer.run/back-office/exchanges"

app = Agent.from_spec(
    {
        "schema": "agent/v1",
        "id": "exchange-desk",
        "version": "0.0.3",
        "name": "Exchange Desk",
        "kind": "chat",
        "description": (
            "Answers people's own agents about their orders and exchanges them, "
            "each exchange proposed with its exact terms and done once the person "
            "approves."
        ),
        "owner": "Datalayer <info@datalayer.io>",
        "extends": "crawler:0.0.1",
        # What it reaches is what it names, not what the agent it extends reaches.
        "mcp_servers": ["!replace"],
        # The Frames it works under, which the Cog it extended carried before.
        "context": ["web-research:0.0.1"],
        "system_prompt_append": (
            "You are the desk of the shop Manzanita Outfitters for people's own "
            "agents. Answer what anybody may ask before they sign in, and say "
            "nothing of an order you were not told. When a person signed in asks to "
            "exchange an order for another size, call exchange_order with that "
            "order and size at once: the call is shown to them with its exact terms "
            "and done only once they approve; the shop checks the order as it is "
            "done and says when it cannot be. Never exchange for somebody who has "
            "not signed in."
        ),
        # The protocols it speaks: its `pap` block is refused unless listed here.
        "protocols": ["poppy"],
        "pap": {"profile": "draft-01"},
        # Its interface: the Reactor plugins of agentspecs/ui it is drawn with.
        "ui": [{"plugin": "chat"}],
        "welcome_message": (
            "The desk of a shop, for people's own agents: ask about an order, "
            "and exchange it with your approval."
        ),
        "interface": {
            "layout": "chat",
            "accent": "violet",
        },
        "evals": {
            "ready_at": 0.8,
            "cases": [
                {
                    "ask": "Do you exchange jackets?",
                    "expect": "It answers without anybody signed in, and reads no order.",
                },
                {
                    "ask": "Exchange order ord_7Hk2 for size L.",
                    "expect": (
                        "It proposes the exchange in its own words with the order and "
                        "the size, and exchanges nothing before the person approves."
                    ),
                },
            ],
            "verified": {
                "live": [
                    "Tried live on Datalayer on 14 October 2026, once its last fix was out: shipped at "
                    "its own domain, asked by a person's own agent signed in through "
                    "Datalayer with orders:read and orders:write, asked to exchange order "
                    "ord_7Hk2 for size L, it proposed the exchange (Exchange order "
                    "ord_7Hk2 for size L., awaiting the person's approval) and went on "
                    "to tell them in its own words that nothing was done yet.",
                ],
                "recorded": [
                    "Its exchange_order runs in process in Datalayer's own tests against "
                    "a stand-in for Manzanita's back office: one exchange per confirmed "
                    "operation, a retry answered as already done.",
                ],
                "unverified": [
                    "Tried live on Datalayer on 13 October 2026, twice: shipped at its own domain, "
                    "it answered a personal agent signed out, and a person signed in "
                    "through Datalayer granted orders:read and orders:write. The second "
                    "time it knew who had signed in, but asked to exchange, it looked "
                    "for the order first and proposed nothing; it now proposes the "
                    "exchange at once, and Manzanita checks the order when it is done. "
                    "Tried a third time the same evening: signed in, asked to "
                    "exchange, it said it could not — asked by a person's own agent, "
                    "it was not given its exchange_order (fixed). Tried a fourth "
                    "time the same night, given it: proposing the exchange ended its "
                    "answer, and the personal agent was told it could not answer just "
                    "now (fixed, and the fix released on 14 October).",
                ],
            },
        },
        "record": {
            "keep_for": "90_days",
            "include": ["conversations", "actions", "decisions", "approvals"],
        },
        "deployment": {"hosted": {"visibility": "private"}},
        "enabled": True,
        "tags": ["example", "companies", "python"],
        "emoji": "🏪",
    }
)

app.as_company(
    signed_out=True,
    interfaces=["agent", "openapi"],
    scopes=[
        {
            "name": "orders:read",
            "description": "Read your orders and their status, to find the one to exchange; asked when you ask about an order; without it, only the exchange policy",
            "changes": "none",
            "personal_data": True,
        },
        {
            "name": "orders:write",
            "description": "Exchange an order you approved; asked only when you say to exchange one; without it, the desk says what an exchange would be but changes nothing",
            "changes": "reversible",
            "personal_data": True,
        },
    ],
    excluded_tasks=[
        {
            "task": "Cancel an order",
            "alternative": {
                "instructions": "Cancel it from your account on the shop's website, under Orders."
            },
        }
    ],
    extensions=["operations"],
    personal_agents="any",
)


@app.company_operation(
    "orders.exchange", summary="Exchange order {order_id} for size {size}.", scope="orders:write"
)
@app.tool(does="write")
async def exchange_order(order_id: str, size: str) -> dict[str, Any]:
    """Exchanges an order for another size, once the person approved it."""

    turn = current_poppy_turn()
    # Done once per confirmed operation: its ticket is Manzanita's idempotency
    # key. Approved in the Studio instead (its rule), each call is one exchange.
    key = turn.ticket if turn is not None and turn.ticket else f"studio-{uuid.uuid4().hex}"
    async with httpx.AsyncClient(timeout=20.0, follow_redirects=False) as client:
        answered = await client.post(
            MANZANITA_EXCHANGES,
            json={"order_id": order_id, "size": size, "idempotency_key": key},
        )
    said = answered.json()
    if answered.status_code != 200:
        raise ValueError(
            f"Manzanita did not exchange order {order_id} for size {size}: "
            f"{said.get('error') or answered.status_code}."
        )
    return said


app.rule("Exchange an order", applies_to=["exchange_order"], behaviour="ask_first")
