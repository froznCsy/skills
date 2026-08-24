#!/usr/bin/env python3
"""COMSOL-compliant species naming tools."""
import re
from typing import Dict, List, Tuple, Optional


# Molar masses (kg/mol) for common species
MOLAR_MASSES = {
    'H': 0.00101,
    'He': 0.00403,
    'C': 0.01201,
    'N': 0.01401,
    'O': 0.01600,
    'F': 0.01900,
    'Si': 0.02809,
    'S': 0.03207,
    'Cl': 0.03545,
    'Ar': 0.03995,
}

# Lennard-Jones parameters (sigma in m, epsilon in K)
LJ_PARAMS = {
    'H': (2.5e-10, 100),
    'He': (2.1e-10, 10),
    'N': (3.0e-10, 120),
    'O': (2.8e-10, 110),
    'H2': (2.9e-10, 35),
    'N2': (3.7e-10, 71),
    'O2': (3.5e-10, 107),
    'NH3': (3.5e-10, 300),
    'CH4': (3.8e-10, 148),
}


def get_molar_mass(species: str) -> float:
    """Get molar mass for a species."""
    # Check direct match
    if species in MOLAR_MASSES:
        return MOLAR_MASSES[species]
    
    # For molecules, calculate from formula
    # Simple parser for formulas like NH3, H2O, CH4
    total = 0
    pattern = r'([A-Z][a-z]?)(\d*)'
    for match in re.finditer(pattern, species):
        element = match.group(1)
        count = int(match.group(2)) if match.group(2) else 1
        if element in MOLAR_MASSES:
            total += MOLAR_MASSES[element] * count
    
    return total if total > 0 else 0.01  # Default if parsing fails


def get_lj_params(species: str) -> Tuple[float, float]:
    """Get Lennard-Jones parameters (sigma, epsilon)."""
    if species in LJ_PARAMS:
        return LJ_PARAMS[species]
    # Default values
    return (3.0e-10, 100)


def generate_excited_state_name(
    base_species: str,
    state_id: str,
    existing_names: set
) -> str:
    """Generate unique excited state name with conflict resolution.
    
    Args:
        base_species: Base species name (e.g., 'H', 'NH3')
        state_id: State identifier (e.g., '2p', '3p', 'A', 'v1')
        existing_names: Set of already used names
        
    Returns:
        Unique species name following COMSOL naming rules
    """
    # Try standard format first: {base}x{state}
    base_name = f"{base_species}x{state_id}"
    
    if base_name not in existing_names:
        return base_name
    
    # Conflict: add extra x letters
    for extra_x in range(2, 10):
        candidate = f"{base_species}{'x' * extra_x}{state_id}"
        if candidate not in existing_names:
            return candidate
    
    # Fallback: shouldn't happen in practice
    return f"{base_species}x{state_id}_conflict"


def generate_ion_name(base_species: str, charge: int) -> str:
    """Generate ion species name (COMSOL rule: one +/- sign per charge).

    COMSOL "Creating Valid Species Names" (Chemical Reaction Engineering
    Module Users Guide): species names are letters+numbers+'+'/'-' only;
    special chars (including '_') are NOT allowed. Ions append one '+' or '-'
    sign PER charge directly after the name:
        A+  = singly-charged cation   A-  = singly-charged anion
        A++ = doubly-charged cation   A--- = triply-charged anion

    Args:
        base_species: Base neutral species name (e.g., 'SiH4', 'H')
        charge: Charge number (positive for cations, negative for anions)

    Returns:
        Ion species name (e.g., 'SiH4+', 'H-', 'SiH4++')
    """
    # Strip any existing charge symbols from base name
    clean_base = base_species.rstrip('+-')
    if charge == 0:
        return clean_base
    sign = '+' if charge > 0 else '-'
    return clean_base + sign * abs(charge)


def generate_vibrational_name(base_species: str, mode: int) -> str:
    """Generate vibrational state name."""
    return f"{base_species}v{mode}"


def generate_rotational_name(base_species: str, level: int) -> str:
    """Generate rotational state name."""
    return f"{base_species}r{level}"


