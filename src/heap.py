"""A small binary min-heap written by us.

Dijkstra (module B), the emergency queue (module D) and Huffman (module E)
all need a heap, and the heap is part of what we are testing, so we do not
use the heapq library. Items are tuples, the smallest tuple comes out first.
"""


class MinHeap:
    def __init__(self):
        self.a = []

    def __len__(self):
        return len(self.a)

    def push(self, item):
        a = self.a
        a.append(item)
        i = len(a) - 1
        # move the new item up while its parent is bigger
        while i > 0:
            p = (i - 1) // 2
            if a[p] <= item:
                break
            a[i] = a[p]
            i = p
        a[i] = item

    def peek(self):
        return self.a[0]

    def pop(self):
        a = self.a
        top = a[0]
        last = a.pop()
        n = len(a)
        if n:
            # put the last item at the root and move it down
            i = 0
            while True:
                c = 2 * i + 1
                if c >= n:
                    break
                if c + 1 < n and a[c + 1] < a[c]:
                    c += 1
                if a[c] >= last:
                    break
                a[i] = a[c]
                i = c
            a[i] = last
        return top
