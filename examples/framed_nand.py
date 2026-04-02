"""
Example: NAND gate topology with auto-generated rigid frame.

Based on example_4_custom_gate_topology() but adds automatic frame generation
so the result is a printable, self-contained mechanism.

Run inside Blender:
    blender --background --python examples/framed_nand.py
"""

import sys
import os

# Add project root to path so imports work
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

import bpy
from mathutils import Vector

from compliant_mechanisms.linkage_builder import LinkageBuilder
from compliant_mechanisms.mechanism_assembler import MechanismAssembler
from compliant_mechanisms.circuit_graph import CircuitGraphBuilder
from compliant_mechanisms.motion_envelope import compute_all_envelopes
from compliant_mechanisms.frame_generator import FrameGenerator
from compliant_mechanisms import constants
from compliant_mechanisms import frame_constants as fc


def create_framed_nand_via_assembler():
    """
    Build a framed NAND gate using the MechanismAssembler pathway.

    Uses MechanismAssembler to build the mechanism, then extracts a
    CircuitGraph via to_circuit_graph(), computes envelopes, and
    generates the frame automatically.
    """
    print("Creating framed NAND gate (assembler pathway)...")

    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()

    builder = LinkageBuilder(material_thickness=2.0)
    asm = MechanismAssembler(builder)

    # --- Define the NAND gate topology (same as example_4) ---

    # Input anchors
    asm.add_wall(
        pos=Vector((0, -5, 0)), width=3, height=6, thickness=2,
        normal=Vector((1, 0, 0)), name="InputA_Anchor",
    )
    asm.add_wall(
        pos=Vector((0, 5, 0)), width=3, height=6, thickness=2,
        normal=Vector((1, 0, 0)), name="InputB_Anchor",
    )

    # Input linkages
    asm.add_linkage(
        length=15, start_pos=Vector((2, -5, 0)),
        direction=Vector((1, 0, 0)), name="InputA",
    )
    asm.add_linkage(
        length=15, start_pos=Vector((2, 5, 0)),
        direction=Vector((1, 0, 0)), name="InputB",
    )

    # Central logic node
    central_node = Vector((17, 0, 0))
    asm.add_node(pos=central_node, name="LogicNode")

    # Output linkage
    asm.add_linkage(
        length=15, start_pos=central_node + Vector((1, 0, 0)),
        direction=Vector((1, 0, 0)), name="Output",
    )

    # Output anchor
    asm.add_wall(
        pos=Vector((33, 0, 0)), width=3, height=6, thickness=2,
        normal=Vector((-1, 0, 0)), name="Output_Stop",
    )

    # --- Extract circuit graph and generate frame ---

    graph = asm.to_circuit_graph()
    print(f"  Circuit: {len(graph.nodes)} nodes, {len(graph.edges)} edges, "
          f"{len(graph.ground_points)} ground points")

    envelopes = compute_all_envelopes(graph, clearance=fc.DEFAULT_ENVELOPE_CLEARANCE)
    print(f"  Computed {len(envelopes)} motion envelopes")

    frame_gen = FrameGenerator(graph, envelopes)
    frame_obj = frame_gen.generate("NAND_Frame")
    print(f"  Frame generated: {frame_obj.name}")

    # Add frame to the assembly and combine
    asm.add_custom_part(frame_obj)
    mechanism = asm.combine(name="FramedNAND", use_boolean=True)

    print(f"  Final: {mechanism.name} "
          f"({len(mechanism.data.vertices)} verts, {len(mechanism.data.polygons)} faces)")
    return mechanism


