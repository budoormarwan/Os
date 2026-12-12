"""
-------------------
Page replacement algorithms for the OS Simulator project.

    * FIFO    - replace the page that has been in memory the longest
    * Optimal - replace the page that will not be used for the longest time
    * LRU     - replace the page that has not been used for the longest time

Each algorithm returns:
    {
        "name":    algorithm name,
        "steps":   [ {page, frames (list, None = empty), fault (bool),
                      victim (page swapped OUT, None if a free frame was used),
                      slot (frame index the new page was swapped IN to, None on a hit)}, ... ],
        "faults": number of page faults (misses),
        "hits":    number of hits,
        "hit_ratio", "miss_ratio": values between 0 and 1
    }
"""



def _result(name, steps, n_refs):
    faults = sum(1 for s in steps if s["fault"])
    hits = n_refs - faults
    return {
        "name": name,
        "steps": steps,
        "faults": faults,
        "hits": hits,
        "hit_ratio": hits / n_refs if n_refs else 0.0,
        "miss_ratio": faults / n_refs if n_refs else 0.0,
    }



def fifo(refs, n_frames):
    frames = [None] * n_frames
    pointer = 0                         # frame holding the oldest page
    steps = []
    for page in refs:
        victim = slot = None
        if page in frames:
            fault = False
        else:
            fault = True
            slot = pointer
            victim = frames[pointer]
            frames[pointer] = page
            pointer = (pointer + 1) % n_frames
        steps.append({"page": page, "frames": list(frames), "fault": fault, "victim": victim, "slot":
slot})
    return _result("FIFO", steps, len(refs))



def optimal(refs, n_frames):
    frames = [None] * n_frames
    steps = []
    for i, page in enumerate(refs):
        victim = slot = None
        if page in frames:
            fault = False
        else:
            fault = True
            if None in frames:                       # a free frame exists
                slot = frames.index(None)
            else:
                # distance to the next use of every resident page
                future = refs[i + 1:]

                def next_use(p):
                    return future.index(p) if p in future else float("inf")
                slot = max(range(n_frames), key=lambda k: (next_use(frames[k]), -k))
                victim = frames[slot]
            frames[slot] = page
        steps.append({"page": page, "frames": list(frames), "fault": fault, "victim": victim, "slot":
slot})
    return _result("Optimal", steps, len(refs))



def lru(refs, n_frames):
    frames = [None] * n_frames
    last_used = {}                       # page -> time of its most recent reference
    steps = []
    for t, page in enumerate(refs):
        victim = slot = None
        if page in frames:
            fault = False



        else:
            fault = True
            if None in frames:
                slot = frames.index(None)
            else:
                slot = min(range(n_frames), key=lambda k: last_used[frames[k]])
                victim = frames[slot]
            frames[slot] = page
        last_used[page] = t
        steps.append({"page": page, "frames": list(frames), "fault": fault, "victim": victim, "slot":
slot})
    return _result("LRU", steps, len(refs))



def run_all(refs, n_frames):
    """Run the three algorithms on the same input (requirement: show all at once)."""
    return [fifo(refs, n_frames), optimal(refs, n_frames), lru(refs, n_frames)]
