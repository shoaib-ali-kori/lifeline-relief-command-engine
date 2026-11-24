"""Module D: emergency queue.

One alarm is answered per tick: the most urgent one among the alarms that
have already arrived (priority 10 is the most urgent; equal priority ->
the smaller alarm_id, which is the one that came first).

Primary: binary heap. Baselines: scan the whole waiting list every tick,
and a bucket queue with one list per priority level.
"""
from src.heap import MinHeap


def _finish(order, arrive, prio, backlog_max):
    waits = [t - arrive[a] for a, t in order]
    return {
        "order": order,
        "max_backlog": backlog_max,
        "mean_wait": sum(waits) / len(waits) if waits else 0.0,
        "max_wait": max(waits) if waits else 0,
        "last_tick": order[-1][1] if order else 0,
    }


def _setup(alarms):
    alarms = sorted(alarms, key=lambda a: (a[1], a[0]))    # by tick, then id
    arrive = {a[0]: a[1] for a in alarms}
    prio = {a[0]: a[2] for a in alarms}
    return alarms, arrive, prio


def release_heap(alarms):
    alarms, arrive, prio = _setup(alarms)
    m = len(alarms)
    heap = MinHeap()
    order = []
    i = 0
    tick = 0
    backlog_max = 0
    while len(order) < m:
        if len(heap) == 0 and i < m and alarms[i][1] > tick:
            tick = alarms[i][1]               # nothing waiting, jump ahead
        while i < m and alarms[i][1] <= tick:
            heap.push((-alarms[i][2], alarms[i][0]))
            i += 1
        if len(heap) > backlog_max:
            backlog_max = len(heap)
        neg_p, aid = heap.pop()
        order.append((aid, tick))
        tick += 1
    return _finish(order, arrive, prio, backlog_max)


def release_scan(alarms):
    alarms, arrive, prio = _setup(alarms)
    m = len(alarms)
    waiting = []
    order = []
    i = 0
    tick = 0
    backlog_max = 0
    while len(order) < m:
        if not waiting and i < m and alarms[i][1] > tick:
            tick = alarms[i][1]
        while i < m and alarms[i][1] <= tick:
            waiting.append(alarms[i][0])
            i += 1
        if len(waiting) > backlog_max:
            backlog_max = len(waiting)
        # look at every waiting alarm to find the best one
        best = 0
        for k in range(1, len(waiting)):
            a, b = waiting[k], waiting[best]
            if prio[a] > prio[b] or (prio[a] == prio[b] and a < b):
                best = k
        aid = waiting.pop(best)
        order.append((aid, tick))
        tick += 1
    return _finish(order, arrive, prio, backlog_max)


def release_buckets(alarms):
    alarms, arrive, prio = _setup(alarms)
    m = len(alarms)
    buckets = [[] for _ in range(11)]      # index = priority 1..10
    heads = [0] * 11
    order = []
    i = 0
    tick = 0
    waiting = 0
    backlog_max = 0
    while len(order) < m:
        if waiting == 0 and i < m and alarms[i][1] > tick:
            tick = alarms[i][1]
        while i < m and alarms[i][1] <= tick:
            # alarms come in id order inside one priority, so each bucket
            # is already sorted by alarm_id
            buckets[alarms[i][2]].append(alarms[i][0])
            waiting += 1
            i += 1
        if waiting > backlog_max:
            backlog_max = waiting
        for p in range(10, 0, -1):
            if heads[p] < len(buckets[p]):
                aid = buckets[p][heads[p]]
                heads[p] += 1
                break
        waiting -= 1
        order.append((aid, tick))
        tick += 1
    return _finish(order, arrive, prio, backlog_max)


def answer_alarms(incidents):
    """Engine entry point. incidents = rows (alarm_id, tick, priority)."""
    res = release_heap(incidents)
    # mean wait for the most urgent group (priority 8 to 10) and the rest
    prio = {a[0]: a[2] for a in incidents}
    arrive = {a[0]: a[1] for a in incidents}
    hi = [t - arrive[a] for a, t in res["order"] if prio[a] >= 8]
    lo = [t - arrive[a] for a, t in res["order"] if prio[a] < 8]
    res["mean_wait_urgent"] = sum(hi) / len(hi) if hi else 0.0
    res["mean_wait_other"] = sum(lo) / len(lo) if lo else 0.0
    return res
