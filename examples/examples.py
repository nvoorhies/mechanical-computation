"""
Example usage of the compliant_mechanisms library.

Run this script inside Blender's Python console or text editor.

Make sure to add the parent directory of compliant_mechanisms to Python path:
    import sys
    sys.path.append('/home/claude')  # or wherever you placed the library
"""

import sys
sys.path.append('/home/claude')  # Adjust this path as needed

from compliant_mechanisms.linkage_builder import LinkageBuilder
from compliant_mechanisms.mechanism_assembler import MechanismAssembler
from mathutils import Vector
import bpy


def example_1_simple_lever():
    """Create a simple lever with one linkage"""
    print("Creating simple lever...")
    
    # Clear scene
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()
    
    # Create builder and assembler
    builder = LinkageBuilder(material_thickness=2.0)
    asm = MechanismAssembler(builder)
    
    # Add parts
    asm.add_wall(
        pos=Vector((0, 0, 0)),
        width=4,
        height=8,
        thickness=2,
        normal=Vector((1, 0, 0)),
        name="Anchor"
    )
    
    asm.add_linkage(
        length=20,
        start_pos=Vector((2, 0, 0)),
        direction=Vector((1, 0, 0)),
        name="Lever"
    )
    
    # Combine with boolean operations for manifold geometry
    mechanism = asm.combine(name="SimpleLever", use_boolean=True)
    print(f"Created: {mechanism.name}")
    
    return mechanism


def example_2_double_linkage():
    """Create a mechanism with two linkages meeting at a node"""
    print("Creating double linkage...")
    
    # Clear scene
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()
    
    builder = LinkageBuilder(material_thickness=2.0)
    asm = MechanismAssembler(builder)
    
    # Base anchor
    asm.add_wall(
        pos=Vector((0, 0, 0)),
        width=4,
        height=8,
        thickness=2,
        normal=Vector((1, 0, 0)),
        name="BaseAnchor"
    )
    
    # First linkage (horizontal)
    asm.add_linkage(
        length=15,
        start_pos=Vector((2, 0, 0)),
        direction=Vector((1, 0, 0)),
        name="Link1"
    )
    
    # Junction node
    junction_pos = Vector((17, 0, 0))
    asm.add_node(
        pos=junction_pos,
        name="Junction"
    )
    
    # Second linkage (at 45 degrees)
    import math
    angle = math.radians(45)
    direction = Vector((math.cos(angle), 0, math.sin(angle)))
    
    asm.add_linkage(
        length=15,
        start_pos=junction_pos,
        direction=direction,
        name="Link2"
    )
    
    # Optional end wall
    end_pos = junction_pos + direction * 15
    asm.add_wall(
        pos=end_pos,
        width=4,
        height=8,
        thickness=2,
        normal=-direction,
        name="EndStop"
    )
    
    mechanism = asm.combine(name="DoubleLinkage", use_boolean=True)
    print(f"Created: {mechanism.name}")
    
    return mechanism


def example_3_grid_structure():
    """Create a grid-like structure with multiple linkages"""
    print("Creating grid structure...")
    
    # Clear scene
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()
    
    builder = LinkageBuilder(material_thickness=2.0)
    asm = MechanismAssembler(builder)
    
    # Parameters
    spacing = 12
    link_length = 10
    
    # Create a 3x3 grid of nodes with connecting linkages
    for i in range(3):
        for j in range(3):
            pos = Vector((i * spacing, j * spacing, 0))
            asm.add_node(pos=pos, name=f"Node_{i}_{j}")
            
            # Add horizontal linkages (except last column)
            if i < 2:
                asm.add_linkage(
                    length=link_length,
                    start_pos=pos + Vector((1, 0, 0)),
                    direction=Vector((1, 0, 0)),
                    name=f"HLink_{i}_{j}"
                )
            
            # Add vertical linkages (except last row)
            if j < 2:
                asm.add_linkage(
                    length=link_length,
                    start_pos=pos + Vector((0, 1, 0)),
                    direction=Vector((0, 1, 0)),
                    name=f"VLink_{i}_{j}"
                )
    
    # Note: For complex structures like this, might want use_boolean=False for speed
    mechanism = asm.combine(name="GridStructure", use_boolean=False)
    print(f"Created: {mechanism.name}")
    
    return mechanism


def example_4_custom_gate_topology():
    """Create a potential NAND gate topology"""
    print("Creating NAND gate topology...")
    
    # Clear scene
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()
    
    builder = LinkageBuilder(material_thickness=2.0)
    asm = MechanismAssembler(builder)
    
    # Fixed base/anchor points
    asm.add_wall(
        pos=Vector((0, -5, 0)),
        width=3,
        height=6,
        thickness=2,
        normal=Vector((1, 0, 0)),
        name="InputA_Anchor"
    )
    
    asm.add_wall(
        pos=Vector((0, 5, 0)),
        width=3,
        height=6,
        thickness=2,
        normal=Vector((1, 0, 0)),
        name="InputB_Anchor"
    )
    
    # Input A linkage (can be pushed/pulled)
    asm.add_linkage(
        length=15,
        start_pos=Vector((2, -5, 0)),
        direction=Vector((1, 0, 0)),
        name="InputA"
    )
    
    # Input B linkage
    asm.add_linkage(
        length=15,
        start_pos=Vector((2, 5, 0)),
        direction=Vector((1, 0, 0)),
        name="InputB"
    )
    
    # Central node where inputs meet
    central_node = Vector((17, 0, 0))
    asm.add_node(pos=central_node, name="LogicNode")
    
    # Output linkage
    asm.add_linkage(
        length=15,
        start_pos=central_node + Vector((1, 0, 0)),
        direction=Vector((1, 0, 0)),
        name="Output"
    )
    
    # Output anchor/stop
    asm.add_wall(
        pos=Vector((33, 0, 0)),
        width=3,
        height=6,
        thickness=2,
        normal=Vector((-1, 0, 0)),
        name="Output_Stop"
    )
    
    mechanism = asm.combine(name="NAND_Gate_Topology", use_boolean=True)
    print(f"Created: {mechanism.name}")
    
    return mechanism


# Run an example (uncomment the one you want)
if __name__ == "__main__":
    # mechanism = example_1_simple_lever()
    # mechanism = example_2_double_linkage()
    # mechanism = example_3_grid_structure()
    mechanism = example_4_custom_gate_topology()
    
    print("\nMechanism created successfully!")
    print(f"Name: {mechanism.name}")
    print(f"Vertices: {len(mechanism.data.vertices)}")
    print(f"Faces: {len(mechanism.data.polygons)}")

    
    bpy.ops.wm.save_as_mainfile(filepath="/tmp/example_mechanisms.blend")