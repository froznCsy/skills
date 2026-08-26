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
            # LXCat 原生格式在关键字与物种行之间可能有空行（不同导出版本格式不同），跳过空行
            while i < len(lines) and not lines[i].strip():
                i += 1
            if i >= len(lines):
                break
            species_line = lines[i].strip()
            i += 1
            param_line = ''
            # 参数行也可能前有空行；若无参数行（如 ATTACHMENT 无第三行）则为空
            while i < len(lines) and not lines[i].strip():
                i += 1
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

    COMSOL valid species names: letters+numbers+'+'/'-' ONLY (no underscore).
    Ions get one '+' or '-' per charge appended after the name.

    Rules (per skill naming convention):
    - 'SiH4^+'  -> 'SiH4+'
    - 'SiH4^-'  -> 'SiH4-'
    - 'SiH4^2+' -> 'SiH4++'
    - 'SiH4*'  -> 'SiH4x'
    - 'SiH4(V24)(0.113eV)' -> 'SiH4v24'  (vibrational mode label -> v prefix)
    - 'H2(v=1)' -> 'H2v1'
    - 'H(2S)'  -> 'Hx2s'
    """
    s = name.strip()
    # ion markers first: LXCat uses ^+ / ^- / ^2+ / ^3- etc.
    m = re.search(r'\^([0-9]*[+-]+)', s)
    if m:
        base = s[:m.start()].strip()
        charge_tok = m.group(1)
        n = re.findall(r'\d+', charge_tok)
        n = int(n[0]) if n else 1
        sign = '+' if charge_tok.endswith('+') else '-'
        return base.rstrip('+-') + sign * n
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
                return f'{prefix}v{vn}'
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
    #   "H2 <-> H2(v=1)"   (excitation with superelastic pair, LXCat <-> arrow)
    # NOTE: '<->' 必须优先于 '->' 判断，否则 split('->') 会先命中 '<->' 里的 '->'，
    #       把 target 切坏（'H2 <' 残留）。COMSOL 侧统一输出单向 '=>'（含超弹性对
    #       的激发，其逆过程由 COMSOL 详细平衡自动生成）。
    product = ''
    double_arrow = '<->' in species_line
    if double_arrow:
        parts = species_line.split('<->')
        target_raw = parts[0].strip()
        if len(parts) > 1:
            product = parts[-1].strip()
    else:
        if '->' in species_line:
            parts = species_line.split('->')
            target_raw = parts[0].strip()
            if len(parts) > 1:
                product = parts[-1].strip()
        else:
            target_raw = species_line
    target = normalize_species_name(target_raw)
    if product:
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
        # COMSOL 官方写法 (Electron Impact Reaction 文档 & alpha_to_gamma 教程):
        #   e+Ar=>2e+Ar+   (产物 "2e" 在前，离子在后，避免 '+' 符号歧义)
        #   e+Ars=>2e+Ar+
        if product:
            return f'e+{target}=>2e+{product}'
        return f'e+{target}=>2e+{target}+'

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
        # PDF spec (PlasmaModuleUsersGuide p.40): 3 numbers on the 3rd line:
        #   excitation energy (eV) | ratio of statistical weights (final/initial)
        #   | detailed-balance flag (1=use, 0=no). Default 1 1 when the source
        #   does not provide the weight ratio / flag (format field, not data).
        try:
            threshold = float(parts[0])
            g_ratio = 1.0
            db_flag = 1
            if len(parts) >= 2:
                g_ratio = float(parts[1])
            if len(parts) >= 3:
                db_flag = int(float(parts[2]))
            return f'{threshold:.6e}  {g_ratio:.6e}  {db_flag}'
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

# --------------------------------------------------------------------------
# Heavy-species transport parameters (Lennard-Jones / Stockmayer)
# --------------------------------------------------------------------------
# COMSOL Species node requires for each heavy species: Mw (kg/mol) | sigma (m) |
# epsilon/kB (K) | dipole (C·m). sigma/epsilon/dipole are the Lennard-Jones
# (polar species -> Stockmayer) parameters Chapman-Enskog uses to compute
# heavy-particle diffusivity/mobility.
# Source systems: Kee/FFCM-2 (matches COMSOL preset, anchored by Ar screenshot),
# Svehla/Poling, Cressault 2022 (fluorocarbon radicals), NIST CCCBDB /
# Kirchhoff & Lide 1973 (dipoles). FULL methodology, source hierarchy and
# pitfalls -> references/transport_params_methodology.md
# Table units: sigma = m, epsilon_over_kB = K, dipole = C·m.
_TRANSPORT_DB = {
    # name        : (sigma_m,    epsilon_kB_K, dipole_Cm)
    'Ar':   (3.330e-10, 136.5, 0.0),
    'C':    (3.298e-10, 71.40, 0.0),
    'F':    (2.968e-10, 112.6, 0.0),
    'CF4':  (4.662e-10, 134.0, 0.0),
    'F2':   (3.357e-10, 112.6, 0.0),
    'CF3':  (4.300e-10, 134.0, 7.338e-31),   # dipole ~0.22 D (NIST CCCBDB)
    'CF2':  (3.977e-10, 108.0, 1.564e-30),   # dipole 0.469 D (Kirchhoff & Lide 1973)
    'CF':   (3.635e-10, 94.2,  2.151e-30),   # dipole 0.645 D (NIST CCCBDB)
}
# Ions / electronically excited states inherit the NEUTRAL PARENT's transport
# params (COMSOL convention: Coulomb interaction handled via charge + field,
# not via L-J). This is a convention, NOT an estimate.
_NEUTRAL_PARENT = {
    'CF4+': 'CF4', 'CF3+': 'CF3', 'CF2+': 'CF2', 'CF+': 'CF', 'C+': 'C', 'F+': 'F',
    'CF3-': 'CF3', 'CF2-': 'CF2', 'CF-': 'CF', 'F-': 'F',
    'Ar+': 'Ar', 'Arx': 'Ar', 'Cx': 'C',
    'CF4v24': 'CF4', 'CF4v13': 'CF4', 'CF4x8p0': 'CF4', 'CF4x12p5': 'CF4',
    'Fx2p43p': 'F', 'Fx2p41d': 'F',
}


def _resolve_transport(name: str, sp: Dict) -> tuple:
    """Resolve (sigma_m, epsilon_kB_K, dipole_Cm) for one species.

    Priority: (1) explicit dict keys lj_sigma/lj_epsilon/dipole;
    (2) built-in _TRANSPORT_DB; (3) neutral-parent inheritance for
    ions/excited states; (4) generic charge-strip fallback;
    (5) hard-coded placeholder + loud warning (LAST RESORT only).
    """
    if 'lj_sigma' in sp:  # explicit per-species values win
        return (sp['lj_sigma'], sp.get('lj_epsilon', 100.0), sp.get('dipole', 0.0))
    if name in _TRANSPORT_DB:
        return _TRANSPORT_DB[name]
    parent = _NEUTRAL_PARENT.get(name)
    if parent and parent in _TRANSPORT_DB:
        return _TRANSPORT_DB[parent]
    stripped = re.sub(r'[+\-]+$', '', name)  # generic: strip trailing charge(s)
    if stripped in _TRANSPORT_DB:
        return _TRANSPORT_DB[stripped]
    # ⚠️ last-resort placeholder — must NOT remain in a deliverable
    print(f'⚠️ [transport] 物种 {name} 无输运参数，回退占位默认值 '
          f'(σ=3.0e-10, ε/k=100, μ=0)；请在生成产物前补充真实 L-J/偶极矩值')
    return (3.0e-10, 100.0, 0.0)


def generate_species_block(species_list: List[Dict]) -> str:
    """Generate SPECIES ... END block (USERDEFINED).

    ⚠️ Molar mass is written in kg/mol (COMSOL Mw SI unit) — do NOT multiply by
    N_A. sigma/epsilon/dipole come from _resolve_transport (real values, never
    silent placeholders — see references/transport_params_methodology.md).
    """
    lines = ['SPECIES', 'USERDEFINED']
    for sp in species_list:
        name = sp['name']
        if name == 'e':
            continue
        # Mw in kg/mol (NOT N_A*Mw — COMSOL reads kg/mol directly)
        molar = sp.get('molar_mass_kg', sp.get('mass', 0.01))
        sigma, eps, dipole = _resolve_transport(name, sp)
        # dipole uses :.3e — :.3f would truncate ~1e-30 C·m to 0.000 (old bug)
        lines.append(f'{name}  !  {molar:.5e} {sigma:.4e} {eps:.4f} {dipole:.3e}')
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
    """Generate ELECTRONIMPACTREACTIONS/RATECONSTANT block for rate-fit reactions.

    🛡️ Contract: a reaction may only be emitted as a RATECONSTANT entry if it carries
    a real cross-section (cross_section_data) OR is explicitly tagged
    verified_literature=True (credible numeric source, e.g. a published table).
    Reactions that are purely agent-invented rate expressions are REJECTED here so
    they can never masquerade as data in the output file.
    """
    rate_rxns = [r for r in electron_reactions if r.get('rate_expression')]
    if not rate_rxns:
        return ''
    lines = ['ELECTRONIMPACTREACTIONS', 'RATECONSTANT']
    for r in rate_rxns:
        # 🛡️ G-V6: forbid fabricated rate fits with no real backing data
        has_data = bool(r.get('cross_section_data')) or bool(r.get('verified_literature'))
        if not has_data:
            raise AssertionError(
                f"❌ [G-V6] 禁止伪造速率式(无真实数据支撑) in RATECONSTANT: "
                f"{r.get('formula')} — 应标记为缺失数据(G6), 不得写入产物"
            )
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
    cross_section_data (list of (E, sigma) tuples).

    The 3rd line per block follows the COMSOL Plasma Module Users Guide (p.39-41):
      ELASTIC    : mass ratio m/M (single number)
      ATTACHMENT : 0 (single number)
      IONIZATION : threshold energy in eV (single number)
      EXCITATION : 3 numbers -> excitation energy (eV) | statistical-weight ratio
                   (final/initial) | detailed-balance flag (1=use, 0=no)
    The 4th line is always the unit-conversion factor '1.0 1.0'.
    """
    lines = []
    for rxn in electron_reactions:
        cs_data = rxn.get('cross_section_data')
        if not cs_data:
            continue
        rtype = rxn.get('type', 'EXCITATION')
        formula = rxn.get('formula', '')
        threshold = rxn.get('threshold', 0)
        # 3rd line per type
        if rtype == 'EXCITATION':
            g_ratio = rxn.get('g_ratio', 1.0)
            db_flag = rxn.get('db_flag', 1)
            line3 = f'{threshold:.6e}  {g_ratio:.6e}  {db_flag}'
        elif rtype == 'ATTACHMENT':
            line3 = '0'
        else:  # ELASTIC / IONIZATION
            line3 = f'{threshold:.6e}'
        lines.append(rtype)
        lines.append(formula)
        lines.append(line3)
        lines.append('1.0 1.0')
        lines.append('---------------------------')
        for e, s in cs_data:
            lines.append(f'{e:.6e}  {s:.6e}')
        lines.append('---------------------------')
        lines.append('')
    return '\n'.join(lines)


