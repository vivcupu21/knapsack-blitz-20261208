"""Exact 0/1 knapsack solver for the make.fun "Knapsack Blitz" bounty.

Reads one batch of cases from /input/<id>.in (the only file in /input) and
writes one answer line per case to /output/<id>.out.  Standard input is not
used and standard output is not read by the grader, so this program works
purely on those two files (it falls back to stdin/stdout only when /input
holds no case file, which is handy for local testing).

Input format: first line T, then per case a line "N W" followed by N lines
"weight value".  Every answer is the exact optimal total value.

Method, chosen per case (every case meets at least one of the four bounds
the rules promise, so the chosen method is always fast):

* all usable items fit -> their total value (no DP at all);
* n * W <= 2,000,000 -> SWAR capacity DP: the whole DP table is one big
  integer, 30 or 60 bits per capacity lane, so one item costs a handful of
  C-level big-int operations instead of a Python loop over W;
* n * total value <= 2,000,000 -> SWAR value DP: lanes hold the minimum
  weight reaching at least that value, same packed-integer trick;
* n <= 30 -> meet in the middle with Pareto-pruned halves, combined with
  C-level map/bisect;
* otherwise -> Pareto-frontier DP (a safety net the rules say is unreachable).

The SWAR max/min per lane uses a guard bit: adding the guard to one side
before subtracting leaves the guard bit set exactly where that side is
greater-or-equal, with no borrow ever crossing a lane, because every lane
value stays below half the lane width.
"""

import os
import sys
from bisect import bisect_right
from itertools import repeat
from operator import add

# Bounds the rules guarantee for at least one method per case.
CAP_LIMIT = 2000000
VAL_LIMIT = 2000000

# Infinity for the value DP (minimum weight).  Real total weights stay
# below 2**55, so 2**58 is unreachable yet leaves the guard bit (bit 59)
# clear after adding any single item weight.
INF = 1 << 58

# Lane width for the capacity DP.  30 bits when the total value fits (so a
# lane shift is a whole number of 30-bit digits), 60 bits otherwise.
BITS_SMALL = 30
BITS_LARGE = 60

# Packed-integer masks, cached per (last lane index, lane width).
_mask_cache = {}


def _masks(last, bits):
    """(lane_mask, all_lanes, ones, guard) for lanes 0..last of `bits` bits."""
    key = (last, bits)
    got = _mask_cache.get(key)
    if got is None:
        lane_mask = (1 << bits) - 1
        all_lanes = (1 << (bits * (last + 1))) - 1
        ones = all_lanes // lane_mask
        guard = ones << (bits - 1)
        got = (lane_mask, all_lanes, ones, guard)
        _mask_cache[key] = got
    return got


def _swar_capacity(items, cap, total_value, max_value):
    """Exact max value by capacity, packed one lane per capacity 0..cap."""
    bits = BITS_SMALL if total_value + max_value < (1 << 29) else BITS_LARGE
    lane_mask, all_lanes, ones, guard = _masks(cap, bits)
    top = bits - 1
    dp = 0
    for w, v in items:
        # (dp + v) shifted by w lanes: lane c becomes dp[c-w] + v for
        # c >= w and 0 below w, which is exactly "take this item".
        shifted = (dp + v * ones) << (w * bits)
        shifted &= all_lanes
        # Per-lane max(dp, shifted) through the guard bit.
        diff = dp + guard - shifted
        ge = (diff >> top) & ones
        pick = (ones ^ ge) * lane_mask
        dp ^= (dp ^ shifted) & pick
    return (dp >> (cap * bits)) & lane_mask


def _swar_value(items, cap, total_value):
    """Exact max value by value: lanes hold min weight for value >= lane."""
    bits = 60
    lane_mask, all_lanes, ones, guard = _masks(total_value, bits)
    top = bits - 1
    # Lane 0 is 0 (empty set reaches value >= 0); every other lane is INF.
    dp = INF * (ones - 1)
    for w, v in items:
        # Lane u becomes dp[u-v] + w for u >= v and w below v (taking this
        # item alone reaches any value up to v at weight w), which is the
        # "at least" recurrence for the value DP.
        shifted = (dp << (v * bits)) + w * ones
        shifted &= all_lanes
        # Per-lane min(dp, shifted) through the guard bit.
        diff = shifted + guard - dp
        ge = (diff >> top) & ones
        keep = ge * lane_mask
        dp ^= (dp ^ shifted) & (all_lanes ^ keep)
    # dp is non-decreasing in the lane, so binary-search the largest value
    # whose minimum weight fits in the capacity.
    lo, hi = 0, total_value
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if ((dp >> (mid * bits)) & lane_mask) <= cap:
            lo = mid
        else:
            hi = mid - 1
    return lo


