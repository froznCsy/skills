#!/usr/bin/env python3
"""Collect reaction data from web sources and databases."""
from typing import List, Dict

try:
    from species_naming import generate_ion_name, generate_excited_state_name
except Exception:  # pragma: no cover - fallback when run outside package
    def generate_ion_name(base, charge):
        base = base.rstrip('+-')
        if charge == 0:
            return base
        if charge > 0:
            return f"{base}_{charge}p"
        return f"{base}_{abs(charge)}m"

    def generate_excited_state_name(base, sid, used):
        nm = f"{base}x{sid}"
        if nm not in used:
            return nm
        i = 2
        while f"{base}{'x' * i}{sid}" in used:
            i += 1
        return f"{base}{'x' * i}{sid}"


# Common decomposition products for gases in plasma
# 'radicals' = fragment species auto-searched for reactions (electron impact + heavy particle)
# 'gas_molecules' = newly formed gas molecules (H2, N2, ...) - ask user whether to include
GAS_DECOMPOSITION_PRODUCTS = {
    'NH3': {
        'ions': ['NH3+', 'NH2+', 'NH+', 'N+', 'H+', 'H2+'],
        'radicals': ['NH2', 'NH', 'N', 'H'],
        'gas_molecules': ['H2', 'N2'],
        'excited_states': [
            {'base': 'NH3', 'state_id': 'A', 'description': 'A-state'},
            {'base': 'H', 'state_id': '2p', 'description': 'H(2p)'},
            {'base': 'H', 'state_id': '2s', 'description': 'H(2s)'},
        ]
    },
    'CH4': {
        'ions': ['CH4+', 'CH3+', 'CH2+', 'CH+', 'C+', 'H+', 'H2+', 'H3+'],
        'radicals': ['CH3', 'CH2', 'CH', 'C', 'H'],
        'gas_molecules': ['H2', 'C2H2', 'C2H4'],
        'excited_states': [
            {'base': 'CH4', 'state_id': 'A', 'description': 'A-state'},
            {'base': 'H', 'state_id': '2p', 'description': 'H(2p)'},
        ]
    },
    'SF6': {
        'ions': ['SF6+', 'SF5+', 'SF4+', 'SF3+', 'SF2+', 'SF+', 'S+', 'F+'],
        'radicals': ['SF5', 'SF4', 'SF3', 'SF2', 'SF', 'S', 'F'],
        'gas_molecules': ['F2', 'S2F10'],
        'excited_states': [
            {'base': 'SF6', 'state_id': 'A', 'description': 'A-state'},
        ]
    },
    'H2': {
        'ions': ['H2+', 'H+'],
        'radicals': ['H'],
        'gas_molecules': [],
        'excited_states': [
            {'base': 'H2', 'state_id': 'a', 'description': 'a-state'},
            {'base': 'H', 'state_id': '2p', 'description': 'H(2p)'},
            {'base': 'H', 'state_id': '2s', 'description': 'H(2s)'},
        ]
    },
    'O2': {
        'ions': ['O2+', 'O+'],
        'radicals': ['O'],
        'gas_molecules': ['O3'],
        'excited_states': [
            {'base': 'O2', 'state_id': 'a', 'description': 'a singlet delta'},
            {'base': 'O2', 'state_id': 'b', 'description': 'b singlet sigma'},
        ]
    },
    'N2': {
        'ions': ['N2+', 'N+'],
        'radicals': ['N'],
        'gas_molecules': [],
        'excited_states': [
            {'base': 'N2', 'state_id': 'A', 'description': 'A triplet sigma'},
            {'base': 'N2', 'state_id': 'B', 'description': 'B triplet pi'},
        ]
    },
    'Ar': {
        'ions': ['Ar+'],
        'radicals': [],
        'gas_molecules': [],
        'excited_states': [
            {'base': 'Ar', 'state_id': '1s5', 'description': '1s5 metastable'},
            {'base': 'Ar', 'state_id': '1s3', 'description': '1s3 metastable'},
            {'base': 'Ar', 'state_id': '2p10', 'description': '2p10'},
        ]
    },
    'Cl2': {
        'ions': ['Cl2+', 'Cl+'],
        'radicals': ['Cl'],
        'gas_molecules': [],
        'excited_states': [
            {'base': 'Cl2', 'state_id': 'v1', 'description': 'v1 vibrational'},
            {'base': 'Cl2', 'state_id': 'v2', 'description': 'v2 vibrational'},
            {'base': 'Cl2', 'state_id': 'v3', 'description': 'v3 vibrational'},
        ]
    },
    'SiH4': {
        'ions': ['SiH4+', 'SiH3+', 'SiH2+', 'SiH+', 'Si+', 'H+', 'H2+', 'H3+'],
        'radicals': ['SiH3', 'SiH2', 'SiH', 'Si', 'H'],
        'gas_molecules': ['H2', 'Si2H6', 'Si2H4'],
        'excited_states': [
            {'base': 'SiH4', 'state_id': 'A', 'description': 'A-state'},
            {'base': 'SiH', 'state_id': 'A', 'description': 'SiH A-state'},
        ]
    },
}


