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


        


