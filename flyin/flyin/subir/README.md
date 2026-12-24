*This project has been created as part of the 42 curriculum by jopajuel.*

# Fly-in

## Description

**Fly-in** is an object-oriented drone routing and discrete-turn simulation system developed in Python 3.10+.

Given a network of interconnected zones with capacity limits, connection restrictions, and different movement costs (`normal`, `priority`, `restricted`, and `blocked`), the application calculates optimal routes and schedules a fleet of drones from `start_hub` to `end_hub` in the fewest possible simulation turns.

The simulation ensures that all movement rules are respected, including zone occupancy limits, connection concurrency restrictions, and special movement costs.

### Main Classes & Architecture

The project is organized into several modules, each responsible for a specific part of the application:

- **`domain.py`**: Defines the core domain models: `ZoneType`, `Zone`, `Connection`, and `NetworkGraph`, including capacities, movement costs, and the adjacency list.

- **`parser.py`**: Implements `MapParser` and `ParsingError` to strictly read and validate map files. Errors report the line number and the cause. `max_drones` is ignored on the start and end hubs.

- **`routing.py`**: Implements `Router`, `TimeExpandedNetwork`, `Arc`, and `Path`. It schedules all drones with a custom maximum-flow algorithm over a time-expanded graph, without external graph libraries.

- **`simulation.py`**: Implements `SimulationEngine`, `TurnLog`, and `SimulationError`. It executes the schedules turn by turn and independently checks zone capacities, connection capacities, and restricted-zone transits.

- **`cli_viewer.py` & `gui_viewer.py`**: Provide two visualization modes:
  - `CLIViewer`: Displays turn-by-turn drone movements and basic simulation metrics in the terminal.
  - `PygameViewer`: Provides an interactive graphical representation of the network and simulation.

- **`main.py`**: Application entry point. It processes command-line arguments (`map_file`, optional `--gui` and `--capacity`) and coordinates map parsing, route planning, simulation execution, and visualization.

### Libraries Used

The project uses Python's standard library and a small set of external tools:

- **Python Standard Library**:
  - `argparse`: Command-line argument parsing.
  - `collections`: Queue (`deque`) for the breadth-first search.
  - `enum`: Enumeration definitions for zone types.
  - `heapq`: Priority queue for Dijkstra's shortest path.
  - `math`: Drone placement in the viewer.
  - `re`: Regular expressions for map parsing.
  - `sys`: System-specific functionality.
  - `typing`: Type annotations and static type support.

- **`pygame`**: Used to create the interactive 2D graphical visualization of zones, connections, and the simulation state.

- **Development & Quality Tools**:
  - `flake8`: Python code style and PEP8 compliance checking.
  - `mypy`: Static type checking.
  - `pytest`: Unit testing framework.

## Instructions

### Environment & Installation

It is recommended to use a Python virtual environment to isolate project dependencies.

Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install the project dependencies using the Makefile:

```bash
make install
```

### Execution & Makefile Targets

The project includes a `Makefile` to automate common development and execution tasks.

| Command | Description |
|---|---|
| `make install` | Installs project dependencies (`flake8`, `mypy`, `pygame`, and `pytest`). |
| `make run MAP=<path/to/map>` | Runs the simulation in CLI mode and displays turn-by-turn drone movements. |
| `make gui MAP=<path/to/map>` | Launches the interactive Pygame graphical viewer. |
| `make debug MAP=<path/to/map>` | Runs the application using Python's debugger (`pdb`). |
| `make lint` | Runs `flake8` and `mypy` with the required type-checking flags. |
| `make lint-strict` | Runs `flake8` and `mypy --strict` for stricter code validation. |
| `make clean` | Removes temporary files and caches, including `__pycache__`, `.mypy_cache`, `.pytest_cache`, and `*.pyc`. |

### Example Commands

Run the simulation in CLI mode:

```bash
python3 main.py maps/easy/03_basic_capacity.txt
```

Launch the graphical interface:

```bash
python3 main.py maps/easy/03_basic_capacity.txt --gui
```


Run code quality checks:

```bash
make lint
```

Run strict code quality checks:

```bash
make lint-strict
```

## Algorithm Choices & Implementation Strategy

### Time-Expanded Graph

The network is copied once per simulation turn. A node means "this zone at this turn", and every possible action is an arc:

- **Wait**: an arc to the same zone in the next turn.
- **Move**: an arc to a neighbour in the next turn.
- **Move to a restricted zone**: an arc that lands two turns later.
- **Blocked zones**: no nodes are created for them.

Each drone is one unit of flow from the start hub to the end hub. Each zone is split into an entry and an exit node, so that the arc between them enforces `max_drones`. Both directions of a connection share one capacity counter per turn. A restricted connection counts on the departure turn only, because it is freed on the arrival turn.

