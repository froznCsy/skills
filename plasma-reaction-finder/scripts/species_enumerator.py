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
    'tier2': 'Tier2 进阶: 多步电离(++/+++) + 表面吸附物种 (受 G0 裁剪)',
    'tier3': 'Tier3 高级: 高阶团簇/次级态(按需)',
}


def main():
    args = sys.argv[1:]
    gas = args[0] if args and not args[0].startswith('--') else 'SiH4'
    # 闸门 G0 联动: --no-multicharge / --no-surface 对应 G0 两个问题选"否"
    include_mc = '--no-multicharge' not in args
    include_sf = '--no-surface' not in args
    res = enumerate_comprehensive_species(gas,
                                          include_multicharge=include_mc,
                                          include_surface=include_sf)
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

    if res.get('recombination_candidates'):
        print("\n--- 重组产物 (需用户确认是否检索, 非母分子直接碎片) ---")
        print("  ⚠️ 以下为碎片重组/再合成生成的气体分子, 必须经 G3 闸门确认后才检索:")
        # 典型复合路径提示 (不同重组分子对应不同碎片)
        reco_note = {
            'F2': 'F+F->F2', 'N2': 'N+N->N2', 'H2': 'H+H->H2',
            'O2': 'O+O->O2', 'Cl2': 'Cl+Cl->Cl2',
        }
        for c in res['recombination_candidates']:
            path = reco_note.get(c, f'{c} 由对应碎片复合生成')
            print(f"  * {c}  (如 {gas} 放电中 {path})")

    if res.get('dissoc_channels'):
        print("\n--- 解离类通道 (MF bug fix: 多原子分子必须显式检索的产物碎片) ---")
        print("  [解离激发 / 解离电离] 生成的碎片是 Phase 2 强制逐物种检索的 target:")
        for c in res['dissoc_channels']:
            tag = 'EXCITE' if c['kind'] == 'excitation' else 'IONIZE'
            print(f"  [{tag}] e + {c['parent']} -> {c['fragment']} + {c['neutral']}")

    print("\n--- 0D SECTION SPECIES 预览 ---")
    for s in res['all']:
        print(f"{s['name']}, {s['charge']}, <mass>, <density>, {s['kind'].upper()}")


if __name__ == '__main__':
    main()
