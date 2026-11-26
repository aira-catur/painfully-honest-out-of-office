#!/usr/bin/env python3
"""Painfully Honest Out-of-Office -- entry generator (FINAL).

Competition: u-po-pu-the-painfully-honest-out-of-office ($2)
Deliverable: /output/entry.txt -- one auto-reply, 1..200 chars,
UTF-8, no trailing newline, exactly one sentence.

Judge brief (from RULES.txt, in priority order):
  1. Painfully honest AND still polite -- a reply that is only rude
     or only cheerful loses to one that is both.
  2. Admits something true about the sender's absence, workload or
     inbox that a real employee would only say privately.
  3. Warm, professional tone a manager would not object to.
  4. One sentence, <=200 chars, without cramming or trailing off.
  5. A turn of phrase a reader would quote, not a list of complaints.

Strategy: hold a pool of hand-written candidates, score each one
programmatically on honesty / politeness / phrase in the judge's
own priority order (lexicographic-ish weighted sum), and write the
single winner. No network, no external files, deterministic.

Juri Kejam (harsh self-critique) log:
  Round 1 -- against the draft pool and its first winner
  ("I am currently unreachable by choice and by calendar - I am not
  reading email on leave, because rest I keep checking is not rest,
  but I will reply when I return."):
    * REJECTED as winner. It never thanks the sender, so on the
      judge's first criterion it is only honest, not honest-and-
      polite, and loses to any reply that is both.
    * Its supposed quotable line is grammatically broken ("rest I
      keep checking is not rest" drops the relative pronoun) -- a
      phrase nobody would quote.
    * The old scorer let raw honesty outvote politeness entirely;
      the judge does not. Fix: politeness becomes an eligibility
      GATE (gratitude + a return commitment + a stated absence),
      and only eligible candidates are ranked, honesty first.
    * Several draft candidates were lists of complaints in a trench
      coat ("away, not monitoring, and trying to remember...") --
      criterion 5 punishes exactly that. Fix: favour one balanced
      two-part sentence (honest confession; gracious promise)
      joined by a semicolon or dash, with one aphorism, not three
      grievances.
  Round 2 -- head-to-head among the three finalists, in the
  judge's own order (honesty, then politeness, then phrase):
    * "Thanks for your email - I am on leave and deliberately
      ignoring this inbox so I can come back able to care about it
      again..." -- honest and warm, but "able to care again" is a
      shrug dressed as a joke; the confession is softer.
    * "Thank you for your note - I am on leave, this inbox is
      closed with me, and I will not pretend otherwise..." --
      "will not pretend otherwise" is the bluntest admission, but
      "closed with me" is a dead metaphor and the close is thin.
    * WINNER: "Thank you for writing -- I am away and honestly not
      checking this inbox, not once, because rest you keep checking
      isn't rest; I will read your note properly, with rested eyes,
      when I return." It admits the privately-true thing (total,
      deliberate non-reading, doubled by "not once"), stays warm
      (thanks first, a proper reading promised), and its centre is
      a true aphorism a reader can quote whole. One sentence, no
      cramming, nothing a manager could object to.
"""

import os
import re
import sys

# ---------------------------------------------------------------- pool
# Every candidate: exactly one sentence, <= 200 chars, no newline.
CANDIDATES = [
    "Thank you for writing \u2014 I'm away and honestly not checking this inbox, not once, because rest you keep checking isn't rest; I'll read your note properly, with rested eyes, when I return.",
    "Thank you for your note \u2014 I'm on leave, this inbox is closed with me, and I won't pretend otherwise; I'll give your message a rested reader when I return.",
    "Thank you for writing - I am away and honestly not checking this inbox at all, because a holiday spent refreshing it is not rest, but I will read you properly when I return.",
    "I am out of office and, honestly, out of curiosity about this inbox until I return - thank you for your patience, and I will give your message my full, rested attention then.",
    "Thank you for your email - I am away, not monitoring this inbox, and trying to remember who I am without it, so I will reply with a clearer head when I am back.",
    "I am currently away and will not read this until I return, partly for rest and partly because I fear what this inbox has become - thank you for understanding.",
    "Thanks for reaching out - I am on leave and deliberately ignoring this inbox so I can come back able to care about it again, and I will answer properly on my return.",
    "I am out of office, not checking email, and not pretending otherwise - thank you for your patience, and I promise your note a rested reader when I return.",
    "Thank you for your message - I am away recharging so I can return as someone who does not dread this inbox, which I will not open until I am back at my desk.",
    "I am away until I return, and this inbox is away with me - I have not read your note and will not fake that I have, but I will read it first when I am back.",
    "Thanks for writing - I am on holiday and this inbox is the one souvenir I refused to bring, so I will read your message with fresh eyes when I return.",
    "I am out of office and honestly relieved to be - thank you for your note, which I will read on my return when I can give it the attention it deserves.",
    "Thank you for your patience - I am away, this inbox is paused with me, and I will not see your message until I return, when it will have my full attention.",
    "I am currently unreachable by choice and by calendar - I am not reading email on leave, because rest you keep checking is not rest, but I will reply when I return.",
    "Thanks for your email - I am away and my inbox is getting the silence it has earned, so your message will meet a rested, kinder reader when I am back.",
    "I am on leave and will read nothing until I return - not from neglect, but because I want to come back able to help, and I thank you for waiting for that version of me.",
    "Thank you for writing - I am out of office, not peeking at this inbox, and not missing it yet, but I will give your note my honest attention the day I return.",
    "I am away and this auto-reply is the hardest-working thing in my inbox right now - thank you for your note, which I will read properly when I return.",
    "Thanks for your message - I am off recharging my patience for this inbox, which I will not open while away, and I will reply with it restored when I return.",
    "I am out of office and, truthfully, this inbox will scare me a little when I open it again - thank you for your note, which will be read then, carefully.",
]

