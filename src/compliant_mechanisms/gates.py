from linkage import create_segment, create_linkage, create_input
import constants
import bpy


# TODO(ncv): Get rid of magic numbers by defining gate dimensions in constants.py
# TODO(ncv): Parameterize gate creation with position 
def create_NAND_gate():
    gate_collection = bpy.data.collections.new("NAND_Gate")
    bpy.context.scene.collection.children.link(gate_collection)

    create_input(gate_collection, (50, 50, 0), (80, 50, 0))
    create_input(gate_collection, (50, 100, 0), (80, 100, 0))
    create_linkage(gate_collection, (80, 100, 0), (80, 50, 0))
    create_linkage(gate_collection, (80, 100, 0), (130, 75, 0))

    create_linkage(gate_collection, (80, 50, 0), (130, 75, 0))
    create_linkage(gate_collection, (130, 75, 0), (130, 25, 0))
    create_linkage(gate_collection, (132.5, 50, 0), (150, 50, 0))
    create_linkage(gate_collection, (130, 25, 0), (200, 25, 0)) 
    create_segment(gate_collection, (70, 54,0), (70,96,0), 10)

    create_segment(gate_collection, (65, 40, 0), end=(100, 40, 0), thickness=10)
    create_segment(gate_collection, (95, 40, 0), end=(95, 10, 0), thickness=10)
    create_segment(gate_collection, (90, 10, 0), end=(155, 10, 0), thickness=10)

    create_segment(gate_collection, (155, 5, 0), end=(155, 20, 0), thickness=10)
    create_segment(gate_collection, (155, 30, 0), end=(155, 115, 0), thickness=10)
    create_segment(gate_collection, (155, 110, 0), end=(65, 110, 0), thickness=10)

    create_segment(gate_collection, begin=(155, 15, constants.MECHANISM_HEIGHT), end=(155, 20, constants.MECHANISM_HEIGHT), thickness=10)
    create_segment(gate_collection, begin=(155, 18, constants.MECHANISM_HEIGHT + 2), end=(155, 23, constants.MECHANISM_HEIGHT + 2), thickness=10)
    create_segment(gate_collection, begin=(155, 20, constants.MECHANISM_HEIGHT + 4), end=(155, 30, constants.MECHANISM_HEIGHT + 4), thickness=10)
    create_segment(gate_collection, begin=(155, 27, constants.MECHANISM_HEIGHT + 2), end=(155, 33, constants.MECHANISM_HEIGHT + 2), thickness=10)
    create_segment(gate_collection, begin=(155, 31, constants.MECHANISM_HEIGHT), end=(155, 36, constants.MECHANISM_HEIGHT), thickness=10)

    create_segment(gate_collection, begin=(70, 40, constants.MECHANISM_HEIGHT), end=(70, 45, constants.MECHANISM_HEIGHT), thickness=10)
    create_segment(gate_collection, begin=(70, 43, constants.MECHANISM_HEIGHT + 2), end=(70, 48, constants.MECHANISM_HEIGHT + 2), thickness=10)
    create_segment(gate_collection, begin=(70, 45, constants.MECHANISM_HEIGHT + 4), end=(70, 55, constants.MECHANISM_HEIGHT + 4), thickness=10)
    create_segment(gate_collection, begin=(70, 52, constants.MECHANISM_HEIGHT + 2), end=(70, 58, constants.MECHANISM_HEIGHT + 2), thickness=10)
    create_segment(gate_collection, begin=(70, 56, constants.MECHANISM_HEIGHT), end=(70, 61, constants.MECHANISM_HEIGHT), thickness=10)

    create_segment(gate_collection, begin=(70, 90, constants.MECHANISM_HEIGHT), end=(70, 95, constants.MECHANISM_HEIGHT), thickness=10)
    create_segment(gate_collection, begin=(70, 93, constants.MECHANISM_HEIGHT + 2), end=(70, 98, constants.MECHANISM_HEIGHT + 2), thickness=10)
    create_segment(gate_collection, begin=(70, 95, constants.MECHANISM_HEIGHT + 4), end=(70, 105, constants.MECHANISM_HEIGHT + 4), thickness=10)
    create_segment(gate_collection, begin=(70, 102, constants.MECHANISM_HEIGHT + 2), end=(70, 108, constants.MECHANISM_HEIGHT + 2), thickness=10)
    create_segment(gate_collection, begin=(70, 106, constants.MECHANISM_HEIGHT), end=(70, 111, constants.MECHANISM_HEIGHT), thickness=10)

    return gate_collection

