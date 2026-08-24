# COMSOL Plasma Module Species Naming Rules

## Overview

COMSOL Plasma Module uses specific naming conventions for species. This document details the rules for naming ions, excited states, ground states, and other species types.

> **⚠️ 命名铁律（2026-08-23 修正，用户指出）**: COMSOL 物种名**禁止下划线**（`_`）。
> 离子用 `+`/`-` 标记（每电荷一个符号），**不是** `_1p`/`_1m`。
> 依据: COMSOL 官方 "Creating Valid Species Names"（Chemical Reaction Engineering
> Module Users Guide）: *"special characters are not allowed as species names or
> part of species names (for example, (), [], *, #, and _)... Ions are labeled
> with one plus or minus sign per species charge added directly after the
> species name. For example, O++ represents an oxygen atom with a twofold
> positive charge; O2+ represents molecular oxygen with a single positive
> charge; and 2O+ represents two oxygen atoms, each with a single positive
> charge."*

## Basic Naming Rules

### Ground State Atoms and Molecules
- Use standard chemical symbols
- Examples: `H`, `N`, `O`, `NH3`, `H2`, `CH4`, `SF6`

### Ions (COMSOL: one `+`/`-` per charge, NO underscore)
- Positive ions: append `+` (single), `++` (double), `+++` (triple)...
- Negative ions: append `-` (single), `--` (double)...
- **物种名中禁止 `_`、括号、`*`、`#` 等特殊字符**；首字符必须为字母
- ⚠️ 注意: `A2+` 在 COMSOL 中表示 **A 的二聚体带单正电荷**（如 Ar2+ = 氩分子离子），
  **不是**双电荷！双电荷必须写作 `A++`
- Examples:
  - `H+` — 氢正离子（单电荷）
  - `H-` — 氢负离子
  - `O2+` — 氧分子离子（单正电荷，二聚体）
  - `O++` — 氧原子双正电荷
  - `SF5-` — SF5 负离子
  - `SiH4+` / `SiH4-` — 硅烷正/负离子
  - `SiH4++` / `SiH4++++` — 硅烷双/四正离子
- 旧约定 `_1p`/`_1m`/`_2p`/`_2m` 已废弃（COMSOL 非法），全部迁移为 `+`/`-`

### Electrons
- Must be named `e` for auto-detection

### 电离反应式写法（COMSOL 官方）
- 电离: `e+Ar=>2e+Ar+`（产物 `2e` 在前，离子在后——避免 `+` 歧义）
- 附着: `e+Ar=>Ar-`
- 参考 COMSOL alpha_to_gamma 教程: `e+Ar=>2e+Ar+` (Ionization, 15.8 eV)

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
Ar+=Ar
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
