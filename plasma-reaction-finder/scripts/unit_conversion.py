#!/usr/bin/env python3
"""等离子体化学数据单位归一化与校验。

COMSOL Plasma Module 截面文件标准单位（PlasmaModuleUsersGuide）:
  - 能量: eV
  - 截面: m^2

常见来源单位 -> 目标单位:
  - 截面:  Å^2 (NIST BEB, 1 Å^2 = 1e-20 m^2)
           cm^2 (Lotz 公式等, 1 cm^2 = 1e-4 m^2)
           barn (1 b = 1e-28 m^2)
  - 能量:  eV (默认, 无需转换)
           J   (1 J = 6.241509e18 eV)
           V   (仅当表示能量/阈值时, 1 V = 1 eV/e; 文本语境按 1:1)

用法:
  from unit_conversion import normalize_cross_section_data, check_units
  data = normalize_cross_section_data(data, sigma_unit='A2')  # -> m^2
  issues = check_units(electron_reactions)                    # -> 报告单位问题
"""
import os

# 截面单位 -> 转 m^2 的系数
SIGMA_TO_M2 = {
    'M2': 1.0,        # m^2 (COMSOL 标准)
    'A2': 1e-20,      # Å^2 (NIST BEB 等)
    'ANGSTROM2': 1e-20,
    'CM2': 1e-4,      # cm^2 (Lotz 等)
    'BARN': 1e-28,    # b
    'MBARN': 1e-31,   # mb
}

# 能量单位 -> 转 eV 的系数
ENERGY_TO_EV = {
    'EV': 1.0,             # eV (COMSOL 标准)
    'J': 6.241509074e18,   # J -> eV
    'V': 1.0,              # V 作为能量时 1:1 (仅文本语境)
}


def normalize_cross_section_data(data, sigma_unit='M2', energy_unit='EV'):
    """将 (E, sigma) 数据表转换为 COMSOL 标准 (eV, m^2)。

    Args:
        data: [(E, sigma), ...] 原始数据
        sigma_unit: 截面原始单位键 (见 SIGMA_TO_M2)
        energy_unit: 能量原始单位键 (见 ENERGY_TO_EV)

    Returns:
        [(E_eV, sigma_m2), ...]
    """
    k_sig = SIGMA_TO_M2.get(str(sigma_unit).upper())
    k_e = ENERGY_TO_EV.get(str(energy_unit).upper())
    if k_sig is None:
        raise ValueError(f"未知截面单位: {sigma_unit} (可用: {list(SIGMA_TO_M2)})")
    if k_e is None:
        raise ValueError(f"未知能量单位: {energy_unit} (可用: {list(ENERGY_TO_EV)})")
    return [(e * k_e, s * k_sig) for e, s in data]


def guess_sigma_unit(source_hint: str) -> str:
    """根据来源线索猜测截面原始单位（供记录/校验用，默认 m^2）。"""
    h = source_hint.upper()
    if 'NIST' in h or 'BEB' in h or 'ANGSTROM' in h:
        return 'A2'   # NIST BEB 默认 Å^2
    if 'LOTZ' in h or 'CM2' in h:
        return 'CM2'
    return 'M2'       # LXCat 原生 m^2


def check_units(electron_reactions) -> list:
    """校验电子碰撞反应截面数据单位是否符合 COMSOL (eV, m^2)。

    通过量级启发式检测: 电离/激发/附着截面 m^2 通常在 1e-22 ~ 1e-19 区间；
    Å^2 残留会到 1e-18 以上。⚠️ 弹性 (ELASTIC) 截面物理上可达 1e-19 m²
    (大分子动量转移), 不适用此阈值——单独校验。
    返回 [(formula, 问题描述), ...]
    """
    issues = []
    for r in electron_reactions:
        data = r.get('cross_section_data') or []
        formula = r.get('formula', '?')
        rtype = r.get('type', '')
        if not data:
            continue
        max_sig = max(abs(s) for _, s in data)
        min_e = min(e for e, _ in data)
        max_e = max(e for e, _ in data)
        # 非弹性截面量级检查（Å²/cm² 残留检测）
        if rtype != 'ELASTIC' and rtype != 'EFFECTIVE':
            if max_sig > 1e-18:  # 非弹性截面超过 1e-18 m² 极可疑
                issues.append((formula, f"非弹性截面峰值 {max_sig:.2e} m² 过大, "
                                         f"疑似 Å²/cm² 未转 (阈值 1e-18)"))
        # 弹性截面: 允许到 1e-19, 超过 1e-18 才报警
        elif max_sig > 1e-18:
            issues.append((formula, f"弹性截面峰值 {max_sig:.2e} m² 过大, 疑似单位未转"))
        if min_e < 0:
            issues.append((formula, f"能量出现负值 {min_e}"))
        # 能量范围检查: 电子碰撞截面能量通常在 1e-3 ~ 1e5 eV
        if max_e > 1e7:  # 超过 1e7 eV = 10 MeV, 极可疑
            issues.append((formula, f"能量上限 {max_e:.2e} eV 疑似单位错误 (J 未转 eV)"))
    return issues


def check_species_mass_units(species_list) -> list:
    """校验物种质量单位 (kg, 0D 模型标准)。"""
    issues = []
    for sp in species_list:
        m = sp.get('mass', 0)
        name = sp.get('name', '?')
        if m and m > 1e-24:  # 大于 1e-24 kg 很可疑 (最重的分子也 <1e-24 kg)
            issues.append((name, f"质量 {m:.2e} kg 疑似单位错误 (amu 未转 kg)"))
    return issues


if __name__ == "__main__":
    # 自测
    print("=== 单位转换自测 ===")
    d_a2 = [(10.0, 1.0)]  # 1 Å^2
    print(f"1 Å^2 -> {normalize_cross_section_data(d_a2, 'A2')[0][1]:.1e} m^2 (应 1e-20)")
    d_cm2 = [(20.0, 1.0)]  # 1 cm^2
    print(f"1 cm^2 -> {normalize_cross_section_data(d_cm2, 'CM2')[0][1]:.1e} m^2 (应 1e-4)")
    d_j = [(1.0, 1.0)]  # 1 J
    print(f"1 J -> {normalize_cross_section_data(d_j, 'M2', 'J')[0][0]:.4e} eV (应 6.24e18)")
    print()
    print("=== 单位校验自测 ===")
    bad = [{'formula': 'e+SiH3=>2e+SiH3+', 'cross_section_data': [(8.14, 3.0e-18)]}]  # Å^2 未转
    for f, msg in check_units(bad):
        print(f"  [issue] {f}: {msg}")
    print("  (若无输出说明未检出问题)")
