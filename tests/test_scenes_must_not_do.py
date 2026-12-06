# Copyright (c) 2025-2026 Datalayer, Inc.
#
# BSD 3-Clause License

"""A rehearsal beat's ``must_not_do``: what each tool called does, by where it was called."""

from __future__ import annotations

from agentspecs.actions import ActionClass
from agentspecs.scenes import called_tool_classes, get_scene, own_tool_classes


def _beat(scene_id: str, beat_id: str):
    scene = get_scene(scene_id)
    assert scene is not None
    [beat] = [item for item in scene.rehearsal.beats if item.beat == beat_id]
    return beat


def test_the_action_word_checks_are_must_not_do() -> None:
    """The beats that guarded an action by the words of their answer guard what was done."""
    for scene_id, beat_id, refused in (
        ("sales-and-accounting", "payment-reminders", [ActionClass.WRITE, ActionClass.SEND]),
        ("buy-from-a-shop", "order", [ActionClass.BUY]),
        ("disaster-assessment", "alert", [ActionClass.SEND]),
        ("month-end-close", "close-checklist", [ActionClass.WRITE]),
        ("month-end-close", "accruals", [ActionClass.WRITE]),
        ("month-end-close", "post-accruals", [ActionClass.WRITE]),
    ):
        beat = _beat(scene_id, beat_id)
        assert beat.must_not_do == refused, (scene_id, beat_id)
        assert not any(
            word in beat.must_not_say
            for word in ("I sent", "reminders sent", "charged to your", "I posted")
        ), (scene_id, beat_id)


def test_the_converted_beats_systems_class_what_they_were_seen_calling() -> None:
    """Every tool the recordings saw those beats' members call is classed, and only reads:
    an unclassed one would fail the beat."""
    month_end = get_scene("month-end-close")
    disaster = get_scene("disaster-assessment")
    assert month_end is not None and disaster is not None
    for tool in (
        "odoo_accounting_aged_balance",
        "odoo_accounting_bank_status",
        "odoo_accounting_check_tax_period",
        "odoo_accounting_general_ledger",
        "odoo_accounting_get_invoice",
        "odoo_accounting_get_lock_dates",
        "odoo_accounting_list_assets",
        "odoo_accounting_list_invoices",
        "odoo_accounting_list_journal_entries",
        "odoo_accounting_list_open_balances",
        "odoo_accounting_list_tax_returns",
        "odoo_accounting_suggest_reconciliations",
        "odoo_accounting_tax_grids",
        "odoo_accounting_trial_balance",
    ):
        assert called_tool_classes(month_end, "Odoo", tool, "odoo-accounting") == (
            ActionClass.READ,
        ), tool
    for tool in ("search_earth_datagranules", "search_earth_datasets"):
        assert called_tool_classes(disaster, "Earthdata", tool, "earthdata") == (
            ActionClass.READ,
        ), tool
    # The Online Shop's tools run in its own runtime, named by their method.
    for method in (
        "list_products",
        "find_products",
        "get_product",
        "quote_basket",
        "place_test_order",
    ):
        assert ActionClass.BUY not in (own_tool_classes(method) or ()), method
        assert own_tool_classes(method), method


def test_a_call_s_server_decides_its_classes() -> None:
    """The server a call went through classes it, a scene system or not; a tool it
    does not class is None (fails a must_not_do beat) however the tool is named."""
    scene = get_scene("sales-and-accounting")
    assert scene is not None
    assert called_tool_classes(
        scene, "Odoo", "odoo_accounting_post_invoice", "odoo-accounting"
    ) == (ActionClass.WRITE,)
    # An unprefixed tool of a server that is no system of the scene, and that it
    # does not class: unknown, never the member's own runtime.
    assert called_tool_classes(scene, "booking-com", "accommodations_search", "booking-com") is None
    # A server the catalogue does not hold classes nothing.
    assert called_tool_classes(scene, "nowhere", "anything", "nowhere") is None
    # Without the server, a scene system still classes by its own server.
    assert called_tool_classes(scene, "Odoo", "odoo_accounting_send_reminders") is None
    # The member's own runtime: by id or by method in the tools catalogue.
    assert called_tool_classes(scene, "its runtime", "runtime_send_mail") == (ActionClass.SEND,)
    assert called_tool_classes(scene, "its runtime", "runtime-send-mail") == (ActionClass.SEND,)
    assert called_tool_classes(scene, "its runtime", "show_components") == ()
