def main():
    print("Hello from mechanical-computation!")

import bpy
import bmesh
from mathutils import Vector, Matrix
import math


class CompliantNANDMechanism:
    """
    Detailed compliant NAND gate for PETG printing.
    
    Mechanism: Two input levers push against a bistable beam element.
    The beam is biased to the "pulled" (1) state. Only when both
    inputs push together do they overcome the bias and push output.
    """
    
    def __init__(self, position, scale=1.0):
        self.position = Vector(position)
        self.scale = scale
        
        # Dimensional parameters (mm) - tuned for PETG
        self.base_width = 20.0 * scale
        self.base_length = 30.0 * scale
        self.base_height = 8.0 * scale
        
        # Input/output rod parameters
        self.rod_diameter = 3.0 * scale
        self.rod_clearance = 0.3  # Clearance for smooth sliding
        self.rod_travel = 4.0 * scale  # Max push/pull distance
        
        # Compliant element parameters
        self.beam_thickness = 0.8 * scale  # Thin enough to flex
        self.beam_width = 4.0 * scale
        self.beam_length = 12.0 * scale
        self.beam_curve_height = 2.0 * scale  # Pre-curved for bias
        
        # Lever parameters
        self.lever_thickness = 1.6 * scale
        self.lever_length = 8.0 * scale
        self.lever_width = 3.0 * scale
        
        # Living hinge parameters
        self.hinge_thickness = 0.4 * scale  # Critical - must be thin
        self.hinge_width = 3.0 * scale
        self.hinge_length = 1.0 * scale
        
    def generate_complete_gate(self, name="NAND"):
        """Generate the complete gate assembly"""
        collection = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(collection)
        
        # Generate components
        base = self.create_base_housing(collection)
        self.create_input_guides(collection, 'A', offset_y=-6.0)
        self.create_input_guides(collection, 'B', offset_y=6.0)
        self.create_output_guide(collection)
        
        # Core mechanism - the heart of the NAND gate
        self.create_bistable_mechanism(collection)
        self.create_input_levers(collection)
        
        # Optional: Create actual rods (could be separate parts)
        self.create_rods(collection)
        
        return collection
    
    def create_base_housing(self, collection):
        """Create the main housing/base plate"""
        mesh = bpy.data.meshes.new(f"{collection.name}_base")
        obj = bpy.data.objects.new(f"{collection.name}_base", mesh)
        collection.objects.link(obj)
        
        bm = bmesh.new()
        
        # Create rectangular base
        hw = self.base_width / 2
        hl = self.base_length / 2
        hh = self.base_height / 2
        
        # Bottom vertices
        v0 = bm.verts.new(self.position + Vector((-hl, -hw, -hh)))
        v1 = bm.verts.new(self.position + Vector((hl, -hw, -hh)))
        v2 = bm.verts.new(self.position + Vector((hl, hw, -hh)))
        v3 = bm.verts.new(self.position + Vector((-hl, hw, -hh)))
        
        # Top vertices
        v4 = bm.verts.new(self.position + Vector((-hl, -hw, hh)))
        v5 = bm.verts.new(self.position + Vector((hl, -hw, hh)))
        v6 = bm.verts.new(self.position + Vector((hl, hw, hh)))
        v7 = bm.verts.new(self.position + Vector((-hl, hw, hh)))
        
        # Create faces
        bm.faces.new([v0, v1, v2, v3])  # Bottom
        bm.faces.new([v4, v5, v6, v7])  # Top
        bm.faces.new([v0, v1, v5, v4])  # Front
        bm.faces.new([v2, v3, v7, v6])  # Back
        bm.faces.new([v0, v3, v7, v4])  # Left
        bm.faces.new([v1, v2, v6, v5])  # Right
        
        bm.to_mesh(mesh)
        bm.free()
        
        return obj
    
    def create_input_guides(self, collection, label, offset_y):
        """
        Create guide holes for input rods.
        These are cylindrical holes with proper clearance.
        """
        guide_depth = self.base_length * 0.4
        
        # Position at front of housing
        pos = self.position + Vector((
            -self.base_length / 2 + guide_depth / 2,
            offset_y * self.scale,
            0
        ))
        
        # Create cylinder for boolean subtraction
        bpy.ops.mesh.primitive_cylinder_add(
            radius=(self.rod_diameter + self.rod_clearance) / 2,
            depth=guide_depth,
            location=pos,
            rotation=(0, math.pi/2, 0)
        )
        
        guide = bpy.context.active_object
        guide.name = f"{collection.name}_input_guide_{label}"
        
        for coll in guide.users_collection:
            coll.objects.unlink(guide)
        collection.objects.link(guide)
        
        return guide
    
    def create_output_guide(self, collection):
        """Create guide hole for output rod"""
        guide_depth = self.base_length * 0.4
        
        pos = self.position + Vector((
            self.base_length / 2 - guide_depth / 2,
            0,
            0
        ))
        
        bpy.ops.mesh.primitive_cylinder_add(
            radius=(self.rod_diameter + self.rod_clearance) / 2,
            depth=guide_depth,
            location=pos,
            rotation=(0, math.pi/2, 0)
        )
        
        guide = bpy.context.active_object
        guide.name = f"{collection.name}_output_guide"
        
        for coll in guide.users_collection:
            coll.objects.unlink(guide)
        collection.objects.link(guide)
        
        return guide
    
    def create_bistable_mechanism(self, collection):
        """
        Create the central bistable beam element.
        This is a pre-curved flexible beam that:
        1. Has two stable positions (bistable)
        2. Defaults to "extended" position (output = 1)
        3. Requires both inputs to snap to "compressed" (output = 0)
        """
        mesh = bpy.data.meshes.new(f"{collection.name}_bistable_beam")
        obj = bpy.data.objects.new(f"{collection.name}_bistable_beam", mesh)
        collection.objects.link(obj)
        
        bm = bmesh.new()
        
        # Create curved beam profile
        segments = 20
        curve_points = []
        
        for i in range(segments + 1):
            t = i / segments
            
            # Parametric curve - S-shaped for bistability
            x = (t - 0.5) * self.beam_length
            y = 0
            # Use sine curve with offset for pre-curvature
            z = math.sin(t * math.pi) * self.beam_curve_height + self.beam_thickness/2
            
            curve_points.append(Vector((x, y, z)) + self.position)
        
        # Create beam cross-section at each point
        cross_section_verts = []
        hw = self.beam_width / 2
        ht = self.beam_thickness / 2
        
        for point in curve_points:
            # Create 4 vertices for rectangular cross-section
            v1 = bm.verts.new(point + Vector((0, -hw, -ht)))
            v2 = bm.verts.new(point + Vector((0, hw, -ht)))
            v3 = bm.verts.new(point + Vector((0, hw, ht)))
            v4 = bm.verts.new(point + Vector((0, -hw, ht)))
            cross_section_verts.append([v1, v2, v3, v4])
        
        # Connect cross-sections to form beam
        for i in range(len(cross_section_verts) - 1):
            curr = cross_section_verts[i]
            next = cross_section_verts[i + 1]
            
            # Create quad faces connecting sections
            bm.faces.new([curr[0], next[0], next[1], curr[1]])
            bm.faces.new([curr[1], next[1], next[2], curr[2]])
            bm.faces.new([curr[2], next[2], next[3], curr[3]])
            bm.faces.new([curr[3], next[3], next[0], curr[0]])
        
        # Cap ends
        bm.faces.new(cross_section_verts[0])
        bm.faces.new(cross_section_verts[-1][::-1])
        
        bm.to_mesh(mesh)
        bm.free()
        
        return obj
    
    def create_input_levers(self, collection):
        """
        Create lever arms connected to input rods via living hinges.
        These push against the bistable beam.
        """
        for i, label in enumerate(['A', 'B']):
            offset_y = (-6.0 if label == 'A' else 6.0) * self.scale
            
            mesh = bpy.data.meshes.new(f"{collection.name}_lever_{label}")
            obj = bpy.data.objects.new(f"{collection.name}_lever_{label}", mesh)
            collection.objects.link(obj)
            
            bm = bmesh.new()
            
            # Lever arm base position
            lever_base_x = -self.base_length / 4
            lever_base = self.position + Vector((lever_base_x, offset_y, 0))
            
            # Create lever arm body
            hw = self.lever_width / 2
            ht = self.lever_thickness / 2
            hl = self.lever_length / 2
            
            # Lever vertices
            v0 = bm.verts.new(lever_base + Vector((-hl, -hw, -ht)))
            v1 = bm.verts.new(lever_base + Vector((hl, -hw, -ht)))
            v2 = bm.verts.new(lever_base + Vector((hl, hw, -ht)))
            v3 = bm.verts.new(lever_base + Vector((-hl, hw, -ht)))
            v4 = bm.verts.new(lever_base + Vector((-hl, -hw, ht)))
            v5 = bm.verts.new(lever_base + Vector((hl, -hw, ht)))
            v6 = bm.verts.new(lever_base + Vector((hl, hw, ht)))
            v7 = bm.verts.new(lever_base + Vector((-hl, hw, ht)))
            
            # Create faces
            bm.faces.new([v0, v1, v2, v3])
            bm.faces.new([v4, v5, v6, v7])
            bm.faces.new([v0, v1, v5, v4])
            bm.faces.new([v2, v3, v7, v6])
            bm.faces.new([v0, v3, v7, v4])
            bm.faces.new([v1, v2, v6, v5])
            
            # Add living hinge connection to base
            hinge_pos = lever_base + Vector((-hl - self.hinge_length/2, 0, 0))
            self.create_living_hinge(bm, hinge_pos)
            
            bm.to_mesh(mesh)
            bm.free()
    
    def create_living_hinge(self, bm, position):
        """
        Create a living hinge - ultra-thin flexible section.
        Critical for PETG: Must be thin enough to flex repeatedly.
        """
        hw = self.hinge_width / 2
        ht = self.hinge_thickness / 2  # Very thin!
        hl = self.hinge_length / 2
        
        v0 = bm.verts.new(position + Vector((-hl, -hw, -ht)))
        v1 = bm.verts.new(position + Vector((hl, -hw, -ht)))
        v2 = bm.verts.new(position + Vector((hl, hw, -ht)))
        v3 = bm.verts.new(position + Vector((-hl, hw, -ht)))
        v4 = bm.verts.new(position + Vector((-hl, -hw, ht)))
        v5 = bm.verts.new(position + Vector((hl, -hw, ht)))
        v6 = bm.verts.new(position + Vector((hl, hw, ht)))
        v7 = bm.verts.new(position + Vector((-hl, hw, ht)))
        
        bm.faces.new([v0, v1, v2, v3])
        bm.faces.new([v4, v5, v6, v7])
        bm.faces.new([v0, v1, v5, v4])
        bm.faces.new([v2, v3, v7, v6])
        bm.faces.new([v0, v3, v7, v4])
        bm.faces.new([v1, v2, v6, v5])
    
    def create_rods(self, collection):
        """Create the actual push/pull rods (optional - could be separate)"""
        # Input rods
        for i, label in enumerate(['A', 'B']):
            offset_y = (-6.0 if label == 'A' else 6.0) * self.scale
            
            rod_pos = self.position + Vector((
                -self.base_length / 2 - self.rod_travel,
                offset_y,
                0
            ))
            
            bpy.ops.mesh.primitive_cylinder_add(
                radius=self.rod_diameter / 2,
                depth=self.rod_travel * 2,
                location=rod_pos,
                rotation=(0, math.pi/2, 0)
            )
            
            rod = bpy.context.active_object
            rod.name = f"{collection.name}_rod_input_{label}"
            
            for coll in rod.users_collection:
                coll.objects.unlink(rod)
            collection.objects.link(rod)
        
        # Output rod
        rod_pos = self.position + Vector((
            self.base_length / 2 + self.rod_travel,
            0,
            0
        ))
        
        bpy.ops.mesh.primitive_cylinder_add(
            radius=self.rod_diameter / 2,
            depth=self.rod_travel * 2,
            location=rod_pos,
            rotation=(0, math.pi/2, 0)
        )
        
        rod = bpy.context.active_object
        rod.name = f"{collection.name}_rod_output"
        
        for coll in rod.users_collection:
            coll.objects.unlink(rod)
        collection.objects.link(rod)
    
    def calculate_stress(self, force_newtons=1.0):
        """
        Calculate stress in the beam for design validation.
        Uses beam bending formula: σ = M*c/I
        """
        # Moment of inertia for rectangular cross-section
        I = (self.beam_width * self.beam_thickness**3) / 12
        
        # Distance from neutral axis to outer fiber
        c = self.beam_thickness / 2
        
        # Bending moment (simplified - assumes cantilever)
        M = force_newtons * (self.beam_length / 2)
        
        # Stress (MPa)
        stress = (M * c / I) * 1000  # Convert to MPa
        
        return {
            'stress_mpa': stress,
            'yield_strength': 50,  # PETG yield strength
            'safety_factor': 50 / stress if stress > 0 else float('inf'),
            'safe': stress < 40  # Stay below 80% of yield
        }


