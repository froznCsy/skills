# COMSOL Plasma Module Species Naming Rules

## Overview

COMSOL Plasma Module uses specific naming conventions for species. This document details the rules for naming ions, excited states, ground states, and other species types.

## Basic Naming Rules

### Ground State Atoms and Molecules
- Use standard chemical symbols
- Examples: `H`, `N`, `O`, `NH3`, `H2`, `CH4`, `SF6`

### Ions
- Positive ions: Append `_1p` (singly charged), `_2p` (doubly charged), etc.
- Negative ions: Append `_1m` (singly charged), `_2m` (doubly charged), etc.
- Examples:
  - `H+` → internal tag `H_1p`
  - `O2+` → internal tag `O2_1p`
  - `SF5-` → internal tag `SF5_1m`
  - `O-` → internal tag `O_1m`

### Electrons
- Must be named `e` for auto-detection

## Excited State Naming

### Electronically Excited States
- Default format: `{species}x{state_identifier}`
- Examples:
  - `Hx2p` - Hydrogen 2p excited state
  - `Hx3p` - Hydrogen 3p excited state
  - `Nx2p` - Nitrogen 2p excited state
  - `Arx4p` - Argon 4p excited state

### Conflict Resolution
When different excited states produce naming conflicts:
- Add extra `x` letters to distinguish
- Example progression: `Hx2s` → `Hxx2s` → `Hxxx2s`
- Multiple `x` letters are allowed

### Vibrational States
- Format: `{species}v{n}` where n is the vibrational quantum number
- Examples:
  - `NH3v1` - NH3 first vibrational mode
  - `NH3v2v1` - Combination vibration
  - `H2v1` - H2 first vibrational state

### Rotational States
- Format: `{species}r{n}` where n is the rotational quantum number
- Examples:
  - `NH3r1` - NH3 first rotational state
  - `H2r1` - H2 first rotational state

### Combined Excited States
- Format: `{species}x{electronic_state}v{vibrational_state}`
- Example: `NH3x_Av1` - NH3 A-state with v1 vibration

## Preset Species in COMSOL

COMSOL provides predefined transport and thermodynamic data for:

### Rare Gases
- He, Ne, Ar, Kr, Xe

### Common Molecules
- H2, N2, O2, CO, CO2, H2O, NH3, CH4, SF6, etc.

### Common Radicals
- H, O, N, OH, CH, CH2, CH3, F, etc.

### Surface Species
- Use `(s)` suffix: `SiCl(s)`, `SiO2(s)`

## Species Properties Format

### Preset Species Data
```
SPECIES
PRESETSPECIESDATA
Ar=Ar
Ars=Ar
Ar_1p=Ar
END
```

### User-Defined Species
```
SPECIES
USERDEFINED
H       ! 0.00101 2.050e-10 145.000 0.000
H2      ! 0.00202 2.920e-10 38.0000 0.000
END
```

Four numbers after `!` (in order):
1. Molar mass (kg/mol)
2. Potential characteristic length (m)
3. Potential energy minimum (K)
4. Dipole moment (Debye)

## Important Notes

1. Species names are case-sensitive
2. Internal tags must be used in Constraint Groups, not GUI names
3. One species must be selected for mass constraint (typically dominant ground state)
4. Plasma must be initially charge-neutral
5. Every species must have loss mechanisms to prevent unbounded growth
