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
        sign = '+' if charge > 0 else '-'
        return base + sign * abs(charge)

    def generate_excited_state_name(base, sid, used):
        nm = f"{base}x{sid}"
        if nm not in used:
            return nm
        i = 2
        while f"{base}{'x' * i}{sid}" in used:
            i += 1
        return f"{base}{'x' * i}{sid}"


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
# The CSE approach replaces the old narrow "decomposition fragments only" view.
# A faithful plasma-chemistry model must account for the fact that the parent
# molecule and EVERY fragment can access a full zoo of states/charges, and ALL
# of them participate in electron collisions, heavy-particle reactions AND
# surface reactions:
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
        # COMSOL naming: negative ions use '-' suffix (no underscore)
        'dissoc_attach': {'SiH4': [('SiH3-', 'H'), ('H-', 'SiH3'), ('SiH2-', 'H2')]},
        # ====================================================================
        # DISSOCIATIVE CHANNELS (MF bug fix): for polyatomic molecules the
        # fragment neutrals / fragment ions produced by DISSOCIATIVE
        # EXCITATION / DISSOCIATIVE IONIZATION are FIRST-CLASS retrieval
        # targets. They MUST NOT be quietly dropped just because the parent's
        # "simple" ionization / excitation products are also listed. Each entry
        # below expands, in enumerate_comprehensive_species(), into an
        # independently-retrieved species flagged is_product_of_dissociation.
        #  - dissoc_excite: e + parent -> e + (excited fragment) + neutral co-product
        #        (the neutral fragment is enumerated; its excited-state data is
        #         pulled from LXCat/literature exactly like any other species)
        #  - dissoc_ionize: e + parent -> 2e + (fragment cation) + neutral co-product
        #        (the fragment cation is enumerated as a charged retrieval target)
        # ====================================================================
        'dissoc_excite': {
            'SiH4': [('SiH3', 'H'), ('SiH2', 'H2'), ('SiH', 'H2+H'), ('Si', 'H2+H2')],
        },
        'dissoc_ionize': {
            'SiH4': [('SiH3+', 'H'), ('SiH2+', 'H2'), ('SiH+', 'H2+H'), ('Si+', 'H2+H2'), ('H+', 'SiH3+H2')],
        },
        # surface-adsorbed species (SiH4 is an a-Si:H deposition precursor)
        'surface': ['sSiH3', 'sSiH2', 'sSiH', 'sSi', 'sH', 'aSiH'],
        # Re-synthesis / ion-molecule products that are NOT direct fragments of
        # the parent. Seed hints ONLY -- the user MUST confirm inclusion
        # (see SKILL.md confirmation gate). Not auto-included in core scope.
        'secondary_hints': ['Si2H6', 'Si2H5', 'Si2H4', 'Si2H3', 'Si2H2', 'H3+'],
    },
    'NF3': {
        'parent': 'NF3',
        # progressive F stripping -> bare atoms; standard decomposition family
        'fragment_family': ['NF2', 'NF', 'N', 'F'],
        # recombination products of the F / N fragments; kept in core scope
        'recombination': ['F2', 'N2'],
        # max reachable cation charge (cap for multi-step ionization)
        'max_charge': {'NF3': 3, 'NF2': 3, 'NF': 3, 'N': 5, 'F': 1, 'F2': 2, 'N2': 2},
        # electron affinity (eV); bound negative ion exists ONLY if EA > 0.
        # F is strongly electronegative (EA=3.40 eV) -> bound F-.
        # NF3 is a weak-EA parent -> attaches dissociatively (see dissoc_attach).
        # NF2/NF have small but positive EA in the literature -> bound anions.
        'electron_affinity': {'F': 3.401, 'NF2': 1.3, 'NF': 0.6, 'N': -0.07,
                              'NF3': -0.5, 'F2': -3.0, 'N2': -2.3},
        # dissociative attachment of weak-EA parent (NF3) -> fragment anions
        'dissoc_attach': {'NF3': [('F-', 'NF2'), ('NF2-', 'F')]},
        # ====================================================================
        # DISSOCIATIVE CHANNELS (MF bug fix) -- see SiH4 block comment above.
        # For NF3 the dominant electron-impact dissociation produces NF2 / NF
        # radicals (and ultimately N + F). These are FIRST-CLASS retrieval
        # targets and MUST be explicitly enumerated and searched, not merely
        # implied by the parent's ionization/attachment products.
        #  - dissoc_excite: neutral fragment radicals from dissociative excitation
        #  - dissoc_ionize: fragment cations from dissociative ionization
        # (NF3+ parent ionization is already in Tier0; these add the FRAGMENT
        #  ions NF2+/NF+/N+/F+ that come from dissociating the parent/radicals)
        # ====================================================================
        'dissoc_excite': {
            'NF3': [('NF2', 'F'), ('NF', 'F2'), ('N', 'F2+F'), ('F', 'NF2')],
        },
        'dissoc_ionize': {
            'NF3': [('NF2+', 'F'), ('NF+', 'F2'), ('N+', 'F2+F'), ('F+', 'NF2')],
        },
        # surface-adsorbed species (NF3 is a chamber-clean / etch gas; F-driven
        # etching leaves F / N / NFx adsorbates and a fluorinated film on walls)
        'surface': ['sF', 'sNF2', 'sNF', 'sN', 'aF'],
        # Re-synthesis / ion-molecule products NOT direct fragments of NF3.
        # Seed hints ONLY -- user MUST confirm inclusion (gate G3).
        'secondary_hints': ['NF2F', 'N2F4', 'NF4+', 'F3+', 'H3+', 'HF'],
    },
    'CF4': {
        'parent': 'CF4',
        # progressive F stripping -> bare atoms; standard fluorocarbon decomposition family
        'fragment_family': ['CF3', 'CF2', 'CF', 'C', 'F'],
        # recombination product of the F fragment; kept in core scope
        'recombination': ['F2'],
        # max reachable cation charge (cap for multi-step ionization)
        'max_charge': {'CF4': 4, 'CF3': 3, 'CF2': 3, 'CF': 3, 'C': 4, 'F': 1, 'F2': 2},
        # electron affinity (eV); bound negative ion exists ONLY if EA > 0.
        # F is strongly electronegative (EA=3.40 eV) -> bound F-.
        # CF4 is a weak-EA parent -> attaches dissociatively (see dissoc_attach).
        # CF3/CF2/CF have positive EA in the literature -> bound anions.
        'electron_affinity': {'F': 3.401, 'CF3': 1.9, 'CF2': 1.7, 'CF': 1.3, 'C': 1.263,
                              'CF4': -0.5, 'F2': -3.0},
        # dissociative attachment of weak-EA parent (CF4) -> fragment anions
        'dissoc_attach': {'CF4': [('F-', 'CF3'), ('CF3-', 'F')]},
        # ====================================================================
        # DISSOCIATIVE CHANNELS (MF bug fix) -- see SiH4 block comment above.
        # For CF4 the dominant electron-impact dissociation produces CF3 / CF2
        # radicals (and ultimately C + F). These are FIRST-CLASS retrieval
        # targets and MUST be explicitly enumerated and searched, not merely
        # implied by the parent's ionization/attachment products.
        # ====================================================================
        'dissoc_excite': {
            'CF4': [('CF3', 'F'), ('CF2', 'F2'), ('CF', 'F2+F'), ('C', 'F2+F2'), ('F', 'CF3')],
        },
        'dissoc_ionize': {
            'CF4': [('CF3+', 'F'), ('CF2+', 'F2'), ('CF+', 'F2+F'), ('C+', 'F2+F2'), ('F+', 'CF3')],
        },
        # surface-adsorbed species (CF4 is a fluorocarbon etch gas; F-driven
        # etching leaves F / CFx adsorbates and a fluorinated film on walls)
        'surface': ['sF', 'sCF3', 'sCF2', 'sCF', 'sC', 'aCF'],
        # Re-synthesis / ion-molecule products NOT direct fragments of CF4.
        # Seed hints ONLY -- user MUST confirm inclusion (gate G3).
        'secondary_hints': ['CF4+', 'CF3F', 'C2F6', 'C2F4', 'F3+', 'CF5+', 'COF2', 'CO'],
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
    include_multicharge: bool = True,
    include_surface: bool = True,
) -> Dict:
    """Enumerate the CORE set of {gas}-related species, tiered by priority.

    Core scope (auto-included, tiers 0-2):
      * Tier 0: parent + direct fragments (ground-state neutrals) + single cations
      * Tier 1: bound negative ions (EA>0) + dissociative-attachment anions
                + excited states -- but excited states are added ONLY from REAL
                LXCat data (excited_from_data), never invented placeholders
      * Tier 2: multi-step ionization + surface-adsorbed species
                (⚠️ both are gated by G0: include_multicharge / include_surface)

    Secondary scope (NOT auto-included -- must be confirmed by the user):
      * re-synthesis / ion-molecule products that appear in the heavy-particle
        mechanism but are not direct fragments of the parent. Returned in
        'secondary_candidates' for the user to approve (see SKILL.md gate).
      * recombination products (e.g. F2, N2 for NF3; H2 for SiH4) -- these are
        NOT direct fragments of the parent molecule, so they MUST be offered to
        the user for confirmation (gate G3) before being retrieved. They are
        returned in 'recombination_candidates' and are NOT added to the core
        scope automatically (MF bug fix: previously silently auto-included).

    Args:
        gas: parent formula (e.g. 'SiH4')
        excited_from_data: optional list of (base, sid, kind, note) tuples from
            REAL LXCat data (kind in {'vib','rot','elec'}); named via the x/v/r
            convention. If omitted, NO excited states are enumerated.
        mechanism_species: optional list of species observed in the heavy-particle
            mechanism; any not in core scope are flagged as secondary candidates.
        include_multicharge: 闸门 G0 问题① — 是否包含多电荷阳离子 (++/+++/++++)
        include_surface: 闸门 G0 问题② — 是否包含表面物种 (s-/a-)

    Returns dict with keys: 'tier0','tier1','tier2','all',
        'negative_ion_channels','dissoc_channels','recombination_candidates',
        'secondary_candidates','error'.
        'dissoc_channels' lists the dissociative excitation / dissociative
        ionization fragment products (MF bug fix) -- each is a first-class Phase-2
        retrieval target, not merely implied by the parent's simple ionization.
        'recombination_candidates' lists the recombination gas molecules (F2/N2
        etc.) that are NOT auto-included -- the user must confirm retrieval.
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

    # ⚠️ MF bug fix: recombination products (F2, N2, H2 ...) are NOT direct
    # fragments of the parent -- they are re-generated gas molecules and MUST be
    # confirmed by the user (gate G3) before retrieval. They are kept OUT of the
    # auto-included core scope and returned as recombination_candidates instead.
    recombination_candidates = list(prof.get('recombination', []))

    all_neutrals = [prof['parent']] + prof['fragment_family']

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
            base_n = nion.rstrip('+-')
            add(nion, base_n, -1, 'anion',
                f'dissociative attachment e+{par}->{nion}+{co}', 'tier1')
            neg_channels.append({'parent': par, 'anion': nion, 'neutral': co})

    # ---- DISSOCIATIVE CHANNELS (MF bug fix): fragment species from
    # dissociative excitation / dissociative ionization are FIRST-CLASS
    # retrieval targets and must be explicitly enumerated so Phase 2 searches
    # them -- they are NOT implied by the parent's simple ionization products.
    # dissoc_excite -> neutral fragment radicals (e + parent -> e + frag + co)
    # dissoc_ionize -> fragment cations (e + parent -> 2e + frag+ + co)
    dissoc_channels = []
    for par, chans in prof.get('dissoc_excite', {}).items():
        for (frag, co) in chans:
            add(frag, frag, 0, 'neutral',
                f'dissociative excitation e+{par}->{frag}+{co}', 'tier1')
            dissoc_channels.append({'parent': par, 'kind': 'excitation',
                                    'fragment': frag, 'neutral': co,
                                    'reaction': f'e+{par}=>e+{frag}+{co}'})
    for par, chans in prof.get('dissoc_ionize', {}).items():
        for (frag_ion, co) in chans:
            base_f = frag_ion.rstrip('+-')
            add(frag_ion, base_f, 1, 'cation',
                f'dissociative ionization e+{par}->{frag_ion}+{co}', 'tier1')
            dissoc_channels.append({'parent': par, 'kind': 'ionization',
                                    'fragment': frag_ion, 'neutral': co,
                                    'reaction': f'e+{par}=>2e+{frag_ion}+{co}'})

    # ---- Tier 2 (advanced): multi-step ionization + surface species ----
    # ⚠️ G0 联动: include_multicharge=False 则不枚举多电荷; include_surface=False 则不枚举表面
    if include_multicharge:
        mc = prof['max_charge']
        for s in all_neutrals:
            cap = mc.get(s, 1)
            for q in range(2, cap + 1):
                add(generate_ion_name(s, q), s, q, 'cation',
                    f'multi-step ionization ({q}+)', 'tier2')
    if include_surface:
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
            'dissoc_channels': dissoc_channels,
            'recombination_candidates': recombination_candidates,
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
    # Test: CSE enumeration (the authoritative species-scope logic)
    res = enumerate_comprehensive_species('SiH4')
    print(f"CSE core species for SiH4: {len(res['all'])}")
    print(f"  secondary_candidates: {res['secondary_candidates']}")

    # Test formula conversion
    print("\nFormula conversion:")
    print(f"  e+NH3=>NH2+H+e -> {format_reaction_for_0d('e+NH3=>NH2+H+e')}")
    print(f"  NH3+NH3=>NH4++NH2 -> {format_reaction_for_0d('NH3+NH3=>NH4++NH2')}")
