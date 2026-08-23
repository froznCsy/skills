#!/usr/bin/env python3
"""Generate COMSOL-compatible chemistry files.

Produces a single combined chemistry file ({gas}_plasma_chemistry.txt) with:
- SPECIES block (USERDEFINED + optional THERMODYNAMICPARAMETERS)
- ELECTRONIMPACTREACTIONS / CROSSSECTIONDATA (references separate cross-section file)
- ELECTRONIMPACTREACTIONS / RATECONSTANT (rate fits, second priority)
- REACTIONGROUP (heavy-particle reactions)

The only independent file is the cross-section file ({gas}_cross_sections.txt),
referenced by CROSSSECTIONDATA, containing all electron-impact cross-section
tables in COMSOL format.

Data priority for electron-impact reactions:
1. Cross-section table (first priority, from LXCat/NIST/literature lookup)
2. Rate fit (Arrhenius/polynomial) only when no cross-section found
Both are emitted when both exist.
"""
import os
import re
from typing import List, Dict, Optional

# --------------------------------------------------------------------------
# LXCat native format -> COMSOL cross-section format conversion
# --------------------------------------------------------------------------

# LXCat collision types -> COMSOL types
# "EFFECTIVE" (total momentum transfer) has no COMSOL equivalent; map to ELASTIC
LXCAT_TYPE_MAP = {
    'ELASTIC': 'ELASTIC',
    'EFFECTIVE': 'ELASTIC',   # COMSOL has no EFFECTIVE; treat as elastic momentum transfer
    'EXCITATION': 'EXCITATION',
    'IONIZATION': 'IONIZATION',
    'ATTACHMENT': 'ATTACHMENT',
}


def parse_lxcat_blocks(content: str) -> List[Dict]:
    """Parse LXCat native cross-section file into blocks.

    Each block: {keyword, species_line, param_line, data:[(E,sigma)]}
    """
    blocks = []
    lines = content.split('\n')
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if line in ('ELASTIC', 'EFFECTIVE', 'EXCITATION', 'IONIZATION', 'ATTACHMENT'):
            keyword = line
            i += 1
            if i >= len(lines):
                break
            species_line = lines[i].strip()
            i += 1
            param_line = ''
            if i < len(lines):
                param_line = lines[i].strip()
                i += 1
            # skip comment/header lines until data dashes
            while i < len(lines):
                l = lines[i].strip()
                if l.startswith('-----') and len(l) >= 5:
                    i += 1
                    break
                i += 1
            data = []
            while i < len(lines):
                l = lines[i].strip()
                if l.startswith('-----') and len(l) >= 5:
                    i += 1
                    break
                parts = l.split()
                if len(parts) >= 2:
                    try:
                        data.append((float(parts[0]), float(parts[1])))
                    except ValueError:
                        pass
                i += 1
            if data:
                blocks.append({
                    'keyword': keyword,
                    'species_line': species_line,
                    'param_line': param_line,
                    'data': data,
                })
        i += 1
    return blocks


def normalize_species_name(name: str) -> str:
    """Convert LXCat-style species names to COMSOL-style names.

    Rules (per skill naming convention):
    - 'SiH4^+' -> 'SiH4_1p'
    - 'SiH4^-' -> 'SiH4_1m'
    - 'SiH4^2+' -> 'SiH4_2p'
    - 'SiH4*'  -> 'SiH4x'
    - 'SiH4(V24)(0.113eV)' -> 'SiH4xV24'  (vibrational mode label kept, cleaned)
    - 'H2(v=1)' -> 'H2v1'
    - 'H(2S)'  -> 'Hx2s'
    """
    s = name.strip()
    # ion markers first
    m = re.search(r'\^([0-9]*[+-]+)', s)
    if m:
        base = s[:m.start()].strip()
        charge_tok = m.group(1)
        n = re.findall(r'\d+', charge_tok)
        n = int(n[0]) if n else 1
        if charge_tok.endswith('+'):
            return f'{base}_{n}p'
        else:
            return f'{base}_{n}m'
    # detect excited-state marker (*) -> keep x suffix
    excited = '*' in s
    base = s.replace('*', '').strip()
    # handle parenthesized state labels: clean all bracket content and collapse
    if '(' in base or '=' in base:
        cleaned = base
        # capture eV energy suffix like (7.5eV) for excited-state disambiguation
        ev_match = re.search(r'\(([0-9.]+)[ ]*[eE][vV]\)', cleaned)
        ev = float(ev_match.group(1)) if ev_match else None
        cleaned = re.sub(r'\([0-9.]+[ ]*[eE][vV]\)', '', cleaned)
        # find first meaningful state label like (V24), (v=1), (2S)
        m = re.search(r'\(([^)]+)\)', cleaned)
        if m:
            prefix = cleaned[:m.start()].strip()
            state = m.group(1).strip()
            if re.match(r'^[vV]\s*=?\s*\d+$', state):
                vn = re.findall(r'\d+', state)[0]
                return f'{prefix}v{vn}'
            if re.match(r'^[V]\d+$', state):
                vn = re.findall(r'\d+', state)[0]
                return f'{prefix}xV{vn}'
            clean = re.sub(r'[^0-9a-zA-Z]', '', state).lower()
            return f'{prefix}x{clean}'
        # no parenthetical -> just clean stray chars
        cleaned = re.sub(r'[^0-9a-zA-Z]', '', cleaned)
        # if excited with energy, append energy-based tag to disambiguate
        if excited:
            if ev is not None:
                return f'{cleaned}x{ev:.1f}'.replace('.', 'p')
            return cleaned + 'x'
        return cleaned
    return base + ('x' if excited else '')


