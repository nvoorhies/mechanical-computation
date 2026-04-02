"""
Automatic frame generation for mechanical computation circuits.

Given a CircuitGraph and its motion envelopes, generates a rigid frame that:
- Surrounds the circuit with perimeter walls
- Connects to all ground/anchor points
- Has guided passages for I/O rods
- Does not interfere with moving parts (subtracts motion envelopes)

Designed for print-in-place: frame and mechanism are a single monolithic print.
"""

import bpy
import math
from mathutils import Vector

from . import constants
from . import frame_constants as fc
from .circuit_graph import CircuitGraph, GroundPoint, IOChannel
from .motion_envelope import MotionEnvelope


class FrameGenerator:
    """Generates a rigid frame around a mechanical circuit."""

    def __init__(self, circuit_graph: CircuitGraph,
                 envelopes: dict[str, MotionEnvelope],
                 frame_margin: float = fc.FRAME_MARGIN,
                 wall_thickness: float = fc.FRAME_WALL_THICKNESS,
                 floor_thickness: float = fc.FRAME_FLOOR_THICKNESS):
        self.graph = circuit_graph
        self.envelopes = envelopes
        self.frame_margin = frame_margin
        self.wall_thickness = wall_thickness
        self.floor_thickness = floor_thickness
        self._frame_parts: list[bpy.types.Object] = []
        self._subtract_parts: list[bpy.types.Object] = []

    def generate(self, collection_name: str = "Frame") -> bpy.types.Object:
        """Generate the complete frame. Returns a single Blender mesh object."""
        collection = bpy.data.collections.new(collection_name)
        bpy.context.scene.collection.children.link(collection)

        # Compute frame boundary from envelopes
        frame_min, frame_max = self._compute_frame_bounds()

        # Build frame components
        self._create_perimeter(frame_min, frame_max)
        self._create_floor(frame_min, frame_max)
        self._create_ground_ribs(frame_min, frame_max)
        self._create_io_passage_cutouts(frame_min, frame_max)
        self._create_envelope_cutouts()

        # Union all frame parts
        if not self._frame_parts:
            raise ValueError("No frame parts generated")

        frame_obj = self._union_parts(self._frame_parts, f"{collection_name}_solid")
        collection.objects.link(frame_obj)

        # Subtract passages and envelope clearances
        for cut in self._subtract_parts:
            self._boolean_subtract(frame_obj, cut)

        frame_obj.name = collection_name
        return frame_obj

    def _compute_frame_bounds(self) -> tuple[Vector, Vector]:
        """Compute the outer boundary of the frame from all envelopes."""
        if not self.envelopes:
            graph_min, graph_max = self.graph.get_bounds()
        else:
            # Start from envelope bounds
            all_mins = []
            all_maxs = []
            for env in self.envelopes.values():
                all_mins.append(env.expanded_min)
                all_maxs.append(env.expanded_max)

            graph_min = Vector((
                min(v.x for v in all_mins),
                min(v.y for v in all_mins),
                min(v.z for v in all_mins),
            ))
            graph_max = Vector((
                max(v.x for v in all_maxs),
                max(v.y for v in all_maxs),
                max(v.z for v in all_maxs),
            ))

        # Also include ground points (they must be inside the frame)
        for gp in self.graph.ground_points:
            p = gp.position
            graph_min.x = min(graph_min.x, p.x - gp.width / 2)
            graph_min.y = min(graph_min.y, p.y - gp.width / 2)
            graph_max.x = max(graph_max.x, p.x + gp.width / 2)
            graph_max.y = max(graph_max.y, p.y + gp.width / 2)

        # Add margin
        m = self.frame_margin
        frame_min = Vector((graph_min.x - m, graph_min.y - m, 0))
        frame_max = Vector((
            graph_max.x + m,
            graph_max.y + m,
            graph_max.z,
        ))
        return frame_min, frame_max

    def _create_perimeter(self, frame_min: Vector, frame_max: Vector):
        """Create four perimeter walls forming a closed rectangle."""
        t = self.wall_thickness
        height = frame_max.z
        if height < 1.0:
            height = constants.MECHANISM_HEIGHT

        # Bottom wall (min Y side)
        self._add_box(
            center=Vector(((frame_min.x + frame_max.x) / 2, frame_min.y - t / 2, height / 2)),
            size=Vector((frame_max.x - frame_min.x + 2 * t, t, height)),
            name="Frame_Wall_Bottom",
        )
        # Top wall (max Y side)
        self._add_box(
            center=Vector(((frame_min.x + frame_max.x) / 2, frame_max.y + t / 2, height / 2)),
            size=Vector((frame_max.x - frame_min.x + 2 * t, t, height)),
            name="Frame_Wall_Top",
        )
        # Left wall (min X side)
        self._add_box(
            center=Vector((frame_min.x - t / 2, (frame_min.y + frame_max.y) / 2, height / 2)),
            size=Vector((t, frame_max.y - frame_min.y, height)),
            name="Frame_Wall_Left",
        )
        # Right wall (max X side)
        self._add_box(
            center=Vector((frame_max.x + t / 2, (frame_min.y + frame_max.y) / 2, height / 2)),
            size=Vector((t, frame_max.y - frame_min.y, height)),
            name="Frame_Wall_Right",
        )

    def _create_floor(self, frame_min: Vector, frame_max: Vector):
        """Create a base plate for structural rigidity."""
        t = self.wall_thickness
        self._add_box(
            center=Vector((
                (frame_min.x + frame_max.x) / 2,
                (frame_min.y + frame_max.y) / 2,
                -self.floor_thickness / 2,
            )),
            size=Vector((
                frame_max.x - frame_min.x + 2 * t,
                frame_max.y - frame_min.y + 2 * t,
                self.floor_thickness,
            )),
            name="Frame_Floor",
        )

    def _create_ground_ribs(self, frame_min: Vector, frame_max: Vector):
        """Create ribs connecting each ground point to the nearest perimeter wall."""
        rib_w = fc.RIB_WIDTH
        t = self.wall_thickness

        for gp in self.graph.ground_points:
            pos = gp.position
            height = gp.height
            if height < 1.0:
                height = constants.MECHANISM_HEIGHT

            # Find the nearest perimeter wall and create a rib to it
            # Check all four directions, pick the closest wall
            candidates = [
                ("left", frame_min.x - t, abs(pos.x - frame_min.x), 0),   # toward -X
                ("right", frame_max.x + t, abs(pos.x - frame_max.x), 1),  # toward +X
                ("bottom", frame_min.y - t, abs(pos.y - frame_min.y), 2),  # toward -Y
                ("top", frame_max.y + t, abs(pos.y - frame_max.y), 3),     # toward +Y
            ]
            candidates.sort(key=lambda c: c[2])

            # Create rib to nearest wall
            wall_name, wall_coord, dist, axis = candidates[0]

            if axis in (0, 1):  # X-axis rib
                if axis == 0:
                    rib_start_x = frame_min.x
                    rib_end_x = pos.x
                else:
                    rib_start_x = pos.x
                    rib_end_x = frame_max.x

                self._add_box(
                    center=Vector((
                        (rib_start_x + rib_end_x) / 2,
                        pos.y,
                        height / 2,
                    )),
                    size=Vector((
                        abs(rib_end_x - rib_start_x),
                        rib_w,
                        height,
                    )),
                    name=f"Rib_{gp.name}",
                )
            else:  # Y-axis rib
                if axis == 2:
                    rib_start_y = frame_min.y
                    rib_end_y = pos.y
                else:
                    rib_start_y = pos.y
                    rib_end_y = frame_max.y

                self._add_box(
                    center=Vector((
                        pos.x,
                        (rib_start_y + rib_end_y) / 2,
                        height / 2,
                    )),
                    size=Vector((
                        rib_w,
                        abs(rib_end_y - rib_start_y),
                        height,
                    )),
                    name=f"Rib_{gp.name}",
                )

    def _create_io_passage_cutouts(self, frame_min: Vector, frame_max: Vector):
        """Create rectangular passage volumes to subtract from frame walls for I/O rods."""
        t = self.wall_thickness

        for ch in self.graph.io_channels:
            rod_d = ch.rod_diameter
            travel = ch.travel
            rod_clearance = ch.clearance
            passage_size = rod_d + 2 * rod_clearance + 2 * fc.PASSAGE_CLEARANCE

            # The rod axis direction
            d = ch.direction
            pos = ch.position

            # Determine which wall(s) the rod axis crosses
            # For each perimeter wall, check if the rod's line intersects it
            # We extend the passage through the wall with extra depth for clean boolean cut
            walls = self._find_wall_intersections(pos, d, frame_min, frame_max, t)

            for wall_center, wall_normal, wall_depth in walls:
                # Passage is a box oriented along the rod axis, cutting through the wall
                # The passage is oversized to ensure clean boolean subtraction
                cut_depth = wall_depth + 4.0  # extra 2mm on each side for clean cut

                # Passage center is at the wall intersection point
                passage_center = Vector((
                    wall_center.x,
                    wall_center.y,
                    pos.z + constants.MECHANISM_HEIGHT / 2,
                ))

                # Size depends on which wall we're cutting through
                if abs(wall_normal.x) > 0.5:  # X-facing wall
                    self._add_subtract_box(
                        center=passage_center,
                        size=Vector((cut_depth, passage_size, passage_size)),
                        name=f"Passage_{ch.name}",
                    )
                else:  # Y-facing wall
                    self._add_subtract_box(
                        center=passage_center,
                        size=Vector((passage_size, cut_depth, passage_size)),
                        name=f"Passage_{ch.name}",
                    )

    def _create_envelope_cutouts(self):
        """Create subtraction volumes for all motion envelopes to clear moving parts."""
        for name, env in self.envelopes.items():
            e_min = env.expanded_min
            e_max = env.expanded_max
            size = e_max - e_min
            center = (e_min + e_max) * 0.5

            if size.x < 0.1 or size.y < 0.1 or size.z < 0.1:
                continue

            self._add_subtract_box(
                center=center,
                size=size,
                name=f"EnvCut_{name}",
            )

    def _find_wall_intersections(self, pos: Vector, direction: Vector,
                                 frame_min: Vector, frame_max: Vector,
                                 wall_thickness: float) -> list[tuple[Vector, Vector, float]]:
        """Find where a ray from pos along direction intersects perimeter walls.

        Returns list of (intersection_center, wall_normal, wall_depth) tuples.
        """
        results = []
        # We cast the ray both forward and backward along direction
        for sign in (1.0, -1.0):
            d = direction * sign

            # Check X walls
            if abs(d.x) > 1e-6:
                for wall_x, normal_x in [(frame_min.x, Vector((-1, 0, 0))),
                                          (frame_max.x, Vector((1, 0, 0)))]:
                    t_param = (wall_x - pos.x) / d.x
                    if t_param > 0:
                        hit_y = pos.y + d.y * t_param
                        if frame_min.y - 1 <= hit_y <= frame_max.y + 1:
                            results.append((
                                Vector((wall_x, hit_y, pos.z)),
                                normal_x,
                                wall_thickness,
                            ))

            # Check Y walls
            if abs(d.y) > 1e-6:
                for wall_y, normal_y in [(frame_min.y, Vector((0, -1, 0))),
                                          (frame_max.y, Vector((0, 1, 0)))]:
                    t_param = (wall_y - pos.y) / d.y
                    if t_param > 0:
                        hit_x = pos.x + d.x * t_param
                        if frame_min.x - 1 <= hit_x <= frame_max.x + 1:
                            results.append((
                                Vector((hit_x, wall_y, pos.z)),
                                normal_y,
                                wall_thickness,
                            ))

        return results

    def _add_box(self, center: Vector, size: Vector, name: str):
        """Add a box to the frame parts list."""
        bpy.ops.mesh.primitive_cube_add(
            size=1.0,
            location=center,
            scale=size,
        )
        obj = bpy.context.active_object
        obj.name = name
        self._frame_parts.append(obj)

    def _add_subtract_box(self, center: Vector, size: Vector, name: str):
        """Add a box to the subtraction list (will be boolean-subtracted from frame)."""
        bpy.ops.mesh.primitive_cube_add(
            size=1.0,
            location=center,
            scale=size,
        )
        obj = bpy.context.active_object
        obj.name = name
        self._subtract_parts.append(obj)

    def _union_parts(self, parts: list[bpy.types.Object], name: str) -> bpy.types.Object:
        """Union a list of mesh objects into one."""
        if len(parts) == 1:
            parts[0].name = name
            return parts[0]

        base = parts[0]
        for i, part in enumerate(parts[1:], 1):
            mod = base.modifiers.new(name=f"Union_{i}", type='BOOLEAN')
            mod.operation = 'UNION'
            mod.object = part
            bpy.context.view_layer.objects.active = base
            bpy.ops.object.modifier_apply(modifier=mod.name)
            bpy.data.objects.remove(part, do_unlink=True)

        base.name = name
        return base

    def _boolean_subtract(self, target: bpy.types.Object, tool: bpy.types.Object):
        """Boolean-subtract tool from target, then remove tool."""
        mod = target.modifiers.new(name=f"Cut_{tool.name}", type='BOOLEAN')
        mod.operation = 'DIFFERENCE'
        mod.object = tool
        bpy.context.view_layer.objects.active = target
        bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.data.objects.remove(tool, do_unlink=True)