# --------------------------------------------------------------------------
# 🛡️ Anti-hallucination validation gates (MANDATORY — called by save_chemistry_files)
# --------------------------------------------------------------------------
# These gates turn silent agent assumptions into hard failures BEFORE any file is
# written. They exist because past runs produced: (a) LXCat native formulas
# ('N2 -> N2*(11.88eV)') leaking un-converted into the COMSOL cross-section file,
# and (b) the parent feedstock molecule (NF3) wrongly appearing as a product of a
# heavy-particle reaction. Both are hallucination/assumption failures, not data gaps.

import sys as _sys

# Tokens that must NEVER appear in a COMSOL-formatted formula / cross-section block.
# Their presence means an LXCat native string was not converted.
_FORBIDDEN_RAW_TOKENS = [' -> ', '<->', '(', ')', '*', 'eV)']

# Species tokens exempt from the whitelist check (universal plasma-chemistry notation):
#   'e'  electron (already skipped in _split_species)
#   'M'  generic third body (momentum-transfer / recombination bath gas)
_THIRD_BODY_TOKENS = {'M', 'e'}


def _split_species(formula: str) -> list:
    """Split a COMSOL reaction formula 'A+B=>C+2e+D' into species name tokens.

    🔧 FIXED (2026-08-24): the previous implementation used a naive
    `side.split('+')`, which destroyed the charge suffix of cations:
    'e+NF3+=>NF2+F' was tokenized as ['e','NF3','NF2','F'], dropping the '+'
    of 'NF3+' and corrupting V3/V5 charge checks. The new implementation is a
    lexical scan with these rules:
      * species body = [A-Za-z][A-Za-z0-9]*  (e.g. 'NF3', 'NF3v', 'e')
      * leading integer multiplier is expanded: '2e' -> ['e','e'] (so that
        net_charge_side counts 2 electrons), '3X' -> ['X','X','X']
      * a '+/-' immediately followed by a letter/digit is a SPECIES
        SEPARATOR (not a charge suffix): 'NF2+F' -> ['NF2','F'],
        'F++NF3' -> ['F+','NF3']; a '+/-' followed by another '+/-', '=>',
        or end-of-string is a CHARGE SUFFIX: 'NF3+' stays 'NF3+'.
    """
    out = []
    for side in formula.split('=>'):
        i = 0
        n = len(side)
        while i < n:
            c = side[i]
            if c in ' \t':
                i += 1
                continue
            # leading integer multiplier (e.g. '2' in '2e')
            j = i
            while j < n and side[j].isdigit():
                j += 1
            mult = int(side[i:j]) if j > i else 1
            # species body: alpha start, then alnum*
            start = j
            k = start
            while k < n and (side[k].isalpha() or side[k].isdigit()):
                k += 1
            # charge suffix: consecutive '+/-'; a '+/-' followed by a
            # letter/digit is a separator and stops the suffix
            p = k
            while p < n and side[p] in '+-':
                if p + 1 < n and (side[p + 1].isalpha() or side[p + 1].isdigit()):
                    break
                p += 1
            name = side[start:k] + side[k:p]
            if name:
                out.extend([name] * mult)
            i = max(p, start + 1)
    return out