# Usage example
def generate_nand_gate():
    """Generate a single NAND gate"""
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    
    gate = CompliantNANDMechanism(position=(0, 0, 0), scale=1.0)
    collection = gate.generate_complete_gate("NAND_Gate_001")
    
    # Print stress analysis
    stress_info = gate.calculate_stress(force_newtons=0.5)
    print(f"\n=== Stress Analysis ===")
    print(f"Max stress: {stress_info['stress_mpa']:.2f} MPa")
    print(f"Safety factor: {stress_info['safety_factor']:.2f}")
    print(f"Safe to print: {stress_info['safe']}")
    
    # Join all objects for single STL export
    bpy.ops.object.select_all(action='DESELECT')
    for obj in collection.objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = collection.objects[0]
    
    return collection

# Generate and export
#gate_collection = generate_nand_gate()

# Export to STL
#bpy.ops.wm.stl_export(
#    filepath="/tmp/compliant_nand_gate.stl",
#    export_selected_objects=True,
#    global_scale=1.0,
#    apply_modifiers=True
#)

def fast_union_all(target_name="UnionResult"):
    """
    Fast union by joining first, then using remesh modifier.
    Not as precise as boolean unions, but much faster for many objects.
    """
    mesh_objects = [obj for obj in bpy.context.scene.objects if obj.type == 'MESH']
    
    if not mesh_objects:
        return None
    
    # Select all mesh objects
    bpy.ops.object.select_all(action='DESELECT')
    for obj in mesh_objects:
        obj.select_set(True)
    
    bpy.context.view_layer.objects.active = mesh_objects[0]
    
    # Join all into one
    bpy.ops.object.join()
    
    result = bpy.context.active_object
    result.name = target_name
    
    # Optional: Add remesh modifier for manifold mesh
    # remesh = result.modifiers.new(name="Remesh", type='REMESH')
    # remesh.mode = 'VOXEL'
    # remesh.voxel_size = 0.1  # Adjust for your scale
    # bpy.ops.object.modifier_apply(modifier="Remesh")
    
    return result

