"""
--------------------
Contiguous memory allocation techniques for the OS Simulator project.

    * First Fit - allocate the FIRST hole that is big enough
    * Best Fit - allocate the SMALLEST hole that is big enough
    * Worst Fit - allocate the LARGEST hole

Model (same as the textbook, Silberschatz Ch. 8):
    Memory is made of free blocks (partitions) laid out one after the other,
    starting at address 0. When a process is placed in a block, it takes a
    contiguous segment at the start of the block's remaining hole and the rest
    of the block stays free (a smaller hole) for later processes. Processes are
    served in the order they request memory. If no hole is big enough the
    process must wait (it is "Not Allocated").
"""



class Block:
    def __init__(self, number, start, size):
        self.number = number      # block number shown to the user (1, 2, ...)
        self.start = start        # starting address of the block
        self.size = size          # original block size
        self.used = 0             # memory already given to processes
        self.allocations = []     # [(process_name, start_address, size), ...]

    @property
    def hole(self):
        """Size of the free hole left in this block."""
        return self.size - self.used

    def allocate(self, name, size):
        addr = self.start + self.used
        self.allocations.append((name, addr, size))
        self.used += size
        return addr



def _choose(blocks, size, strategy):
    """Return the block selected by the strategy, or None if nothing fits."""
    candidates = [b for b in blocks if b.hole >= size]
    if not candidates:
        return None
    if strategy == "First Fit":
        return candidates[0]                                  # lowest address
    if strategy == "Best Fit":
        return min(candidates, key=lambda b: (b.hole, b.start))   # smallest hole
    if strategy == "Worst Fit":
        return max(candidates, key=lambda b: (b.hole, -b.start)) # largest hole
    raise ValueError("Unknown strategy: %s" % strategy)



def allocate(block_sizes, process_sizes, strategy):
    """Run one allocation strategy.

    Returns a dict:
        name, blocks (list of Block), rows (one per process), summary numbers
    """
    blocks, addr = [], 0



    for i, s in enumerate(block_sizes):
        blocks.append(Block(i + 1, addr, s))
        addr += s

    rows = []
    for i, psize in enumerate(process_sizes):
        name = "P%d" % (i + 1)
        b = _choose(blocks, psize, strategy)
        if b is None:
            rows.append({"process": name, "size": psize, "block": None,
                          "block_size": None, "address": None,
                          "hole_before": None, "hole_after": None})
            continue
        before = b.hole
        a = b.allocate(name, psize)
        rows.append({"process": name, "size": psize, "block": b.number,
                      "block_size": b.size, "address": (a, a + psize - 1),
                      "hole_before": before, "hole_after": b.hole})

    allocated = [r for r in rows if r["block"] is not None]
    total_mem = sum(block_sizes)
    used = sum(r["size"] for r in allocated)
    free = total_mem - used
    waiting = [r for r in rows if r["block"] is None]
    largest_hole = max((b.hole for b in blocks), default=0)
    # External fragmentation: free memory exists, but it is split into holes
    # that are each too small for a waiting process.
    ext_frag = free if waiting and any(r["size"] <= free for r in waiting) else 0
    return {
        "name": strategy,
        "blocks": blocks,
        "rows": rows,
        "total": total_mem,
        "used": used,
        "free": free,
        "allocated_count": len(allocated),
        "waiting_count": len(waiting),
        "largest_hole": largest_hole,
        "utilization": (100.0 * used / total_mem) if total_mem else 0.0,
        "external_fragmentation": ext_frag,
    }



STRATEGIES = ["First Fit", "Best Fit", "Worst Fit"]
