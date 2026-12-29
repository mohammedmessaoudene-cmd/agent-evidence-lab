# SPDX-License-Identifier: MIT
"""Deterministic synthetic decisions for F01. Python 3.11 standard library."""

from collections import Counter
from dataclasses import dataclass, replace
from itertools import product
import json


def check(condition, description):
    if not condition:
        raise RuntimeError(description)


def compare(expected, actual):
    check(len(expected) == len(actual), "Unequal sample sizes")
    return {
        "missed": sum(want and not got for want, got in zip(expected, actual)),
        "extra": sum(got and not want for want, got in zip(expected, actual)),
    }


def conflict(start, cost, spent):
    if start < 10 and start + 2 > 8:
        return "flag"
    if spent is None:
        return "review"
    return "flag" if spent + 5 + cost > 10 else "clear"


def commitments():
    # Two pending requests. The confirmed calendar is empty.
    cases = list(product((9, 10, 11), (2, 3, 4), (0, 2)))
    expected = [
        bool({8, 9}.intersection(range(start, start + 2)))
        or cost > 10 - spent - 5
        for start, cost, spent in cases
    ]
    calendar = [False for _ in cases]
    time_only = [start < 10 for start, _, _ in cases]
    combined = [conflict(*case) == "flag" for case in cases]
    check(len(cases) == 18 and expected == combined, "02 conflict matrix")
    check(conflict(10, 3, 2) == "clear" and conflict(10, 4, 2) == "flag",
          "02 inclusive cap")
    check(conflict(9, 3, 2) == "flag", "02 adjacent intervals")
    missing = conflict(10, 3, None)
    check(missing == "review", "02 unknown spending")
    return {
        "cases": len(cases),
        "conflicts": sum(expected),
        "confirmed_calendar": compare(expected, calendar),
        "pending_time_only": compare(expected, time_only),
        "time_and_budget": compare(expected, combined),
        "unknown_spend_reviews": int(missing == "review"),
        "avoidable_reviews_if_spend_zero": int(missing == "review"
                                                and conflict(10, 3, 0) == "clear"),
        "hidden_spend_missed": int(conflict(10, 3, 0) == "clear"
                                   and conflict(10, 3, 3) == "flag"),
    }


@dataclass(frozen=True)
class Question:
    shared_id: str | None
    version: int
    choice: str
    local_id: str


def resolution(answered, pending):
    if not pending.shared_id or not answered.shared_id:
        return "review"
    if pending.shared_id != answered.shared_id:
        return "keep"
    if (pending.version, pending.choice) != (answered.version, answered.choice):
        return "conflict"
    return "withdraw"


def withdrawals():
    answered = Question("A", 2, "red", "left")
    cases = [Question(*values) for values in
             product(("A", "B"), (1, 2, 3), ("red", "blue"), ("left", "right"))]
    expected = [q in (answered, replace(answered, local_id="right")) for q in cases]
    actions = [resolution(answered, q) for q in cases]
    native = [(q.shared_id, q.version, q.choice) ==
              (answered.shared_id, answered.version, answered.choice) for q in cases]
    check([action == "withdraw" for action in actions] == expected == native,
          "03 exact duplicates")
    check(actions.count("conflict") == 10 and actions.count("keep") == 12,
          "03 preserve divergent requests")
    unlinked = resolution(answered, replace(answered, shared_id=None))
    check(unlinked == "review", "03 unlinked request")
    return {
        "cases": len(cases),
        "withdrawals": sum(expected),
        "preserved_conflicts": actions.count("conflict"),
        "local_id_only": compare(expected, [q.local_id == "left" for q in cases]),
        "shared_id_only": compare(expected, [q.shared_id == "A" for q in cases]),
        "native_compound_key": compare(expected, native),
        "missing_id_reviews": int(unlinked == "review"),
        "possible_duplicate_left_pending": int(unlinked != "withdraw"),
    }


def review_change(old, new):
    if any(new[field] is None for field in ("unit", "destination")):
        return True
    return any(old[field] != new[field] for field in ("unit", "destination"))