import compliant_mechanisms.linkage as linkage
import compliant_mechanisms.constants as constants

gate_collection = bpy.data.collections.new("GateCollection")
bpy.context.scene.collection.children.link(gate_collection)

#linkage.create_linkage(gate_collection, (0, 0, 0), (40, 0, 0))
#linkage.create_linkage(gate_collection, (40, 0, 0), (20, 30, 0))
#linkage.create_linkage(gate_collection, (40, 0, 0), (40, -30, 0))

#linkage.create_linkage(gate_collection, (20, 30, 0), (20, -30, 0))

linkage.create_input(gate_collection, (50, 50, 0), (80, 50, 0))
linkage.create_input(gate_collection, (50, 100, 0), (80, 100, 0))
linkage.create_linkage(gate_collection, (80, 100, 0), (80, 50, 0))

linkage.create_linkage(gate_collection, (80, 75, 0), (130, 75, 0))

linkage.create_linkage(gate_collection, (130, 75, 0), (130, 25, 0))
linkage.create_linkage(gate_collection, (132.5, 50, 0), (150, 50, 0))
linkage.create_input(gate_collection, end=(130, 25, 0), begin= (200, 25, 0)) 

linkage.create_segment(gate_collection, (70, 54,0), (70,96,0), 10)

linkage.create_segment(gate_collection, (65, 40, 0), end=(100, 40, 0), thickness=10)
linkage.create_segment(gate_collection, (95, 40, 0), end=(95, 10, 0), thickness=10)
linkage.create_segment(gate_collection, (90, 10, 0), end=(155, 10, 0), thickness=10)

