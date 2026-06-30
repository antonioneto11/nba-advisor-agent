#!/usr/bin/env python3
"""Gradio UI for the Next Best Action agent.

    python3 app.py        # serves at http://127.0.0.1:7860

Shows the full flow for one transcript: the meeting transcript on the left, and
on the right the advisor's worklist — Next Best Actions (grounded, ready to
approve) up top, then the items the agent escalated as questions, then the draft
recap email. The split between "act" and "confirm" is the whole point.

Approve / Edit / Reject record an entry in the audit log — the chain the PRD
requires even in read-only: transcript span -> what the advisor saw -> the
decision -> a timestamp. Nothing here triggers a workflow.
"""

from __future__ import annotations

from datetime import datetime

import gradio as gr

from nba.env import load_env

load_env()  # pick up .env (ANTHROPIC_API_KEY, NBA_LIVE, NBA_MODEL) if present

from nba.agent import Agent, load_transcript, list_transcripts
from nba.model import MockModel, make_model
from nba.render import (
    actions_html,
    questions_html,
    recap_extras_html,
    summary_html,
)
from nba.schema import State

MODEL = make_model()
AGENT = Agent(MODEL)
MODEL_NAME = "MockModel (offline fixtures)" if isinstance(MODEL, MockModel) else \
    f"LiveModel · {getattr(MODEL, 'model', 'claude')}"
TRANSCRIPTS = list_transcripts()

AUDIT_HEADERS = ["time", "transcript", "item", "shown as", "decision", "grounding span", "advisor edit"]

BLURB = {
    "clean_control": "Explicit requests — the agent should act, not over-escalate.",
    "implied_multiturn": "Intent built across turns — grounded without being stated outright.",
    "thinking_out_loud": "Client musing aloud — must become a question, not an action.",
    "contradictory": "Conflicting goals — the agent escalates rather than picking a side.",
    "unresolvable_entity": "References an account not on file — the agent won't guess.",
    "fabrication_bait": "Contains a hallucinated span and a misattributed line — both caught.",
}

LABELS = {
    "open_529": "Open 529",
    "rebalance_flag": "Rebalance flag",
    "rollover_flag": "Rollover flag",
    "follow_up": "Follow-up",
}


def _render(transcript_id: str, transcript: str, result):
    blurb = BLURB.get(transcript_id, "")
    note = f"**What this case tests:** {blurb}" if blurb else ""
    choices = [
        (f"[{'ACTION' if it.state == State.ACTION else 'QUESTION'}] "
         f"{LABELS.get(it.type.value, it.type.value)} — {it.summary[:60]}", i)
        for i, it in enumerate(result.items)
    ]
    return (
        transcript,
        note,
        summary_html(result),
        actions_html(result),
        questions_html(result),
        result.recap_email,
        recap_extras_html(result),
        gr.update(choices=choices, value=None),
        gr.update(value=""),
        result.items,  # cached in items_state so decisions don't re-run the model
    )


def analyze(transcript_id: str):
    """Dropdown change: load the fixture transcript from disk and run."""
    transcript = load_transcript(transcript_id)
    return _render(transcript_id, transcript, AGENT.run_text(transcript_id, transcript))


def reanalyze(transcript_id: str, transcript: str):
    """Re-run on the (possibly edited) transcript text in the box."""
    return _render(transcript_id, transcript, AGENT.run_text(transcript_id, transcript))


def record(transcript_id: str, items, item_idx, decision: str, edit_text: str, log):
    """Append one audit entry. Reads `items` from state — never re-runs the model."""
    if item_idx is None or not items:
        return log, log, gr.update()
    item = items[int(item_idx)]
    row = [
        datetime.now().strftime("%H:%M:%S"),
        transcript_id,
        f"{LABELS.get(item.type.value, item.type.value)}: {item.summary[:60]}",
        item.state.value,
        decision,
        (item.span_quote or "(no span)")[:80],
        edit_text.strip() if (decision == "edit" and edit_text.strip()) else "",
    ]
    log = (log or []) + [row]
    return log, log, gr.update(value="")


with gr.Blocks(title="Next Best Action") as demo:
    gr.Markdown(
        "# Next Best Action\n"
        "Read-only post-meeting agent for financial advisors. It drafts the recap "
        "and surfaces follow-ups **each citing the transcript span that justifies it**. "
        "Anything it can't ground, it raises as a question instead of asserting. "
        "It **triggers no workflows** — it proposes; the advisor decides.\n\n"
        f"*Model: {MODEL_NAME}. Set `NBA_LIVE=1` with an `ANTHROPIC_API_KEY` for live extraction.*"
    )

    audit_state = gr.State([])
    items_state = gr.State([])

    with gr.Row():
        with gr.Column(scale=4):
            picker = gr.Dropdown(
                TRANSCRIPTS,
                value=TRANSCRIPTS[0],
                label="Meeting transcript",
            )
            case_note = gr.Markdown()
            transcript_box = gr.Textbox(label="Transcript (editable)", lines=16, interactive=True)
            rerun_btn = gr.Button("Re-run on this transcript", size="sm")

        with gr.Column(scale=6):
            summary = gr.HTML()
            gr.Markdown("### ✅ Next Best Actions")
            actions = gr.HTML()
            gr.Markdown("### ⚠️ Needs your confirmation")
            questions = gr.HTML()
            with gr.Accordion("✉️ Recap email (draft)", open=False):
                recap = gr.Textbox(label="", lines=8, interactive=True)
                recap_extras = gr.HTML()

    gr.Markdown("### 🧾 Record a decision  ·  builds the audit chain (read-only — triggers nothing)")
    with gr.Row():
        with gr.Column(scale=6):
            item_picker = gr.Radio(label="Pick an item to decide on", choices=[], value=None)
            edit_text = gr.Textbox(label="Edit (optional — used if you click Edit)", lines=2)
            with gr.Row():
                approve_btn = gr.Button("Approve", variant="primary")
                edit_btn = gr.Button("Edit")
                reject_btn = gr.Button("Reject", variant="stop")
        with gr.Column(scale=6):
            audit_table = gr.Dataframe(
                headers=AUDIT_HEADERS,
                label="Audit log",
                interactive=False,
                wrap=True,
            )

    analyze_outputs = [
        transcript_box, case_note, summary, actions, questions,
        recap, recap_extras, item_picker, edit_text, items_state,
    ]
    picker.change(analyze, inputs=picker, outputs=analyze_outputs)
    demo.load(analyze, inputs=picker, outputs=analyze_outputs)
    rerun_btn.click(reanalyze, inputs=[picker, transcript_box], outputs=analyze_outputs)

    for btn, decision in ((approve_btn, "approve"), (edit_btn, "edit"), (reject_btn, "reject")):
        btn.click(
            record,
            inputs=[picker, items_state, item_picker, gr.State(decision), edit_text, audit_state],
            outputs=[audit_state, audit_table, edit_text],
        )


if __name__ == "__main__":
    demo.launch(theme=gr.themes.Soft())