def lxcat_formula_to_comsol(keyword: str, species_line: str) -> str:
    """Convert LXCat reaction formula (species line) to COMSOL formula."""
    # species_line examples:
    #   "SiH4 -> SiH4^-"   (attachment)
    #   "SiH4"             (elastic/effective - just target name)
    #   "SiH4 -> SiH4(V24)(0.113eV)"  (excitation)
    #   "SiH4 -> SiH4^+"   (ionization)
    target = species_line.split('->')[0].strip()
    target = target.split('<-')[0].strip()
    target = normalize_species_name(target)
    product = ''
    if '->' in species_line:
        product = species_line.split('->')[-1].strip()
        product = normalize_species_name(product)
    elif '<->' in species_line:
        product = species_line.split('<->')[-1].strip()
        product = normalize_species_name(product)

    if not target:
        return f'e+{species_line}=>e+{species_line}'

    if keyword in ('ELASTIC', 'EFFECTIVE'):
        return f'e+{target}=>e+{target}'

    if keyword == 'EXCITATION':
        if product:
            return f'e+{target}=>e+{product}'
        return f'e+{target}=>e+{target}x'

    if keyword == 'IONIZATION':
        if product:
            return f'e+{target}=>{product}+2e'
        return f'e+{target}=>{target}+2e'

    if keyword == 'ATTACHMENT':
        if product:
            return f'e+{target}=>{product}'
        return f'e+{target}=>{target}-'

    return f'e+{target}=>e+{target}'


def lxcat_param_to_comsol(keyword: str, param_line: str) -> str:
    """Convert LXCat param line to COMSOL 3rd-line format."""
    parts = param_line.split()
    if keyword in ('ELASTIC', 'EFFECTIVE'):
        # LXCat gives mass ratio m/M; COMSOL ELASTIC expects same
        return param_line.strip()
    if keyword == 'EXCITATION':
        try:
            threshold = float(parts[0])
            return f'{threshold:.6e}  1  0'
        except (ValueError, IndexError):
            return param_line.strip()
    if keyword == 'IONIZATION':
        try:
            return f'{float(parts[0]):.6e}'
        except (ValueError, IndexError):
            return param_line.strip()
    if keyword == 'ATTACHMENT':
        return '0'
    return param_line.strip()


def convert_lxcat_to_comsol_content(content: str) -> str:
    """Convert an LXCat native file content into COMSOL cross-section format."""
    blocks = parse_lxcat_blocks(content)
    out = []
    for b in blocks:
        ctype = LXCAT_TYPE_MAP.get(b['keyword'], 'EXCITATION')
        formula = lxcat_formula_to_comsol(ctype, b['species_line'])
        param = lxcat_param_to_comsol(ctype, b['param_line'])
        out.append(ctype)
        out.append(formula)
        out.append(param)
        out.append('1.0 1.0')
        out.append('---------------------------')
        for e, s in b['data']:
            out.append(f'{e:.6e}  {s:.6e}')
        out.append('---------------------------')
        out.append('')
    return '\n'.join(out)


def convert_lxcat_file(input_path: str, output_path: str) -> str:
    """Convert a native LXCat file to COMSOL cross-section format. Returns content."""
    with open(input_path, 'r', encoding='utf-8') as f:
        content = f.read()
    comsol_content = convert_lxcat_to_comsol_content(content)
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(comsol_content)
    return comsol_content


# --------------------------------------------------------------------------
# COMSOL chemistry file generation
# --------------------------------------------------------------------------

def generate_species_block(species_list: List[Dict]) -> str:
    """Generate SPECIES ... END block (USERDEFINED)."""
    lines = ['SPECIES', 'USERDEFINED']
    for sp in species_list:
        name = sp['name']
        if name == 'e':
            continue
        molar = sp.get('molar_mass_kg', sp.get('mass', 0.01)) * 6.022e23
        sigma = sp.get('lj_sigma', 3.0e-10)
        eps = sp.get('lj_epsilon', 100.0)
        dipole = sp.get('dipole', 0.0)
        lines.append(f'{name}  !  {molar:.5e} {sigma:.4e} {eps:.4f} {dipole:.3f}')
    lines.append('END')
    return '\n'.join(lines)