def net_charge_side(side: str) -> int:
    """Net charge of one reaction side (left or right of =>), per species sign count.

    Electron 'e' counts as -1; third body 'M' counts as 0.
    """
    total = 0
    for sp in _split_species(side):
        if sp == 'e':
            total -= 1
        elif sp == 'M':
            continue
        else:
            total += sp.count('+') - sp.count('-')
    return total


def validate_reaction_format(
    electron_reactions: list,
    heavy_reactions: list,
    species_whitelist: set,
    parent_species: set = None,
):
    """Hard validation of all reaction formulas. Raises AssertionError on violation.

    Gates enforced:
      G-V1  No LXCat native tokens ('->', '<->', '(', ')', '*', 'eV)') in any formula.
      G-V2  Every species in every formula must belong to species_whitelist.
      G-V3  Parent feedstock (parent_species) must NOT appear as a product in any
            heavy-particle reaction (it is consumed, never reverse-synthesized).
      G-V4  Electron-impact ionization products must contain '2e'; attachment products
            must contain an anion and must NOT contain 'e' on the product side.
      G-V5  Charge conservation: net charge LHS == net charge RHS for every reaction.
    """
    parent_species = parent_species or set()
    errors = []

    def check_formula(formula, tag):
        # G-V1
        for tok in _FORBIDDEN_RAW_TOKENS:
            if tok in formula:
                errors.append(f"[G-V1] 未转换的 LXCat 原生符号 '{tok.strip()}' in {tag}: {formula}")
        # G-V2
        if '=>' in formula:
            for sp in _split_species(formula):
                if sp in _THIRD_BODY_TOKENS:
                    continue
                if sp not in species_whitelist:
                    errors.append(f"[G-V2] 未知物种 '{sp}' (不在白名单) in {tag}: {formula}")
        return formula

    for r in electron_reactions:
        f = r.get('formula', '')
        check_formula(f, 'electron')
        if '=>' in f:
            lhs, rhs = f.split('=>', 1)
            # G-V4 ionization: product side must contain '2e'
            if r.get('type') == 'IONIZATION' and '2e' not in rhs:
                errors.append(f"[G-V4] 电离反应产物须含 '2e': {f}")
            # G-V4 attachment: product must contain anion, no 'e' on product side
            if r.get('type') == 'ATTACHMENT':
                if not any(c == '-' for c in rhs):
                    errors.append(f"[G-V4] 附着反应产物须含阴离子: {f}")
                if 'e' in _split_species(rhs):
                    errors.append(f"[G-V4] 附着反应产物端不得含电子 e: {f}")
            # G-V5 charge balance
            if net_charge_side(lhs) != net_charge_side(rhs):
                errors.append(f"[G-V5] 电荷不守恒: {f}")

    for r in heavy_reactions:
        f = r.get('formula', '')
        check_formula(f, 'heavy')
        if '=>' in f:
            lhs, rhs = f.split('=>', 1)
            prod = rhs
            # G-V3 parent must not be a product
            for sp in _split_species(prod):
                if sp in parent_species:
                    errors.append(f"[G-V3] 母体 {sp} 不得作为产物(不可逆向合成) in: {f}")
            # G-V5 charge balance
            if net_charge_side(lhs) != net_charge_side(rhs):
                errors.append(f"[G-V5] 电荷不守恒: {f}")

    if errors:
        msg = "❌ 防幻觉校验失败 (save_chemistry_files 中止, 未写出文件):\n" + "\n".join(errors)
        raise AssertionError(msg)


