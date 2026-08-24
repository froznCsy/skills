#!/usr/bin/env python3
"""Generate 0D model input file format."""
import os
from typing import List, Dict
from species_naming import get_molar_mass, get_lj_params


def _side_to_0d(side: str) -> str:
    """Tokenize one side of a COMSOL formula into 0D 'A + B + ...' form.

    Lexical scan that keeps ion charge suffixes and integer multipliers:
      'e+NF3'    -> 'e + NF3'
      '2e+NF3+'  -> '2e + NF3+'
      'F++NF3'   -> 'F+ + NF3'
    A '+/-' followed by a letter/digit is a separator; otherwise it is a
    charge suffix attached to the preceding species body.
    """
    toks = []
    i = 0
    n = len(side)
    while i < n:
        if side[i] in ' \t':
            i += 1
            continue
        j = i
        while j < n and side[j].isdigit():
            j += 1
        mult = int(side[i:j]) if j > i else 1
        start = j
        k = start
        while k < n and (side[k].isalpha() or side[k].isdigit()):
            k += 1
        p = k
        while p < n and side[p] in '+-':
            if p + 1 < n and (side[p + 1].isalpha() or side[p + 1].isdigit()):
                break
            p += 1
        name = side[start:k] + side[k:p]
        if name:
            toks.append(name if mult == 1 else f'{mult}{name}')
        i = max(p, start + 1)
    return ' + '.join(toks)


def format_0d_formula(formula: str) -> str:
    """Convert COMSOL-style formula to 0D format: A+B=>C+D -> A + B > C + D

    🔧 FIXED (2026-08-24): the previous implementation used a naive
    `split('+')`, which corrupted ion formulas ('2e+NF3+' became
    '2e + NF3 + ' with a dangling '+', 'F++NF3' became 'F +  + NF3').
    Now handled by the lexical scan in _side_to_0d.
    """
    if not formula:
        return ''
    if '=>' in formula:
        lhs, rhs = formula.split('=>', 1)
        return f'{_side_to_0d(lhs)} > {_side_to_0d(rhs)}'
    return formula


def generate_0d_species_section(species_list: List[Dict]) -> str:
    """Generate SECTION SPECIES for 0D model.
    
    Args:
        species_list: List of species dictionaries
        
    Returns:
        SECTION SPECIES content
    """
    lines = ["SECTION SPECIES"]
    
    for sp in species_list:
        name = sp['name']
        charge = sp.get('charge', 0)
        mass = sp.get('mass', get_molar_mass(name))
        density = sp.get('initial_density', 1e14)
        sp_type = sp.get('type', '')
        
        # Format: name, charge, mass, density, type
        if sp_type:
            lines.append(f"{name}, {charge}, {mass:.6e}, {density:.1e}, {sp_type}")
        else:
            lines.append(f"{name}, {charge}, {mass:.6e}, {density:.1e}")
    
    lines.append("END")
    return "\n".join(lines)


def generate_0d_reactions_section(
    electron_reactions: List[Dict],
    heavy_reactions: List[Dict]
) -> str:
    """Generate SECTION REACTIONS for 0D model.
    
    Electron-impact reactions with cross-section data use BOLSIG type,
    referencing the LXCat raw cross-section file by relative path:
        e + SiH4 > e + SiH4 : BOLSIG : database_SiH4/SiH4_xsecs.txt : 0.0 : ELASTIC/SiH4
    Reactions without cross-sections fall back to E_DEPENDENT rate fits.
    
    Args:
        electron_reactions: List of electron-impact reaction dictionaries
        heavy_reactions: List of heavy-particle reaction dictionaries
        
    Returns:
        SECTION REACTIONS content
    """
    lines = ["SECTION REACTIONS"]
    
    # Electron-impact reactions
    lines.append("# ---- Electron impact reactions ----")
    for rxn in electron_reactions:
        formula = format_0d_formula(rxn.get('formula_0d', rxn.get('formula', '')))
        rate_expr = rxn.get('rate_expression', '')
        energy_loss = rxn.get('energy_loss', rxn.get('threshold', 0))
        
        # If cross-section file provided, reference it via BOLSIG (priority)
        cs_file = rxn.get('cross_section_file', '')
        if cs_file:
            # BOLSIG: formula : BOLSIG : filepath : energy_loss : TYPE/species
            rxn_type = rxn.get('type', 'ELASTIC')
            target = rxn.get('target_species', '')
            lines.append(f"{formula} : BOLSIG : {cs_file} : {energy_loss} : {rxn_type}/{target}")
        elif rate_expr:
            rate_type = rxn.get('rate_type_0d', 'E_DEPENDENT')
            lines.append(f"{formula} : {rate_type} : {rate_expr} : {energy_loss}")
    
    # Heavy-particle reactions
    lines.append("# ---- Heavy particle reactions ----")
    for rxn in heavy_reactions:
        formula = format_0d_formula(rxn.get('formula_0d', rxn.get('formula', '')))
        rate_type = rxn.get('rate_type_0d', 'CONSTANT')
        rate_expr = rxn.get('rate_expression', '')
        energy_loss = rxn.get('energy_loss', 0)
        
        if rate_expr:
            lines.append(f"{formula} : {rate_type} : {rate_expr} : {energy_loss}")
    
    lines.append("END")
    return "\n".join(lines)