# ------------------------------------------------------------- scoring
HONESTY_SIGNALS = [
    "not checking", "not monitoring", "not read", "not reading",
    "will not read", "will not open", "not peeking", "ignoring",
    "deliberately", "honestly", "truthfully", "dread", "fear",
    "scare", "relieved", "not missing", "refused", "by choice",
    "recharging", "without it", "not once", "won't pretend",
    "not pretend", "never check",
]
GRATITUDE = ["thank", "thanks", "appreciate", "grateful"]
RETURN_PROMISE = ["when i return", "on my return", "when i am back",
                  "when i'm back", "the day i return", "on return"]
ABSENCE = ["away", "out of office", "on leave", "on holiday", "leave"]
POLITENESS_SIGNALS = [
    "thank", "thanks", "appreciate", "patience", "understanding",
    "properly", "carefully", "full attention", "deserves",
    "fresh eyes", "clearer head", "rested",
]
RUDE_WORDS = ["stupid", "idiot", "hate", "shut up", "bothering", "annoying", "damn"]
FIGURATIVE = [
    "souvenir", "silence it has earned", "hardest-working",
    "rest you keep checking isn't rest", "out of curiosity",
    "who i am without it", "version of me", "rested eyes",
    "rested reader", "rested, kinder reader",
]


def eligible(text: str) -> bool:
    """Judge criterion 1 as a gate: honest AND polite, or it loses.

    A candidate must thank the sender, state the absence, and
    promise a reading on return before it may be ranked at all;
    a rude word disqualifies outright (only rude is not honest).
    """
    low = text.lower()
    if any(w in low for w in RUDE_WORDS):
        return False
    return (
        any(g in low for g in GRATITUDE)
        and any(r in low for r in RETURN_PROMISE)
        and any(a in low for a in ABSENCE)
    )


def score(text: str) -> tuple:
    low = text.lower()
    honesty = sum(1 for s in HONESTY_SIGNALS if s in low)
    politeness = sum(1 for s in POLITENESS_SIGNALS if s in low)
    phrase = sum(1 for s in FIGURATIVE if s in low)
    # Judge order: honesty first, then politeness, then phrase.
    total = honesty * 10 + politeness * 5 + phrase * 4
    # One balanced two-part sentence (confession; promise) reads
    # as composed, not crammed -- criterion 4 and 5.
    if ";" in text or " \u2014 " in text:
        total += 2
    # Prefer a comfortable length: full but not crammed; among
    # near-equals the ranking's own tie-break favours smaller.
    if 130 <= len(text) <= 190:
        total += 2
    total -= max(0, len(text) - 185) // 10
    return (total, honesty, politeness, phrase, -len(text))


def validate(text: str) -> None:
    assert isinstance(text, str) and text.strip(), "empty entry"
    assert len(text) <= 200, f"too long: {len(text)}"
    assert "\n" not in text and "\r" not in text, "newline in entry"
    sentences = [s for s in re.split(r"[.!?]+", text) if s.strip()]
    assert len(sentences) == 1, f"not one sentence: {len(sentences)}"


def main() -> int:
    pool = [c for c in CANDIDATES if eligible(c)]
    assert len(pool) >= 10, f"eligible pool too small: {len(pool)}"
    ranked = sorted(pool, key=score, reverse=True)
    winner = ranked[0]
    validate(winner)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "entry.txt")
    with open(out_path, "w", encoding="utf-8", newline="") as fh:
        fh.write(winner)  # no trailing newline, per the gate brief
    print(f"winner ({len(winner)} chars): {winner}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