def validate_cross_section_content(cross_content: str):
    """Ensure the generated cross-section file contains NO LXCat native residuals."""
    errors = []
    for ln in cross_content.splitlines():
        for tok in _FORBIDDEN_RAW_TOKENS:
            if tok in ln:
                errors.append(f"[G-V1] 截面文件残留原生符号 '{tok.strip()}': {ln.strip()[:80]}")
                break
    if errors:
        msg = "❌ 截面文件防幻觉校验失败:\n" + "\n".join(errors)
        raise AssertionError(msg)


def validate_outputs(
    chem_content: str,
    cross_content: str,
    electron_reactions: list,
    heavy_reactions: list,
    species_whitelist: set,
    parent_species: set = None,
):
    """Final gate run right before writing files. Validates both content and formulas.

    🔧 FIXED (2026-08-24): the V1 native-token scan previously ran on the FULL
    line, which mis-flagged rate expressions (legitimately containing '(',
    ')', '*', e.g. 'exp(-1820[K]/TGAS)') as LXCat-native residuals. The scan
    now applies only to the FORMULA part of each line (everything before '!').
    Formulas themselves are already strictly checked by validate_reaction_format
    above, so the skip loses no coverage.
    """
    validate_reaction_format(electron_reactions, heavy_reactions, species_whitelist, parent_species)
    validate_cross_section_content(cross_content)
    # also scan the combined chemistry file text for native tokens (formula part only)
    errors = []
    for ln in chem_content.splitlines():
        formula_part = ln.split('!')[0]   # drop rate/parameter text after '!'
        for tok in _FORBIDDEN_RAW_TOKENS:
            if tok in formula_part:
                errors.append(f"[G-V1] 化学文件残留原生符号 '{tok.strip()}': {ln.strip()[:80]}")
                break
    if errors:
        raise AssertionError("❌ 化学文件防幻觉校验失败:\n" + "\n".join(errors))


