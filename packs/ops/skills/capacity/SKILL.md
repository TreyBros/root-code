---
name: capacity
description: Queue and staffing math for an ops process: utilisation, wait times, people needed for a target wait. Use when asked whether a team is understaffed, why a backlog exists, or how long a request will take.
---

A backlog is arithmetic, not attitude.

## Step 1 — the four inputs

    python3 <skill folder>/capacity.py --arrivals 120 --minutes 18 --people 3 --hours 8 --target-wait 30

- arrivals: items per day (tickets, orders, invoices, applications)
- minutes: average hands-on minutes per item
- people: how many work the queue
- hours: staffed hours per person per day

If the user does not know the minutes, ask for a sample of 10 items and take the
average — it is the number that changes the answer most.

## Step 2 — what the numbers mean

- **Utilisation** = work available ÷ work capacity. Above 85% the queue explodes
  on any bad day; at 100% it never clears, ever.
- **Mean wait** is what the customer feels; the 9-in-10 figure is what they
  complain about. Report both.
- **The lever that works** is usually minutes-per-item, not headcount: halving
  the work per item doubles capacity without hiring. Ask what takes the longest
  and whether it is genuinely required.
- **Little's law** for the backlog: backlog = arrivals × time in system. If the
  backlog is 400 and 120 arrive a day, the wait is already 3+ days.

## Step 3 — report

Capacity vs demand in one line, wait time in minutes, then the two options with
their arithmetic: add N people (cost) or cut minutes per item by X%. If the
current team is genuinely over capacity, say the number and the date the backlog
clears with no change — it never does.
