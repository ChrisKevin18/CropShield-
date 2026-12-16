from collections import defaultdict
from hashlib import sha256


class HashIndex:
    """BK-tree for Hamming-distance queries over perceptual image hashes."""

    def __init__(self):
        self.root = None

    def add(self, hash_value, item):
        branch = [hash_value, [item], {}]
        if self.root is None:
            self.root = branch
            return
        node = self.root
        while True:
            distance = (hash_value ^ node[0]).bit_count()
            if distance == 0:
                node[1].append(item)
                return
            if distance not in node[2]:
                node[2][distance] = branch
                return
            node = node[2][distance]

    def find(self, hash_value, radius):
        nodes = [self.root] if self.root else []
        while nodes:
            key, items, children = nodes.pop()
            distance = (hash_value ^ key).bit_count()
            if distance <= radius:
                yield from items
            nodes.extend(node for edge, node in children.items() if abs(distance - edge) <= radius)


def duplicate_groups(rows, radius):
    parents = list(range(len(rows)))
    exact = defaultdict(list)
    index = HashIndex()
    indexed_hashes = set()

    def root(i):
        while parents[i] != i:
            parents[i] = parents[parents[i]]
            i = parents[i]
        return i

    for i, row in enumerate(rows):
        value = int(row["phash"], 16)
        for j in index.find(value, radius):
            parents[root(j)] = root(i)
        matches = exact[row["sha256"]]
        if matches:
            parents[root(matches[0])] = root(i)
        matches.append(i)
        if value not in indexed_hashes:
            index.add(value, i)
            indexed_hashes.add(value)

    clusters = defaultdict(list)
    for i in range(len(rows)):
        clusters[root(i)].append(i)
    for members in clusters.values():
        digest = sha256("".join(sorted({rows[i]["sha256"] for i in members})).encode()).hexdigest()
        for i in members:
            rows[i]["group"] = digest
    return [members for members in exact.values() if len(members) > 1], [
        members for members in clusters.values() if len({rows[i]["sha256"] for i in members}) > 1
    ]