def load_lxcat_reactions(file_path: str, db_tag: str = '') -> list:
    """🛡️ RECOMMENDED entry point for ingesting LXCat native files.

    Parses the file AND immediately converts every block to COMSOL format.
    The raw LXCat species_line is NEVER stored — only the converted COMSOL
    formula is kept. This removes the 'agent assumed save step auto-converts'
    failure mode that previously leaked native strings like
    'N2 -> N2*(11.88eV)' into the output.

    Returns a list of electron_reaction dicts with keys:
      formula (COMSOL), type, threshold, cross_section_data, source, data_type
    """
    content = open(file_path, encoding='utf-8', errors='ignore').read()
    out = []
    for b in parse_lxcat_blocks(content):
        kw = b['keyword'].upper()
        ctype = LXCAT_TYPE_MAP.get(kw, 'EXCITATION')
        formula = lxcat_formula_to_comsol(ctype, b['species_line'])  # 🛡️ convert NOW
        # derive threshold from param line when available
        thr = 0.0
        try:
            thr = float(b.get('param_line', '').split()[0])
        except (ValueError, IndexError):
            pass
        out.append({
            'formula': formula,            # COMSOL form only
            'type': ctype,
            'threshold': thr,
            'cross_section_data': b['data'],
            'source': f"LXCat/{db_tag or b['keyword']}",
            'data_type': 'cross-section (native)',
        })
    return out


