# 重粒子输运参数（LJ / Stockmayer σ·ε/k_b·μ_D）检索方法论

> 配套 `plasma-reaction-finder` SKILL.md「重粒子输运参数检索方法论（强制）」段。
> 本文件给出完整来源层级、数表、单位换算与踩坑记录。COMSOL `Species` 节点四参数：
> M_w (kg/mol) | σ (m) | ε/k_b (K) | μ_D (C·m)，由 Chapman–Enskog 经 L-J
> （极性物种 Stockmayer）势计算重粒子扩散系数/迁移率。

## 1. 参数与单位

| 字段 | 物理量 | COMSOL 输入单位 | 数表常用单位 | 换算 |
|---|---|---|---|---|
| M_w | 摩尔质量 | kg/mol | kg/mol / g/mol | 1 g/mol = 1e-3 kg/mol |
| σ | L-J 碰撞直径 | m | Å | 1 Å = 1e-10 m |
| ε/k_b | L-J 势阱深度 | K | K | 直接 |
| μ_D | 偶极矩 | C·m | Debye | 1 D = 3.33564e-30 C·m |

- SPECIES 行 `!` 后缀格式：`M_w  σ(m)  ε/k_b(K)  μ_D(C·m)`。
- ⚠️ M_w **必须是 kg/mol，不得乘 N_A**（旧代码 `*6.022e23` 是 bug，已修）。用户 Ar 截图
  显示 `M_m=0.039948 kg/mol`，而旧的 `N_A·M_w`（2.40579e22）是错的。

## 2. 检索流程（唯一标准流程）

1. **中性母体/自由基**：先查 `comsol_formatter._TRANSPORT_DB`（已内置 Kee/FFCM-2 +
   Svehla/Poling + Cressault 2022 体系）。数表缺则按下方来源层级检索并回填。
2. **来源层级（高→低）**：
   - ① COMSOL 预设物种值（Ar/C/F 等；底层 Kee/FFCM-2，**Ar 截图锚定体系**）
   - ② Kee et al. 输运数据库 / FFCM-2（Stanford）— 原子与常见分子权威
   - ③ Svehla 1962 / Poling《Properties of Gases and Liquids》L-J 表 — 分子
   - ④ Cressault et al. *Frontiers in Materials* 2022, Table 2 — **氟碳自由基专用**（CF3/CF2/CF）
   - ⑤ NIST CCCBDB / Kirchhoff & Lide 1973（微波谱实验）— **偶极矩**权威
   - ⑥ 各气体等离子体输运文献（如 Wang 2024 PSST）— 交叉验证，引用其参考 L-J 表
3. **离子 / 电子激发态**：按 COMSOL 惯例**继承中性母体** σ/ε/μ（库仑作用经电荷与电场另计；
   电子激发态额外计焓但输运参数取基态）。**这是约定，不是估算**——绝不为离子单独编 L-J 值。
4. **绝不写占位默认**：σ=3.0e-10 / ε/k_b=100 / μ_D=0 仅作最后兜底并打印警告。

## 3. 内置数表（comsol_formatter._TRANSPORT_DB，可扩展）

| 物种 | σ (m) | ε/k_b (K) | μ_D (C·m) | 来源 |
|---|---|---|---|---|
| Ar | 3.330e-10 | 136.5 | 0 | Kee/FFCM-2（=COMSOL 预设，截图锚定） |
| C | 3.298e-10 | 71.40 | 0 | Kee et al. [31] |
| F | 2.968e-10 | 112.6 | 0 | Wang 2024 / Cressault |
| CF4 | 4.662e-10 | 134.0 | 0 | Svehla/Poling = Wang 2024 |
| F2 | 3.357e-10 | 112.6 | 0 | Svehla/Cressault |
| CF3 | 4.300e-10 | 134.0 | 7.338e-31 | Cressault 2022 + NIST CCCBDB (μ) |
| CF2 | 3.977e-10 | 108.0 | 1.564e-30 | Cressault 2022 + Kirchhoff & Lide 1973 (μ) |
| CF | 3.635e-10 | 94.2 | 2.151e-30 | Cressault 2022 + NIST CCCBDB (μ) |

## 4. 离子/激发态继承映射（_NEUTRAL_PARENT，可扩展）

CF4+/CF3+/CF2+/CF+/C+/F+ 与 CF3-/CF2-/CF-/F- 分别继承 CF4/CF3/CF2/CF/C/F；
Ar+/Arx 继承 Ar；Cx 继承 C；CF4v*/CF4x* 继承 CF4；Fx* 继承 F。
（通用兜底：去掉尾部 `+`/`-` 后查数表，覆盖未显式列出的简单离子。）

## 5. 容易出现的错误（踩坑记录）

- **E1（最严重，旧 bug）**：全部物种写占位默认 σ/ε/μ。COMSOL 据此算出的扩散/迁移率全错，
  且 σ=3 Å 对 CF4 等大分子明显偏小。
- **E2（formatter 截断 bug，已修）**：旧 `generate_species_block` 用 `:.3f` 写 μ_D，
  ~1e-30 C·m 被截成 `0.000`——填入正确偶极也被吞。已改 `:.3e`。
- **E3（摩尔质量占位）**：集总激发态（如 `Cx`）与电子激发态（如 `Fx2p4*`）的 M_w 曾误写
  0.01 kg/mol（应为 C 0.012011 / F 0.018998）。激发态 M_w 取对应中性基态真实质量。
- **E4（L-J 体系混用）**：同一原子不同来源 L-J 值差异极大（C：Kee 3.298 Å/71.4 K vs
  Cressault 3.385 Å/30.6 K）。**必须与 COMSOL 预设体系一致**（Ar 截图已证采用 Kee），勿混搭。
- **E5（付费墙 L-J 表）**：氟碳建模文献常引用某付费墙后 "Table III" 的自由基 L-J 参数；
  取不到时用 Cressault 2022 公开表替代，并在报告标注「文献值，非 COMSOL 预设，待原文校准」。
- **E6（偶极矩对称性）**：CF3 实测为棱锥形 C3v 有微小偶极（~0.22 D），非平面 D3h 零偶极；
  CF2=0.469 D、CF=0.645 D 为实验确认值。
- **E7（摩尔质量 ×N_A bug，已修）**：旧 `generate_species_block` 输出 `M_w × 6.022e23`，
  写成 N_A·M_w（Ar=2.40579e22），而 COMSOL 要的是 kg/mol（Ar=0.039948）。已改为直接写
  `molar_mass_kg`（kg/mol）。

## 6. 产物同步

输运参数须同步写入：COMSOL 化学文件 `SPECIES` 块（经 `_TRANSPORT_DB` 或 species dict 的
`lj_sigma`/`lj_epsilon`/`dipole` 键传入 `generate_species_block`）、查询报告（逐物种列
σ/ε/μ 来源与置信度）、以及 0D 模型（若有）`LJ SIGMA=/EPSILON=` 段。
