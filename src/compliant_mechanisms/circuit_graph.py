"""
Circuit graph data model for mechanical computation circuits.

Provides a structured representation of circuit topology, ground connections,
and I/O channels that is independent of Blender geometry. Used by the motion
envelope calculator and frame generator.
"""

from dataclasses import dataclass, field
from typing import Literal, Optional

from mathutils import Vector


@dataclass
class CircuitNode:
    """A point in the mechanism where linkages meet or anchoring occurs."""
    name: str
    position: Vector
    node_type: Literal["junction", "anchor"] = "junction"
    connected_edges: list[str] = field(default_factory=list)


@dataclass
class CircuitEdge:
    """A linkage, segment, spring, or rod connecting two points."""
    name: str
    edge_type: Literal["linkage", "segment", "spring", "input_rod"]
    start_pos: Vector
    end_pos: Vector
    thickness: float
    params: dict = field(default_factory=dict)

    @property
    def direction(self) -> Vector:
        d = self.end_pos - self.start_pos
        if d.length > 1e-6:
            return d.normalized()
        return Vector((1, 0, 0))

    @property
    def length(self) -> float:
        return (self.end_pos - self.start_pos).length


@dataclass
class GroundPoint:
    """A wall/anchor that must attach to the frame."""
    name: str
    position: Vector
    normal: Vector
    width: float
    height: float
    thickness: float


@dataclass
class IOChannel:
    """An input or output rod that must pass through the frame."""
    name: str
    position: Vector
    direction: Vector
    rod_diameter: float
    travel: float
    clearance: float
    channel_type: Literal["input", "output"]


@dataclass
class CircuitGraph:
    """Complete circuit topology with ground points and I/O channels."""
    nodes: dict[str, CircuitNode] = field(default_factory=dict)
    edges: dict[str, CircuitEdge] = field(default_factory=dict)
    ground_points: list[GroundPoint] = field(default_factory=list)
    io_channels: list[IOChannel] = field(default_factory=list)

    def get_bounds(self) -> tuple[Vector, Vector]:
        """Compute axis-aligned bounding box of all node positions and edge endpoints."""
        all_points = []
        for node in self.nodes.values():
            all_points.append(node.position)
        for edge in self.edges.values():
            all_points.append(edge.start_pos)
            all_points.append(edge.end_pos)
        for gp in self.ground_points:
            all_points.append(gp.position)

        if not all_points:
            return (Vector((0, 0, 0)), Vector((0, 0, 0)))

        min_corner = Vector((
            min(p.x for p in all_points),
            min(p.y for p in all_points),
            min(p.z for p in all_points),
        ))
        max_corner = Vector((
            max(p.x for p in all_points),
            max(p.y for p in all_points),
            max(p.z for p in all_points),
        ))
        return (min_corner, max_corner)


