"""
Mechanism assembler for composing linkages and walls into complete mechanisms.

Handles combining multiple parts using boolean operations or simple joining.
"""

import bpy
from mathutils import Vector


class MechanismAssembler:
    """Compose linkages, walls, and nodes into complete mechanisms"""

    def __init__(self, builder):
        """
        Initialize assembler.

        Args:
            builder: LinkageBuilder instance to use for creating parts
        """
        self.builder = builder
        self.parts = []
        self._part_metadata: list[dict] = []
        
    def add_linkage(self, length, start_pos, direction, name="Linkage"):
        """
        Add a linkage to the assembly.
        
        Args:
            length: total linkage length
            start_pos: Vector for starting position
            direction: Vector for linkage direction
            name: linkage name
            
        Returns:
            Created linkage object
        """
        linkage = self.builder.create_linkage(length, start_pos, direction, name)
        self.parts.append(linkage)
        self._part_metadata.append({
            "kind": "linkage",
            "name": name,
            "length": length,
            "start_pos": Vector(start_pos),
            "direction": Vector(direction),
        })
        return linkage
    
    def add_wall(self, pos, width, height, thickness, normal, name="Wall"):
        """
        Add a wall to the assembly.
        
        Args:
            pos: center position
            width: width perpendicular to normal
            height: height (Z direction)
            thickness: thickness along normal
            normal: Vector pointing outward from wall
            name: wall name
            
        Returns:
            Created wall object
        """
        wall = self.builder.create_wall(pos, width, height, thickness, normal, name)
        self.parts.append(wall)
        self._part_metadata.append({
            "kind": "wall",
            "name": name,
            "pos": Vector(pos),
            "width": width,
            "height": height,
            "thickness": thickness,
            "normal": Vector(normal),
        })
        return wall
    
    def add_node(self, pos, radius=None, name="Node"):
        """
        Add a connector node to the assembly.
        
        Args:
            pos: center position (Vector)
            radius: sphere radius (defaults to builder's material_thickness/2)
            name: node name
            
        Returns:
            Created node object
        """
        node = self.builder.create_connector_node(pos, radius, name)
        self.parts.append(node)
        self._part_metadata.append({
            "kind": "node",
            "name": name,
            "pos": Vector(pos),
            "radius": radius,
        })
        return node
    
    def add_custom_part(self, obj):
        """
        Add a custom Blender object to the assembly.
        
        Args:
            obj: Blender object to add
        """
        self.parts.append(obj)
    
    def combine(self, name="Mechanism", use_boolean=True):
        """
        Combine all parts into single object.
        
        Args:
            name: final object name
            use_boolean: if True, use boolean unions (slower but creates manifold mesh)
                        if False, just join meshes (faster but may not be manifold)
            
        Returns:
            Combined Blender object
        """
        if not self.parts:
            raise ValueError("No parts to combine")
        
        if use_boolean:
            return self._boolean_combine(name)
        else:
            return self._join_combine(name)
    
    def _boolean_combine(self, name):
        """
        Combine using boolean unions for manifold geometry.
        
        This is slower but produces proper manifold meshes suitable for 3D printing.
        """
        base = self.parts[0]
        base.name = f"{name}_base"
        
        for i, part in enumerate(self.parts[1:], 1):
            # Create boolean modifier
            mod = base.modifiers.new(name=f"Union_{i}", type='BOOLEAN')
            mod.operation = 'UNION'
            mod.object = part
            
            # Apply modifier
            bpy.context.view_layer.objects.active = base
            bpy.ops.object.modifier_apply(modifier=mod.name)
            
            # Remove merged object
            bpy.data.objects.remove(part, do_unlink=True)
        
        base.name = name
        return base
    
    def _join_combine(self, name):
        """
        Combine by joining meshes (faster but may not be manifold).
        
        This is faster than boolean operations but may leave internal faces
        and may not produce a proper manifold mesh.
        """
        bpy.ops.object.select_all(action='DESELECT')
        for part in self.parts:
            part.select_set(True)
        
        bpy.context.view_layer.objects.active = self.parts[0]
        bpy.ops.object.join()
        
        result = bpy.context.active_object
        result.name = name
        return result
    
    def clear(self):
        """Clear all parts from the assembly without deleting them from the scene."""
        self.parts.clear()
    
    def get_parts(self):
        """
        Get list of all parts in the assembly.
        
        Returns:
            List of Blender objects
        """
        return self.parts.copy()
    
    def get_bounds(self):
        """
        Calculate bounding box for all parts in the assembly.
        
        Returns:
            tuple: (min_corner Vector, max_corner Vector)
        """
        if not self.parts:
            return (Vector((0, 0, 0)), Vector((0, 0, 0)))
        
        # Initialize with first part's bounds
        first = self.parts[0]
        min_corner = Vector(first.bound_box[0])
        max_corner = Vector(first.bound_box[0])
        
        # Expand to encompass all parts
        for part in self.parts:
            for corner in part.bound_box:
                world_corner = part.matrix_world @ Vector(corner)
                min_corner.x = min(min_corner.x, world_corner.x)
                min_corner.y = min(min_corner.y, world_corner.y)
                min_corner.z = min(min_corner.z, world_corner.z)
                max_corner.x = max(max_corner.x, world_corner.x)
                max_corner.y = max(max_corner.y, world_corner.y)
                max_corner.z = max(max_corner.z, world_corner.z)
        
        return (min_corner, max_corner)

    def to_circuit_graph(self):
        """
        Convert the assembler's accumulated parts into a CircuitGraph.

        Uses _part_metadata recorded during add_* calls to reconstruct
        the circuit topology without re-inspecting Blender objects.

        Returns:
            CircuitGraph instance
        """
        from .circuit_graph import CircuitGraphBuilder

        gb = CircuitGraphBuilder()

        for meta in self._part_metadata:
            kind = meta["kind"]
            name = meta["name"]

            if kind == "wall":
                gb.add_wall(
                    name=name,
                    pos=meta["pos"],
                    width=meta["width"],
                    height=meta["height"],
                    thickness=meta["thickness"],
                    normal=meta["normal"],
                )
            elif kind == "linkage":
                start = meta["start_pos"]
                direction = meta["direction"].normalized()
                end = start + direction * meta["length"]
                gb.add_linkage(name=name, begin=start, end=end)
            elif kind == "node":
                gb.add_node(name=name, pos=meta["pos"])

        return gb.build()


