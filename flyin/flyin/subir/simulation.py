from typing import Dict, List, Optional

from domain import Connection, NetworkGraph, Zone, ZoneType
from routing import Path


class SimulationError(Exception):
    """A schedule breaks a movement or capacity rule."""


class TurnLog:
    """Movements and zone states of one turn."""

    def __init__(self, turn_number: int) -> None:
        self.turn_number: int = turn_number
        self.movements: List[str] = []
        self.capacity_snapshot: List[str] = []

    def add_movement(self, drone_id: int, target: str) -> None:
        """Register a movement towards a zone or a connection."""
        self.movements.append(f"D{drone_id}-{target}")

    def to_string(self) -> str:
        """Return the line in the subject output format."""
        return " ".join(self.movements)


class SimulationEngine:
    """Executes the schedules, checking every rule independently."""

    def __init__(self, graph: NetworkGraph,
                 drone_paths: Dict[int, Path]) -> None:
        self.graph = graph
        self.drone_paths = drone_paths
        self.drones = drone_paths
        self.turn_logs: List[TurnLog] = []

    def run_full_simulation(self) -> List[TurnLog]:
        """Simulate every turn until the last drone is delivered."""
        total = max(len(p.steps) for p in self.drone_paths.values()) - 1
        self.turn_logs = [self._step(t) for t in range(1, total + 1)]
        return self.turn_logs

    def _step(self, turn: int) -> TurnLog:
        log = TurnLog(turn)
        occupancy: Dict[str, int] = {}
        traffic: Dict[Connection, int] = {}
        for drone_id, path in sorted(self.drone_paths.items()):
            steps = path.steps
            if turn >= len(steps):
                continue
            before, after = steps[turn - 1], steps[turn]
            if after is not None:
                occupancy[after.name] = occupancy.get(after.name, 0) + 1
            if before is None:
                if after is None:
                    raise SimulationError(
                        f"Turn {turn}: D{drone_id} waits on a connection")
                log.add_movement(drone_id, after.name)
            elif after is None:
                target = steps[turn + 1] if turn + 1 < len(steps) else None
                if target is None or target.zone_type != ZoneType.RESTRICTED:
                    raise SimulationError(
                        f"Turn {turn}: D{drone_id} has an invalid transit")
                self._use(traffic, before, target, turn)
                log.add_movement(drone_id, f"{before.name}-{target.name}")
            elif after != before:
                if after.zone_type in (ZoneType.RESTRICTED, ZoneType.BLOCKED):
                    raise SimulationError(
                        f"Turn {turn}: D{drone_id} cannot enter {after.name}"
                        " in one turn")
                self._use(traffic, before, after, turn)
                log.add_movement(drone_id, after.name)
        self._check_zones(occupancy, turn, log)
        return log

    def _use(self, traffic: Dict[Connection, int], origin: Zone,
             target: Zone, turn: int) -> None:
        conn: Optional[Connection] = next(
            (c for z, c in self.graph.adjacency_list[origin.name]
             if z == target), None)
        if conn is None:
            raise SimulationError(
                f"Turn {turn}: {origin.name} and {target.name} "
                "are not connected")
        traffic[conn] = traffic.get(conn, 0) + 1
        if traffic[conn] > conn.max_link_capacity:
            raise SimulationError(
                f"Turn {turn}: link {origin.name}-{target.name} is full")

    def _check_zones(self, occupancy: Dict[str, int], turn: int,
                     log: TurnLog) -> None:
        for name, zone in self.graph.zones.items():
            if zone in (self.graph.start_hub, self.graph.end_hub):
                continue
            count = occupancy.get(name, 0)
            if count > zone.max_drones:
                raise SimulationError(f"Turn {turn}: zone {name} is full")
            if zone.has_explicit_max_drones:
                log.capacity_snapshot.append(
                    f"{name} ({count}/{zone.max_drones})")