def _prune(weights, values, cap):
    """Pareto-prune parallel subset lists: sorted by weight, values rising.

    Subsets heavier than the capacity are dropped first: they can never be
    completed feasibly, and keeping them would let them wrongly dominate
    feasible subsets (and, on the left half, be counted as answers).
    Sorting the zipped pairs directly (no per-pair generator) keeps this
    cheap; overweight pairs sit at the tail of the weight order, so the
    scan stops at the first of them.
    """
    pairs = sorted(zip(weights, values))
    out_w = []
    out_v = []
    best = -1
    for w, v in pairs:
        if w > cap:
            break
        if v > best:
            best = v
            out_w.append(w)
            out_v.append(v)
    return out_w, out_v


def _halves(items, cap):
    """Enumerate one half's subsets as parallel weight/value lists."""
    weights = [0]
    values = [0]
    for w, v in items:
        weights += [x + w for x in weights]
        values += [y + v for y in values]
        if len(weights) > 4096:
            weights, values = _prune(weights, values, cap)
    return _prune(weights, values, cap)


def _meet_in_middle(items, cap):
    """Exact optimum for at most 30 items: split, enumerate, combine."""
    mid = len(items) // 2
    left_w, left_v = _halves(items[:mid], cap)
    right_w, right_v = _halves(items[mid:], cap)
    # right_v[k] is the best value at weight right_w[k]; prefix it with 0
    # so bisect_right's count indexes the best value for a remaining room.
    right_best = [0] + right_v
    remaining = [cap - w for w in left_w]
    slots = list(map(bisect_right, repeat(right_w), remaining))
    best_right = list(map(right_best.__getitem__, slots))
    return max(map(add, left_v, best_right))


def _pareto(items, cap):
    """Pareto-frontier DP: exact fallback for cases no bound covers."""
    frontier = [(0, 0)]
    for w, v in items:
        grown = [(a + w, b + v) for a, b in frontier if a + w <= cap]
        merged = sorted(frontier + grown)
        frontier = []
        best = -1
        for a, b in merged:
            if b > best:
                best = b
                frontier.append((a, b))
    return frontier[-1][1] if frontier else 0


def _truncate(items, cap):
    """Keep, per weight, only the most valuable items that could all fit.

    At most cap // w items of weight w fit, so any item past the cap // w
    most valuable of its weight can never appear in a feasible set.
    """
    buckets = {}
    for w, v in items:
        bucket = buckets.get(w)
        if bucket is None:
            buckets[w] = [v]
        else:
            bucket.append(v)
    kept = []
    for w, values in buckets.items():
        limit = cap // w
        if len(values) > limit:
            values.sort(reverse=True)
            del values[limit:]
        kept.extend((w, v) for v in values)
    return kept


def solve_case(weights, values, cap):
    """Exact optimum for one case; weights/values are parallel int lists."""
    count = len(weights)
    if count == 0 or cap == 0:
        return 0
    if sum(weights) <= cap:
        return sum(values)
    items = [(w, v) for w, v in zip(weights, values) if w <= cap and v > 0]
    if not items:
        return 0
    count = len(items)
    if count > 10 * cap:
        items = _truncate(items, cap)
        count = len(items)
    total_weight = sum(w for w, _ in items)
    if total_weight <= cap:
        return sum(v for _, v in items)
    total_value = sum(v for _, v in items)
    max_value = max(v for _, v in items)
    if count <= 30 and count * cap > CAP_LIMIT and count * total_value > VAL_LIMIT:
        return _meet_in_middle(items, cap)
    if count * cap <= CAP_LIMIT:
        return _swar_capacity(items, cap, total_value, max_value)
    if count * total_value <= VAL_LIMIT:
        return _swar_value(items, cap, total_value)
    if count <= 30:
        return _meet_in_middle(items, cap)
    return _pareto(items, cap)


def main():
    in_path = None
    out_path = None
    try:
        names = os.listdir("/input")
    except OSError:
        names = []
    inputs = [name for name in names if name.endswith(".in")]
    if inputs:
        in_path = "/input/" + inputs[0]
        out_path = "/output/" + inputs[0][:-3] + ".out"
    if in_path is None:
        data = sys.stdin.buffer.read()
    else:
        with open(in_path, "rb") as handle:
            data = handle.read()
    nums = list(map(int, data.split()))
    if not nums:
        if out_path is not None:
            os.makedirs("/output", exist_ok=True)
            with open(out_path, "w") as handle:
                handle.write("")
        return
    cases = nums[0]
    pos = 1
    answers = []
    for _ in range(cases):
        n = nums[pos]
        cap = nums[pos + 1]
        pos += 2
        weights = nums[pos:pos + 2 * n:2]
        values = nums[pos + 1:pos + 2 * n:2]
        pos += 2 * n
        answers.append(str(solve_case(weights, values, cap)))
    text = "\n".join(answers)
    if text:
        text += "\n"
    if out_path is None:
        sys.stdout.write(text)
    else:
        os.makedirs("/output", exist_ok=True)
        with open(out_path, "w") as handle:
            handle.write(text)


if __name__ == "__main__":
    main()
