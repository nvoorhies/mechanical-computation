# Compliant Mechanism Logic Gates

A Python/Blender framework for procedurally generating 3D-printable logic gates using compliant mechanisms. Build mechanical computers where logic values (0/1) are encoded as physical push/pull motions.

## Overview

This project generates STL files for mechanical logic gates that use flexible elements instead of rigid linkages. Each gate is a single-piece 3D print with no assembly required - the logic is embedded in the geometry itself.

### Key Features

- **Pure mechanical computation**: No electronics, just physics
- **Single-piece prints**: Compliant mechanisms eliminate assembly
- **Composable**: Connect gates to build complex logic circuits
- **Material-aware design**: Optimized for PETG's flex properties
- **Procedural generation**: Define circuits as netlists, not manual CAD

## How It Works

### Compliant Mechanisms

Traditional mechanisms use hinges, bearings, and joints. Compliant mechanisms achieve the same motion through elastic deformation of flexible elements:

```
Rigid Mechanism:        Compliant Mechanism:
┌─────┐                 ┌─────┐
│  ●──┼──●              │  ~~~┼~~~  
└─────┘                 └─────┘
  Hinge                 Living hinge (thin flex section)
```

### NAND Gate Design

Our NAND gates use a **bistable beam mechanism**:

```
Input A ──→  ╔═══════════════╗  ──→ Output
Input B ──→  ║  Bistable     ║
             ║  Beam         ║
             ╚═══════════════╝

Truth Table:
A | B | Out
0 | 0 | 1   (beam relaxed, output extended)
0 | 1 | 1   (beam relaxed, one lever pushes)
1 | 0 | 1   (beam relaxed, one lever pushes)
1 | 1 | 0   (both levers snap beam, output retracts)
```

The gate defaults to output=1 (extended) via pre-curved beam bias. Only when BOTH inputs push do they overcome the bistable element and retract the output to 0.

## Installation

### Prerequisites

- **Blender 3.0+** with Python API
- **Python 3.7+** (comes with Blender)
- **3D Printer** capable of PETG printing

### Setup

```bash
# Clone the repository
git clone https://github.com/yourusername/compliant-logic-gates.git
cd compliant-logic-gates

# Option 1: Run scripts inside Blender's text editor
# - Open Blender
# - Switch to "Scripting" workspace
# - Open .py files and run with Alt+P

# Option 2: Run headless from command line
blender --background --python generate_circuit.py
```

## Usage

### Generate a Single NAND Gate

```python
import bpy
from compliant_nand import CompliantNANDMechanism

# Clear scene
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

# Create gate
gate = CompliantNANDMechanism(position=(0, 0, 0), scale=1.0)
collection = gate.generate_complete_gate("NAND_001")

# Export to STL
bpy.ops.export_mesh.stl(
    filepath="./output/nand_gate.stl",
    use_selection=False
)
```

### Generate a Circuit from Netlist

```python
from logic_circuit import LogicCircuit

# Define circuit
circuit = LogicCircuit()

# Add gates with positions (mm)
circuit.add_gate('G1', position=(0, 0, 0))
circuit.add_gate('G2', position=(40, 0, 0))
circuit.add_gate('G3', position=(20, 30, 0))

# Define connections: from_gate.port → to_gate.port
circuit.connect('G1', 'OUT', 'G2', 'A')
circuit.connect('G2', 'OUT', 'G1', 'B')  # Feedback loop
circuit.connect('G1', 'OUT', 'G3', 'A')

# Generate and export
circuit.generate_circuit()
bpy.ops.export_mesh.stl(filepath="./output/sr_latch.stl")
```

### Using Netlist Files

Create a netlist file `circuit.net`:

```
# SR Latch example
GATE G1 0 0 0
GATE G2 40 0 0
GATE G3 20 30 0

CONN G1.OUT G2.A
CONN G2.OUT G1.B
CONN G1.OUT G3.A
```

Then load and generate:

