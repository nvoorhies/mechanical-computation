"""
Motion envelope computation for mechanical circuit components.

Computes axis-aligned bounding boxes (AABBs) that represent the volume
swept by each component through its full range of motion, plus clearance.
The frame generator uses these to avoid interfering with moving parts.
"""

from dataclasses import dataclass

from mathutils import Vector

from . import constants
from .circuit_graph import CircuitEdge, CircuitGraph, GroundPoint


@dataclass
class MotionEnvelope:
    """Axis-aligned bounding box representing a component's swept volume."""
    min_corner: Vector
    max_corner: Vector
    clearance: float = 1.0

    @property
    def expanded_min(self) -> Vector:
        """Min corner with clearance applied."""
        c = self.clearance
        return Vector((self.min_corner.x - c, self.min_corner.y - c, self.min_corner.z - c))

    @property
    def expanded_max(self) -> Vector:
        """Max corner with clearance applied."""
        c = self.clearance
        return Vector((self.max_corner.x + c, self.max_corner.y + c, self.max_corner.z + c))

    @property
    def center(self) -> Vector:
        return (self.min_corner + self.max_corner) * 0.5

    @property
    def size(self) -> Vector:
        return self.max_corner - self.min_corner


def compute_edge_envelope(edge: CircuitEdge,
                          clearance: float = 1.0) -> MotionEnvelope:
    """Compute the motion envelope for a single circuit edge."""
    if edge.edge_type == "linkage":
        return _envelope_linkage(edge, clearance)
    elif edge.edge_type == "input_rod":
        return _envelope_input_rod(edge, clearance)
    elif edge.edge_type == "segment":
        return _envelope_segment(edge, clearance)
    elif edge.edge_type == "spring":
        return _envelope_spring(edge, clearance)
    else:
        return _envelope_segment(edge, clearance)


def _envelope_linkage(edge: CircuitEdge, clearance: float) -> MotionEnvelope:
    """Linkage envelope: static AABB expanded by MAX_FLEX_DEFLECTION perpendicular to axis."""
    p0 = edge.start_pos
    p1 = edge.end_pos
    half_thick = edge.thickness / 2.0
    half_height = constants.MECHANISM_HEIGHT / 2.0
    flex_deflection = constants.MAX_FLEX_DEFLECTION

    # Static AABB of the linkage body
    min_x = min(p0.x, p1.x) - half_thick
    max_x = max(p0.x, p1.x) + half_thick
    min_y = min(p0.y, p1.y) - half_thick
    max_y = max(p0.y, p1.y) + half_thick
    min_z = min(p0.z, p1.z)
    max_z = max(p0.z, p1.z) + constants.MECHANISM_HEIGHT

    # Expand perpendicular to linkage axis by flex deflection
    direction = edge.direction
    # Perpendicular expansion in XY plane
    perp_expand = flex_deflection
    min_x -= perp_expand
    max_x += perp_expand
    min_y -= perp_expand
    max_y += perp_expand

    return MotionEnvelope(
        min_corner=Vector((min_x, min_y, min_z)),
        max_corner=Vector((max_x, max_y, max_z)),
        clearance=clearance,
    )


def _envelope_input_rod(edge: CircuitEdge, clearance: float) -> MotionEnvelope:
    """Input rod envelope: cylinder AABB extended by travel in both directions along axis."""
    p0 = edge.start_pos
    p1 = edge.end_pos
    rod_diameter = edge.params.get("rod_diameter", constants.ROD_DIAMETER)
    travel = edge.params.get("travel", constants.ROD_TRAVEL)
    half_r = rod_diameter / 2.0

    direction = edge.direction

    # Extend endpoints by travel distance along axis
    extended_start = p0 - direction * travel
    extended_end = p1 + direction * travel

    min_x = min(extended_start.x, extended_end.x) - half_r
    max_x = max(extended_start.x, extended_end.x) + half_r
    min_y = min(extended_start.y, extended_end.y) - half_r
    max_y = max(extended_start.y, extended_end.y) + half_r
    min_z = min(extended_start.z, extended_end.z)
    max_z = max(extended_start.z, extended_end.z) + constants.MECHANISM_HEIGHT

    return MotionEnvelope(
        min_corner=Vector((min_x, min_y, min_z)),
        max_corner=Vector((max_x, max_y, max_z)),
        clearance=clearance,
    )


def _envelope_segment(edge: CircuitEdge, clearance: float) -> MotionEnvelope:
    """Rigid segment envelope: exact AABB with no motion expansion."""
    p0 = edge.start_pos
    p1 = edge.end_pos
    half_thick = edge.thickness / 2.0

    min_x = min(p0.x, p1.x) - half_thick
    max_x = max(p0.x, p1.x) + half_thick
    min_y = min(p0.y, p1.y) - half_thick
    max_y = max(p0.y, p1.y) + half_thick
    min_z = min(p0.z, p1.z)
    max_z = max(p0.z, p1.z) + constants.MECHANISM_HEIGHT

    return MotionEnvelope(
        min_corner=Vector((min_x, min_y, min_z)),
        max_corner=Vector((max_x, max_y, max_z)),
        clearance=0.0,  # Static — no extra clearance needed
    )


def _envelope_spring(edge: CircuitEdge, clearance: float) -> MotionEnvelope:
    """Spring envelope: AABB expanded by ~25% of length along primary axis."""
    p0 = edge.start_pos
    p1 = edge.end_pos
    width = edge.params.get("width", edge.thickness)
    half_width = width / 2.0
    spring_length = edge.length
    compression = spring_length * 0.25  # Conservative 25% compression ratio

    direction = edge.direction
    extended_start = p0 - direction * compression
    extended_end = p1 + direction * compression

    min_x = min(extended_start.x, extended_end.x) - half_width
    max_x = max(extended_start.x, extended_end.x) + half_width
    min_y = min(extended_start.y, extended_end.y) - half_width
    max_y = max(extended_start.y, extended_end.y) + half_width
    min_z = min(extended_start.z, extended_end.z)
    max_z = max(extended_start.z, extended_end.z) + constants.MECHANISM_HEIGHT

    return MotionEnvelope(
        min_corner=Vector((min_x, min_y, min_z)),
        max_corner=Vector((max_x, max_y, max_z)),
        clearance=clearance,
    )


def compute_all_envelopes(graph: CircuitGraph,
                          clearance: float = 1.0) -> dict[str, MotionEnvelope]:
    """Compute motion envelopes for all edges in a circuit graph."""
    envelopes = {}
    for name, edge in graph.edges.items():
        envelopes[name] = compute_edge_envelope(edge, clearance)
    return envelopes


def envelopes_overlap(a: MotionEnvelope, b: MotionEnvelope) -> bool:
    """Check if two expanded envelopes overlap."""
    a_min = a.expanded_min
    a_max = a.expanded_max
    b_min = b.expanded_min
    b_max = b.expanded_max
    return (a_min.x <= b_max.x and a_max.x >= b_min.x and
            a_min.y <= b_max.y and a_max.y >= b_min.y and
            a_min.z <= b_max.z and a_max.z >= b_min.z)
