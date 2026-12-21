# Copyright (c) 2025-2026 Datalayer, Inc.
# Distributed under the terms of the Modified BSD License.

"""An agent's `custom_ui`: the UI its builder defines in the Studio, data only.

Read and written back as said; refused, with the sentence naming the definition,
where the page would refuse it (agent-runtimes' `validateCustomUi`).
"""

from __future__ import annotations

import pytest

from agentspecs.agents import AgentError, dump_agent, json_schema, parse_agent
from agentspecs.custom_ui import CUSTOM_UI_ICONS, custom_ui_problems

CARD = {
    "id": "invoice-card",
    "kind": "message",
    "name": "Invoice",
    "tool": "get_invoice",
    "fields": [{"label": "Amount", "path": "invoice.amount", "format": "money"}],
    "actions": [{"label": "Approve", "send": "Approve invoice {{invoice.number}}"}],
}
BUTTON = {
    "id": "open-invoices",
    "kind": "button",
    "name": "Open invoices",
    "icon": "file",
    "send": "Show me the open invoices.",
}
INDICATOR = {
    "id": "total-due",
    "kind": "indicator",
    "name": "Due",
    "tool": "list_invoices",
    "path": "total",
    "format": "money",
}


def chat(custom_ui: object) -> dict:
    return {"id": "books", "name": "Books", "kind": "chat", "custom_ui": custom_ui}


def test_an_agent_reads_and_writes_its_custom_ui_as_said() -> None:
    agent = parse_agent(chat([CARD, BUTTON, INDICATOR]))
    assert [ui.id for ui in agent.custom_ui] == ["invoice-card", "open-invoices", "total-due"]
    assert dump_agent(agent)["custom_ui"] == [CARD, BUTTON, INDICATOR]
    assert "custom_ui" not in dump_agent(parse_agent(chat([])))


@pytest.mark.parametrize(
    ("change", "sentence"),
    [
        ({"kind": "script"}, "is of no kind"),
        ({"onClick": "alert(1)"}, "says `onClick`, which a button does not take"),
        ({"id": "Bad Id"}, "has no valid id"),
        ({"send": "Approve {{invoice.number}}"}, "its turn is filled from nothing"),
        ({"icon": "skull"}, 'shows the icon "skull"'),
        ({"name": "<b>Open</b>"}, "name holds HTML"),
        ({"send": "See https://evil.io"}, "turn holds an address"),
        ({"placement": "banner"}, 'not "banner"'),
    ],
)
def test_a_custom_ui_the_page_would_refuse_is_refused(change: dict, sentence: str) -> None:
    with pytest.raises(AgentError, match=sentence.replace("{", r"\{").replace("}", r"\}")):
        parse_agent(chat([{**BUTTON, **change}]))


def test_the_rules_are_the_pages_in_its_sentences() -> None:
    assert custom_ui_problems([BUTTON, BUTTON]) == [
        "The custom UI 'open-invoices' is defined twice."
    ]
    assert custom_ui_problems([{**INDICATOR, "path": "a.__proto__"}]) == [
        "The custom UI 'total-due' names no valid path to the value it shows: a dotted path "
        "into the result, such as total, invoice.amount or items.0.name."
    ]
    assert custom_ui_problems([CARD, {**CARD, "id": "other-card"}]) == [
        "The custom UI 'other-card' draws the result of get_invoice, which the custom UI "
        "'invoice-card' draws already: one message card per tool."
    ]
    assert len(custom_ui_problems([{**BUTTON, "id": f"b-{n:02d}"} for n in range(13)])) == 1


def test_the_schema_lists_its_icons_and_kinds() -> None:
    schema = json_schema()
    assert schema["properties"]["custom_ui"]["maxItems"] == 12
    custom = schema["$defs"]["CustomUi"]
    assert custom["additionalProperties"] is False
    assert custom["properties"]["kind"]["enum"] == ["message", "button", "indicator"]
    icons = custom["properties"]["icon"]["anyOf"][0]["enum"]
    assert icons == list(CUSTOM_UI_ICONS)
