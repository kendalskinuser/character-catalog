"""Iterator pattern: depth-first walk over the text tree."""


class DepthFirstIterator:
    """Yields (node, depth) pairs in reading order without recursion."""

    def __init__(self, start) -> None:
        self._stack = [(start, 0)]

    def __iter__(self) -> "DepthFirstIterator":
        return self

    def __next__(self):
        if not self._stack:
            raise StopIteration
        node, depth = self._stack.pop()
        children = getattr(node, "children", ())
        self._stack += [(child, depth + 1) for child in reversed(children)]
        return node, depth