### Maximum Flow

1. Dijkstra checks that the end hub is reachable, otherwise an error is reported.
2. Turns are added one at a time.
3. After each new turn, breadth-first search looks for augmenting paths (Edmonds-Karp). Each path adds one drone and may reroute drones planned earlier.
4. The first number of turns that fits every drone is the result.
5. The flow is split into one schedule per drone, and useless round trips are replaced by waiting.

The shared connection counter is an addition to classic maximum flow, so optimality is not formally proven. In tests, the results matched an exhaustive search on 1149 small random maps.

### Priority Zones

Arcs towards `priority` zones are explored first, so they are preferred between otherwise equivalent routes. This is a tie-break, not a guarantee.

### Turn Resolution

All movements in a turn are simultaneous. The engine checks the state at the end of each turn, so space freed during a turn can be used in that same turn. The start and end hubs have unlimited capacity.

### Complexity

With `V` zones, `E` connections, `D` drones and `T` turns (at most the shortest path cost plus `D`):

- **Planning time**: `O((D + T) * (V + E) * T)`.
- **Detour cleanup**: `O(D * T^2)`.
- **Memory**: `O((V + E + D) * T)`.

The whole schedule is computed once and stored, so nothing is recalculated during the simulation. Very large fleets are slower: on the circular loop map, 200 drones took about 0.4 s and 1000 drones about 24 s on the test machine.

### Benchmarks

| Map | Turns | Subject optimum |
|---|---|---|
| Dead end trap | 8 | 8 |
| Circular loop | 10 | 10 |
| Priority puzzle | 6 | 6 |
| Maze nightmare | 13 | 13 |
| Capacity hell | 16 | 16 |
| Ultimate challenge | 26 | 26 |

## Example Input & Output

Input map:

```text
nb_drones: 3
start_hub: start 0 0 [color=green]
hub: middle 1 0 [color=blue]
hub: tunnel 2 0 [zone=restricted color=red]
end_hub: goal 3 0 [color=yellow]
connection: start-middle
connection: middle-tunnel
connection: tunnel-goal
```

Expected output (colors are shown only in an interactive terminal; metrics are printed separately on stderr):

```text
D1-middle
D1-middle-tunnel D2-middle
D1-tunnel D2-middle-tunnel D3-middle
D1-goal D2-tunnel D3-middle-tunnel
D2-goal D3-tunnel
D3-goal
```

### Visual Representation

The project provides two ways to monitor the simulation.

**CLI Output**

The command-line interface displays each simulation turn on a separate line.

Drone movements are represented using the following notation:

- `D<ID>-<zone>`: The drone has moved into a zone.
- `D<ID>-<connection>`: The drone is in transit towards a restricted zone.

Stationary drones are omitted from the output.

The simulation ends when all drones have reached `end_hub`, followed by a metrics summary on stderr. Destinations are colored according to the map metadata, and `--capacity` adds zone occupancy, which makes bottlenecks easy to spot.

**Pygame GUI (`--gui`)**

The graphical interface provides a visual representation of the network and the simulation process.

Its main features include:

- Dynamic scaling of logical `(x, y)` coordinates to the window dimensions.
- Zone colors based on map metadata, roles, or zone types.
- Visual representation of connections and drone movements.
- Active simulation turn counter.
- Movement log displaying the current simulation state.
- Manual simulation navigation:
  - `RIGHT`: Advance one turn.
  - `LEFT`: Go back one turn.
  - `SPACE`: Toggle automatic playback.

  ## Resources

  ### Classic & Official References

  The following documentation and references are useful for understanding the technologies and algorithms used in this project.

  - **Python 3 Documentation**: Official documentation for `typing`, `heapq`, `re`, `argparse`, and `enum`.
    - https://docs.python.org/3/

  - **Pygame Documentation**: Official documentation for graphical rendering, events, and user interaction.
    - https://www.pygame.org/docs/

  - **Algorithms**:
    - Ford, L. R., and Fulkerson, D. R. (1956). *Maximal Flow Through a Network*.
    - Edmonds, J., and Karp, R. M. (1972). *Theoretical Improvements in Algorithmic Efficiency for Network Flow Problems*.
    - Cormen, T. H., et al. *Introduction to Algorithms* (maximum flow and shortest paths).

  - **mypy Documentation**: Static type checking for Python.
    - https://mypy.readthedocs.io/

  - **flake8 Documentation**: Python style guide enforcement and code quality checks.
    - https://flake8.pycqa.org/

  ### AI Tool Usage
  AI was used for the creation of tests and the optimization of algorithm complexity.

All generated code, edge cases, and application behaviors were reviewed, tested, and manually verified during development and before submission.
