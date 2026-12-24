import math
import sys
from typing import Dict, List, Optional, Tuple
import pygame

from domain import NetworkGraph, ZoneType
from simulation import TurnLog, SimulationEngine
from routing import Path


# RGB COLOR
COLOR_MAP = {
    "green": (46, 204, 113),
    "yellow": (241, 196, 15),
    "red": (231, 76, 60),
    "blue": (52, 152, 219),
    "gray": (149, 165, 166),
    "purple": (155, 89, 182),
    "white": (236, 240, 241),
    "orange": (230, 126, 34),
    "cyan": (26, 188, 156),
    "brown": (141, 85, 36),
    "lime": (163, 230, 53),
    "magenta": (217, 70, 239),
    "gold": (212, 175, 55),
    "dark_bg": (30, 30, 36),
    "line": (127, 140, 141),
}


class DroneVisualState:
    """Position of a drone at a given turn."""

    def __init__(
        self,
        drone_id: int,
        zone_name: Optional[str] = None,
        transit_from: Optional[str] = None,
        transit_to: Optional[str] = None,
    ) -> None:
        self.drone_id = drone_id
        self.zone_name = zone_name
        self.transit_from = transit_from
        self.transit_to = transit_to


class PygameViewer:

    def __init__(
            self,
            graph: NetworkGraph,
            drone_paths: Dict[int, Path],
            width: int = 1000, height: int = 800) -> None:
        pygame.init()
        pygame.font.init()

        self.graph = graph
        self.drone_paths = drone_paths
        self.width = width
        self.height = height
        self.screen = pygame.display.set_mode((width, height))
        pygame.display.set_caption("Fly-in: Drone Routing Simulation")

        self.font = pygame.font.SysFont("Consolas", 14, bold=True)
        self.clock = pygame.time.Clock()

        self.engine = SimulationEngine(self.graph, self.drone_paths)
        self.turn_logs: List[TurnLog] = []
        self.current_turn_idx: int = 0
        self.auto_play: bool = False

        self.node_positions: Dict[str, Tuple[int, int]] = (
            self._calculate_screen_positions())

    def _calculate_screen_positions(self) -> Dict[str, Tuple[int, int]]:
        """Scale map coordinates to the window."""
        if not self.graph.zones:
            return {}

        x_coords = [z.x for z in self.graph.zones.values()]
        y_coords = [z.y for z in self.graph.zones.values()]

        min_x, max_x = min(x_coords), max(x_coords)
        min_y, max_y = min(y_coords), max(y_coords)

        padding = 100
        drawable_w = self.width - (2 * padding)
        drawable_h = self.height - (2 * padding)

        range_x = (max_x - min_x) if max_x != min_x else 1
        range_y = (max_y - min_y) if max_y != min_y else 1

        positions: Dict[str, Tuple[int, int]] = {}
        for zone_name, zone in self.graph.zones.items():
            screen_x = int(padding + ((zone.x - min_x) / range_x) * drawable_w)
            screen_y = int(padding + ((zone.y - min_y) / range_y) * drawable_h)
            positions[zone_name] = (screen_x, screen_y)

        return positions

    def run(self) -> None:
        """Open the window and loop until closed."""
        running = True

        self.turn_logs = self.engine.run_full_simulation()

        while running:
            self.screen.fill(COLOR_MAP["dark_bg"])
            self._handle_events()

            if self.auto_play and self.current_turn_idx < len(self.turn_logs):
                self.current_turn_idx += 1
                pygame.time.delay(500)
            elif self.current_turn_idx >= len(self.turn_logs):
                self.auto_play = False

            self._draw_connections()
            self._draw_zones()
            self._draw_drones(self.screen, self.node_positions)
            self._draw_drones_and_info()

            pygame.display.flip()
            self.clock.tick(30)

        pygame.quit()

    def _handle_events(self) -> None:
        """Process keyboard and window events."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_RIGHT:
                    self.auto_play = False
                    if self.current_turn_idx < len(self.turn_logs):
                        self.current_turn_idx += 1
                elif event.key == pygame.K_LEFT:
                    self.auto_play = False
                    if self.current_turn_idx > 0:
                        self.current_turn_idx -= 1
                elif event.key == pygame.K_SPACE:
                    if self.current_turn_idx >= len(self.turn_logs):
                        self.current_turn_idx = 0
                    self.auto_play = not self.auto_play

    def _draw_connections(self) -> None:
        """Draw the links."""

        for conn in self.graph.connections:
            p1 = self.node_positions[conn.zone1.name]
            p2 = self.node_positions[conn.zone2.name]
            pygame.draw.line(self.screen, COLOR_MAP["line"], p1, p2, 2)

    def _draw_zones(self) -> None:
        """Draw the zones."""

        for name, zone in self.graph.zones.items():
            pos = self.node_positions[name]

            color = (
                COLOR_MAP.get(zone.color, COLOR_MAP["blue"])
                if zone.color
                else COLOR_MAP["blue"]
            )
            if zone == self.graph.start_hub:
                color = COLOR_MAP["green"]
            elif zone == self.graph.end_hub:
                color = COLOR_MAP["yellow"]
            elif zone.zone_type == ZoneType.RESTRICTED:
                color = COLOR_MAP["red"]
            elif zone.zone_type == ZoneType.BLOCKED:
                color = COLOR_MAP["gray"]

            pygame.draw.circle(self.screen, color, pos, 22)
            pygame.draw.circle(self.screen, (255, 255, 255), pos, 22, 2)

            label = self.font.render(zone.name, True, COLOR_MAP["white"])
            self.screen.blit(label, (pos[0] - 15, pos[1] - 35))

    def _draw_drones_and_info(self) -> None:
        """Draw the turn counter and movements."""
        turn_text = f"Turno: {self.current_turn_idx} / {len(self.turn_logs)}"
        control_text = "ARROWS: manual | Space: Auto Play"

        lbl_turn = self.font.render(turn_text, True, COLOR_MAP["white"])
        lbl_ctrl = self.font.render(control_text, True, COLOR_MAP["gray"])

        self.screen.blit(lbl_turn, (20, 20))
        self.screen.blit(lbl_ctrl, (20, 45))

        if 0 < self.current_turn_idx <= len(self.turn_logs):
            current_log = self.turn_logs[self.current_turn_idx - 1]
            caps_part = (
                " [capacity] " + " ".join(current_log.capacity_snapshot)
                if current_log.capacity_snapshot
                else ""
            )
            log_str = f"Movements: {current_log.to_string()}{caps_part}"
            lbl_log = self.font.render(log_str, True, COLOR_MAP["yellow"])
            self.screen.blit(lbl_log, (20, 70))

    def _get_drones_state_at_turn(
            self, turn_idx: int) -> Dict[int, DroneVisualState]:
        """Rebuild where each drone is after `turn_idx` turns."""
        assert self.graph.start_hub is not None
        drone_ids = sorted(self.engine.drones.keys())
        states: Dict[int, DroneVisualState] = {
            d_id: DroneVisualState(d_id, self.graph.start_hub.name)
            for d_id in drone_ids
        }

        for log in self.turn_logs[:turn_idx]:
            for state in states.values():
                state.transit_from = None
                state.transit_to = None

            for item in log.movements:
                parts = item.split("-")
                if len(parts) < 2 or not parts[0].startswith("D"):
                    continue
                try:
                    d_id = int(parts[0][1:])
                except ValueError:
                    continue
                if d_id not in states:
                    continue

                rest = item.split("-", 1)[1]
                if rest in self.graph.zones:
                    states[d_id].zone_name = rest
                    states[d_id].transit_from = None
                    states[d_id].transit_to = None
                else:
                    edge_parts = rest.split("-")
                    if len(edge_parts) == 2:
                        origin, dest = edge_parts[0], edge_parts[1]
                        states[d_id].zone_name = None
                        states[d_id].transit_from = origin
                        states[d_id].transit_to = dest

        return states

    def _draw_drones(
        self,
        surface: pygame.Surface,
        scaled_positions: Dict[str, Tuple[int, int]],
    ) -> None:
        states = self._get_drones_state_at_turn(self.current_turn_idx)

        drones_by_zone: Dict[str, List[int]] = {}
        for d_id, state in states.items():
            if state.zone_name and state.zone_name in scaled_positions:
                drones_by_zone.setdefault(state.zone_name, []).append(d_id)

        font = pygame.font.SysFont("arial", 13, bold=True)
        drone_radius = 9

        for zone_name, d_ids in drones_by_zone.items():
            cx, cy = scaled_positions[zone_name]
            count = len(d_ids)
            for idx, d_id in enumerate(d_ids):
                if count == 1:
                    dx, dy = cx, cy
                else:
                    angle = (2.0 * math.pi * idx) / count
                    orbit_radius = min(22, 10 + count * 2)
                    dx = int(cx + orbit_radius * math.cos(angle))
                    dy = int(cy + orbit_radius * math.sin(angle))

                pygame.draw.circle(
                    surface, (255, 215, 0), (dx, dy), drone_radius)
                pygame.draw.circle(
                    surface, (20, 20, 20), (dx, dy), drone_radius, 2)

                label = font.render(str(d_id), True, (15, 15, 15))
                label_rect = label.get_rect(center=(dx, dy))
                surface.blit(label, label_rect)

        for d_id, state in states.items():
            if (
                state.transit_from
                and state.transit_to
                and state.transit_from in scaled_positions
                and state.transit_to in scaled_positions
            ):
                x1, y1 = scaled_positions[state.transit_from]
                x2, y2 = scaled_positions[state.transit_to]
                mx = int((x1 + x2) / 2)
                my = int((y1 + y2) / 2)

                pygame.draw.circle(
                    surface, (255, 255, 255), (mx, my), drone_radius, 2)
                pygame.draw.circle(
                    surface, (255, 255, 255), (mx, my), drone_radius, 2)

                label = font.render(str(d_id), True, (10, 10, 10))
                label_rect = label.get_rect(center=(mx, my))
                surface.blit(label, label_rect)
