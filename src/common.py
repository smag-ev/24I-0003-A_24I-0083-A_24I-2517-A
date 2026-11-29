"""Shared helpers: errors and a counting binary min-heap."""


class ValidationError(Exception):
    pass


class MinHeap:
    """Binary min-heap over comparable keys; counts comparisons and moves."""

    def __init__(self):
        self.a = []
        self.cmp = 0
        self.mov = 0

    def __len__(self):
        return len(self.a)

    def push(self, item):
        a = self.a
        a.append(item)
        i = len(a) - 1
        self.mov += 1
        while i > 0:
            p = (i - 1) >> 1
            self.cmp += 1
            if a[i] < a[p]:
                a[i], a[p] = a[p], a[i]
                self.mov += 2
                i = p
            else:
                break

    def pop(self):
        a = self.a
        if not a:
            raise IndexError("pop from empty heap")
        top = a[0]
        last = a.pop()
        self.mov += 1
        if a:
            a[0] = last
            self.mov += 1
            i, n = 0, len(a)
            while True:
                l, r, m = 2 * i + 1, 2 * i + 2, i
                if l < n:
                    self.cmp += 1
                    if a[l] < a[m]:
                        m = l
                if r < n:
                    self.cmp += 1
                    if a[r] < a[m]:
                        m = r
                if m == i:
                    break
                a[i], a[m] = a[m], a[i]
                self.mov += 2
                i = m
        return top
