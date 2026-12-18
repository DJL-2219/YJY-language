"""Shortest walking path including pushes. Yield periodically for Tk."""
from collections import deque


def solve(board, state):
    width = board["width"]

    def index(point):
        return point["y"] * width + point["x"]

    floor = {y * width + x for y in range(1, board["height"] - 1)
             for x in range(1, width - 1)} - set(map(index, board["walls"]))
    goals = tuple(sorted(map(index, board["goals"])))
    start = index(state["player"]), tuple(sorted(map(index, state["boxes"])))
    queue = deque([start])
    parents = {start: None}
    visited = 0
    moves = (("w", -width), ("s", width), ("a", -1), ("d", 1))
    while queue:
        current = queue.popleft()
        player, boxes = current
        visited += 1
        if boxes == goals:
            path = []
            while current != start:
                current, key = parents[current]
                path.append(key)
            return "".join(reversed(path))
        if visited % 4000 == 0:
            yield visited
        for key, delta in moves:
            dest = player + delta
            if dest not in floor:
                continue
            updated = boxes
            if dest in boxes:
                beyond = dest + delta
                if beyond not in floor or beyond in boxes:
                    continue
                updated = tuple(sorted(beyond if b == dest else b for b in boxes))
            child = dest, updated
            if child not in parents:
                parents[child] = current, key
                queue.append(child)
    return None
