import bpy
import compliant_mechanisms.constants as constants
from scipy.spatial.transform import Rotation as R
import numpy as np
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def rotation_matrix_from_vector(vector):
    new_x = vector / np.linalg.norm(vector)
    new_z = np.array([0, 0, 1])
    new_y = np.cross(new_z, new_x)
    rotation_matrix = np.array([new_x, new_y, new_z])
    return rotation_matrix

def create_segment(collection, begin, end, thickness):
    logger.log(logging.INFO, f"Creating segment from {begin} to {end} with thickness {thickness}")
    angles = euler_angles_from_vector(np.array(end) - np.array(begin))
    rotation_matrix = rotation_matrix_from_vector(np.array(end) - np.array(begin))

    offset =  np.array([np.linalg.norm(np.array(end) - np.array(begin))/2, 0, constants.MECHANISM_HEIGHT/2]) @ rotation_matrix
    bpy.ops.mesh.primitive_cube_add(size=1.0, 
                                    location=(begin[0] + offset[0], begin[1] + offset[1], begin[2] + offset[2]), 
                                    scale=(np.linalg.norm(np.array(end) - np.array(begin)), thickness, constants.MECHANISM_HEIGHT),
                                    rotation=(angles[0], angles[1], angles[2])
                                    )


def euler_angles_from_vector(vector):
    new_x = vector / np.linalg.norm(vector)
    new_z = np.array([0, 0, -1])
    new_y = np.cross(new_z, new_x)
    rotation_matrix = np.array([new_x, new_y, new_z])
    rotation = R.from_matrix(rotation_matrix)
    euler_angles = rotation.as_euler('xyz', degrees=False)
    logger.log(logging.INFO, f"Euler angles: {euler_angles} from vector: {vector}")
    return euler_angles

def create_input(collection, begin, end):
    create_linkage(collection, begin, end)
    bpy.ops.mesh.primitive_cylinder_add(
        radius=constants.INPUT_WIDTH / 2,
        depth=constants.MECHANISM_HEIGHT,
        location=(begin[0], begin[1], begin[2] + constants.MECHANISM_HEIGHT/2),
        rotation=(0, 0, 0))


def create_linkage(collection, begin, end):
    mesh = bpy.data.meshes.new(f"{collection.name}_linkage")
    obj = bpy.data.objects.new(f"{collection.name}_linkage", mesh)
    collection.objects.link(obj)

    bpy.ops.mesh.primitive_cylinder_add(
        radius=constants.FLEX_WIDTH / 2,
        depth=constants.MECHANISM_HEIGHT,
        location=(begin[0], begin[1], begin[2] + constants.MECHANISM_HEIGHT/2),
        rotation=(0, 0, 0))    
    bpy.ops.mesh.primitive_cylinder_add(
        radius=constants.FLEX_WIDTH / 2,
        depth=constants.MECHANISM_HEIGHT,
        location=(end[0], end[1], end[2] + constants.MECHANISM_HEIGHT/2),
        rotation=(0, 0, 0))    

    # A linkage consists of a flexible portion, a rigid portion, and another flexible portion
    # We assume that the printer bed is at Y=0 and we're printing on the bed
    # The resulting mesh looks like A --====-- B for a linkage from point A to point B
    linkage_matrix = np.array([[1,0,0],
                               [0,1,0],
                               [0,0,1]])
    rotation = R.from_matrix(linkage_matrix)
    euler_angles = rotation.as_euler('xyz', degrees=True)
    
    linkage_length = np.linalg.norm(np.array(end) - np.array(begin))
    
    if linkage_length < 2.0 * constants.FLEX_LENGTH:
        create_segment(collection, begin, end, constants.FLEX_WIDTH)
        return
    
    linkage_direction = (np.array(end) - np.array(begin)) / linkage_length
    
    # since we know there's a rigid portion in the middle, figure out where it begins and ends
    rigid_begin = np.array(begin) + constants.FLEX_LENGTH * linkage_direction
    rigid_end = np.array(end) - constants.FLEX_LENGTH * linkage_direction
    
    # now create the three portions
    create_segment(collection, begin, rigid_begin, constants.FLEX_WIDTH)
    create_segment(collection, rigid_begin, rigid_end, constants.RIGID_WIDTH)
    create_segment(collection, rigid_end, end, constants.FLEX_WIDTH)

def create_serpentine_spring(collection, begin, end, width, num_windings=5):
    logger.log(logging.INFO, f"Creating serpentine spring from {begin} to {end}")
    begin_arr = np.array(begin)
    end_arr = np.array(end)
    
    vector = end_arr - begin_arr
    length = np.linalg.norm(vector)
    
    if length < 1e-5:
        return

    direction = vector / length
    
    # Calculate perpendicular vector in XY plane
    # Assuming Z is up (0,0,1)
    up = np.array([0, 0, 1])
    
    # If direction is vertical, handle gracefully
    if np.abs(np.dot(direction, up)) > 0.99:
        perp = np.array([1, 0, 0])
    else:
        perp_raw = np.cross(up, direction)
        perp = perp_raw / np.linalg.norm(perp_raw)
        
    # Calculate spacing
    # We have num_windings full transverse segments (crossings)
    # And num_windings + 1 internal axial segments
    # And 2 half-length axial segments at ends
    step = length / (num_windings + 2)
    
    current_pos = begin_arr
    
    # 1. Start Axial (Half segment)
    p_axial_start = current_pos + direction * (step / 2)
    create_segment(collection, current_pos, p_axial_start, constants.FLEX_WIDTH)
    current_pos = p_axial_start
    
    # 2. Out (Transverse, half width)
    side_direction = 1 
    p_out = current_pos + perp * (width / 2 * side_direction)
    create_segment(collection, current_pos, p_out, constants.FLEX_WIDTH)
    current_pos = p_out
    
    # 3. Windings
    for _ in range(num_windings):
        # Axial segment
        p_next_axial = current_pos + direction * step
        create_segment(collection, current_pos, p_next_axial, constants.FLEX_WIDTH)
        current_pos = p_next_axial
        
        # Transverse segment (full width)
        side_direction *= -1
        p_next_side = current_pos + perp * (width * side_direction)
        create_segment(collection, current_pos, p_next_side, constants.FLEX_WIDTH)
        current_pos = p_next_side
        
    # 4. Final Axial (after last crossing)
    p_pre_in_axial = current_pos + direction * step
    create_segment(collection, current_pos, p_pre_in_axial, constants.FLEX_WIDTH)
    current_pos = p_pre_in_axial
    
    # 5. In (Transverse, half width)
    p_in = current_pos - perp * (width / 2 * side_direction)
    create_segment(collection, current_pos, p_in, constants.FLEX_WIDTH)
    current_pos = p_in
    
    # 6. End Axial (Half segment)
    create_segment(collection, current_pos, end_arr, constants.FLEX_WIDTH)


        