def get_decomposition_products(gas: str) -> Dict:
    """Get expected decomposition products for a gas.
    
    Args:
        gas: Gas formula (e.g., 'NH3', 'CH4')
        
    Returns:
        Dictionary with decomposition products
    """
    gas_upper = gas.upper()
    
    # Check if we have predefined data
    for key in GAS_DECOMPOSITION_PRODUCTS:
        if key.upper() == gas_upper:
            return GAS_DECOMPOSITION_PRODUCTS[key]
    
    # Return empty structure for unknown gases
    return {
        'ions': [],
        'radicals': [],
        'gas_molecules': [],
        'excited_states': []
    }


def format_reaction_for_0d(formula: str) -> str:
    """Convert COMSOL-style reaction formula to 0D model format.
    
    COMSOL: e+NH3=>NH2+H+e
    0D: e + NH3 > NH2 + H + e
    """
    # Replace => with >
    result = formula.replace('=>', '>')
    # Add spaces around + and >
    result = result.replace('+', ' + ')
    result = result.replace('>', ' > ')
    # Clean up multiple spaces
    while '  ' in result:
        result = result.replace('  ', ' ')
    return result.strip()


def create_reaction_dict(
    formula: str,
    rxn_type: str = '',
    threshold: float = 0,
    rate_expression: str = '',
    energy_loss: float = 0,
    data_type: str = '',
    source: str = '',
    cross_section_data: List = None
) -> Dict:
    """Create a standardized reaction dictionary."""
    return {
        'formula': formula,
        'formula_0d': format_reaction_for_0d(formula),
        'type': rxn_type,
        'threshold': threshold,
        'rate_expression': rate_expression,
        'energy_loss': energy_loss,
        'data_type': data_type,
        'source': source,
        'cross_section_data': cross_section_data,
        'rate_type_0d': 'E_DEPENDENT' if 'Te' in rate_expression else 'CONSTANT'
    }


# ============================================================================
# Comprehensive Species Enumeration (CSE)  -- fixes the "scope too narrow" bug
# ----------------------------------------------------------------------------
# The legacy GAS_DECOMPOSITION_PRODUCTS above only listed a handful of fragment
# radicals, a few single ions, and 1-2 excited states. That is WRONG for a
# faithful plasma-chemistry model: "SiH4-related" species are NOT just the
# decomposition fragments. The parent molecule and EVERY fragment can access a
# full zoo of states/charges, and ALL of them participate in electron
# collisions, heavy-particle reactions AND surface reactions:
#   * vibrational / rotational / electronic excited states of parent & fragments
#   * negative ions (electronegative attachment; dissociative for weak-EA parent)
#   * multi-step (successive) ionization -> doubly / triply charged cations
#   * metastables / Penning-ionization partners
#   * surface-adsorbed species and surface reactions (deposition / etching)
# CSE enumerates the full set and tiers it so the user can choose scope.
# ============================================================================