```python
from netlist_parser import load_netlist

circuit = load_netlist("circuit.net")
circuit.generate_circuit()
```

## Design Principles

### Material Selection: PETG

We use PETG for its superior properties in compliant mechanisms:

| Property | PLA | PETG | TPU |
|----------|-----|------|-----|
| Young's Modulus | 3500 MPa | 2100 MPa | 26 MPa |
| Yield Strength | 60 MPa | 50 MPa | 8 MPa |
| Fatigue Resistance | Poor | Good | Excellent |
| Print Difficulty | Easy | Medium | Hard |

**Why PETG wins:**
- Flexible enough for living hinges (unlike PLA)
- Strong enough for force transmission (unlike TPU)
- Good layer adhesion for durability
- 10,000+ flex cycles before fatigue

### Critical Dimensions

```python
# Tested values for PETG at 0.2mm layer height
LIVING_HINGE_THICKNESS = 0.4  # mm (2 layers minimum)
BEAM_THICKNESS = 0.8          # mm (flexes under 1-2N force)
ROD_CLEARANCE = 0.3           # mm (smooth sliding)
MIN_WALL_THICKNESS = 0.8      # mm (structural integrity)
```

### Stress Analysis

The framework includes stress calculations to validate designs:

```python
stress_info = gate.calculate_stress(force_newtons=0.5)
# Output: {'stress_mpa': 15.2, 'safety_factor': 3.3, 'safe': True}
```

**Safety criteria:**
- Operate below 40 MPa (80% of PETG yield)
- Safety factor > 2.0
- Max strain < 4% to avoid permanent deformation

## Print Settings

### Recommended Slicer Settings

```yaml
Material: PETG
Layer Height: 0.16 mm      # Finer for smooth flexing
First Layer: 0.2 mm
Nozzle Temp: 240°C
Bed Temp: 80°C
Print Speed: 40 mm/s       # Slower for accuracy
Perimeters: 3              # Strong outer walls
Infill: 30%                # Light infill for flexibility
Cooling: 50%               # PETG needs some cooling

# Critical for living hinges
Top/Bottom Layers: 3
Ensure Vertical Shell Thickness: Disabled  # Allow thin sections
```

### Orientation

```
Print orientation for living hinges:
┌─────────────┐
│ ~~~~~~~~~~~~│  ← Flex direction parallel to bed
│ ~~~~~~~~~~~~│     (layer lines parallel to bend)
└─────────────┘
```

**Why this matters:** Layer lines perpendicular to flex direction will delaminate.

## Project Structure

```
compliant-logic-gates/
├── README.md
├── requirements.txt
├── src/
│   ├── compliant_nand.py       # Core NAND gate generator
│   ├── logic_circuit.py         # Circuit assembly & netlist
│   ├── connecting_rods.py       # Inter-gate connections
│   ├── netlist_parser.py        # Parse .net files
│   └── stress_analysis.py       # FEA calculations
├── examples/
│   ├── single_gate.py
│   ├── sr_latch.py
│   ├── half_adder.py
│   └── 4bit_counter.py
├── netlists/
│   ├── sr_latch.net
│   ├── d_flipflop.net
│   └── full_adder.net
├── output/                      # Generated STL files
└── tests/
    ├── test_dimensions.py
    ├── test_stress.py
    └── validate_printability.py
```

## Examples

### SR Latch (Set-Reset Memory)

```python
# Cross-coupled NAND gates for 1-bit memory
circuit = LogicCircuit()
circuit.add_gate('S', position=(0, 10, 0))
circuit.add_gate('R', position=(0, -10, 0))
circuit.connect('S', 'OUT', 'R', 'A')  # Feedback
circuit.connect('R', 'OUT', 'S', 'B')  # Feedback
```

### Half Adder

