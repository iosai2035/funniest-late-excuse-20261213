#!/usr/bin/env python3
"""One Line: The Funniest Excuse for Being Late.

A deterministic candidate selector. It holds a table of original one-line
excuses, scores each against the five judge criteria (in priority order),
rejects anything that breaks the gate or leans on a stock angle, and emits
the single winning line.

Craft rules baked into the scores, from one-liner practice:
  * normal premise, pivot at the end -- the funny word lands last;
  * economy -- every word must serve the premise or the pivot;
  * specificity -- exact times, counts and names read as truth;
  * deadpan -- no winking, no explaining the joke;
  * engines -- reversal, escalation and literalization beat generic mishaps.

Normal run: write the winning line to /output/entry.txt and print it.
Nothing else is printed. Use --explain for the ranked table and
--selftest for the assertion suite.
"""

import argparse
import os
import sys

# Judge criteria, in the order the brief ranks them, with weights that
# mirror that order. Weights sum to 100.
CRITERIA = (
    ("excuse_clarity", 15),    # 1. one funny excuse for being late, one line
    ("funny", 30),             # 2. funnier; punchline lands in 2 seconds
    ("specific_absurd", 25),   # 3. more specific and absurd, concrete detail
    ("surprising_deadpan", 20),  # 4. surprising/deadpan; dare-not-say-aloud
    ("brevity", 10),           # 5. shorter and cleaner
)

MAX_CHARS = 200          # hard gate from the brief
TARGET_CHARS = 120       # internal ceiling: brevity is a scored criterion

# Stock angles the brief's spirit rules out. Any candidate containing one
# of these phrases is rejected before scoring, however funny it looks.
BANNED_PHRASES = (
    "traffic",
    "alarm didn't go off",
    "alarm did not go off",
    "dog ate",
    "overslept",
    "train was delayed",
    "train delay",
    "car wouldn't start",
    "car would not start",
    "lost track of time",
)

# Each candidate: (line, scores) where scores are 0-10 in CRITERIA order:
# (excuse_clarity, funny, specific_absurd, surprising_deadpan, brevity).
# All lines are original inventions for this entry.
CANDIDATES = (
    # The eventual winner: a named usher, the wrong wedding, and etiquette
    # as the reason for staying. Concrete, absurd, deadpan, punch word last.
    (
        "Sorry I'm late; an usher named Dale seated me at the wrong "
        "wedding, and leaving before the vows felt rude.",
        (10, 10, 10, 10, 8),
    ),
    (
        "Sorry I'm late; my houseplant finally said something at 8:04 "
        "and I refused to interrupt.",
        (10, 9, 9, 10, 9),
    ),
    (
        "Sorry I'm late; my neighbor's parrot learned my alarm sound "
        "and has been lying to me since Tuesday.",
        (10, 9, 9, 9, 8),
    ),
    (
        "Sorry I'm late; I followed a man who looked exactly like me "
        "for six blocks, hoping he knew a shortcut.",
        (10, 9, 8, 9, 9),
    ),
    (
        "Sorry I'm late; I spent 11 minutes trying to leave a party "
        "in my own kitchen.",
        (10, 9, 8, 9, 10),
    ),
    (
        "Sorry I'm late; I rehearsed this excuse 14 times and the "
        "first 13 were better.",
        (9, 9, 8, 9, 10),
    ),
    (
        "Sorry I'm late; I had to wait 47 minutes for my reflection "
        "to finish getting ready first.",
        (10, 8, 8, 9, 9),
    ),
    (
        "Sorry I'm late; I walked into the wrong wedding and stayed "
        "for the vows out of politeness.",
        (10, 8, 7, 9, 9),
    ),
    (
        "Sorry I'm late; my toddler hid my shoes in the freezer again, "
        "next to last Tuesday's keys.",
        (10, 8, 9, 7, 9),
    ),
    (
        "Sorry I'm late; I was locked in a staring contest with my cat "
        "and she refuses to lose.",
        (10, 8, 6, 8, 9),
    ),
    (
        "Sorry I'm late; my GPS said 'recalculating' in a tone I "
        "needed to address personally.",
        (10, 8, 7, 8, 9),
    ),
    (
        "Sorry I'm late; I stopped to help an old lady cross the "
        "street, then she helped me back.",
        (10, 8, 6, 8, 9),
    ),
    (
        "Sorry I'm late; I had to return a library book from 2019 and "
        "explain myself to three librarians.",
        (10, 7, 9, 7, 8),
    ),
    (
        "Sorry I'm late; I took a nap in my car and woke up legally "
        "parked in another timezone.",
        (10, 8, 7, 8, 9),
    ),
    (
        "Sorry I'm late; I was avoiding my ex, who now works at the "
        "only bridge in town.",
        (10, 7, 7, 8, 10),
    ),
    (
        "Sorry I'm late; the shower was at the perfect temperature "
        "and we had a moment.",
        (10, 7, 6, 7, 10),
    ),
    (
        "Sorry I'm late; I was held hostage by a group chat that "
        "needed one more 'haha'.",
        (10, 7, 6, 7, 10),
    ),
    (
        "Sorry I'm late; my dentist appointment ran long because he "
        "found feelings in there.",
        (10, 7, 6, 8, 9),
    ),
)