CSE_PROFILES = {
    'SiH4': {
        'parent': 'SiH4',
        'fragment_family': ['SiH3', 'SiH2', 'SiH', 'Si', 'H'],
        # H2 is the standard recombination product of the H fragment; kept in
        # core scope. Higher silanes (Si2Hx) are re-synthesis products and are
        # listed under secondary_hints instead (user must confirm).
        'recombination': ['H2'],
        # max reachable cation charge (cap for multi-step ionization)
        'max_charge': {'SiH4': 4, 'SiH3': 3, 'SiH2': 3, 'SiH': 3,
                       'Si': 4, 'H': 1, 'H2': 2},
        # electron affinity (eV); bound negative ion exists ONLY if EA > 0.
        # weak-EA parents (SiH4) attach dissociatively -> see dissoc_attach.
        'electron_affinity': {'H': 0.754, 'Si': 1.385, 'SiH': 1.1, 'SiH2': 1.0,
                              'SiH3': 1.3, 'SiH4': -0.5, 'H2': -3.7},
        # NOTE: no 'excited' placeholder block. Excited states are added ONLY
        # from real LXCat data via enumerate_comprehensive_species(
        #   excited_from_data=[(base, sid, kind, note), ...]).
        # dissociative attachment of weak-EA parent -> (negative fragment ion, neutral co-product)
        'dissoc_attach': {'SiH4': [('SiH3_1m', 'H'), ('H_1m', 'SiH3'), ('SiH2_1m', 'H2')]},
        # surface-adsorbed species (SiH4 is an a-Si:H deposition precursor)
        'surface': ['sSiH3', 'sSiH2', 'sSiH', 'sSi', 'sH', 'aSiH'],
        # Re-synthesis / ion-molecule products that are NOT direct fragments of
        # the parent. Seed hints ONLY -- the user MUST confirm inclusion
        # (see SKILL.md confirmation gate). Not auto-included in core scope.
        'secondary_hints': ['Si2H6', 'Si2H5', 'Si2H4', 'Si2H3', 'Si2H2', 'H3+'],
    },
}


def make_excited_name(base, sid, kind, used=None):
    """Canonical excited-state name following the x / v / r convention.

    NASTY GOTCHA we hit before: never auto-generate placeholder states such as
    {base}xA, {base}v1, {base}r1 -- those don't correspond to real physics and
    violate the naming convention. Only call this with REAL states discovered
    from LXCat / literature data.

    Naming rule (user convention):
      * electronic excited : {base}x{descriptor}   e.g. SiH4x7p5
      * vibrational        : {base}v{n}             e.g. SiH4v24
      * rotational         : {base}r{n}             e.g. SiH4r12
    The sid already carries the leading letter for vib/rot; electronic states
    get the 'x' prefix.
    """
    if kind == 'vib':
        nm = base + sid if sid.startswith('v') else f"{base}v{sid}"
    elif kind == 'rot':
        nm = base + sid if sid.startswith('r') else f"{base}r{sid}"
    else:  # elec
        nm = f"{base}x{sid}"
    if used is None:
        return nm
    if nm not in used:
        return nm
    cand = nm
    while cand in used:
        cand = cand + 'x'
    return cand


