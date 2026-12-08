"""Exact 0/1 knapsack solver -- make.fun "0/1 Knapsack Blitz: Fastest Solver Wins".

Reads the batch from /input/<id>.in, writes one optimal total value per case
to /output/<id>.out. Python 3.13, standard library only, no network.

Every case meets at least one of four bounds, so per case the cheapest exact
method is picked:
  (1) n*W <= 2,000,000            -> DP over capacities
  (2) n * total_value <= 2,000,000 -> DP over values
  (3) n <= 30                      -> meet-in-the-middle
  (4) total weight <= W            -> sum of all values
(n counts usable items: weight <= W, value > 0.)

Speed notes: whole-file parse with map(int, split); both DPs run their inner
loop as tight list comprehensions over list slices (benchmarked fastest here); same-weight items are
grouped (keep the top floor(W/w) values per weight -- exact, a solution can
hold at most that many of one weight) which collapses e.g. 20,000 items at
W=60 to under 300; meet-in-the-middle prunes subsets heavier than W while
generating.
"""

import os
from bisect import bisect_right

INF = 1 << 62


def cap_dp(items, W):
    """DP over capacities. dp[c] = max value with total weight <= c.

    Inner loop as two tight list comprehensions (add, then elementwise max);
    the slices are copies, so the recurrence reads the previous item's dp
    (0/1 semantics). Benchmarked ~1.8x faster than map(max, ...) here.
    """
    dp = [0] * (W + 1)
    for w, v in items:
        seg = [x + v for x in dp[:W - w + 1]]
        dp[w:] = [a if a > b else b for a, b in zip(dp[w:], seg)]
    return dp[W]


def value_dp(items, W, total_v):
    """DP over values. dp[v] = min weight achieving exactly value v."""
    dp = [INF] * (total_v + 1)
    dp[0] = 0
    for w, v in items:
        seg = [x + w for x in dp[:total_v - v + 1]]
        dp[v:] = [a if a < b else b for a, b in zip(dp[v:], seg)]
    for v in range(total_v, -1, -1):
        if dp[v] <= W:
            return v
    return 0


def meet_in_the_middle(items, W):
    """Meet-in-the-middle for small n. Subsets heavier than W are pruned."""
    n = len(items)
    half = n // 2
    left = items[:half]
    right = items[half:]

    sums = [(0, 0)]
    for w, v in left:
        sums += [(sw + w, sv + v) for sw, sv in sums if sw + w <= W]
    sums.sort()
    ws = []
    best = []
    mv = -1
    for w, v in sums:
        if v > mv:
            mv = v
            ws.append(w)
            best.append(v)

    sums_r = [(0, 0)]
    for w, v in right:
        sums_r += [(sw + w, sv + v) for sw, sv in sums_r if sw + w <= W]
    ans = 0
    for w, v in sums_r:
        i = bisect_right(ws, W - w) - 1
        if i >= 0:
            tot = v + best[i]
            if tot > ans:
                ans = tot
    return ans


def frontier_dp(items, W):
    """Pareto-frontier DP. Fallback only -- the four bounds guarantee one of
    the fast methods applies, but this stays exact if they ever do not."""
    front = [(0, 0)]
    for w, v in items:
        cand = [(fw + w, fv + v) for fw, fv in front if fw + w <= W]
        merged = sorted(front + cand)
        pruned = []
        mv = -1
        for mw, mval in merged:
            if mval > mv:
                mv = mval
                pruned.append((mw, mval))
        front = pruned
    return front[-1][1] if front else 0


def group_same_weight(items, W):
    """Keep, per weight w, only the top floor(W/w) values.

    Exact: no feasible set holds more than floor(W/w) items of weight w, and
    swapping a dropped lower-value item for a kept higher-value one of the
    same weight never hurts. Items arrive sorted by (weight, value)."""
    grouped = []
    n = len(items)
    j = 0
    while j < n:
        w = items[j][0]
        k = j + 1
        while k < n and items[k][0] == w:
            k += 1
        keep = W // w
        if k - j > keep:
            grouped.extend(items[k - keep:k])
        else:
            grouped.extend(items[j:k])
        j = k
    return grouped


def solve_case(items, W):
    """items: usable items only (weight <= W, value > 0)."""
    n = len(items)
    if n == 0 or W == 0:
        return 0
    total_w = 0
    total_v = 0
    for w, v in items:
        total_w += w
        total_v += v
    if total_w <= W:
        return total_v
    if n > 200:
        items.sort()
        items = group_same_weight(items, W)
        n = len(items)
        total_w = 0
        total_v = 0
        for w, v in items:
            total_w += w
            total_v += v
        if total_w <= W:
            return total_v

    cap_cost = n * W if n * W <= 2000000 else None
    val_cost = n * total_v if n * total_v <= 2000000 else None
    # MITM builds ~2**(n/2+1) subset tuples (Python-level) plus a sort;
    # weight it ~4x a C-level DP cell so the comparison is honest.
    mitm_cost = (1 << (n // 2 + 2)) * 4 if n <= 34 else None

    if mitm_cost is not None and (cap_cost is None or mitm_cost < cap_cost) \
            and (val_cost is None or mitm_cost < val_cost):
        return meet_in_the_middle(items, W)
    if val_cost is not None and (cap_cost is None or val_cost < cap_cost):
        return value_dp(items, W, total_v)
    if cap_cost is not None:
        return cap_dp(items, W)
    return frontier_dp(items, W)


def main():
    names = os.listdir('/input')
    name = names[0]
    in_path = os.path.join('/input', name)
    out_name = name[:-3] + '.out' if name.endswith('.in') else name + '.out'
    out_path = os.path.join('/output', out_name)

    with open(in_path, 'rb') as f:
        data = f.read()
    nums = list(map(int, data.split()))
    if not nums:
        with open(out_path, 'w') as f:
            f.write('')
        return
    t = nums[0]
    i = 1
    answers = []
    for _ in range(t):
        n = nums[i]
        W = nums[i + 1]
        i += 2
        items = []
        ap = items.append
        for _ in range(n):
            w = nums[i]
            v = nums[i + 1]
            i += 2
            if w <= W and v > 0:
                ap((w, v))
        answers.append(solve_case(items, W))

    with open(out_path, 'w') as f:
        f.write('\n'.join(map(str, answers)) + '\n')


if __name__ == '__main__':
    main()
