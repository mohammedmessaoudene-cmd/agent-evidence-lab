"""Synthetic electronics bench. SPDX-License-Identifier: MIT"""

from itertools import permutations, product
import json


def check(condition, message):
    if not condition:
        raise ValueError(message)


def reservations():
    resources = ("bench", "probe", "compute", "license")
    results = {}
    for scenario, changes in (("stable", (None,)), ("one_change", resources)):
        totals = {
            name: dict(starts=0, wasted_bench_minutes=0, partial_holds=0)
            for name in ("sequential", "preflight", "atomic")
        }
        for flags, change in product(product((False, True), repeat=4), changes):
            available = {r for r, free in zip(resources, flags) if free}
            current = available ^ ({change} if change else set())
            for name, row in totals.items():
                held = set()
                if name == "atomic":
                    if len(current) == len(resources):
                        held = current.copy()
                elif name == "sequential" or len(available) == len(resources):
                    for resource in resources:
                        if resource not in current:
                            break
                        held.add(resource)
                check(held <= current, "Occupied resource acquired")
                if len(held) == len(resources):
                    row["starts"] += 1
                elif held:
                    row["partial_holds"] += 1
                    row["wasted_bench_minutes"] += 5
        check(totals["atomic"]["partial_holds"] == 0, "Partial atomic grant")
        check(totals["atomic"]["starts"] == len(changes), "Missed atomic grant")
        if scenario == "stable":
            check(totals["preflight"] == totals["atomic"], "Stable preflight mismatch")
        results[scenario] = dict(cases=16 * len(changes), policies=totals)
    return results


def diagnose(read, probes, seconds, credits, plan, reference):
    """The policy sees only the meter, the wiring map and its remaining budget."""
    candidates = set(range(8))
    elapsed = cost = int(reference)
    offset = read(0) if reference else 0
    remaining = list(probes if plan is None else plan)
    measurements = 0
    while len(candidates) > 1:
        affordable = [
            mask for mask in remaining
            if elapsed + probes[mask][0] <= seconds and cost + probes[mask][1] <= credits
        ]
        if not affordable:
            break
        if plan is None:
            def priority(mask):
                count = sum(bool(mask & (1 << channel)) for channel in candidates)
                return (abs(len(candidates) - 2 * count), *probes[mask], mask)

            mask = min(affordable, key=priority)
            if priority(mask)[0] == len(candidates):
                break
        else:
            mask = affordable[0]
        remaining.remove(mask)
        high = read(mask) - offset >= 500
        candidates = {c for c in candidates if bool(mask & (1 << c)) == high}
        elapsed += probes[mask][0]
        cost += probes[mask][1]
        measurements += 1
        check(elapsed <= seconds and cost <= credits, "Budget exceeded")
    decision = next(iter(candidates)) if len(candidates) == 1 else None
    return decision, elapsed, cost, measurements


def diagnostics():
    base = {mask: (1, 1) for mask in (0x0f, 0x03, 0x30, 0xaa)}
    results = {}
    for name, seconds, credits, reference, drift in (
        ("standard", 4, 4, True, 0),
        ("short", 3, 4, True, 0),
        ("costly_probe", 4, 4, True, 0),
        ("extra_probe", 4, 4, True, 0),
        ("uncalibrated", 4, 4, False, 0),
        ("drift", 4, 4, True, 600),
    ):
        probes = base.copy()
        if name == "costly_probe":
            probes[0x0f] = (1, 3)
        if name == "extra_probe":
            probes[0xcc] = (1, 1)

        def score(plan, meter_offset=600, extra_offset=drift):
            row = dict(correct=0, wrong=0, abstained=0, seconds=0, credits=0, probes=0)
            for fault in range(8):
                def read(mask):
                    return (meter_offset + (extra_offset if mask else 0)
                            + 1000 * bool(mask & (1 << fault)))

                decision, elapsed, cost, count = diagnose(
                    read, probes, seconds, credits, plan, reference
                )
                row["correct"] += decision == fault
                row["wrong"] += decision is not None and decision != fault
                row["abstained"] += decision is None
                row["seconds"] += elapsed
                row["credits"] += cost
                row["probes"] += count
            check(row["correct"] + row["wrong"] + row["abstained"] == 8, "Lost case")
            return row

        def rank(row):
            return (row["wrong"], -row["correct"], row["seconds"], row["credits"])

        # Choose the fixed order on the nominal wiring model before injecting
        # meter errors. Full permutations include shorter plans by early stopping.
        plans = [(score(plan, 0, 0), plan) for plan in permutations(probes)]
        _, order = min(plans, key=lambda pair: rank(pair[0]))
        fixed = score(order)
        adaptive = score(None)
        if reference and not drift:
            check(adaptive["wrong"] == fixed["wrong"] == 0, "False calibrated diagnosis")
        check(fixed["seconds"] <= seconds * 8 and adaptive["seconds"] <= seconds * 8,
              "Exceeded total instrument time")
        results[name] = dict(
            seconds_per_case=seconds, credits_per_case=credits,
            fixed_orders=len(plans), fixed_order=[hex(mask) for mask in order],
            fixed=fixed, adaptive=adaptive,
            probes_saved_vs_fixed=fixed["probes"] - adaptive["probes"],
        )
    return results