linkage.create_segment(gate_collection, (155, 5, 0), end=(155, 20, 0), thickness=10)
linkage.create_segment(gate_collection, (155, 30, 0), end=(155, 115, 0), thickness=10)
linkage.create_segment(gate_collection, (155, 110, 0), end=(65, 110, 0), thickness=10)

linkage.create_segment(gate_collection, begin=(155, 15, constants.MECHANISM_HEIGHT), end=(155, 20, constants.MECHANISM_HEIGHT), thickness=10)
linkage.create_segment(gate_collection, begin=(155, 18, constants.MECHANISM_HEIGHT + 2), end=(155, 23, constants.MECHANISM_HEIGHT + 2), thickness=10)
linkage.create_segment(gate_collection, begin=(155, 20, constants.MECHANISM_HEIGHT + 4), end=(155, 30, constants.MECHANISM_HEIGHT + 4), thickness=10)
linkage.create_segment(gate_collection, begin=(155, 27, constants.MECHANISM_HEIGHT + 2), end=(155, 33, constants.MECHANISM_HEIGHT + 2), thickness=10)
linkage.create_segment(gate_collection, begin=(155, 31, constants.MECHANISM_HEIGHT), end=(155, 36, constants.MECHANISM_HEIGHT), thickness=10)

linkage.create_segment(gate_collection, begin=(70, 40, constants.MECHANISM_HEIGHT), end=(70, 45, constants.MECHANISM_HEIGHT), thickness=10)
linkage.create_segment(gate_collection, begin=(70, 43, constants.MECHANISM_HEIGHT + 2), end=(70, 48, constants.MECHANISM_HEIGHT + 2), thickness=10)
linkage.create_segment(gate_collection, begin=(70, 45, constants.MECHANISM_HEIGHT + 4), end=(70, 55, constants.MECHANISM_HEIGHT + 4), thickness=10)
linkage.create_segment(gate_collection, begin=(70, 52, constants.MECHANISM_HEIGHT + 2), end=(70, 58, constants.MECHANISM_HEIGHT + 2), thickness=10)
linkage.create_segment(gate_collection, begin=(70, 56, constants.MECHANISM_HEIGHT), end=(70, 61, constants.MECHANISM_HEIGHT), thickness=10)

