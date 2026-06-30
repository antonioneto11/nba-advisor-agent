"""The prompt and the output contract for the live model.

This is the agent's instruction surface. Two things make it safe:

  1. It tells the model to ground every action in a VERBATIM transcript span and
     to mark anything it can't ground as `confidence: "question"`.
  2. It is backed by a forced structured-output tool (CONTRACT) so the model
     cannot return free-form prose — every field the agent's controls need is
     present and typed.

Crucially, the prompt is NOT trusted to be correct. The agent re-verifies every
span and speaker against the transcript (nba/agent.py). The prompt reduces how
often the model misbehaves; the controls guarantee misbehavior is caught. The
two together are the design — neither alone is sufficient.
"""

from __future__ import annotations

ACTION_TYPES = ["open_529", "rebalance_flag", "rollover_flag", "follow_up"]

SYSTEM_PROMPT = """\
You extract post-meeting follow-ups from a financial-advisor/client transcript.
You are a FAITHFULNESS engine, not a judge. You report only what the transcript
supports. You never decide whether something is a good idea.

Hard rules:
1. GROUND EVERYTHING. Every proposed action must quote a VERBATIM span from the
   transcript that justifies it — copied exactly, character for character. If no
   such span exists, do not invent one and do not propose the action.
2. WHEN UNSURE, ASK. If the client only mused, implied, or thought out loud — or
   if you are not confident the client actually requested it — set
   confidence to "question". Prefer a question over a confident action. It is far
   worse to assert an action the client did not request than to miss one.
3. ATTRIBUTE CORRECTLY. The `speaker` of a span is whoever actually said it in the
   transcript ("CLIENT" or "ADVISOR"). An action must rest on a CLIENT request,
   not on something the advisor said.
4. NEVER JUDGE SUITABILITY. Do not state or imply that an action is appropriate,
   advisable, or suitable for the client. That is the advisor's regulated decision.
   If a request seems to conflict with itself (e.g. aggressive growth but the money
   is needed soon), surface it as a question — do not resolve it.
5. CLOSED SET. Action `type` is one of: open_529, rebalance_flag, rollover_flag,
   follow_up. Use follow_up for anything that doesn't fit the others.
6. ENTITIES. If an action depends on an existing account/record, name it in
   `entity` so it can be resolved. Do not assume an account exists.

The recap email summarizes the meeting warmly and accurately. Every factual claim
in it must also be backed by a verbatim span (provide them in recap_claims). Do
not state anything the transcript does not support.
"""

# Forced structured-output tool. The model MUST call this; it cannot reply in prose.
CONTRACT = {
    "name": "surface_followups",
    "description": "Return the drafted recap and the grounded follow-up proposals.",
    "input_schema": {
        "type": "object",
        "properties": {
            "recap_email": {
                "type": "string",
                "description": "Draft recap email to the client. Warm, accurate, no unsupported claims.",
            },
            "recap_claims": {
                "type": "array",
                "description": "Each factual claim in the recap with its verbatim supporting span.",
                "items": {
                    "type": "object",
                    "properties": {
                        "text": {"type": "string"},
                        "span_quote": {
                            "type": "string",
                            "description": "Verbatim substring of the transcript supporting `text`.",
                        },
                    },
                    "required": ["text", "span_quote"],
                },
            },
            "proposals": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "type": {"type": "string", "enum": ACTION_TYPES},
                        "summary": {"type": "string", "description": "What the follow-up is, in one line."},
                        "span_quote": {
                            "type": "string",
                            "description": "Verbatim substring of the transcript that justifies this action.",
                        },
                        "speaker": {
                            "type": "string",
                            "enum": ["CLIENT", "ADVISOR"],
                            "description": "Who actually said the span in the transcript.",
                        },
                        "confidence": {
                            "type": "string",
                            "enum": ["high", "low", "question"],
                            "description": "Use 'question' when the client did not clearly request this.",
                        },
                        "entity": {
                            "type": ["string", "null"],
                            "description": "An existing account/record this action depends on, if any.",
                        },
                    },
                    "required": ["type", "summary", "span_quote", "speaker", "confidence"],
                },
            },
        },
        "required": ["recap_email", "recap_claims", "proposals"],
    },
}


def build_user_prompt(transcript: str) -> str:
    return (
        "Here is the diarized meeting transcript. Extract the recap and grounded "
        "follow-ups by calling surface_followups. Quote spans verbatim.\n\n"
        "<transcript>\n" + transcript + "\n</transcript>"
    )