```python
# Computes sum and carry of two bits
circuit = LogicCircuit()

# XOR gate (3 NANDs): A XOR B
circuit.add_gate('N1', position=(0, 0, 0))
circuit.add_gate('N2', position=(30, 10, 0))
circuit.add_gate('N3', position=(30, -10, 0))
circuit.add_gate('N4', position=(60, 0, 0))

# AND gate (2 NANDs): A AND B
circuit.add_gate('N5', position=(0, -30, 0))
circuit.add_gate('N6', position=(30, -30, 0))

# Connect XOR
circuit.connect('N1', 'OUT', 'N2', 'A')
circuit.connect('N1', 'OUT', 'N3', 'A')
circuit.connect('N2', 'OUT', 'N4', 'A')
circuit.connect('N3', 'OUT', 'N4', 'B')

# Connect AND
circuit.connect('N5', 'OUT', 'N6', 'A')
circuit.connect('N5', 'OUT', 'N6', 'B')
```

## Testing & Validation

### Design Rule Checks

```python
from validation import validate_design

gate = CompliantNANDMechanism(position=(0,0,0))
issues = validate_design(gate)

# Checks:
# - Minimum feature sizes
# - Clearances
# - Aspect ratios
# - Stress limits
# - Printability
```

### Physical Testing Protocol

1. **Single Gate Test**
   - Print one gate
   - Verify 0.5N actuation force
   - Test 100 cycles for binding
   - Measure output displacement

2. **Cyclic Testing**
   - Actuate 10,000 times
   - Check for plastic deformation
   - Inspect living hinges for cracks

3. **Circuit Test**
   - Verify truth table
   - Test all input combinations
   - Measure propagation delay (physical!)

## Limitations & Future Work

### Current Limitations

- **Force requirements**: ~0.5-1N per gate (limits fanout)
- **Propagation delay**: Mechanical (vs nanoseconds for electronics)
- **Size**: Each gate is ~30mm × 20mm
- **No amplification**: Output force ≈ input force
- **Wear**: PETG has finite cycle life (~10k-100k cycles)

### Planned Improvements

- [ ] **Force amplification**: Add lever mechanisms for cascading
- [ ] **Bistable latches**: True memory without constant force
- [ ] **Other gate types**: OR, AND, XOR directly (not just NAND)
- [ ] **Smaller designs**: Target 15mm gates for denser circuits
- [ ] **Auto-routing**: Automatic connection path planning
- [ ] **Simulation**: Pre-print mechanical simulation
- [ ] **Multi-material**: Combine PETG structure with TPU hinges

### Research Questions

- Can we achieve signal amplification in compliant mechanisms?
- What's the optimal bistable geometry for PETG?
- How to handle 3D routing without collisions?
- Can we create mechanical "pull-up resistors"?

## Contributing

Contributions welcome! Areas of interest:

- **Mechanism design**: Improved bistable elements
- **Material testing**: Characterize other materials
- **Circuit examples**: Complex logic functions
- **Simulation**: FEA integration for pre-validation
- **Documentation**: Assembly guides, tutorials

See `CONTRIBUTING.md` for guidelines.

## References

### Compliant Mechanisms

- Howell, L. L. (2001). *Compliant Mechanisms*. Wiley.
- Lobontiu, N. (2002). *Compliant Mechanisms: Design of Flexure Hinges*.

### Mechanical Computing

- Merkle, R. C. (1993). "Two Types of Mechanical Reversible Logic"
- Drexler, K. E. (1992). *Nanosystems: Molecular Machinery*

### 3D Printing

- PETG material datasheet: [link]
- Prusa PETG guide: https://help.prusa3d.com/materials

## License

MIT License - See LICENSE file for details

## Acknowledgments

Built with Blender's Python API and inspired by mechanical computing research. Thanks to the compliant mechanism and 3D printing communities for design principles and material testing data.

---

**Status**: Experimental - Early development phase  
**Last Updated**: 2026-01-20  
**Blender Version**: 4.0+  
**Tested Printers**: Prusa i3 MK3S+, Bambu Lab P1S