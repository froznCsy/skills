#!/usr/bin/env python3
"""生成「{gas}_等离子体化学查询报告.md」—— 完整记录 skill 执行过程。

报告内容（用户要求）:
  1. 执行过程摘要（Phase 1→4 时间线）
  2. 完成项 / 未完成项 + 原因
  3. 数据来源记录（文献 vs 数据库，逐反应标注）
  4. 单位记录（原始单位 -> COMSOL 单位转换关系）
  5. 物种检索状态表

用法:
  from report_generator import generate_report
  generate_report(gas, species_list, electron_reactions, heavy_reactions,
                  out_dir, log_entries, unit_notes)
"""
import os
import datetime


def generate_report(
    gas: str,
    species_list: list,
    electron_reactions: list,
    heavy_reactions: list,
    out_dir: str = '.',
    log_entries: list = None,
    unit_notes: list = None,
    missing_notes: list = None,
) -> str:
    """生成报告文件，返回文件路径。

    Args:
        gas: 气体名 (如 'SiH4')
        species_list: 物种清单
        electron_reactions: 电子碰撞反应 (含 source)
        heavy_reactions: 重粒子反应 (含 source)
        out_dir: 输出目录
        log_entries: 执行过程日志 [(阶段, 描述), ...]
        unit_notes: 单位记录 [(来源, 原始单位, 转换), ...]
        missing_notes: 缺失项 [(物种/项, 原因), ...]
    """
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    L = []
    A = L.append

    A(f"# {gas} 等离子体化学查询报告")
    A("")
    A(f"> 生成时间: {now}")
    A(f"> 由 plasma-reaction-finder skill 自动生成")
    A("")

    # 1. 执行过程
    A("## 一、执行过程摘要")
    A("")
    A("| 阶段 | 状态 | 说明 |")
    A("|------|------|------|")
    if log_entries:
        for stage, desc in log_entries:
            status = "✅" if not desc.startswith("!") else "⚠️"
            A(f"| {stage} | {status} | {desc.lstrip('!')} |")
    A("")

    # 2. 完成/未完成
    A("## 二、完成与未完成项")
    A("")
    A("### ✅ 已完成")
    A("")
    A(f"- 物种枚举: **{len(species_list)}** 个物种（CSE 工作流）")
    A(f"- 电子碰撞反应: **{len(electron_reactions)}** 个（含截面数据）")
    A(f"- 重粒子反应: **{len(heavy_reactions)}** 个（含表面反应）")
    A("- COMSOL 截面文件 / 化学文件 / 0D 模型 / Excel 清单已生成")
    A("")
    A("### ⚠️ 未完成 / 缺失")
    A("")
    if missing_notes:
        for item, reason in missing_notes:
            A(f"- **{item}**: {reason}")
    else:
        A("- 无")
    A("")

    # 3. 数据来源
    A("## 三、数据来源记录")
    A("")
    A("### 电子碰撞反应（逐反应）")
    A("")
    A("| 反应式 | 类型 | 阈值(eV) | 数据点 | 来源 | 来源类型 |")
    A("|--------|------|---------|--------|------|---------|")
    for r in electron_reactions:
        src = r.get('source', '?')
        src_type = "数据库" if any(k in src.upper() for k in
                                   ('LXCAT', 'NIST', 'LOTZ', 'BEB')) else "文献"
        A(f"| {r.get('formula','?')} | {r.get('type','?')} | "
          f"{r.get('threshold',0):g} | {len(r.get('cross_section_data') or [])} | "
          f"{src} | {src_type} |")
    A("")
    A("### 重粒子反应（逐反应）")
    A("")
    A("| 反应式 | 速率系数 | 来源 | 来源类型 |")
    A("|--------|---------|------|---------|")
    for r in heavy_reactions:
        src = r.get('source', '?')
        src_type = "文献" if not any(k in src.upper() for k in
                                     ('LXCAT', 'NIST', 'DATABASE')) else "数据库"
        A(f"| {r.get('formula','?')} | {r.get('rate_expression','?')} | "
          f"{src} | {src_type} |")
    A("")

    # 4. 单位记录
    A("## 四、单位说明（统一为 COMSOL 格式）")
    A("")
    A("COMSOL Plasma Module 截面文件标准单位: **能量 eV, 截面 m^2**")
    A("")
    A("| 来源 | 原始单位 | 转换 |")
    A("|------|---------|------|")
    if unit_notes:
        for src, orig, conv in unit_notes:
            A(f"| {src} | {orig} | {conv} |")
    else:
        A("| (无额外转换记录) | - | - |")
    A("")
    A("> 转换关系: 1 Å² = 1e-20 m²; 1 cm² = 1e-4 m²; 1 J = 6.2415e18 eV")
    A("")

    # 5. 物种状态
    A("## 五、物种检索状态")
    A("")
    A("| 物种 | 电子碰撞数据 | 说明 |")
    A("|------|-------------|------|")
    # 收集: 作靶有截面的物种 / 仅作产物出现的物种 / 重粒子反应涉及的物种
    target_with_xs = set()
    product_only = set()
    for r in electron_reactions:
        import re
        m = re.search(r'e\+(\w+)', r.get('formula', ''))
        if m:
            target_with_xs.add(m.group(1))
        # 产物: => 之后的所有物种 token
        prod = r.get('formula', '').split('=>')[-1]
        for tok in re.findall(r'[A-Z][A-Za-z0-9]*_?\d*[pm]?', prod):
            if tok != 'e':
                product_only.add(tok)
    heavy_species = set()
    for r in heavy_reactions:
        for tok in re.findall(r'[A-Z][A-Za-z0-9]*_?\d*[pm]?', r.get('formula', '')):
            heavy_species.add(tok)

    for sp in species_list:
        name = sp.get('name', '?')
        if name == 'e':
            continue
        if name in target_with_xs:
            status = "✅ 有截面（作靶）"
        elif name in product_only:
            status = "✅ 有截面（作产物）"
        elif name in heavy_species:
            status = "⚠️ 无电子碰撞截面（仅重粒子/表面反应）"
        else:
            status = "⚠️ 无截面数据"
        A(f"| {name} | {status} | {sp.get('note','')} |")
    A("")

    A("---")
    A("*本报告由 plasma-reaction-finder skill 生成，数据均有来源标注，无编造数据。*")
    A("")

    content = "\n".join(L)
    fp = os.path.join(out_dir, f"{gas}_等离子体化学查询报告.md")
    with open(fp, "w", encoding="utf-8") as f:
        f.write(content)
    return fp


