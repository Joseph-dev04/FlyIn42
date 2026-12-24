import argparse
import sys
from typing import NoReturn

from cli_viewer import CLIViewer
from parser import MapParser, ParsingError
from routing import Router
from simulation import SimulationEngine, SimulationError


def error_exit(message: str, code: int = 1) -> NoReturn:
    """Print an error and exit."""
    print(f"Error: {message}", file=sys.stderr)
    sys.exit(code)


def main() -> None:
    """Parse the map, plan the routes and show the simulation."""
    parser = argparse.ArgumentParser(
        description="Fly-in: Drone routing and simulation system."
    )
    parser.add_argument("map_file", type=str, help="Path to the map file .map")
    parser.add_argument(
        "--gui", action="store_true",
        help="Activate the interactive graphical interface using Pygame"
    )

    parser.add_argument(
        "--capacity", action="store_true",
        help="Show zone occupancy after each turn"
    )

    args = parser.parse_args()

    try:
        graph, nb_drones = MapParser().parse_file(args.map_file)
        assignments = Router(graph).assign_paths_to_drones(nb_drones)
        if args.gui:
            from gui_viewer import PygameViewer
            PygameViewer(graph, assignments).run()
        else:
            logs = SimulationEngine(graph, assignments).run_full_simulation()
            CLIViewer.print_simulation_logs(
                logs, graph, sys.stdout.isatty(), args.capacity)
            CLIViewer.print_metrics(logs, nb_drones)
    except (ParsingError, SimulationError, ValueError, OSError,
            ImportError) as exc:
        error_exit(str(exc))
    except KeyboardInterrupt:
        error_exit("Interrupted", 130)


if __name__ == "__main__":
    main()
