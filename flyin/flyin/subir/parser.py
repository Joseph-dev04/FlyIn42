import re
from typing import Dict, Set, Tuple

from domain import NetworkGraph, Zone, ZoneType


class ParsingError(Exception):
    """Invalid map file."""

    def __init__(self, line_number: int, message: str) -> None:
        super().__init__(f"Parsing error on line {line_number}: {message}")
        self.line_number = line_number


class MapParser:
    """Builds a NetworkGraph from a map file."""

    LINE_PATTERN = re.compile(r"^([a-zA-Z0-9_]+):\s*(.+)$")
    BLOCK_PATTERN = re.compile(r"^([^\[\]]*)(?:\[([^\[\]]*)\])?$")
    ZONE_KEYS = {"zone", "color", "max_drones"}
    LINK_KEYS = {"max_link_capacity"}

    def __init__(self) -> None:
        self.graph = NetworkGraph()
        self.nb_drones = 0
        self._connections: Set[Tuple[str, str]] = set()

    def parse_file(self, file_path: str) -> Tuple[NetworkGraph, int]:
        """Parse a map and return the graph and the number of drones.

        Raises:
            ParsingError: on invalid content.
            OSError: if the file cannot be read.
        """
        number = 0
        with open(file_path, "r", encoding="utf-8") as file:
            for number, raw_line in enumerate(file, start=1):
                line = raw_line.split("#")[0].strip()
                if line:
                    self._parse_line(line, number)
        if self.nb_drones == 0:
            raise ParsingError(number, "missing 'nb_drones'")
        if self.graph.start_hub is None:
            raise ParsingError(number, "missing 'start_hub'")
        if self.graph.end_hub is None:
            raise ParsingError(number, "missing 'end_hub'")
        return self.graph, self.nb_drones

    def _parse_line(self, line: str, number: int) -> None:
        match = self.LINE_PATTERN.match(line)
        if not match:
            raise ParsingError(number, f"invalid syntax: '{line}'")
        prefix, content = match.group(1), match.group(2).strip()
        if self.nb_drones == 0:
            if prefix != "nb_drones":
                raise ParsingError(number, "first line must be 'nb_drones'")
            self.nb_drones = self._positive(content, "nb_drones", number)
        elif prefix in ("start_hub", "end_hub", "hub"):
            self._parse_zone(prefix, content, number)
        elif prefix == "connection":
            self._parse_connection(content, number)
        else:
            raise ParsingError(number, f"unknown prefix '{prefix}'")

    @staticmethod
    def _positive(text: str, name: str, number: int) -> int:
        if not re.fullmatch(r"\d+", text) or int(text) <= 0 or int(text) >= 40:
            raise ParsingError(
                number, f"{name} must be a positive integer, got '{text}'")
        return int(text)

    def _split(self, content: str, allowed: Set[str],
               number: int) -> Tuple[str, Dict[str, str]]:
        match = self.BLOCK_PATTERN.match(content)
        if not match:
            raise ParsingError(number, "invalid metadata block")
        metadata: Dict[str, str] = {}
        for token in (match.group(2) or "").split():
            key, separator, value = token.partition("=")
            if (not separator or not value or "=" in value
                    or key not in allowed or key in metadata):
                raise ParsingError(number, f"invalid metadata '{token}'")
            metadata[key] = value
        return match.group(1).strip(), metadata

    def _parse_zone(self, prefix: str, content: str, number: int) -> None:
        base, metadata = self._split(content, self.ZONE_KEYS, number)
        tokens = base.split()
        if len(tokens) != 3:
            raise ParsingError(number, "expected '<name> <x> <y>'")
        name = tokens[0]
        if "-" in name:
            raise ParsingError(number, f"dash in zone name '{name}'")
        if name in self.graph.zones:
            raise ParsingError(number, f"duplicate zone '{name}'")
        try:
            x, y = int(tokens[1]), int(tokens[2])
        except ValueError:
            raise ParsingError(number, "coordinates must be integers")
        try:
            zone_type = ZoneType(metadata.get("zone", "normal"))
        except ValueError:
            raise ParsingError(
                number, f"invalid zone type '{metadata['zone']}'")
        explicit = prefix == "hub" and "max_drones" in metadata
        max_drones = 1
        if explicit:
            max_drones = self._positive(
                metadata["max_drones"], "max_drones", number)
        zone = Zone(name, x, y, zone_type, max_drones,
                    metadata.get("color"), explicit)
        if prefix == "start_hub":
            if self.graph.start_hub is not None:
                raise ParsingError(number, "more than one 'start_hub'")
            self.graph.start_hub = zone
        elif prefix == "end_hub":
            if self.graph.end_hub is not None:
                raise ParsingError(number, "more than one 'end_hub'")
            self.graph.end_hub = zone
        self.graph.add_zone(zone)

    def _parse_connection(self, content: str, number: int) -> None:
        base, metadata = self._split(content, self.LINK_KEYS, number)
        names = base.split("-")
        if len(names) != 2:
            raise ParsingError(number, "expected '<zone1>-<zone2>'")
        first, second = names[0].strip(), names[1].strip()
        for name in (first, second):
            if name not in self.graph.zones:
                raise ParsingError(number, f"undefined zone '{name}'")
        if first == second:
            raise ParsingError(number, "a zone cannot connect to itself")
        pair = (min(first, second), max(first, second))
        if pair in self._connections:
            raise ParsingError(number, f"duplicate connection '{base}'")
        self._connections.add(pair)
        capacity = 1
        if "max_link_capacity" in metadata:
            capacity = self._positive(
                metadata["max_link_capacity"], "max_link_capacity", number)
        self.graph.add_connection(first, second, capacity)