def create_framed_nand_via_graph_builder():
    """
    Build a framed NAND gate using the CircuitGraphBuilder directly.

    This shows the 'graph-first' workflow where you define the circuit
    topology abstractly, then generate both mechanism geometry and frame
    from the same graph.
    """
    print("Creating framed NAND gate (graph-builder pathway)...")

    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()

    # --- Define circuit graph ---

    gb = CircuitGraphBuilder()

    # Ground points (anchors)
    gb.add_wall("InputA_Anchor", pos=Vector((0, -5, 0)), width=3, height=6,
                thickness=2, normal=Vector((1, 0, 0)))
    gb.add_wall("InputB_Anchor", pos=Vector((0, 5, 0)), width=3, height=6,
                thickness=2, normal=Vector((1, 0, 0)))
    gb.add_wall("Output_Stop", pos=Vector((33, 0, 0)), width=3, height=6,
                thickness=2, normal=Vector((-1, 0, 0)))

    # I/O channels (rods that pass through the frame)
    gb.add_input("InputA", begin=Vector((-5, -5, 0)), end=Vector((2, -5, 0)),
                 rod_diameter=constants.ROD_DIAMETER,
                 travel=constants.ROD_TRAVEL,
                 clearance=constants.ROD_CLEARANCE)
    gb.add_input("InputB", begin=Vector((-5, 5, 0)), end=Vector((2, 5, 0)),
                 rod_diameter=constants.ROD_DIAMETER,
                 travel=constants.ROD_TRAVEL,
                 clearance=constants.ROD_CLEARANCE)

    # Internal linkages
    gb.add_linkage("LinkA", begin=Vector((2, -5, 0)), end=Vector((17, 0, 0)))
    gb.add_linkage("LinkB", begin=Vector((2, 5, 0)), end=Vector((17, 0, 0)))
    gb.add_node("LogicNode", pos=Vector((17, 0, 0)))

    # Output
    gb.add_output("OutputRod", begin=Vector((18, 0, 0)), end=Vector((38, 0, 0)),
                  rod_diameter=constants.ROD_DIAMETER,
                  travel=constants.ROD_TRAVEL,
                  clearance=constants.ROD_CLEARANCE)

    graph = gb.build()
    print(f"  Circuit: {len(graph.nodes)} nodes, {len(graph.edges)} edges, "
          f"{len(graph.ground_points)} ground points, {len(graph.io_channels)} I/O channels")

    # --- Compute envelopes ---

    envelopes = compute_all_envelopes(graph, clearance=fc.DEFAULT_ENVELOPE_CLEARANCE)
    print(f"  Computed {len(envelopes)} motion envelopes")

    # --- Generate mechanism geometry using existing builder ---

    builder = LinkageBuilder(material_thickness=2.0)
    asm = MechanismAssembler(builder)

    # Recreate walls
    for gp in graph.ground_points:
        asm.add_wall(pos=gp.position, width=gp.width, height=gp.height,
                     thickness=gp.thickness, normal=gp.normal, name=gp.name)

    # Recreate linkages
    for name, edge in graph.edges.items():
        if edge.edge_type == "linkage":
            direction = edge.direction
            asm.add_linkage(length=edge.length, start_pos=edge.start_pos,
                            direction=direction, name=name)

    # Add logic node
    for name, node in graph.nodes.items():
        if node.node_type == "junction":
            asm.add_node(pos=node.position, name=name)

    # --- Generate and attach frame ---

    frame_gen = FrameGenerator(graph, envelopes)
    frame_obj = frame_gen.generate("NAND_Frame")
    print(f"  Frame generated: {frame_obj.name}")

    asm.add_custom_part(frame_obj)
    mechanism = asm.combine(name="FramedNAND_GraphBuilt", use_boolean=True)

    print(f"  Final: {mechanism.name} "
          f"({len(mechanism.data.vertices)} verts, {len(mechanism.data.polygons)} faces)")
    return mechanism


if __name__ == "__main__":
    # Run the assembler pathway by default
    mechanism = create_framed_nand_via_assembler()

    # Save outputs
    bpy.ops.wm.save_as_mainfile(filepath="/tmp/framed_nand.blend")
    print(f"\nSaved to /tmp/framed_nand.blend")

    # Export STL
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.wm.stl_export(
        filepath="/tmp/framed_nand.stl",
        export_selected_objects=True,
        global_scale=1.0,
        apply_modifiers=True,
    )
    print(f"Exported to /tmp/framed_nand.stl")
