#!/usr/bin/env python3
"""CLI: Comprehensive Species Enumeration (CSE) for plasma-reaction-finder.

Usage:
    python species_enumerator.py [GAS]        # default GAS=SiH4

Prints the full tiered species set a gas can access (excited states, negative
ions, multi-step ionization, surface species), confirming that the scope of a
plasma-chemistry model is NOT just the decomposition fragments.

Also prints the dissociative-attachment negative-ion channels and a preview of
the 0D SECTION SPECIES block.
"""
import sys

from reaction_collector import enumerate_comprehensive_species

TIER_LABELS = {
    'tier0': 'Tier0 核心 (必含): 基态中性 + 单电荷离子',
    'tier1': 'Tier1 推荐: 转动/振动/电子激发态 + 负离子(含解离附着)',
    'tier2': 'Tier2 进阶: 多步电离(_2p/_3p) + 表面吸附物种',
    'tier3': 'Tier3 高级: 高阶团簇/次级态(按需)',
}


def main():
    gas = sys.argv[1] if len(sys.argv) > 1 else 'SiH4'
    res = enumerate_comprehensive_species(gas)
    if 'error' in res:
        print(res['error'])
        sys.exit(1)

    print(f"===== 全面物种枚举 (CSE): {gas} =====")
    for t in ['tier0', 'tier1', 'tier2', 'tier3']:
        rows = res.get(t, [])
        if not rows:
            continue
        print(f"\n## {TIER_LABELS[t]}  ({len(rows)} 物种)")
        print(f"{'COMSOL名':<14}{'基态':<10}{'电荷':<5}{'类别':<20}{'说明'}")
        print('-' * 70)
        for s in rows:
            print(f"{s['name']:<14}{s['base']:<10}{str(s['charge']):<5}{s['kind']:<20}{s['note']}")

    print(f"\n>>> 总计 {len(res['all'])} 个物种")

    if res['negative_ion_channels']:
        print("\n--- 解离附着负离子通道 (电子亲和势弱的母体) ---")
        for c in res['negative_ion_channels']:
            print(f"  e + {c['parent']} -> {c['anion']} + {c['neutral']}")

    print("\n--- 0D SECTION SPECIES 预览 ---")
    for s in res['all']:
        print(f"{s['name']}, {s['charge']}, <mass>, <density>, {s['kind'].upper()}")


if __name__ == '__main__':
    main()
