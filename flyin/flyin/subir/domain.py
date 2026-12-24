from enum import Enum
from typing import Dict, List, Optional, Tuple


class ZoneType(Enum):
    """Kinds of zone."""

    NORMAL = "normal"
    BLOCKED = "blocked"
    RESTRICTED = "restricted"
    PRIORITY = "priority"


class Zone:
    """A node of the network."""

    def __init__(
        self,
        name: str,
        x: int,
        y: int,
        zone_type: ZoneType = ZoneType.NORMAL,
        max_drones: int = 1,
        color: Optional[str] = None,
        has_explicit_max_drones: bool = False,
    ) -> None:
        self.name = name
        self.x = x
        self.y = y
        self.zone_type = zone_type
        self.max_drones = max_drones
        self.color = color
        self.has_explicit_max_drones = has_explicit_max_drones

    def get_movement_cost(self) -> int:
        """Turns needed to enter this zone."""
        return 2 if self.zone_type == ZoneType.RESTRICTED else 1


class Connection:
    """A bidirectional link between two zones."""

    def __init__(self, zone1: Zone, zone2: Zone,
                 max_link_capacity: int = 1) -> None:
        self.zone1 = zone1
        self.zone2 = zone2
        self.max_link_capacity = max_link_capacity


class NetworkGraph:
    """Zones, connections and adjacency list."""

    def __init__(self) -> None:
        self.zones: Dict[str, Zone] = {}
        self.connections: List[Connection] = []
        self.adjacency_list: Dict[str, List[Tuple[Zone, Connection]]] = {}
        self.start_hub: Optional[Zone] = None
        self.end_hub: Optional[Zone] = None

    def add_zone(self, zone: Zone) -> None:
        """Add a zone to the graph."""
        self.zones[zone.name] = zone
        self.adjacency_list[zone.name] = []

    def add_connection(self, zone1_name: str, zone2_name: str,
                       max_link_capacity: int = 1) -> None:
        """Link two existing zones."""
        first = self.zones[zone1_name]
        second = self.zones[zone2_name]
        connection = Connection(first, second, max_link_capacity)
        self.connections.append(connection)
        self.adjacency_list[first.name].append((second, connection))
        self.adjacency_list[second.name].append((first, connection))
