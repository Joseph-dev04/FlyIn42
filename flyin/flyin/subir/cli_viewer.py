import sys
from typing import Dict, List

from domain import NetworkGraph
from simulation import TurnLog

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
    "brown": "\033[38;5;130m",
    "magenta": "\033[38;5;201m",
    "gold": "\033[38;5;220m",
}
ANSI_RESET = "\033[0m"


class CLIViewer:
    """Prints the simulation in the terminal."""

    @staticmethod
    def print_simulation_logs(logs: List[TurnLog], graph: NetworkGraph,
                              use_color: bool = True,
                              show_capacity: bool = False) -> None:
        """Print one line per turn, optionally followed by zone states."""
        for log in logs:
            items: List[str] = []
            for item in log.movements:
                zone = graph.zones[item.split("-")[-1]]
                if use_color and zone.color:
                    code = ANSI_COLORS.get(
                        zone.color.lower(), ANSI_COLORS["white"])
                    item = f"{code}{item}{ANSI_RESET}"
                items.append(item)
            print(" ".join(items))
            if show_capacity and log.capacity_snapshot:
                print("[capacity] " + " ".join(log.capacity_snapshot))

    @staticmethod
    def print_metrics(logs: List[TurnLog], total_drones: int) -> None:
        """Print metrics on stderr, keeping stdout in the subject format."""
        moves = sum(len(log.movements) for log in logs)
        print(f"\nTurns: {len(logs)} | Drones: {total_drones} | "
              f"Moves per turn: {moves / len(logs):.2f}", file=sys.stderr)