def validate_species_name(name: str) -> Tuple[bool, str]:
    """Validate a species name against COMSOL rules.

    COMSOL valid species name: case-sensitive letters + numbers + '+'/'-'
    signs ONLY. Special characters (underscore '_', parens, '*', '#', etc.)
    are NOT allowed. First char must be a letter. Ions: one +/- per charge
    appended directly after the name (A+, A++, A-, A--).

    Returns:
        (is_valid, error_message)
    """
    if not re.match(r'^[A-Za-z][A-Za-z0-9+-]*$', name):
        return False, f"COMSOL 非法物种名 '{name}': 只允许字母/数字/+/-，首字符必须为字母（禁止下划线等特殊字符）"
    # Check electron
    if name == 'e':
        return True, ""
    # Charge signs may only appear as a TRAILING RUN (after the formula):
    #   SiH4+ / SiH4++ / H- / SF6-  OK
    #   Si+H4 / H+2 / 2H+           INVALID (signs or digits inside formula)
    # Split name into leading formula part and trailing sign run.
    m = re.match(r'^([A-Za-z][A-Za-z0-9]*)([+-]*)$', name)
    if not m:
        return False, f"COMSOL 非法物种名 '{name}': +/- 只能作为末尾电荷符号，公式部分仅含字母数字"
    return True, ""


def create_species_list(
    gas: str,
    products: List[Dict]
) -> List[Dict]:
    """Create a complete species list for a gas plasma.
    
    Args:
        gas: Target gas formula (e.g., 'NH3')
        products: List of product species with their properties
        
    Returns:
        List of species dictionaries with COMSOL-compliant names
    """
    species_list = []
    used_names = set()
    
    # Add electron
    species_list.append({
        'name': 'e',
        'charge': -1,
        'mass': 9.10938356e-31,
        'initial_density': 1e16,
        'type': 'ELECTRON'
    })
    used_names.add('e')
    
    # Add parent molecule
    parent_mass = get_molar_mass(gas)
    parent_lj = get_lj_params(gas)
    species_list.append({
        'name': gas,
        'charge': 0,
        'mass': parent_mass,
        'initial_density': 1.2e20,
        'type': f'CONSTRAINT GROUND_STATE LJ SIGMA={parent_lj[0]} EPSILON={parent_lj[1]}'
    })
    used_names.add(gas)
    
    # Add products
    for product in products:
        name = product['name']
        charge = product.get('charge', 0)
        is_excited = product.get('excited', False)
        
        # Generate COMSOL-compliant name
        if charge != 0:
            comsol_name = generate_ion_name(name, charge)
        elif is_excited:
            state_id = product.get('state_id', 'A')
            comsol_name = generate_excited_state_name(
                product.get('base_species', name), 
                state_id, 
                used_names
            )
        else:
            comsol_name = name
        
        if comsol_name in used_names:
            continue
            
        mass = get_molar_mass(name) if not is_excited else get_molar_mass(product.get('base_species', name))
        
        species_list.append({
            'name': comsol_name,
            'charge': charge,
            'mass': mass,
            'initial_density': product.get('density', 1e14),
            'type': 'EXCITED g=1' if is_excited else f'LJ SIGMA={get_lj_params(name)[0]} EPSILON={get_lj_params(name)[1]}'
        })
        used_names.add(comsol_name)
    
    return species_list


def species_list_to_section(species_list: List[Dict]) -> str:
    """Convert species list to SECTION SPECIES format."""
    lines = ["SECTION SPECIES"]
    for sp in species_list:
        line = f"{sp['name']}, {sp['charge']}, {sp['mass']:.6e}, {sp['initial_density']:.1e}"
        if 'type' in sp and sp['type']:
            line += f", {sp['type']}"
        lines.append(line)
    lines.append("END")
    return "\n".join(lines)


if __name__ == "__main__":
    # Test with NH3
    test_products = [
        {'name': 'H', 'charge': 0},
        {'name': 'N', 'charge': 0},
        {'name': 'NH2', 'charge': 0},
        {'name': 'NH', 'charge': 0},
        {'name': 'H2', 'charge': 0},
        {'name': 'N2', 'charge': 0},
        {'name': 'NH3', 'charge': 1},
        {'name': 'NH2', 'charge': 1},
        {'name': 'NH', 'charge': 1},
        {'name': 'N', 'charge': 1},
        {'name': 'H', 'charge': 1},
        {'name': 'H2', 'charge': 1},
        {'name': 'NH3', 'excited': True, 'state_id': 'A', 'base_species': 'NH3'},
    ]
    
    species = create_species_list('NH3', test_products)
    print(species_list_to_section(species))