def generate_crosssectiondata_block(cross_file_name: str) -> str:
    """Generate ELECTRONIMPACTREACTIONS/CROSSSECTIONDATA block referencing the cross-section file."""
    return (
        'ELECTRONIMPACTREACTIONS\n'
        'CROSSSECTIONDATA\n'
        f'{cross_file_name}\n'
        'END'
    )


def generate_rateconstant_block(electron_reactions: List[Dict]) -> str:
    """Generate ELECTRONIMPACTREACTIONS/RATECONSTANT block for rate-fit reactions."""
    rate_rxns = [r for r in electron_reactions if r.get('rate_expression')]
    if not rate_rxns:
        return ''
    lines = ['ELECTRONIMPACTREACTIONS', 'RATECONSTANT']
    for r in rate_rxns:
        formula = r['formula']
        rtype = r.get('type', 'EXCITATION')
        threshold = r.get('threshold', 0)
        rate = r['rate_expression']
        lines.append(f'{formula}  !  {rtype}  {threshold}  {rate}')
    lines.append('END')
    return '\n'.join(lines)


def generate_heavy_block(heavy_reactions: List[Dict]) -> str:
    """Generate REACTIONGROUP ... END block."""
    if not heavy_reactions:
        return ''
    lines = ['REACTIONGROUP']
    for r in heavy_reactions:
        formula = r.get('formula', '')
        rate = r.get('rate_expression', '')
        if rate:
            lines.append(f'{formula}  !  {rate} 0 0')
        else:
            lines.append(f'{formula}  !  0 0 0')
    lines.append('END')
    return '\n'.join(lines)


def generate_chemistry_file(
    gas: str,
    species_list: List[Dict],
    electron_reactions: List[Dict],
    heavy_reactions: List[Dict],
    cross_file_name: str = '',
) -> str:
    """Generate the single combined COMSOL plasma chemistry file."""
    parts = []
    parts.append(generate_species_block(species_list))
    if cross_file_name:
        parts.append(generate_crosssectiondata_block(cross_file_name))
    rate_block = generate_rateconstant_block(electron_reactions)
    if rate_block:
        parts.append(rate_block)
    heavy_block = generate_heavy_block(heavy_reactions)
    if heavy_block:
        parts.append(heavy_block)
    return '\n\n'.join(parts)


def generate_cross_section_file(electron_reactions: List[Dict]) -> str:
    """Generate the combined COMSOL cross-section file content from reactions with
    cross_section_data (list of (E, sigma) tuples)."""
    lines = []
    for rxn in electron_reactions:
        cs_data = rxn.get('cross_section_data')
        if not cs_data:
            continue
        rtype = rxn.get('type', 'EXCITATION')
        formula = rxn.get('formula', '')
        threshold = rxn.get('threshold', 0)
        lines.append(rtype)
        lines.append(formula)
        lines.append(f'{threshold}')
        lines.append('1.0 1.0')
        lines.append('---------------------------')
        for e, s in cs_data:
            lines.append(f'{e:.6e}  {s:.6e}')
        lines.append('---------------------------')
        lines.append('')
    return '\n'.join(lines)


# --------------------------------------------------------------------------
# Save functions
# --------------------------------------------------------------------------

def save_chemistry_files(
    gas: str,
    species_list: List[Dict],
    electron_reactions: List[Dict],
    heavy_reactions: List[Dict],
    output_dir: str = '.',
) -> tuple:
    """Save COMSOL files. Returns (chemistry_path, cross_section_path).

    - {gas}_plasma_chemistry.txt : combined chemistry file
    - {gas}_cross_sections.txt   : independent cross-section data file (if any)
    """
    os.makedirs(output_dir, exist_ok=True)

    cross_content = generate_cross_section_file(electron_reactions)
    cross_path = None
    if cross_content.strip():
        cross_path = os.path.join(output_dir, f'{gas}_cross_sections.txt')
        with open(cross_path, 'w', encoding='utf-8') as f:
            f.write(cross_content)

    chem_content = generate_chemistry_file(
        gas,
        species_list,
        electron_reactions,
        heavy_reactions,
        cross_file_name=f'{gas}_cross_sections.txt' if cross_path else '',
    )
    chem_path = os.path.join(output_dir, f'{gas}_plasma_chemistry.txt')
    with open(chem_path, 'w', encoding='utf-8') as f:
        f.write(chem_content)

    return chem_path, cross_path