def authorizations():
    old = {"version": 1, "schema": "integer", "label": "Send",
           "unit": "g", "destination": "A"}
    changes = list(product((False, True), repeat=3))
    cases = [dict(old, label="Move" if label else "Send",
                  unit="kg" if unit else "g", destination="B" if dest else "A")
             for label, unit, dest in changes]
    expected = [unit or dest for _, unit, dest in changes]
    relevant = [review_change(old, case) for case in cases]
    check(relevant == expected, "04 semantic changes")
    missing = [review_change(old, dict(old, **{field: None}))
               for field in ("unit", "destination")]
    check(all(missing), "04 missing field")
    # The visible contract is unchanged while the actual target differs.
    hidden = dict(old, destination="B")
    missed = not review_change(old, old) and review_change(old, hidden)
    check(missed, "04 hidden destination")
    return {
        "cases": len(cases),
        "required_reviews": sum(expected),
        "version_and_schema": compare(expected, [False for _ in cases]),
        "whole_contract": compare(expected, [case != old for case in cases]),
        "relevant_fields": compare(expected, relevant),
        "missing_field_reviews": sum(missing),
        "hidden_change_missed": int(missed),
    }


def source_filter(votes, origins):
    return (len(votes) == len(origins) == 3 and all(votes)
            and None not in origins and len(set(origins)) == 3)


def provenance():
    votes = (True, True, True)
    cases = list(product("ABC", repeat=3))
    expected = [a != b and b != c and a != c for a, b, c in cases]
    passed = [source_filter(votes, origins) for origins in cases]
    check(passed == expected and sum(passed) == 6, "05 source join")
    unknown = source_filter(votes, ("A", "B", None))
    dissent = source_filter((True, True, False), ("A", "B", "C"))
    alias = (not source_filter(votes, ("A", "A", "A"))
             and source_filter(votes, ("A", "B", "C")))
    check(not unknown and not dissent and alias, "05 missing, dissent or aliases")
    return {
        "cases": len(cases),
        "single_source_cases": sum(a == b == c for a, b, c in cases),
        "unanimity": compare(expected, [all(votes) for _ in cases]),
        "distinct_source_join": compare(expected, passed),
        "passed_filter": sum(passed),
        "withheld": len(cases) - sum(passed),
        "missing_source_withheld": int(not unknown),
        "dissent_withheld": int(not dissent),
        "hidden_alias_false_pass": int(alias),
    }


@dataclass(frozen=True)
class Request:
    number: int
    deadline: int
    options: tuple[str, ...]
    silence: str


def schedule(requests, *, earliest=False, group_by=None, budget=10):
    # The synthetic participant explicitly chooses the first option per gesture.
    groups = {}
    for request in requests:
        key = request.number if group_by is None else group_by(request)
        groups.setdefault(key, []).append(request)
    ordered = list(groups.values())
    if earliest:
        ordered.sort(key=lambda group: min(request.deadline for request in group))
    decisions = {}
    for gesture, group in enumerate(ordered[:budget], 1):
        for request in group:
            if gesture <= request.deadline:
                decisions[request.number] = group[0].options[0]
    urgent = [request for request in requests if request.deadline == 10]
    masked = sum(
        (request.options, request.silence) != (group[0].options, group[0].silence)
        for group in ordered[:budget] for request in group
    )
    return {
        "gestures": min(budget, len(ordered)),
        "answered": len(decisions),
        "unanswered": len(requests) - len(decisions),
        "urgent_missed": sum(request.number not in decisions for request in urgent),
        "masked_choices": masked,
    }


def full_choice(request):
    return request.deadline, request.options, request.silence


def human_queue():
    # Ten urgent groups of five follow fifty routine questions.
    requests = [Request(i, 100, ("later", "skip"), "expire") for i in range(50)]
    requests.extend(Request(i, 10, (f"option-{i // 5}", "skip"), "expire")
                    for i in range(50, 100))
    routine = requests[:50]
    separate = schedule(routine, budget=100)
    batched = schedule(routine, group_by=full_choice, budget=100)
    check(separate["answered"] == batched["answered"] == len(routine),
          "13 equal routine coverage")
    fifo = schedule(requests)
    earliest = schedule(requests, earliest=True)
    grouped = schedule(requests, earliest=True, group_by=full_choice)
    check([result["urgent_missed"] for result in (fifo, earliest, grouped)]
          == [50, 40, 0], "13 urgent decisions")
    check(grouped["masked_choices"] == 0 and grouped["unanswered"] == 50,
          "13 no implicit response")
    variants = requests.copy()
    variants[51] = replace(variants[51], options=("option-10", "later"))
    variants[52] = replace(variants[52], silence="escalate")
    coarse = schedule(variants, earliest=True, group_by=lambda r: r.options[0])
    careful = schedule(variants, earliest=True, group_by=full_choice)
    check(coarse["masked_choices"] == 2 and careful["masked_choices"] == 0,
          "13 alternative and silence")
    check(careful["urgent_missed"] == 10, "13 splitting costs gestures")
    return {
        "requests": len(requests),
        "urgent": sum(request.deadline == 10 for request in requests),
        "routine_gestures_separate": separate["gestures"],
        "routine_gestures_grouped": batched["gestures"],
        "fifo": fifo,
        "earliest_deadline": earliest,
        "explicit_groups": grouped,
        "coarse_groups_with_variants": coarse,
        "explicit_groups_with_variants": careful,
    }