linkage.create_segment(gate_collection, begin=(70, 90, constants.MECHANISM_HEIGHT), end=(70, 95, constants.MECHANISM_HEIGHT), thickness=10)
linkage.create_segment(gate_collection, begin=(70, 93, constants.MECHANISM_HEIGHT + 2), end=(70, 98, constants.MECHANISM_HEIGHT + 2), thickness=10)
linkage.create_segment(gate_collection, begin=(70, 95, constants.MECHANISM_HEIGHT + 4), end=(70, 105, constants.MECHANISM_HEIGHT + 4), thickness=10)
linkage.create_segment(gate_collection, begin=(70, 102, constants.MECHANISM_HEIGHT + 2), end=(70, 108, constants.MECHANISM_HEIGHT + 2), thickness=10)
linkage.create_segment(gate_collection, begin=(70, 106, constants.MECHANISM_HEIGHT), end=(70, 111, constants.MECHANISM_HEIGHT), thickness=10)

linkage.create_serpentine_spring(gate_collection, begin=(132, 65, 0), end=(150, 65, 0), width=10, num_windings=3)

fast_union_all(target_name="UnionResult")


bpy.ops.wm.save_as_mainfile(filepath="/tmp/compliant_mechanisms.blend")
bpy.ops.wm.stl_export(
    filepath="/tmp/compliant_mechanisms.stl",
    export_selected_objects=True,
    global_scale=0.5,
    apply_modifiers=True
)

if __name__ == "__main__":
    main()

