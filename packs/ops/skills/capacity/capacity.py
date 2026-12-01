#!/usr/bin/env python3
"""Queue capacity: utilisation, wait times and the staff needed for a target wait. Stdlib only.

    capacity.py --arrivals 120 --minutes 18 --people 3 --hours 8
    capacity.py --arrivals 120 --minutes 18 --people 3 --hours 8 --target-wait 60 --target 0.8

Arrivals per day, average minutes of work per item, people serving, and staffed
hours each. Uses the M/M/c queue (Erlang C): the standard warning that wait time
explodes near 100% utilisation, not a precise forecast.
"""
import math
import sys


def _opts(argv):
    """--flag value (space form) and --flag=value both work; bare --flag is True."""
    out, pos, i = {}, [], 0
    while i < len(argv):
        a = argv[i]
        if a.startswith("--"):
            if "=" in a:
                out[a.split("=")[0].lstrip("-")] = a.split("=", 1)[1]
            elif i + 1 < len(argv) and not argv[i + 1].startswith("--"):
                out[a.lstrip("-")] = argv[i + 1]
                i += 1
            else:
                out[a.lstrip("-")] = True
        else:
            pos.append(a)
        i += 1
    return out, pos


def wait(lambda_, mu_per_day, c):
    """Mean wait in the queue (days) for an M/M/c system. lambda_: arrivals/day, c servers each mu."""
    rho = lambda_ / (c * mu_per_day)
    if rho >= 1:
        return rho, math.inf
    total = sum((lambda_ / mu_per_day) ** n / math.factorial(n) for n in range(c))
    last = (lambda_ / mu_per_day) ** c / math.factorial(c) * (1 / (1 - rho))
    p_wait = last / (total + last)
    return rho, p_wait / (c * mu_per_day - lambda_)


def staff_for(lambda_, per_person, target_rho=None, target_wait_days=None, max_people=100):
    """Smallest team that meets the constraint: utilisation at or below target, or wait under target."""
    for c in range(1, max_people + 1):
        rho, wq = wait(lambda_, per_person, c)
        if target_rho is not None and rho <= target_rho:
            return c, rho, wq
        if target_wait_days is not None and rho < 0.95 and wq <= target_wait_days:
            return c, rho, wq
    return None, None, None


def main():
    opts, pos = _opts(sys.argv[1:])
    if not all(opts.get(k) for k in ("arrivals", "minutes", "people", "hours")):
        print(__doc__.strip())
        return 1
    arrivals = float(opts["arrivals"])
    minutes = float(opts["minutes"])
    people = int(float(opts["people"]))
    hours = float(opts["hours"])
    per_person = hours * 60 / minutes                  # items one person can serve per day
    capacity = people * per_person
    rho, wq = wait(arrivals, per_person, people)
    print(f"{arrivals:.0f} items/day · {minutes:.0f} min each · {people} people × {hours:g}h "
          f"= {capacity:,.0f} items/day of capacity")
    print(f"utilisation {rho:.0%} · capacity {capacity:,.0f} items/day")
    if rho >= 1:
        print(f"at {rho:.0%} utilisation the queue grows all day and never clears. "
              f"At this volume you need more than {math.ceil(arrivals / per_person) - 1} people.")
    else:
        print(f"mean wait in the queue: {wq * 60 * hours:.0f} minutes"
              f" ({wq * hours:.2f} staff-hours) · end-to-end {wq * 60 * hours + minutes:.0f} minutes")
        print(f"9 in 10 items wait under about {wq * math.log(10) * 60 * hours:.0f} minutes "
              f"(exponential tail: the average hides the bad days)")
        if rho > 0.85:
            print("over 85% utilisation the wait curve is nearly vertical: one person off sick and the "
                  "queue doubles. Leave headroom or protect the queue with a triage step.")
        if rho < 0.5:
            print("under 50% utilisation: the team is not the constraint, or the volume is not there yet.")
    target = float(opts["target"]) if opts.get("target") else 0.8
    if target >= 1:
        print("a utilisation target of 100% has an infinite queue: use 0.8 or 0.85")
    else:
        needed, nr, nw = staff_for(arrivals, per_person, target_rho=target)
        if needed:
            print(f"to keep utilisation at or below {target:.0%}: {needed} people "
                  f"(utilisation {nr:.0%}, mean wait {nw * 60 * hours:.0f} min)")
        else:
            print(f"{target:.0%} utilisation is not reachable at this volume with under 100 people")
    if opts.get("target-wait"):
        tw = float(opts["target-wait"])
        needed, nr, nw = staff_for(arrivals, per_person, target_wait_days=tw / 60 / hours + 1e-9)
        if needed:
            print(f"to keep the mean wait under {tw:.0f} minutes: {needed} people "
                  f"(utilisation {nr:.0%}, wait {nw * 60 * hours:.0f} min)")
        else:
            print(f"{tw:.0f} minutes is not reachable at this volume with under 100 people")
    print("\nChange one number at a time. Halving the work per item (doing the task right in the tool, "
          "not around it) helps more than adding a person near the top of the curve.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