def generate_0d_file(
    gas: str,
    species_list: List[Dict],
    electron_reactions: List[Dict],
    heavy_reactions: List[Dict]
) -> str:
    """Generate complete 0D model input file content.
    
    Only includes: SECTION SPECIES and SECTION REACTIONS
    """
    lines = []
    
    # Header comment
    lines.append(f"# {gas} plasma global model (0-D)")
    lines.append("# Generated by plasma-reaction-finder skill")
    lines.append("")
    
    # Species section
    lines.append(generate_0d_species_section(species_list))
    lines.append("")
    
    # Reactions section
    lines.append(generate_0d_reactions_section(electron_reactions, heavy_reactions))
    
    return "\n".join(lines)


def save_0d_file(
    gas: str,
    species_list: List[Dict],
    electron_reactions: List[Dict],
    heavy_reactions: List[Dict],
    output_dir: str = '.',
    cross_section_dir: str = 'lxcat_raw'
) -> str:
    """Save 0D model input file.

    Args:
        gas: Gas formula
        species_list: species dicts
        electron_reactions: electron-impact reaction dicts
        heavy_reactions: heavy-particle reaction dicts
        output_dir: output directory
        cross_section_dir: directory (relative to output_dir) holding raw
            LXCat cross-section files referenced by BOLSIG entries.
    """
    content = generate_0d_file(gas, species_list, electron_reactions, heavy_reactions)
    filepath = os.path.join(output_dir, f"{gas}_global.inp")
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    return filepath


if __name__ == "__main__":
    # Test
    test_species = [
        {'name': 'e', 'charge': -1, 'mass': 9.10938356e-31, 'initial_density': 1e16, 'type': 'ELECTRON'},
        {'name': 'NH3', 'charge': 0, 'mass': 2.822e-26, 'initial_density': 1.2e20, 'type': 'CONSTRAINT GROUND_STATE LJ SIGMA=3.5e-10 EPSILON=300'},
        {'name': 'H', 'charge': 0, 'mass': 1.674e-27, 'initial_density': 1e14, 'type': 'LJ SIGMA=2.5e-10 EPSILON=100'},
        {'name': 'NH3+', 'charge': 1, 'mass': 2.822e-26, 'initial_density': 1e16, 'type': ''},
    ]
    test_electron = [
        {'formula': 'e+NH3=>NH2+H+e', 'formula_0d': 'e + NH3 > NH2 + H + e', 'rate_type_0d': 'E_DEPENDENT', 'rate_expression': '1.5e-13 * pow(Te,-0.5) * exp(-10.0/Te)', 'energy_loss': 4.0},
    ]
    test_heavy = [
        {'formula': 'NH3+NH3=>NH4++NH2', 'formula_0d': 'NH3 + NH3+ > NH4+ + NH2', 'rate_type_0d': 'CONSTANT', 'rate_expression': '2.6e-10', 'energy_loss': 0},
    ]
    
    print(generate_0d_file('NH3', test_species, test_electron, test_heavy))
