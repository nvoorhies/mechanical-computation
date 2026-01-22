"""
Linkage builder for compliant mechanisms using cylindrical sections.

Creates linkages with flexible ends and stiff middle sections,
all using extruded cylinders to avoid sharp corners.
"""

import bpy
import bmesh
from mathutils import Vector


class LinkageBuilder:
    """Build compliant mechanism linkages with cylindrical sections"""
    
    def __init__(self, material_thickness=2.0):
        """
        Initialize linkage builder.
        
        Args:
            material_thickness: diameter of stiff sections (mm)
        """
        self.material_thickness = material_thickness
        self.flex_diameter = 0.8        # Thin diameter for living hinge
        self.flex_length = 3.0          # Length of flexible section
        self.cylinder_segments = 16      # Smoothness of cylinders
        
    def create_linkage(self, length, start_pos, direction, name="Linkage"):
        """
        Create a linkage with flexible ends and stiff middle.
        
        Args:
            length: total length of linkage
            start_pos: Vector for starting position
            direction: Vector for linkage direction (will be normalized)
            name: object name
            
        Returns:
            Blender object representing the linkage
        """
        dir_vec = direction.normalized()
        
        # Calculate section lengths
        stiff_length = length - (2 * self.flex_length)
        if stiff_length < 0:
            raise ValueError(f"Linkage too short ({length}) for flexible sections (need > {2 * self.flex_length})")
        
        # Build segments
        segments = []
        
        # Start flexible section
        flex1_center = start_pos + dir_vec * (self.flex_length / 2)
        flex1 = self._create_cylinder_along_vector(
            center=flex1_center,
            direction=dir_vec,
            length=self.flex_length,
            radius=self.flex_diameter / 2,
            name=f"{name}_flex_start"
        )
        segments.append(flex1)
        
        # Stiff middle section
        stiff_center = start_pos + dir_vec * (self.flex_length + stiff_length / 2)
        stiff = self._create_cylinder_along_vector(
            center=stiff_center,
            direction=dir_vec,
            length=stiff_length,
            radius=self.material_thickness / 2,
            name=f"{name}_stiff"
        )
        segments.append(stiff)
        
        # End flexible section
        flex2_center = start_pos + dir_vec * (self.flex_length + stiff_length + self.flex_length / 2)
        flex2 = self._create_cylinder_along_vector(
            center=flex2_center,
            direction=dir_vec,
            length=self.flex_length,
            radius=self.flex_diameter / 2,
            name=f"{name}_flex_end"
        )
        segments.append(flex2)
        
        # Join all segments into single object
        linkage = self._join_objects(segments, name)
        
        return linkage
    
    def create_wall(self, pos, width, height, thickness, normal, name="Wall"):
        """
        Create a fixed wall/anchor point.
        
        Args:
            pos: center position (Vector)
            width: width perpendicular to normal
            height: height (Z direction)
            thickness: thickness along normal direction
            normal: Vector pointing outward from wall
            name: object name
            
        Returns:
            Blender object representing the wall
        """
        normal_vec = normal.normalized()
        
        # Create box oriented with normal
        bpy.ops.mesh.primitive_cube_add(size=1, location=pos)
        wall = bpy.context.active_object
        wall.name = name
        
        # Determine orientation
        up = Vector((0, 0, 1))
        right = normal_vec.cross(up).normalized()
        if right.length < 0.01:  # Normal is vertical
            right = Vector((1, 0, 0))
        
        wall.scale = (thickness, width, height)
        bpy.ops.object.transform_apply(scale=True)
        
        # Orient wall to face along normal
        default_normal = Vector((1, 0, 0))
        rotation_quat = default_normal.rotation_difference(normal_vec)
        wall.rotation_euler = rotation_quat.to_euler()
        
        return wall
    
    def _create_cylinder_along_vector(self, center, direction, length, radius, name):
        """
        Create a cylinder aligned along an arbitrary direction vector.
        
        Args:
            center: Vector for cylinder center point
            direction: Vector for cylinder axis (will be normalized)
            length: cylinder height/length
            radius: cylinder radius
            name: object name
            
        Returns:
            Blender object
        """
        dir_vec = direction.normalized()
        
        # Create cylinder at origin along Z axis (Blender default)
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=self.cylinder_segments,
            radius=radius,
            depth=length,
            location=(0, 0, 0)
        )
        
        cyl = bpy.context.active_object
        cyl.name = name
        
        # Rotate from Z-axis to desired direction
        z_axis = Vector((0, 0, 1))
        rotation_quat = z_axis.rotation_difference(dir_vec)
        cyl.rotation_euler = rotation_quat.to_euler()
        
        # Move to final position
        cyl.location = center
        
        return cyl
    
    def _join_objects(self, objects, name):
        """
        Join multiple objects into one.
        
        Args:
            objects: list of Blender objects to join
            name: name for resulting object
            
        Returns:
            Single joined Blender object
        """
        if not objects:
            return None
        
        # Deselect all
        bpy.ops.object.select_all(action='DESELECT')
        
        # Select all objects to join
        for obj in objects:
            obj.select_set(True)
        
        # Set first as active
        bpy.context.view_layer.objects.active = objects[0]
        
        # Join
        bpy.ops.object.join()
        
        result = bpy.context.active_object
        result.name = name
        
        return result
    
    def create_connector_node(self, pos, radius=None, name="Node"):
        """
        Create a spherical connector node for joining multiple linkages.
        
        Args:
            pos: center position (Vector)
            radius: sphere radius (defaults to material_thickness/2)
            name: object name
            
        Returns:
            Blender object
        """
        if radius is None:
            radius = self.material_thickness / 2
        
        bpy.ops.mesh.primitive_uv_sphere_add(
            radius=radius,
            location=pos,
            segments=self.cylinder_segments,
            ring_count=self.cylinder_segments // 2
        )
        
        node = bpy.context.active_object
        node.name = name
        
        return node