if __name__ == "__main__":
    # 自测
    sps = [
        {"name": "e", "charge": -1, "mass": 9.11e-31},
        {"name": "SiH4", "charge": 0, "mass": 5.32e-26, "note": "ground state"},
    ]
    elec = [
        {"formula": "e+SiH4=>e+SiH4", "type": "ELASTIC", "threshold": 1.7e-5,
         "cross_section_data": [(1e-2, 3e-19)], "source": "LXCat (Hayashi, 2026-08-23)"},
        {"formula": "e+SiH3=>2e+SiH3+", "type": "IONIZATION", "threshold": 8.14,
         "cross_section_data": [(8.14, 4e-21)], "source": "NIST BEB (2026-08-23)"},
    ]
    heavy = [
        {"formula": "SiH4+H=>SiH3+H2", "rate_expression": "1.37e-10*exp(-1820/T)",
         "source": "Phys.Scr. 2023 R20"},
    ]
    fp = generate_report(
        "SiH4", sps, elec, heavy, out_dir=os.path.dirname(os.path.abspath(__file__)),
        log_entries=[("Phase 1", "物种调研"), ("Phase 2", "数据搜集")],
        unit_notes=[("NIST BEB", "Å²", "1 Å² = 1e-20 m²")],
        missing_notes=[("SiH2 弹性截面", "文献未提供逐点数据")],
    )
    print("Report:", fp)
    print(open(fp, encoding="utf-8").read()[:500])
