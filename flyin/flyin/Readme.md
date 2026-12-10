

# Fly-in

## Description

**Fly-in** is an object-oriented drone routing and discrete-turn simulation system developed in Python 3.10+.

Given a network of interconnected zones with capacity limits, connection restrictions, and different movement costs (`normal`, `priority`, `restricted`, and `blocked`), the application calculates optimal routes and schedules a fleet of drones from `start_hub` to `end_hub` in the fewest possible simulation turns.

The simulation ensures that all movement rules are respected, including zone occupancy limits, connection concurrency restrictions, and special movement costs.

### Main Classes & Architecture

The project is organized into several modules, each responsible for a specific part of the application:

- **`domain.py`**: Defines the core domain models: `ZoneType`, `Zone`, `Connection`, `Drone`, and `NetworkGraph`. These classes manage zone capacities, movement costs, active connection transits, and graph adjacency relationships.

- **`parser.py`**: Implements `MapParser` and `ParsingError` to read and validate map files. It supports comments (`#`) and optional `[...]` metadata while checking syntax, coordinates, zone names, capacities, and the uniqueness of start and end hubs.

- **`routing.py`**: Implements `Path` and `Router`, using a custom A* search algorithm based on Python's `heapq` module. It searches the adjacency graph to find optimal paths and distribute drones across multiple routes without relying on external graph libraries.

- **`simulation.py`**: Implements `TurnLog` and `SimulationEngine` to manage the simulation turn by turn. It handles two-turn transit into `restricted` zones, capacity release when drones leave zones, unlimited capacity for `start_hub` and `end_hub`, and formatted simulation logs.

- **`cli_viewer.py` & `gui_viewer.py`**: Provide two visualization modes:
  - `CLIViewer`: Displays turn-by-turn drone movements and basic simulation metrics in the terminal.
  - `PygameViewer`: Provides an interactive graphical representation of the network and simulation.

- **`main.py`**: Application entry point. It processes command-line arguments (`map_file` and optional `--gui`) and coordinates map parsing, route calculation, simulation execution, and visualization.

### Libraries Used

The project uses Python's standard library and a small set of external tools:

- **Python Standard Library**:
  - `argparse`: Command-line argument parsing.
  - `enum`: Enumeration definitions for zone types.
  - `heapq`: Priority queue implementation for A* pathfinding.
  - `math`: Mathematical operations and Euclidean distance calculations.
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

### Custom Graph & A* Pathfinding

Since external graph libraries such as `networkx` and `graphlib` are not allowed, the project implements its own graph structure.

`NetworkGraph` uses an adjacency list to represent connections between zones, while `Router` implements the A* pathfinding algorithm using `heapq` as its priority queue.

The heuristic is based on the Euclidean distance between zone coordinates `(x, y)`, helping the algorithm estimate the remaining distance to the destination.

### Movement Costs & Priority Tie-Breaking

Different zone types influence the routing algorithm:

- **Normal zones**: Standard movement cost.
- **Priority zones**: Receive a slight tie-breaking preference during route selection, favoring them when route costs are otherwise comparable.
- **Restricted zones**: Require two simulation turns to enter.
- **Blocked zones**: Cannot be used as part of a route.

These rules allow the routing algorithm to account for different movement conditions when calculating paths.

### Multi-Path Distribution

To improve overall simulation performance, the `Router` searches for alternative paths instead of assigning every drone to the same route.

The algorithm:

- Avoids rediscovering previously explored paths using path signatures.
- Excludes single-capacity intermediate zones when exploring additional routes.
- Distributes drones according to the estimated arrival load of each path.

The assignment strategy considers the total path cost and the number of drones already assigned to it:

`estimated_load = total_cost + assigned_drones_count`

This helps balance traffic across multiple available routes.

### Discrete Turn Resolution

The `SimulationEngine` processes the simulation one turn at a time.

Each turn follows a specific resolution order:

1. **Complete restricted-zone transits**: Drones that have finished their two-turn transit are moved into their destination zones.
2. **Evaluate remaining movements**: The engine checks which drones can move to their next zones.
3. **Check zone capacities**: A drone can only enter a zone if its occupancy limit allows it.
4. **Check connection limits**: Active connection usage must respect concurrency restrictions.
5. **Release occupied capacity**: When a drone leaves a zone, its occupied capacity becomes available.

The `start_hub` and `end_hub` zones have unlimited capacity.

This turn-based resolution ensures that all movements remain consistent with the network's constraints.

### Visual Representation

The project provides two ways to monitor the simulation.

**CLI Output**

The command-line interface displays each simulation turn on a separate line.

Drone movements are represented using the following notation:

- `D<ID>-<zone>`: The drone has moved into a zone.
- `D<ID>-<connection>`: The drone is in transit towards a restricted zone.

Stationary drones are omitted from the output.

The simulation ends when all drones have reached `end_hub`, followed by a summary containing basic simulation metrics.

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

- **A* Search Algorithm**:
  - Hart, P. E., Nilsson, N. J., and Raphael, B. (1968). *A Formal Basis for the Heuristic Determination of Minimum Cost Paths*.
  - Cormen, T. H., et al. *Introduction to Algorithms*.

- **mypy Documentation**: Static type checking for Python.
  - https://mypy.readthedocs.io/

- **flake8 Documentation**: Python style guide enforcement and code quality checks.
  - https://flake8.pycqa.org/

### AI Tool Usage
AI was used for the creation of tests and the optimization of algorithm complexity.

All generated code, edge cases, and application behaviors were reviewed, tested, and manually verified during development and before submission.