class CircuitGraphBuilder:
    """Builds a CircuitGraph incrementally, mirroring the MechanismAssembler API."""

    def __init__(self):
        self._nodes: dict[str, CircuitNode] = {}
        self._edges: dict[str, CircuitEdge] = {}
        self._ground_points: list[GroundPoint] = []
        self._io_channels: list[IOChannel] = []

    def add_node(self, name: str, pos: Vector,
                 node_type: Literal["junction", "anchor"] = "junction") -> CircuitNode:
        node = CircuitNode(name=name, position=Vector(pos), node_type=node_type)
        self._nodes[name] = node
        return node

    def add_linkage(self, name: str, begin: Vector, end: Vector,
                    thickness: float = 5.0, **params) -> CircuitEdge:
        """Add a flex-rigid-flex linkage between two points."""
        edge = CircuitEdge(
            name=name,
            edge_type="linkage",
            start_pos=Vector(begin),
            end_pos=Vector(end),
            thickness=thickness,
            params=params,
        )
        self._edges[name] = edge
        # Auto-create endpoint nodes if not already present
        self._ensure_node(f"{name}_start", begin)
        self._ensure_node(f"{name}_end", end)
        return edge

    def add_segment(self, name: str, begin: Vector, end: Vector,
                    thickness: float = 10.0, **params) -> CircuitEdge:
        """Add a rigid structural segment."""
        edge = CircuitEdge(
            name=name,
            edge_type="segment",
            start_pos=Vector(begin),
            end_pos=Vector(end),
            thickness=thickness,
            params=params,
        )
        self._edges[name] = edge
        return edge

    def add_spring(self, name: str, begin: Vector, end: Vector,
                   width: float = 5.0, num_windings: int = 5,
                   **params) -> CircuitEdge:
        """Add a serpentine spring."""
        p = {"width": width, "num_windings": num_windings}
        p.update(params)
        edge = CircuitEdge(
            name=name,
            edge_type="spring",
            start_pos=Vector(begin),
            end_pos=Vector(end),
            thickness=width,
            params=p,
        )
        self._edges[name] = edge
        return edge

    def add_input(self, name: str, begin: Vector, end: Vector,
                  rod_diameter: float = 3.0, travel: float = 4.0,
                  clearance: float = 0.3) -> tuple[CircuitEdge, IOChannel]:
        """Add an input rod. Creates both an edge and an IOChannel."""
        edge = CircuitEdge(
            name=name,
            edge_type="input_rod",
            start_pos=Vector(begin),
            end_pos=Vector(end),
            thickness=rod_diameter,
            params={"rod_diameter": rod_diameter, "travel": travel, "clearance": clearance},
        )
        self._edges[name] = edge

        direction = (Vector(end) - Vector(begin))
        if direction.length > 1e-6:
            direction = direction.normalized()

        channel = IOChannel(
            name=name,
            position=Vector(begin),
            direction=direction,
            rod_diameter=rod_diameter,
            travel=travel,
            clearance=clearance,
            channel_type="input",
        )
        self._io_channels.append(channel)
        return edge, channel

    def add_output(self, name: str, begin: Vector, end: Vector,
                   rod_diameter: float = 3.0, travel: float = 4.0,
                   clearance: float = 0.3) -> tuple[CircuitEdge, IOChannel]:
        """Add an output rod. Creates both an edge and an IOChannel."""
        edge = CircuitEdge(
            name=name,
            edge_type="input_rod",
            start_pos=Vector(begin),
            end_pos=Vector(end),
            thickness=rod_diameter,
            params={"rod_diameter": rod_diameter, "travel": travel, "clearance": clearance},
        )
        self._edges[name] = edge

        direction = (Vector(end) - Vector(begin))
        if direction.length > 1e-6:
            direction = direction.normalized()

        channel = IOChannel(
            name=name,
            position=Vector(end),
            direction=direction,
            rod_diameter=rod_diameter,
            travel=travel,
            clearance=clearance,
            channel_type="output",
        )
        self._io_channels.append(channel)
        return edge, channel

    def add_wall(self, name: str, pos: Vector, width: float, height: float,
                 thickness: float, normal: Vector) -> GroundPoint:
        """Add a wall/anchor. All walls are treated as ground points."""
        gp = GroundPoint(
            name=name,
            position=Vector(pos),
            normal=Vector(normal).normalized(),
            width=width,
            height=height,
            thickness=thickness,
        )
        self._ground_points.append(gp)
        # Also register as an anchor node
        self.add_node(name, pos, node_type="anchor")
        return gp

    def build(self) -> CircuitGraph:
        """Return a frozen CircuitGraph from the accumulated data."""
        # Wire up connected_edges on nodes
        for edge in self._edges.values():
            for node in self._nodes.values():
                dist_start = (node.position - edge.start_pos).length
                dist_end = (node.position - edge.end_pos).length
                if dist_start < 0.5 or dist_end < 0.5:
                    if edge.name not in node.connected_edges:
                        node.connected_edges.append(edge.name)

        return CircuitGraph(
            nodes=dict(self._nodes),
            edges=dict(self._edges),
            ground_points=list(self._ground_points),
            io_channels=list(self._io_channels),
        )

    def _ensure_node(self, name: str, pos: Vector):
        """Add a node if no existing node is within 0.5mm of this position."""
        pos_v = Vector(pos)
        for existing in self._nodes.values():
            if (existing.position - pos_v).length < 0.5:
                return existing
        return self.add_node(name, pos_v)