def weighted_score(scores):
    """Weighted total on a 0-1000 scale (weights sum to 100, scores 0-10)."""
    if len(scores) != len(CRITERIA):
        raise ValueError("score tuple must match CRITERIA")
    total = 0
    for (_name, weight), score in zip(CRITERIA, scores):
        if not 0 <= score <= 10:
            raise ValueError("scores must be within 0-10")
        total += weight * score
    return total


def rejection_reason(line):
    """Return why a line fails the gate, or None if it may compete."""
    if not line or line != line.strip():
        return "empty or padded"
    if "\n" in line or "\r" in line:
        return "multi-line"
    if len(line) > MAX_CHARS:
        return "over %d chars" % MAX_CHARS
    if len(line) > TARGET_CHARS:
        return "over internal %d-char ceiling" % TARGET_CHARS
    lowered = line.lower()
    for phrase in BANNED_PHRASES:
        if phrase in lowered:
            return "stock angle: %s" % phrase
    try:
        line.encode("utf-8")
    except UnicodeEncodeError:
        return "not UTF-8 encodable"
    return None


def ranked():
    """Eligible candidates, best first.

    Order: highest weighted score, then shorter line, then earlier entry.
    """
    eligible = []
    for index, (line, scores) in enumerate(CANDIDATES):
        if rejection_reason(line) is None:
            eligible.append((weighted_score(scores), line, scores, index))
    eligible.sort(key=lambda item: (-item[0], len(item[1]), item[3]))
    return eligible


def winner():
    board = ranked()
    if not board:
        raise RuntimeError("no eligible candidate")
    return board[0]


def emit(line):
    """Write the line to /output/entry.txt (best effort) and print it."""
    try:
        os.makedirs("/output", exist_ok=True)
        with open("/output/entry.txt", "w", encoding="utf-8") as handle:
            handle.write(line + "\n")
    except OSError:
        pass  # local runs may not have a writable /output; printing is enough
    print(line)


def explain():
    print("Ranked candidates (weighted score / 1000):")
    for place, (score, line, scores, _index) in enumerate(ranked(), 1):
        detail = " ".join(
            "%s=%d" % (name, value)
            for (name, _weight), value in zip(CRITERIA, scores)
        )
        print("%2d. %4d  %3d chars  %s" % (place, score, len(line), line))
        print("     %s" % detail)
    rejected = [
        (line, rejection_reason(line))
        for line, _scores in CANDIDATES
        if rejection_reason(line) is not None
    ]
    if rejected:
        print("Rejected before scoring:")
        for line, reason in rejected:
            print("  - (%s) %s" % (reason, line))


def selftest():
    assert sum(weight for _name, weight in CRITERIA) == 100
    assert 16 <= len(CANDIDATES) <= 18
    lines = [line for line, _scores in CANDIDATES]
    assert len(set(lines)) == len(lines), "candidates must be unique"
    for line, scores in CANDIDATES:
        assert rejection_reason(line) is None, line
        assert 1 <= len(line) <= TARGET_CHARS, line
        assert "\n" not in line
        weighted_score(scores)  # validates arity and range
    score, line, _scores, _index = winner()
    assert line == ranked()[0][1]
    assert score == max(weighted_score(s) for _l, s in CANDIDATES)
    # The board must already be in winner order: score desc, length asc.
    board = ranked()
    assert board == sorted(board, key=lambda i: (-i[0], len(i[1]), i[3]))
    # Winner honours the internal ceiling and is clean UTF-8, one line.
    assert len(line) <= TARGET_CHARS
    assert len(line.encode("utf-8")) == len(line)  # plain ASCII, no surprises
    assert line.startswith("Sorry I'm late;")
    # Gate behaviour on synthetic bad input.
    assert rejection_reason("x" * (MAX_CHARS + 1)) is not None
    assert rejection_reason("two\nlines") is not None
    assert rejection_reason("Sorry, traffic was awful.") is not None
    assert rejection_reason("Sorry I'm late; a perfectly fine excuse.") is None
    print("selftest OK: %d candidates, winner %d chars, score %d/1000"
          % (len(CANDIDATES), len(line), score))


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Emit one funny excuse for being late.")
    parser.add_argument("--explain", action="store_true",
                        help="print the ranked candidate table")
    parser.add_argument("--selftest", action="store_true",
                        help="run assertions and report")
    args = parser.parse_args(argv)
    if args.selftest:
        selftest()
    elif args.explain:
        explain()
    else:
        emit(winner()[1])
    return 0


if __name__ == "__main__":
    sys.exit(main())