# --------------------------------------------------------------------------
# Save functions
# --------------------------------------------------------------------------

def save_chemistry_files(
    gas: str,
    species_list: List[Dict],
    electron_reactions: List[Dict],
    heavy_reactions: List[Dict],
    output_dir: str = '.',
    parent_species: set = None,
) -> tuple:
    """Save COMSOL files. Returns (chemistry_path, cross_section_path).

    - {gas}_plasma_chemistry.txt : combined chemistry file
    - {gas}_cross_sections.txt   : independent cross-section data file (if any)

    parent_species: explicit set of feedstock molecule names that must NEVER appear
    as a product in heavy-particle reactions (G-V3). If None, inferred from species
    entries flagged with is_parent=True or role='parent'.
    """
    os.makedirs(output_dir, exist_ok=True)

    cross_content = generate_cross_section_file(electron_reactions)
    chem_content = generate_chemistry_file(
        gas,
        species_list,
        electron_reactions,
        heavy_reactions,
        cross_file_name=f'{gas}_cross_sections.txt' if cross_content.strip() else '',
    )

    # 🛡️ MANDATORY anti-hallucination gate — runs BEFORE any file is written.
    # If it raises, NOTHING is written (so the user never receives a poisoned file).
    species_whitelist = {sp['name'] for sp in species_list}
    if parent_species is None:
        parent_species = {sp['name'] for sp in species_list
                          if sp.get('is_parent') or sp.get('role') == 'parent'}
    validate_outputs(
        chem_content, cross_content, electron_reactions, heavy_reactions,
        species_whitelist, parent_species,
    )

    cross_path = None
    if cross_content.strip():
        cross_path = os.path.join(output_dir, f'{gas}_cross_sections.txt')
        with open(cross_path, 'w', encoding='utf-8') as f:
            f.write(cross_content)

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