def create_simple_lever(builder=None):
    """
    Example: Create a simple lever mechanism.
    
    Args:
        builder: Optional LinkageBuilder instance (creates default if None)
        
    Returns:
        Combined mechanism object
    """
    from .linkage_builder import LinkageBuilder
    
    if builder is None:
        builder = LinkageBuilder(material_thickness=2.0)
    
    # Clear scene
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()
    
    asm = MechanismAssembler(builder)
    
    # Left wall (anchor point)
    asm.add_wall(
        pos=Vector((0, 0, 5)),
        width=4,
        height=10,
        thickness=2,
        normal=Vector((1, 0, 0)),
        name="LeftAnchor"
    )
    
    # Horizontal linkage
    asm.add_linkage(
        length=20,
        start_pos=Vector((2, 0, 5)),
        direction=Vector((1, 0, 0)),
        name="Lever"
    )
    
    # Right wall (optional constraint)
    asm.add_wall(
        pos=Vector((22, 0, 5)),
        width=4,
        height=10,
        thickness=2,
        normal=Vector((-1, 0, 0)),
        name="RightStop"
    )
    
    # Combine
    mechanism = asm.combine(name="SimpleLever", use_boolean=True)
    return mechanism


def create_l_linkage(builder=None):
    """
    Example: Create an L-shaped linkage mechanism.
    
    Args:
        builder: Optional LinkageBuilder instance (creates default if None)
        
    Returns:
        Combined mechanism object
    """
    from .linkage_builder import LinkageBuilder
    
    if builder is None:
        builder = LinkageBuilder(material_thickness=2.0)
    
    # Clear scene
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()
    
    asm = MechanismAssembler(builder)
    
    # Base wall
    asm.add_wall(
        pos=Vector((0, 0, 5)),
        width=6,
        height=10,
        thickness=3,
        normal=Vector((1, 0, 0)),
        name="Base"
    )
    
    # Horizontal arm
    asm.add_linkage(
        length=15,
        start_pos=Vector((3, 0, 5)),
        direction=Vector((1, 0, 0)),
        name="HorizontalArm"
    )
    
    # Vertical arm connected to end of horizontal
    asm.add_linkage(
        length=12,
        start_pos=Vector((18, 0, 5)),
        direction=Vector((0, 0, 1)),
        name="VerticalArm"
    )
    
    # Optional: add connector node at joint
    asm.add_node(
        pos=Vector((18, 0, 5)),
        name="Joint"
    )
    
    mechanism = asm.combine(name="L_Linkage", use_boolean=True)
    return mechanism