def suspend(parents, root):
    stopped = {root}
    while True:
        additions = {task for task, owners in parents.items()
                     if owners and owners <= stopped} - stopped
        if not additions:
            break
        stopped.update(additions)
    shared = {task for task, owners in parents.items()
              if task not in stopped and owners & stopped}
    return stopped, shared


def suspension():
    parents = {"root": set(), "child": {"root"}, "grandchild": {"child"},
               "independent": set(), "shared": {"root", "independent"}}
    effects = {"root": "ended", "child": "active", "grandchild": "unknown",
               "independent": "active", "shared": "active"}
    stopped, shared = suspend(parents, "root")
    check(stopped == {"root", "child", "grandchild"} and shared == {"shared"},
          "14 ownership")
    inventory = Counter(effects[task] for task in stopped | shared)
    check(inventory == {"active": 2, "unknown": 1, "ended": 1},
          "14 unresolved effects")
    missing, _ = suspend(dict(parents, grandchild=set()), "root")
    check(stopped - missing == {"grandchild"}, "14 missing edge")
    return {
        "tasks": len(parents),
        "direct_cancel_derived_missed": len(stopped - {"root"}),
        "dependency_traversal_stopped": len(stopped),
        "independent_stopped": int("independent" in stopped),
        "shared_review": len(shared),
        "effects_in_scope": dict(inventory),
        "inventory_complete": not inventory["unknown"],
        "missing_link_derived_missed": len(stopped - missing),
    }


def original(items, limit):
    return sorted(items, key=lambda item: (item[1], item[0]))[:limit]


def replacement(items, limit):
    # This engine preserves insertion order on ties.
    return sorted(items, key=lambda item: item[1])[:limit]


def portability():
    # Each scenario stores an input snapshot, a display limit and a visible result.
    cases = [
        ([("A", 2), ("B", 1)], 1, [("B", 1)]),
        ([("B", 1), ("A", 1)], 1, [("A", 1)]),
        ([("A", 1), ("B", 2)], 2, [("A", 1), ("B", 2)]),
    ]
    backup = json.loads(json.dumps(cases))
    restored = [([(name, rank) for name, rank in items], limit,
                 [(name, rank) for name, rank in output])
                for items, limit, output in backup]
    check(restored == cases, "17 data restoration")
    legacy = [original(items, limit) == output for items, limit, output in restored]
    migrated = [replacement(items, limit) == output for items, limit, output in restored]
    check(all(legacy) and migrated == [True, False, True], "17 tie order")
    # A candidate that passes all three scenarios but silently caps longer lists.
    def capped(items, limit):
        return original(items, min(2, limit))

    check(all(capped(items, limit) == output for items, limit, output in restored),
          "17 sampled scenarios")
    extra = [("A", 1), ("B", 2), ("C", 3)]
    mismatch = capped(extra, 3) != original(extra, 3)
    check(mismatch, "17 unsampled behavior")
    return {
        "habits": len(cases),
        "data_round_trips": len(restored),
        "replacement_matches": sum(migrated),
        "scenario_mismatches_detected": migrated.count(False),
        "code_and_data_matches": sum(legacy),
        "out_of_sample_mismatch_after_full_pass": int(mismatch),
    }


if __name__ == "__main__":
    results = {
        "02": commitments(),
        "03": withdrawals(),
        "04": authorizations(),
        "05": provenance(),
        "13": human_queue(),
        "14": suspension(),
        "17": portability(),
    }
    print(json.dumps(results, sort_keys=True, separators=(",", ":")))
