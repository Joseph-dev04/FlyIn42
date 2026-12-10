from typing import List, Dict, Optional
from simulation import TurnLog
from domain import NetworkGraph, Zone, ZoneType

ANSI_COLORS: Dict[str, str] = {
    "red": "\033[91m",
    "green": "\033[92m",
    "yellow": "\033[93m",
    "blue": "\033[94m",
    "purple": "\033[95m",
    "cyan": "\033[96m",
    "white": "\033[97m",
    "gray": "\033[90m",
    "orange": "\033[33m",
}
ANSI_RESET = "\033[0m"

class CLIViewer:

    @staticmethod
    def _color_for_zone(zone: Optional[Zone]) -> str:
        if zone is None:
            return ""
        if zone.color and zone.color.lower() in ANSI_COLORS:
            return ANSI_COLORS[zone.color.lower()]
        if zone.zone_type == ZoneType.RESTRICTED:
            return ANSI_COLORS["red"]
        if zone.zone_type == ZoneType.BLOCKED:
            return ANSI_COLORS["gray"]
        return ""

    @staticmethod
    def print_simulation_logs(logs: List[TurnLog], graph: Optional[NetworkGraph] = None, use_color: bool = True) -> None:
        for log in logs:
            if not use_color or graph is None:
                print(log.to_string())
                continue

            colored_items: List[str] = []
            for item in log.movements:
                parts = item.split("-", 1)
                target_name = parts[1] if len(parts) == 2 else ""
                zone = graph.zones.get(target_name)
                color_code = CLIViewer._color_for_zone(zone)
                if color_code:
                    colored_items.append(f"{color_code}{item}{ANSI_RESET}")
                else:
                    colored_items.append(item)
            line = " ".join(colored_items) if (use_color and graph is not None) else log.to_string()
            if log.capacity_snapshot:
                cap_str = " ".join(log.capacity_snapshot)
                line = f"{line} [capacidades] {cap_str}" if line else f"[capacidades] {cap_str}"
            print(line)


    @staticmethod
    def print_metrics(total_turns: int, total_drones: int) -> None:
        """Muestra metricas secundarias util para peer-evaluation."""
        print("\n--- Metricas de Rendimiento ---")
        print(f"Total de turnos: {total_turns}")
        print(f"Total de drones: {total_drones}")
        print(f"Promedio de drones movidos por turno:"
              f" {total_drones / total_turns:.2f}")
