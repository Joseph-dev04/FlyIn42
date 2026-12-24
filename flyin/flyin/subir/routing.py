import heapq
from collections import deque
from typing import Deque, Dict, List, Optional, Set, Tuple

from domain import Connection, NetworkGraph, Zone, ZoneType

LinkTurn = Tuple[Connection, int]


class Path:
    """Schedule of one drone.

    Attributes:
        steps: steps[t] is the zone occupied at the end of turn t, or None
            while the drone is on a connection to a restricted zone.
    """

    def __init__(self, steps: List[Optional[Zone]]) -> None:
        self.steps = steps


class Arc:
    """Directed arc of the flow network."""

    def __init__(self, head: int, capacity: int,
                 group: Optional[LinkTurn] = None) -> None:
        self.head = head
        self.capacity = capacity
        self.flow = 0
        self.group = group


class TimeExpandedNetwork:
    """One copy of the graph per turn; each unit of flow is one drone."""

    SOURCE = 0
    SINK = 1

    def __init__(self, graph: NetworkGraph, nb_drones: int) -> None:
        assert graph.start_hub is not None and graph.end_hub is not None
        self.graph = graph
        self.start = graph.start_hub
        self.end = graph.end_hub
        self.nb_drones = nb_drones
        self.arcs: List[Arc] = []
        self.out: List[List[int]] = [[], []]
        self.where: Dict[int, Tuple[Zone, int]] = {}
        self.entry: Dict[Tuple[str, int], int] = {}
        self.exit: Dict[Tuple[str, int], int] = {}
        self.used: Dict[LinkTurn, int] = {}
        self.turns = 0
        self._add_zones(0)
        self._add_arc(self.SOURCE, self.entry[self.start.name, 0], nb_drones)

    def _add_node(self, zone: Zone, turn: int) -> int:
        self.out.append([])
        node = len(self.out) - 1
        self.where[node] = (zone, turn)
        return node

    def _add_arc(self, tail: int, head: int, capacity: int,
                 group: Optional[LinkTurn] = None) -> None:
        self.out[tail].append(len(self.arcs))
        self.arcs.append(Arc(head, capacity, group))
        self.out[head].append(len(self.arcs))
        self.arcs.append(Arc(tail, 0))

    def _add_zones(self, turn: int) -> None:
        for zone in self.graph.zones.values():
            if zone.zone_type == ZoneType.BLOCKED:
                continue
            entry = self._add_node(zone, turn)
            leave = self._add_node(zone, turn)
            self.entry[zone.name, turn] = entry
            self.exit[zone.name, turn] = leave
            unlimited = zone in (self.start, self.end)
            capacity = self.nb_drones if unlimited else zone.max_drones
            self._add_arc(entry, leave, capacity)

    def add_turn(self) -> None:
        """Extend the network by one simulation turn."""
        self.turns += 1
        turn = self.turns
        self._add_zones(turn)
        zones = sorted(self.graph.zones.values(),
                       key=lambda z: z.zone_type != ZoneType.PRIORITY)
        for zone in zones:
            if zone.zone_type == ZoneType.BLOCKED:
                continue
            departure = turn - zone.get_movement_cost()
            if departure >= 0:
                for origin, conn in self.graph.adjacency_list[zone.name]:
                    if (origin.zone_type == ZoneType.BLOCKED
                            or origin == self.end):
                        continue
                    self._add_arc(
                        self.exit[origin.name, departure],
                        self.entry[zone.name, turn],
                        conn.max_link_capacity,
                        (conn, departure + 1))
            if zone != self.end:
                self._add_arc(self.exit[zone.name, turn - 1],
                              self.entry[zone.name, turn], self.nb_drones)
        self._add_arc(self.entry[self.end.name, turn], self.SINK,
                      self.nb_drones)

    def _residual(self, index: int) -> int:
        arc = self.arcs[index]
        free = arc.capacity - arc.flow
        if arc.group is not None:
            conn = arc.group[0]
            shared = conn.max_link_capacity - self.used.get(arc.group, 0)
            free = min(free, shared)
        return free

    def _search(self, banned: Set[int]) -> List[int]:
        parent: Dict[int, int] = {}
        queue: Deque[int] = deque([self.SOURCE])
        while queue:
            node = queue.popleft()
            for index in self.out[node]:
                head = self.arcs[index].head
                if (head == self.SOURCE or head in parent or index in banned
                        or self._residual(index) <= 0):
                    continue
                parent[head] = index
                if head == self.SINK:
                    path: List[int] = []
                    while head != self.SOURCE:
                        path.append(parent[head])
                        head = self.arcs[parent[head] ^ 1].head
                    return path
                queue.append(head)
        return []

    def augment(self) -> bool:
        banned: Set[int] = set()
        while True:
            path = self._search(banned)
            if not path:
                return False
            change: Dict[LinkTurn, int] = {}
            last: Dict[LinkTurn, int] = {}
            for index in path:
                group = self.arcs[index].group
                if group is not None:
                    change[group] = change.get(group, 0) + 1
                    last[group] = index
                reverse = self.arcs[index ^ 1].group
                if reverse is not None:
                    change[reverse] = change.get(reverse, 0) - 1
            over = [
                last[g] for g, delta in change.items()
                if delta > 0
                and self.used.get(g, 0) + delta > g[0].max_link_capacity
            ]
            if not over:
                break
            banned.update(over)
        for index in path:
            self.arcs[index].flow += 1
            self.arcs[index ^ 1].flow -= 1
        for group, delta in change.items():
            self.used[group] = self.used.get(group, 0) + delta
        return True

    def extract_paths(self) -> List[Path]:
        """Split the flow into one schedule per drone."""
        left = [max(0, arc.flow) for arc in self.arcs]
        paths: List[Path] = []
        for _ in range(self.nb_drones):
            steps: List[Optional[Zone]] = [self.start]
            node = self.SOURCE
            while node != self.SINK:
                index = next(i for i in self.out[node] if left[i] > 0)
                left[index] -= 1
                node = self.arcs[index].head
                if node == self.SINK:
                    break
                zone, turn = self.where[node]
                if turn >= len(steps):
                    steps.extend([None] * (turn - len(steps)))
                    steps.append(zone)
            paths.append(Path(steps))
        return paths