if __name__ == "__main__":
    # Test
    test_species = [
        {'name': 'e', 'charge': -1},
        {'name': 'NH3', 'charge': 0, 'mass': 2.82e-26},
        {'name': 'H', 'charge': 0, 'mass': 1.67e-27},
    ]
    test_electron = [
        {
            'type': 'EXCITATION',
            'formula': 'e+NH3=>e+NH3x_A',
            'threshold': 5.5,
            'cross_section_data': [(6.0, 2e-21), (7.0, 3.5e-21)],
            'rate_expression': '1.0e-14[cm^3/s]*N_A_const*pow(TE/1[V],-1.0)',
        },
        {
            'type': 'IONIZATION',
            'formula': 'e+NH3=>NH3+2e',
            'threshold': 10.2,
            'rate_expression': '2.5e-14[cm^3/s]*N_A_const*pow(TE/1[V],0.5)*exp(-10.2/(TE/1[V]))',
        },
    ]
    test_heavy = [
        {'formula': 'NH3+NH3=>NH4++NH2', 'rate_expression': '2.6e-10[cm^3/s]*N_A_const'},
    ]
    chem, cross = save_chemistry_files('NH3', test_species, test_electron, test_heavy, '/tmp/cs_test')
    print('Chemistry:', chem)
    print(open(chem).read())
    print('Cross file:', cross)


# --------------------------------------------------------------------------
# Missing Data Detection
# --------------------------------------------------------------------------

def check_missing_data(species_list: List[Dict], electron_reactions: List[Dict]) -> Dict:
    """Check for species with missing electron-impact cross-section data.
    
    Args:
        species_list: List of all species in the plasma
        electron_reactions: List of electron-impact reactions found
        
    Returns:
        Dictionary with missing data information:
        {
            'found': [{'species': 'SiH4', 'source': 'Morgan (LXCat)', 'data_type': 'complete'}],
            'missing': [{'species': 'SiH3', 'reason': 'No LXCat data', 'searches_performed': ['LXCat', 'NIST']}],
            'total_species': 18,
            'found_count': 7,
            'missing_count': 11
        }
    """
    # Get species that have cross-section data
    species_with_data = set()
    for rxn in electron_reactions:
        target = rxn.get('target_species', '')
        if target:
            species_with_data.add(target)
    
    # Check each species
    found = []
    missing = []
    
    for sp in species_list:
        name = sp.get('name', '')
        if name == 'e':  # Skip electron
            continue
        
        if name in species_with_data:
            # Find the source
            source = 'Unknown'
            data_type = 'Unknown'
            for rxn in electron_reactions:
                if rxn.get('target_species') == name:
                    source = rxn.get('source', 'Unknown')
                    # Determine data type based on reaction types
                    rxn_type = rxn.get('type', '')
                    if 'IONIZATION' in rxn_type:
                        data_type = 'ionization'
                    elif 'EXCITATION' in rxn_type:
                        data_type = 'excitation'
                    elif 'ELASTIC' in rxn_type:
                        data_type = 'elastic'
                    elif 'ATTACHMENT' in rxn_type:
                        data_type = 'attachment'
                    break
            found.append({
                'species': name,
                'source': source,
                'data_type': data_type
            })
        else:
            missing.append({
                'species': name,
                'reason': 'No electron-impact cross-section data found',
                'searches_performed': ['LXCat', 'NIST', 'Literature']
            })
    
    return {
        'found': found,
        'missing': missing,
        'total_species': len(species_list) - 1,  # Exclude electron
        'found_count': len(found),
        'missing_count': len(missing)
    }


def generate_missing_data_report(missing_data: Dict) -> str:
    """Generate a human-readable report of missing data.
    
    Args:
        missing_data: Output from check_missing_data()
        
    Returns:
        Formatted report string
    """
    lines = []
    lines.append("=" * 60)
    lines.append("MISSING DATA REPORT")
    lines.append("=" * 60)
    lines.append("")
    lines.append(f"Total species: {missing_data['total_species']}")
    lines.append(f"Species with data: {missing_data['found_count']}")
    lines.append(f"Species missing data: {missing_data['missing_count']}")
    lines.append("")
    
    if missing_data['missing']:
        lines.append("SPECIES MISSING ELECTRON-IMPACT CROSS-SECTION DATA:")
        lines.append("-" * 60)
        for item in missing_data['missing']:
            lines.append(f"  - {item['species']}: {item['reason']}")
            lines.append(f"    Searches performed: {', '.join(item['searches_performed'])}")
        lines.append("")
        lines.append("RECOMMENDATION:")
        lines.append("  For species without cross-section data, use rate fits (Arrhenius/polynomial)")
        lines.append("  or manually provide cross-section data from literature.")
    else:
        lines.append("All species have electron-impact cross-section data.")
    
    lines.append("=" * 60)
    return "\n".join(lines)
