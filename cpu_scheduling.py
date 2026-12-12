"""



-----------------
CPU scheduling algorithms for the OS Simulator project.

Implemented algorithms
    * FCFS - First Come First Served
    * SJF   - Shortest Job First (non-preemptive)
    * SRTF - Shortest Job First (preemptive, a.k.a. Shortest Remaining Time First)
    * RR    - Round Robin (with a user given time quantum)

Every algorithm returns the same kind of result dictionary:

    {
        "name":      algorithm name,
        "gantt":     [(label, start, end), ...]   label is "P1", "P2", ... or "Idle"
        "rows":      [ {pid, arrival, burst, completion, turnaround, waiting, response}, ... ],
        "avg_wt":    average waiting time,
        "avg_tat":   average turnaround time,
    }

Formulas used (standard textbook definitions):
    Turnaround Time (TAT) = Completion Time - Arrival Time
    Waiting Time    (WT) = Turnaround Time - Burst Time
"""

from collections import deque



class Process:
    """A simple record describing one process."""

    def __init__(self, pid, arrival, burst, index):
        self.pid = pid          # display name, e.g. "P1"
        self.arrival = arrival # arrival time
        self.burst = burst      # CPU burst time
        self.index = index      # original input order (used to break ties)



def make_processes(arrivals, bursts, names=None):
    """Build Process objects from two lists. Missing arrival times default to 0.
    `names` is optional (e.g. ["P2", "P3", "P4", "P1", "P5"]); default P1, P2, ..."""
    procs = []
    for i, burst in enumerate(bursts):
        at = arrivals[i] if i < len(arrivals) else 0
        name = names[i] if names and i < len(names) else "P%d" % (i + 1)
        procs.append(Process(name, at, burst, i))
    return procs



# --------------------------------------------------------------------------- helpers
def _add_segment(gantt, label, start, end):
    """Append a segment to the Gantt chart, merging it with the previous one if
    the same process (or Idle) simply continues running."""
    if end <= start:
        return
    if gantt and gantt[-1][0] == label and gantt[-1][2] == start:
        gantt[-1] = (label, gantt[-1][1], end)
    else:
        gantt.append((label, start, end))



def _build_result(name, procs, gantt, completion, first_run):
    rows = []
    for p in procs:
        ct = completion[p.pid]
        tat = ct - p.arrival
        wt = tat - p.burst



        rows.append({
             "pid": p.pid,
             "arrival": p.arrival,
             "burst": p.burst,
             "completion": ct,
             "turnaround": tat,
             "waiting": wt,
             "response": first_run[p.pid] - p.arrival,
        })
    n = len(rows)
    return {
        "name": name,
        "gantt": gantt,
        "rows": rows,
        "avg_wt": sum(r["waiting"] for r in rows) / n,
        "avg_tat": sum(r["turnaround"] for r in rows) / n,
    }



# --------------------------------------------------------------------------- FCFS
def fcfs(procs):
    """First Come First Served: run processes in order of arrival."""
    order = sorted(procs, key=lambda p: (p.arrival, p.index))
    time = 0
    gantt, completion, first_run = [], {}, {}
    for p in order:
        if time < p.arrival:                        # CPU idle until the process arrives
             _add_segment(gantt, "Idle", time, p.arrival)
             time = p.arrival
        first_run[p.pid] = time
        _add_segment(gantt, p.pid, time, time + p.burst)
        time += p.burst
        completion[p.pid] = time
    return _build_result("FCFS", procs, gantt, completion, first_run)



# --------------------------------------------------------------------------- SJF (non-preemptive)
def sjf_non_preemptive(procs):
    """Among the processes that have arrived, always pick the one with the
    shortest burst time and run it to completion."""
    remaining = list(procs)
    time = 0
    gantt, completion, first_run = [], {}, {}
    while remaining:
        ready = [p for p in remaining if p.arrival <= time]
        if not ready:                                # nothing ready -> idle
             nxt = min(p.arrival for p in remaining)
             _add_segment(gantt, "Idle", time, nxt)
             time = nxt
             continue
        p = min(ready, key=lambda x: (x.burst, x.arrival, x.index))
        first_run[p.pid] = time
        _add_segment(gantt, p.pid, time, time + p.burst)
        time += p.burst
        completion[p.pid] = time
        remaining.remove(p)
    return _build_result("SJF (Non-Preemptive)", procs, gantt, completion, first_run)



# --------------------------------------------------------------------------- SJF (preemptive) / SRTF
def sjf_preemptive(procs):
    """Shortest Remaining Time First. The scheduler is re-evaluated every time
    unit, so a newly arrived shorter job pre-empts the running one."""
    rem = {p.pid: p.burst for p in procs}
    done = 0
    time = 0
    gantt, completion, first_run = [], {}, {}



    n = len(procs)
    while done < n:
        ready = [p for p in procs if p.arrival <= time and rem[p.pid] > 0]
        if not ready:
            nxt = min(p.arrival for p in procs if rem[p.pid] > 0)
            _add_segment(gantt, "Idle", time, nxt)
            time = nxt
            continue
        p = min(ready, key=lambda x: (rem[x.pid], x.arrival, x.index))
        first_run.setdefault(p.pid, time)
        _add_segment(gantt, p.pid, time, time + 1)   # run for one time unit
        rem[p.pid] -= 1
        time += 1
        if rem[p.pid] == 0:
            completion[p.pid] = time
            done += 1
    return _build_result("SJF (Preemptive / SRTF)", procs, gantt, completion, first_run)



# --------------------------------------------------------------------------- Round Robin
def round_robin(procs, quantum):
    """Round Robin with time quantum q. Processes that arrive while another one
    is running join the ready queue before the pre-empted process re-joins it."""
    if quantum <= 0:
        raise ValueError("Quantum must be a positive number")
    order = sorted(procs, key=lambda p: (p.arrival, p.index))
    rem = {p.pid: p.burst for p in procs}
    queue = deque()
    time = 0
    i = 0                                   # next process in `order` not yet queued
    gantt, completion, first_run = [], {}, {}
    n = len(order)

    def admit(up_to):
        nonlocal i
        while i < n and order[i].arrival <= up_to:
            queue.append(order[i])
            i += 1

    admit(time)
    while queue or i < n:
        if not queue:                       # CPU idle until next arrival
            nxt = order[i].arrival
            _add_segment(gantt, "Idle", time, nxt)
            time = nxt
            admit(time)
            continue
        p = queue.popleft()
        first_run.setdefault(p.pid, time)
        run = min(quantum, rem[p.pid])
        _add_segment(gantt, p.pid, time, time + run)
        time += run
        rem[p.pid] -= run
        admit(time)                         # arrivals during this slice go first
        if rem[p.pid] > 0:
            queue.append(p)                 # back to the tail of the queue
        else:
            completion[p.pid] = time
    return _build_result("Round Robin (q=%s)" % _fmt(quantum), procs, gantt, completion, first_run)



def _fmt(x):
    return str(int(x)) if float(x).is_integer() else ("%.2f" % x)



ALGORITHMS = {
    "FCFS": lambda procs, q: fcfs(procs),



    "SJF (Non-Preemptive)": lambda procs, q: sjf_non_preemptive(procs),
    "SJF (Preemptive / SRTF)": lambda procs, q: sjf_preemptive(procs),
    "Round Robin": lambda procs, q: round_robin(procs, q),
}