class Router:

    def __init__(self, graph: NetworkGraph) -> None:
        self.graph = graph

    def shortest_cost(self) -> Optional[int]:
        """Dijkstra cost from start to end, or None if unreachable."""
        assert self.graph.start_hub is not None
        assert self.graph.end_hub is not None
        start, end = self.graph.start_hub, self.graph.end_hub
        if ZoneType.BLOCKED in (start.zone_type, end.zone_type):
            return None
        queue: List[Tuple[int, str]] = [(0, start.name)]
        best: Dict[str, int] = {start.name: 0}
        while queue:
            cost, name = heapq.heappop(queue)
            if name == end.name:
                return cost
            for zone, _ in self.graph.adjacency_list[name]:
                if zone.zone_type == ZoneType.BLOCKED:
                    continue
                new_cost = cost + zone.get_movement_cost()
                if new_cost < best.get(zone.name, new_cost + 1):
                    best[zone.name] = new_cost
                    heapq.heappush(queue, (new_cost, zone.name))
        return None

    def assign_paths_to_drones(self, num_drones: int) -> Dict[int, Path]:
        """Return the schedule of each drone, keyed by drone id.

        Raises:
            ValueError: if the end zone cannot be reached.
        """
        shortest = self.shortest_cost()
        if shortest is None:
            raise ValueError("No valid path from 'start_hub' to 'end_hub'")
        network = TimeExpandedNetwork(self.graph, num_drones)
        delivered = 0
        while delivered < num_drones:
            if network.turns > shortest + num_drones:
                raise ValueError("Unable to schedule all the drones")
            network.add_turn()
            while delivered < num_drones and network.augment():
                delivered += 1
        paths = network.extract_paths()
        self._remove_detours(paths)
        paths.sort(key=self._order)
        return dict(enumerate(paths, start=1))

    @staticmethod
    def _order(path: Path) -> Tuple[int, int]:
        start = path.steps[0]
        departure = next(
            (t for t, z in enumerate(path.steps) if z != start), 0)
        return departure, len(path.steps)

    def _remove_detours(self, paths: List[Path]) -> None:
        """Replace round trips (a, b, a) by waiting when there is room."""
        usage: Dict[Tuple[str, int], int] = {}
        for path in paths:
            for turn, zone in enumerate(path.steps):
                if zone is not None:
                    key = (zone.name, turn)
                    usage[key] = usage.get(key, 0) + 1
        for path in paths:
            steps = path.steps
            for i in range(len(steps)):
                zone = steps[i]
                if zone is None:
                    continue
                j = max(k for k in range(i, len(steps)) if steps[k] == zone)
                between = range(i + 1, j)
                free = zone == self.graph.start_hub or all(
                    steps[t] == zone
                    or usage.get((zone.name, t), 0) < zone.max_drones
                    for t in between)
                if not free:
                    continue
                for t in between:
                    old = steps[t]
                    if old != zone:
                        if old is not None:
                            usage[old.name, t] -= 1
                        usage[zone.name, t] = usage.get((zone.name, t), 0) + 1
                        steps[t] = zone