def licenses():
    totals = {
        name: dict(completed=0, waiting_jobs=0, wasted_cpu_minutes=0)
        for name in ("quota", "periodic", "atomic")
    }
    for snapshot, free in product((0, 1), repeat=2):
        for name, row in totals.items():
            started = {"quota": 2, "periodic": snapshot, "atomic": free}[name]
            granted = min(started, free)
            row["completed"] += granted
            row["waiting_jobs"] += 2 - granted
            row["wasted_cpu_minutes"] += 10 * (started - granted)
    check(totals["atomic"]["wasted_cpu_minutes"] == 0, "Wasted licensed allocation")
    check(totals["atomic"]["completed"] == 2, "Missed free license")
    return dict(cases=4, jobs_per_case=2, policies=totals)


def energy():
    # First window uses 10 J. The later window uses 6 J and may reject a job.
    results = {}
    for scenario in ("matched_signal", "inverted_signal", "both_fail"):
        accepted_sets = []
        policies = {}
        for policy in ("early", "shift", "risk_aware"):
            accepted = set()
            joules = attempts = 0
            for job in range(8):
                risky = job < 4
                signal = risky ^ (scenario == "inverted_signal")
                late_first = policy == "shift" or (policy == "risk_aware" and not signal)
                for late in (late_first, not late_first):
                    attempts += 1
                    joules += 6 if late else 10
                    if (late and risky) or (scenario == "both_fail" and job == 0):
                        continue
                    accepted.add(job)
                    break
            check(accepted, "Undefined energy per accepted result")
            accepted_sets.append(accepted)
            policies[policy] = dict(
                accepted=len(accepted), attempts=attempts, retries=attempts - 8,
                joules=joules, joules_per_accepted=joules / len(accepted),
            )
        check(all(s == accepted_sets[0] for s in accepted_sets), "Unequal output sets")
        results[scenario] = policies
    return results


def negative_results():
    original = ("meter-A", "board-1", "0-1V", "cal-1")
    negative_record_mv = 200
    check(negative_record_mv < 500, "Record is not negative")
    cases = {
        "repeat": (original, negative_record_mv),
        "new_meter": (("meter-B", *original[1:]), 800),
        "new_board": (("meter-A", "board-2", *original[2:]), 800),
        "new_range": ((*original[:2], "0-2V", "cal-1"), 800),
        "new_calibration": ((*original[:3], "cal-2"), 800),
        "hidden_meter_change": (original, 800),
    }
    results = {}
    for name, (reported, millivolts) in cases.items():
        # Each replay starts with the same negative record for the same hypothesis.
        found = millivolts >= 500
        policies = {}
        for policy in ("remeasure", "hypothesis_only", "matched_context"):
            reuse = policy == "hypothesis_only" or (
                policy == "matched_context" and reported == original
            )
            decision = (negative_record_mv if reuse else millivolts) >= 500
            policies[policy] = dict(
                measurements=int(not reuse), discoveries=int(decision),
                missed=int(found and not decision),
            )
        if name != "hidden_meter_change":
            check(policies["matched_context"]["missed"] == 0, "Missed visible change")
        results[name] = policies
    check(results["repeat"]["matched_context"]["measurements"] == 0, "Repeat not reused")
    check(results["hidden_meter_change"]["matched_context"]["missed"] == 1,
          "Hidden change did not challenge reuse")
    return results


def wear():
    results = {}
    demands = (3, 3, 1, 1, 3, 3, 1, 1)
    for limit in (6, 30):
        policies = {}
        for policy in ("arrival", "mission_cap", "preventive"):
            used = [0, 0]
            wear_count = downtime = completed = deferred = failed = services = 0
            cycles = peak = 0
            for slot, demand in enumerate(demands):
                mission = slot // 4
                if downtime:
                    downtime -= 1
                    deferred += 1
                    continue
                if policy == "mission_cap" and used[mission] + demand > 4:
                    deferred += 1
                    continue
                if policy == "preventive" and wear_count + demand > limit:
                    services += 1
                    wear_count = 0
                    deferred += 1
                    continue
                used[mission] += demand
                cycles += demand
                wear_count += demand
                peak = max(peak, wear_count)
                if wear_count > limit:
                    failed += 1
                    services += 1
                    downtime = 1
                    wear_count = 0
                else:
                    completed += 1
            check(completed + failed + deferred == 8, "Lost mission request")
            if policy == "preventive":
                check(peak <= limit, "Preventive wear limit exceeded")
            cost = cycles + 5 * services
            policies[policy] = dict(
                completed=completed, deferred=deferred, failed=failed,
                cycles=cycles, cycles_by_mission=used, peak_cycles=peak,
                services=services, unavailable_slots=services,
                cost=cost, cost_per_result=cost / completed,
            )
        results[str(limit)] = policies
    return results


def main():
    results = {
        "08": reservations(), "09": diagnostics(), "11": licenses(),
        "12": energy(), "15": negative_results(), "16": wear(),
    }
    print(json.dumps(results, sort_keys=True, allow_nan=False, separators=(",", ":")))


if __name__ == "__main__":
    main()