def enumerate_comprehensive_species(
    gas: str,
    excited_from_data: List = None,
    mechanism_species: List = None,
) -> Dict:
    """Enumerate the CORE set of {gas}-related species, tiered by priority.

    Core scope (auto-included, tiers 0-2):
      * Tier 0: parent + direct fragments (ground-state neutrals) + single cations
      * Tier 1: bound negative ions (EA>0) + dissociative-attachment anions
                + excited states -- but excited states are added ONLY from REAL
                LXCat data (excited_from_data), never invented placeholders
      * Tier 2: multi-step ionization + surface-adsorbed species

    Secondary scope (NOT auto-included -- must be confirmed by the user):
      * re-synthesis / ion-molecule products that appear in the heavy-particle
        mechanism but are not direct fragments of the parent. Returned in
        'secondary_candidates' for the user to approve (see SKILL.md gate).

    Args:
        gas: parent formula (e.g. 'SiH4')
        excited_from_data: optional list of (base, sid, kind, note) tuples from
            REAL LXCat data (kind in {'vib','rot','elec'}); named via the x/v/r
            convention. If omitted, NO excited states are enumerated.
        mechanism_species: optional list of species observed in the heavy-particle
            mechanism; any not in core scope are flagged as secondary candidates.

    Returns dict with keys: 'tier0','tier1','tier2','all',
        'negative_ion_channels','secondary_candidates','error'.
    """
    prof = CSE_PROFILES.get(gas)
    if prof is None:
        return {'error': f"No CSE profile for {gas}; use the manual CSE checklist in SKILL.md."}

    used: set = set()
    tiers = {'tier0': [], 'tier1': [], 'tier2': []}

    def add(name, base, charge, kind, note, tier):
        if name in used:
            return
        used.add(name)
        tiers[tier].append({'name': name, 'base': base, 'charge': charge,
                           'kind': kind, 'note': note, 'tier': tier})

    all_neutrals = [prof['parent']] + prof['fragment_family'] + prof.get('recombination', [])

    # ---- Tier 0 (mandatory): ground-state neutrals + single-positive ions ----
    add('e', 'e', -1, 'electron', 'electron', 'tier0')
    for s in all_neutrals:
        add(s, s, 0, 'neutral', 'ground state', 'tier0')
    for s in all_neutrals:
        add(generate_ion_name(s, 1), s, 1, 'cation', 'single ionization', 'tier0')

    # ---- Tier 1 (recommended): excited states (REAL DATA ONLY) + negative ions ----
    # Excited states come ONLY from real LXCat data -- never auto-generated
    # placeholders (e.g. base+xA / base+v1 / base+r1). Naming follows the
    # x/v/r convention via make_excited_name().
    for (base, sid, kind, note) in (excited_from_data or []):
        nm = make_excited_name(base, sid, kind, used)
        add(nm, base, 0, f'excited({kind})', note, 'tier1')
    ea = prof['electron_affinity']
    for s in all_neutrals:
        if ea.get(s, 0) > 0:
            nm = generate_ion_name(s, -1)
            add(nm, s, -1, 'anion', f'attachment (EA={ea[s]} eV)', 'tier1')
    neg_channels = []
    for par, chans in prof.get('dissoc_attach', {}).items():
        for (nion, co) in chans:
            base_n = nion.replace('_1m', '')
            add(nion, base_n, -1, 'anion',
                f'dissociative attachment e+{par}->{nion}+{co}', 'tier1')
            neg_channels.append({'parent': par, 'anion': nion, 'neutral': co})

    # ---- Tier 2 (advanced): multi-step ionization + surface species ----
    mc = prof['max_charge']
    for s in all_neutrals:
        cap = mc.get(s, 1)
        for q in range(2, cap + 1):
            add(generate_ion_name(s, q), s, q, 'cation',
                f'multi-step ionization ({q}+)', 'tier2')
    for sp in prof.get('surface', []):
        add(sp, sp, 0, 'surface', 'surface-adsorbed species', 'tier2')

    # ---- Secondary candidates: re-synthesis / ion-molecule products ----
    # NOT auto-included. Combine (a) species seen in the heavy mechanism but
    # outside core scope, and (b) per-gas seed hints. The agent presents this
    # list to the user for explicit confirmation (see SKILL.md confirmation gate).
    hints = list(prof.get('secondary_hints', []))
    mech = identify_secondary_species(list(used), mechanism_species or [])
    secondary = sorted(set(hints) | set(mech))

    ordered = tiers['tier0'] + tiers['tier1'] + tiers['tier2']
    return {'tier0': tiers['tier0'], 'tier1': tiers['tier1'],
            'tier2': tiers['tier2'], 'all': ordered,
            'negative_ion_channels': neg_channels,
            'secondary_candidates': secondary}


def identify_secondary_species(core_species: List, mechanism_species: List) -> List:
    """Return species present in the heavy-particle mechanism but absent from
    the core (auto-included) scope.

    These are re-synthesis products (e.g. dimers and their fragments) and
    ion-molecule products that the parent's direct fragments can form. They are
    NOT direct fragments of the parent molecule, so they must NOT be auto-included.

    The agent MUST present the returned list to the user for explicit
    confirmation before including any of them in the chemistry set.
    """
    core = set(core_species)
    return sorted({s for s in mechanism_species if s not in core})


if __name__ == "__main__":
    # Test
    products = get_decomposition_products('NH3')
    print("NH3 decomposition products:")
    print(f"  Ions: {products['ions']}")
    print(f"  Radicals: {products['radicals']}")
    print(f"  Gas molecules: {products['gas_molecules']}")
    print(f"  Excited: {[e['description'] for e in products['excited_states']]}")
    
    # Test formula conversion
    print("\nFormula conversion:")
    print(f"  e+NH3=>NH2+H+e -> {format_reaction_for_0d('e+NH3=>NH2+H+e')}")
    print(f"  NH3+NH3=>NH4++NH2 -> {format_reaction_for_0d('NH3+NH3=>NH4++NH2')}")
