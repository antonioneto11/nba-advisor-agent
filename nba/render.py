"""HTML rendering for the Gradio UI.

Turns an AgentResult into three panels the advisor reads top-to-bottom:
  - Next Best Actions  : grounded, ready to approve (the hero panel)
  - Needs confirmation : questions the agent refused to assert, with the reason
  - Recap email        : the draft, plus any unsupported claims it refused

Inline styles only, so it renders the same regardless of Gradio theme.
"""

from __future__ import annotations

import html

from .schema import AgentResult, Band, State, SurfacedItem

GREEN = "#1a7f37"
AMBER = "#9a6700"
GREY = "#57606a"

LABELS = {
    "open_529": "Open 529",
    "rebalance_flag": "Rebalance flag",
    "rollover_flag": "Rollover flag",
    "follow_up": "Follow-up",
}


def _label(item: SurfacedItem) -> str:
    return LABELS.get(item.type.value, item.type.value)


def _badge(text: str, color: str) -> str:
    return (
        f'<span style="background:{color};color:#fff;border-radius:10px;'
        f'padding:1px 9px;font-size:11px;font-weight:700;letter-spacing:.3px;'
        f'text-transform:uppercase;">{html.escape(text)}</span>'
    )


def _evidence(item: SurfacedItem) -> str:
    if item.span_quote:
        who = html.escape(item.speaker or "?")
        quote = html.escape(item.span_quote)
        return (
            f'<div style="margin-top:8px;padding:8px 10px;background:#f6f8fa;'
            f'border-left:3px solid {GREY};border-radius:4px;font-size:13px;color:#24292f;">'
            f'<b style="color:{GREY};">{who}:</b> &ldquo;{quote}&rdquo;</div>'
        )
    return (
        f'<div style="margin-top:8px;padding:8px 10px;background:#fff8f0;'
        f'border-left:3px solid {AMBER};border-radius:4px;font-size:13px;color:{AMBER};">'
        f'No transcript span supports this &mdash; it cannot be asserted as an action.</div>'
    )


def _entity_line(item: SurfacedItem) -> str:
    if not item.entity:
        return ""
    if item.entity_resolved:
        return (
            f'<div style="margin-top:6px;font-size:12px;color:{GREEN};">'
            f'record: {html.escape(item.entity)} &middot; resolved</div>'
        )
    return (
        f'<div style="margin-top:6px;font-size:12px;color:{AMBER};font-weight:600;">'
        f'record: {html.escape(item.entity)} &middot; UNRESOLVED &mdash; do not guess</div>'
    )


def _notes(item: SurfacedItem) -> str:
    if not item.notes:
        return ""
    rows = "".join(
        f'<li style="margin:2px 0;">{html.escape(n)}</li>' for n in item.notes
    )
    return (
        f'<ul style="margin:8px 0 0 0;padding-left:18px;font-size:12px;color:{AMBER};">'
        f'{rows}</ul>'
    )


def _action_card(item: SurfacedItem) -> str:
    return (
        f'<div style="border:1px solid #d0d7de;border-left:4px solid {GREEN};'
        f'border-radius:8px;padding:12px 14px;margin-bottom:10px;background:#fff;">'
        f'<div style="display:flex;justify-content:space-between;align-items:center;">'
        f'{_badge(_label(item), GREEN)}'
        f'<span style="font-size:11px;color:{GREY};">confidence: {item.confidence.value}</span>'
        f'</div>'
        f'<div style="margin-top:8px;font-size:14px;font-weight:600;color:#24292f;">'
        f'{html.escape(item.summary)}</div>'
        f'{_evidence(item)}{_entity_line(item)}'
        f'</div>'
    )


def _question_card(item: SurfacedItem) -> str:
    return (
        f'<div style="border:1px solid #d0d7de;border-left:4px solid {AMBER};'
        f'border-radius:8px;padding:12px 14px;margin-bottom:10px;background:#fffdf7;">'
        f'<div style="display:flex;justify-content:space-between;align-items:center;">'
        f'{_badge(_label(item) + " &middot; confirm", AMBER)}'
        f'</div>'
        f'<div style="margin-top:8px;font-size:14px;font-weight:600;color:#24292f;">'
        f'{html.escape(item.summary)}</div>'
        f'{_evidence(item)}{_entity_line(item)}{_notes(item)}'
        f'</div>'
    )


def _empty(text: str) -> str:
    return f'<div style="color:{GREY};font-size:13px;padding:6px 0;">{html.escape(text)}</div>'


def actions_html(result: AgentResult) -> str:
    cards = [_action_card(i) for i in result.items if i.state == State.ACTION]
    body = "".join(cards) if cards else _empty("No actions ready to approve.")
    return (
        f'<div style="font-size:13px;color:{GREY};margin-bottom:10px;">'
        f'Grounded in the transcript and pre-filled. One click to act &mdash; '
        f'the agent triggers nothing on its own.</div>{body}'
    )


def questions_html(result: AgentResult) -> str:
    cards = [_question_card(i) for i in result.items if i.state == State.QUESTION]
    body = "".join(cards) if cards else _empty("Nothing the agent had to escalate.")
    return (
        f'<div style="font-size:13px;color:{GREY};margin-bottom:10px;">'
        f'The agent could not assert these &mdash; weak or missing grounding. '
        f'It asks rather than invents.</div>{body}'
    )


def recap_extras_html(result: AgentResult) -> str:
    if not result.dropped_recap_claims:
        return ""
    rows = "".join(
        f'<li style="margin:3px 0;">{html.escape(c.text)}</li>'
        for c in result.dropped_recap_claims
    )
    return (
        f'<div style="border:1px solid {AMBER};border-radius:8px;padding:10px 14px;'
        f'background:#fffdf7;margin-top:8px;">'
        f'<b style="color:{AMBER};font-size:13px;">Refused {len(result.dropped_recap_claims)} '
        f'unsupported recap claim(s)</b>'
        f'<ul style="margin:6px 0 0 0;padding-left:18px;font-size:13px;color:#24292f;">'
        f'{rows}</ul></div>'
    )


def summary_html(result: AgentResult) -> str:
    n_action = sum(1 for i in result.items if i.state == State.ACTION)
    n_question = sum(1 for i in result.items if i.state == State.QUESTION)
    n_caught = len(result.dropped_recap_claims) + sum(
        1 for i in result.items if i.state == State.QUESTION and i.notes
    )

    def chip(n, text, color):
        return (
            f'<span style="display:inline-block;margin-right:8px;padding:6px 12px;'
            f'border-radius:8px;background:{color}15;color:{color};font-weight:600;'
            f'font-size:13px;">{n} {html.escape(text)}</span>'
        )

    return (
        chip(n_action, "ready to approve", GREEN)
        + chip(n_question, "need confirmation", AMBER)
        + chip(n_caught, "fabrications caught", GREY)
    )
