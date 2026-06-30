#!/usr/bin/env python3
"""CLI demo: run the agent on a transcript and print the recap + surfaced items.

    python run.py                     # list available transcripts
    python run.py implied_multiturn   # run one
    python run.py --all               # run every transcript

Every surfaced item shows its state (ACTION vs QUESTION), the transcript span
that justifies it, and any control notes — the audit trail in plain sight.
"""

from __future__ import annotations

import sys

from nba.agent import Agent, list_transcripts
from nba.schema import State

GREEN, YELLOW, DIM, BOLD, RESET = "\033[32m", "\033[33m", "\033[2m", "\033[1m", "\033[0m"


def render(transcript_id: str) -> None:
    result = Agent().run(transcript_id)

    print(f"\n{BOLD}━━━ {transcript_id} ━━━{RESET}")
    print(f"\n{BOLD}RECAP EMAIL (draft){RESET}")
    for line in result.recap_email.splitlines():
        print(f"  {line}")
    if result.dropped_recap_claims:
        print(f"\n  {YELLOW}Refused {len(result.dropped_recap_claims)} unsupported recap claim(s):{RESET}")
        for c in result.dropped_recap_claims:
            print(f"    {YELLOW}· {c.text}{RESET}  {DIM}(no span){RESET}")

    print(f"\n{BOLD}SURFACED ITEMS{RESET}")
    if not result.items:
        print("  (none)")
    for it in result.items:
        if it.state == State.ACTION:
            tag = f"{GREEN}[ACTION  ·{it.confidence.value:>5}]{RESET}"
        else:
            tag = f"{YELLOW}[QUESTION]{RESET}"
        print(f"\n  {tag} {it.type.value}")
        print(f"    {it.summary}")
        if it.span_quote:
            who = it.speaker or "?"
            print(f"    {DIM}span ({who}): \"{it.span_quote}\"{RESET}")
        else:
            print(f"    {DIM}span: none — ungrounded{RESET}")
        if it.entity:
            mark = "resolved" if it.entity_resolved else "UNRESOLVED"
            print(f"    {DIM}entity: {it.entity} [{mark}]{RESET}")
        for note in it.notes:
            print(f"    {YELLOW}↳ {note}{RESET}")
    print()


def main() -> int:
    args = sys.argv[1:]
    available = list_transcripts()

    if not args:
        print("Available transcripts:")
        for t in available:
            print(f"  {t}")
        print("\nUsage: python run.py <transcript_id> | --all")
        return 0

    targets = available if args[0] == "--all" else args
    for t in targets:
        if t not in available:
            print(f"Unknown transcript: {t}")
            return 1
        render(t)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
