"""
test_simulator.py - checks the algorithms against well-known textbook examples.
Run: python test_simulator.py
"""
import cpu_scheduling as cs
import memory_allocation as ma
import page_replacement as pr



def check(label, got, expected):
    ok = abs(got - expected) < 1e-9 if isinstance(expected, float) else got == expected
    print("[%s] %-55s got=%s expected=%s" % ("PASS" if ok else "FAIL", label, got, expected))
    return ok



results = []

# ---- CPU scheduling: Silberschatz examples ----
p = cs.make_processes([0, 0, 0], [24, 3, 3])
results.append(check("FCFS avg WT (24,3,3)", cs.fcfs(p)["avg_wt"], 17.0))
results.append(check("RR q=4 avg WT (24,3,3)", round(cs.round_robin(p, 4)["avg_wt"], 2), 5.67))

p = cs.make_processes([0, 0, 0, 0], [6, 8, 7, 3])
results.append(check("SJF avg WT (6,8,7,3)", cs.sjf_non_preemptive(p)["avg_wt"], 7.0))

p = cs.make_processes([0, 1, 2, 3], [8, 4, 9, 5])
results.append(check("SRTF avg WT (AT 0,1,2,3 / BT 8,4,9,5)", cs.sjf_preemptive(p)["avg_wt"], 6.5))

# Lecture slide 6.37: P2 P3 P4 P1 P5, AT 0 3 5 10 12, BT 12 8 4 10 6, RR q=5
p = cs.make_processes([0, 3, 5, 10, 12], [12, 8, 4, 10, 6], ["P2", "P3", "P4", "P1", "P5"])
rr = cs.round_robin(p, 5)
results.append(check("RR q=5 slide 6.37 Gantt order", [g[0] for g in rr["gantt"]],
                     ["P2", "P3", "P4", "P2", "P1", "P3", "P5", "P2", "P1", "P5"]))
results.append(check("RR q=5 slide 6.37 avg TAT", rr["avg_tat"], 24.8))
results.append(check("RR q=5 slide 6.37 avg WT", rr["avg_wt"], 16.8))

# ---- Contiguous allocation: Silberschatz exercise ----
blocks, procs = [100, 500, 200, 300, 600], [212, 417, 112, 426]
ff = ma.allocate(blocks, procs, "First Fit")
bf = ma.allocate(blocks, procs, "Best Fit")
wf = ma.allocate(blocks, procs, "Worst Fit")
results.append(check("First Fit blocks", [r["block"] for r in ff["rows"]], [2, 5, 2, None]))
results.append(check("Best Fit blocks", [r["block"] for r in bf["rows"]], [4, 2, 3, 5]))
results.append(check("Worst Fit blocks", [r["block"] for r in wf["rows"]], [5, 2, 5, None]))

# ---- Page replacement: Silberschatz reference string, 3 frames ----
refs = [7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2, 1, 2, 0, 1, 7, 0, 1]



results.append(check("FIFO faults", pr.fifo(refs, 3)["faults"], 15))
results.append(check("Optimal faults", pr.optimal(refs, 3)["faults"], 9))
results.append(check("LRU faults", pr.lru(refs, 3)["faults"], 12))
results.append(check("LRU hit ratio", pr.lru(refs, 3)["hit_ratio"], 0.4))
fifo4 = pr.fifo(refs, 3)["steps"][3]           # 4th reference (page 2) swaps out page 7
results.append(check("FIFO step 4 swap: out 7, in 2 at Frame 1", (fifo4["victim"], fifo4["page"],
fifo4["slot"]), (7, 2, 0)))

print("\n%d/%d tests passed" % (sum(results), len(results)))
