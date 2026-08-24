---
name: plasma-reaction-finder
author: 冰封爱万俟
description: 为用户指定气体检索等离子体化学反应数据（电子碰撞截面与重粒子反应速率系数），数据源覆盖 LXCat、NIST 及扩展数据库（VAMDC/BASECOL、KIDA、UMIST、IAEA CollisionDB/PSIDB、OpenADAS、ESCS、IDEADB、Quantemol QDB 等），并生成兼容 COMSOL 与 0D 模型的产物文件。当用户要求查找某气体的等离子体反应、电子截面、重粒子速率系数或等离子体化学（如"查找 NH3 等离子体反应"、"获取 CH4 电子碰撞数据"、"查找 SF6 等离子体反应"）时触发。
---

# 等离子体反应检索器

为用户指定气体检索等离子体反应数据，并生成兼容 COMSOL 的产物文件。

## 🚦 用户确认闸门总览（G0–G6，全部强制）

> 本 skill 的全部用户交互都是**选择题式闸门**——agent 用 AskUserQuestion 提供
> **预设选项，用户只需点击**，**全程零打字**。确认前绝不继续，
> 不存在"自由提问""填空题"或"agent 自主决定"的确认点。

### 提问打包策略（重要：减少打断次数）

> **闸门 ≠ 每次对话都停一次。** 多个闸门必须**打包成尽量少的提问轮次**，
> 用一次 AskUserQuestion 问多个问题（单次上限 4 问）。执行 agent 应：

| 轮次 | 打包的闸门 | 时机 | 问题数 |
|---|---|---|---|
| **第 1 轮** | G0 ① 高次电离 + G0 ② 表面反应 | 开始执行前（范围先定，才能枚举） | 2 问 |
| **第 2 轮** | G1 物种清单 + G1b 激发态粒度 + G2 分层 + G3 次级物种 | CSE 枚举完成后一次问清（G3 的次级清单此时已生成） | 4 问 |
| **按需** | G4 搜索失败（某物种无数据时触发） | 逐物种搜索中 | 1 问/次 |
| **按需** | G5 多来源冲突（同一反应多源时触发） | 数据收集中 | 1 问/次 |
| **收尾** | G6 缺失数据 | 报告生成时记录（记录性，不阻塞） | — |

> **全程典型交互 ≤ 2 次主动提问**（G0 一轮 + 主确认一轮）+ 按需触发（G4/G5，
> 通常 0–3 次）。**严禁把每个闸门拆成独立对话轮次逐一询问**——那会打断用户 7 次。

| 闸门 | 阶段 | 确认内容 | 选项 | 确认前不执行 |
|---|---|---|---|---|
| **G0** | **Phase 0（开始执行前）** | **建模范围前置确认**: ① 是否需要高次电离离子（多电荷阳离子 ++/+++/++++）② 是否需要表面反应部分 | 2 个独立问题，各 [是] [否] | 不开始任何搜索/枚举 |
| **G1** | Phase 1 末 | 物种清单最终确认（分类/命名/完整性） | 选择题: [确认通过] [删除] [补充] [调整] | 不进入 Phase 2 |
| **G1b** | Phase 1 末 | **激发态命名粒度**: 逐态分开 vs 集总合并 vs 部分合并 | 3 选项 | 不锁定激发态命名方案 |
| **G2** | Phase 1.5 | Tier 分层范围（Tier0/1/2/3） | 层级勾选 | 不进入 Phase 2 |
| **G3** | Phase 1.6 | 次级/再合成物种（Si2Hx、H3+ 等）是否收录 | [纳入] [不纳入]（默认不收录） | 绝不写入产物 |
| **G4** | Phase 2 | 某物种搜索失败: 是否继续全网搜索 | [继续全网搜索] [跳过] | 绝不静默跳过 |
| **G5** | Phase 2 | 同一反应多来源冲突: 选用哪个来源 | 来源列表选择 | 绝不自主决定 |
| **G6** | Phase 4 | 缺失数据项确认（报告如实标注） | [确认缺失] [换源/近似] | 报告必须记录 |

> 编号说明: G0 为**前置闸门**，任何搜索/枚举开始前必须先完成；G1b 依附于 G1 同步提问；
> G6 为记录性闸门（不阻塞产物，但必须在报告中如实标注）。

## 工作流

### Phase 0: 建模范围前置确认（★ 闸门 G0，强制 — agent 开始执行前必问）

> **在用户指定目标气体后、任何搜索/枚举开始之前**，必须先完成 G0。
> 这两问直接决定后续 species 枚举范围与 Phase 2 搜索策略，**不可跳过、不可替用户默认**。

**问题 ①：是否需要高次电离离子（多电荷阳离子）？**
- **背景**: 高次电离离子 = 多电荷阳离子（`{sp}++`、`{sp}+++`、`{sp}++++`，
  如 SiH4++、Si++）。它们参与多步电离、电荷转移与表面反应，但：
  - 多数流体/全局模型在典型放电条件（Te ≈ 1–5 eV）下双电离产额很低，
    可省略以减小物种数与计算量；
  - 若关注高能电子、强电离区（如 ICP 高功率、微波放电），则需包含。
- **选项（闸门）**:
  * [是，包含高次电离离子] — 枚举并搜索多电荷离子（++/+++/++++）
  * [否，只需单电荷离子] — 只保留 `{sp}+`，不枚举/不搜索多电荷（默认推荐）
- **确认前**: 不开始 Phase 1 的物种调研与 CSE 枚举。
- **影响**: 选"否"则 G2 的 Tier2（多步电离项）自动剔除，报告记录用户选择。

**问题 ②：是否需要增加表面反应部分？**
- **背景**: 表面反应 = 吸附/脱附/复合/插入/溅射等（涉及表面物种 `s{sp}`、
  体相 `a{sp}`，需粘附系数 β / 复合概率等参数）：
  - 沉积/刻蚀类气体（SiH4、CH4、SF6…）通常**需要**表面反应（a-Si:H 沉积、
    刻蚀、表面复合是等离子体-壁相互作用的关键）；
  - 纯气相研究（如放电物理验证、无壁面化学）可省略。
- **选项（闸门）**:
  * [是，包含表面反应] — 枚举表面物种（s-/a-），搜索并参数化表面反应
    （粘附系数 β 来自 Perrin/文献，不编造）
  * [否，只要气相反应] — 不枚举表面物种、不生成表面反应（默认推荐仅当
    用户明确做纯气相研究时）
- **确认前**: 不开始 Phase 1 的物种调研与 CSE 枚举。
- **影响**: 选"否"则 CSE Tier2 表面物种项剔除，Phase 2 的表面反应搜索跳过。

**记录**: 两个答案（及理由，若有）必须记入查询报告（`{gas}_等离子体化学查询报告.md`）
的执行过程摘要。

### Phase 1: 物种调研

用户指定目标气体（如 "NH3"）后：

1. 网络检索该气体在等离子体环境中的分解产物。
2. 识别可能的物种并**按来源分类**：
   - **母体分子**（SiH4）及其**单电荷与多电荷离子**（SiH4+、SiH4++、SiH4+++、SiH4++++ …）
   - **碎片自由基**（SiH3、SiH2、SiH、Si、H）——直接分解产物，
     **一律自动检索其反应**（电子碰撞 + 重粒子）
   - **每个中性的激发态**——振动（`v{n}`）、转动（`r{n}`）、
     电子（`x{descriptor}`）及亚稳态，覆盖**母体与每个碎片**
   - **负离子**（电负性）：束缚阴离子（`H-`、`SiH3-` …，电子亲和势 > 0）；
     弱亲和势母体的**解离附着**碎片
   - **新生成的气体分子**（H2、Si2H6 …）——复合/缩合产物，
     **需询问用户是否单独检索其反应数据**
   - **表面物种**（`sSiH3`、`sH`、`aSiH` …）用于沉积/刻蚀场景
   - ⚠️ 使用 **Phase 1.5（CSE）** 做自动化、完整的枚举与分层——
     不要停留在"碎片 + 主离子"就停止。
   - 激发态——见 **Phase 1.5（CSE）** 的完整枚举：振动/转动/电子态必须为
     **母体与每个碎片**生成，而非仅一两个物种。
3. 生成符合 COMSOL 命名的物种清单。
4. **★ 闸门 G1（强制）: 物种清单最终确认 — 选择题式，用户零打字** — 此步不可跳过！
   - 以表格形式展示全部物种（见下例）——**仅作展示，用户不用逐项打字**
   - agent 已按规则自查: 分类 / COMSOL 命名 / 完整性 / 必要性
   - **用户只需从选项中选择**（AskUserQuestion 呈现，点击即可，无需打字）:
     * 选项 1: [确认通过] — 物种清单无误，按此继续
     * 选项 2: [删除某些物种] — 用户点选要移除的物种（agent 列出可多选的物种复选框）
     * 选项 3: [补充遗漏物种] — 用户指定要加的名字（仅在确有必要时，正常不需打字）
     * 选项 4: [命名/分类需调整] — agent 列出待改项，用户勾选
   - 对"新生成气体分子"（H2、Si2H6 等）的收录，也做成选择题:
     [全部纳入] / [全部排除] / [逐个勾选]
   - **等待用户选择**后再进入 Phase 2
   - 确认格式示例：
     ```
     物种清单（{N} 个）已生成，agent 已完成分类/命名/完整性自查：
     | 类型 | 物种 | COMSOL名称 |
     |------|------|-----------|
     | 母体 | NH3 | NH3 |
     | 自由基 | NH2 | NH2 |
     | 自由基 | NH | NH |
     | 自由基 | N | N |
     | 自由基 | H | H |
     | 气体分子 | H2 | H2 |
     | 离子 | NH3+ | NH3+ |
     | 激发态 | NH3(A) | NH3xA |
     | ... | ... | ... |
     请选择: [确认通过] [删除某些物种] [补充遗漏物种] [命名/分类需调整]
     ```
5. **★ 闸门 G1b（强制）: 激发态命名粒度确认** — 必须在物种清单确认时同步提问:
   - **问题**: 主物种（母分子）的多个激发态，是否需要**合并成同一个集总名称表示**？
   - **背景**: 一个分子常有多个真实激发态（如 SiH4: V24 0.113eV、V13 0.265eV、*7.5eV、*8.4eV）。
     COMSOL 建模有两种策略:
     * **A. 逐态分开**（默认，信息完整）: 每个真实激发态独立命名
       （`SiH4v24`、`SiH4v13`、`SiH4x7p5`、`SiH4x8p4`），截面逐态保留。
     * **B. 集总合并**（推荐用于简化模型）: 所有激发态合并为一个代表态
       （如 `SiH4x`），截面按能量加权/叠加合并——物种数少、计算快，
       常用于不关心态分辨的全局/流体模型。
   - **闸门方式（选择题式，用户零打字）**: 用 AskUserQuestion 呈现，点击即可:
     * 选项 1: [逐态分开] — 每个真实激发态独立命名（默认，信息完整）
     * 选项 2: [集总合并] — 全部激发态合并为 `{base}x` 一个代表态
     * 选项 3: [部分合并] — 低能振动态合并，高能电子态分开（混合策略）
   - **确认流程（闸门）**: agent 列出上述选项 → 等用户明确选择 → 选择前
     **不进入 Phase 2、不锁定激发态命名方案**；此选择影响 Phase 3 全部产物
     （截面文件/化学文件/0D/Excel/报告）。

### Phase 1.5: 全面物种枚举（CSE）— 强制（修复范围缺陷）

Phase 1 上方的"分解产物"清单是**错误/不完整的**：它把范围收窄成"母体的几个碎片 + 主离子 + 1~2 个激发态"，漏掉了母体与每个碎片能访问的**完整状态/电荷空间**。这是 skill 的逻辑缺陷。

**核心原则：物种范围 ≠ 分解碎片。**
SiH4（以及任意目标气体）相关的物种，必须包含母体 G 与**每一个**碎片能访问的全部状态/电荷，因为它们**全都参与电子碰撞、重粒子反应、以及表面反应**：

1. **中性家族（基态）**：母体 G；逐级 H 脱除碎片 G−H, G−2H … 直到裸原子（SiH4→SiH3→SiH2→SiH→Si）；H 原子。**重组/加成产物（H2, F2, N2, Si2H6 …）不是母分子的直接碎片**——它们由碎片再复合生成，按下方 G3 闸门处理，**不得自动纳入核心 scope**。
2. **每个中性物种的激发态 — 命名约定与"只收真实数据态"铁律**
   - 命名约定（详见下方「COMSOL 物种命名规则 → 激发态命名」）：
     * 电子激发 `{base}x{descriptor}`（示例：`SiH4x7p5`、`SiHx_a`）
     * 振动激发 `{base}v{n}`（示例：`SiH4v24`）
     * 转动激发 `{base}r{n}`（示例：`SiH4r12`）
   - ⚠️ **严禁自动枚举泛型占位态**（如 `xA`/`v1`/`r1` 这类占位符）。
     激发态只能来自 **LXCat / 文献中真实存在且有数据** 的态，并按 `x` 约定命名。
     对母体 **和每个碎片**，应尽力从数据中收集其真实激发态；没有真实数据的态，**不要编造**。
   - 亚稳态（在 note 中标明），它们是 **Penning 电离伙伴**与能量转移载体（示例：`H(2s)`、`SiH(a)`、`H2(b)`）
3. **负离子（电负性粒子）**：
   - 仅对**电子亲和势 EA > 0** 的物种生成束缚负离子 `{sp}-`（如 H-, Si-, SiH-, SiH2-, SiH3-）。
   - **电子亲和势弱的母体（如 SiH4, EA≈−0.5 eV）不形成束缚负离子**，其附着是**解离附着**，产生碎片负离子：
     `e + SiH4 → SiH3- + H`、`e + SiH4 → H- + SiH3`、`e + SiH4 → SiH2- + H2`。

### ⚠️ 解离类通道强制检索（MF bug fix — 多原子分子必含，不可省略）

> **这是此前 NF3 检索漏掉 NF2/NF 自由基截面的根因**：旧枚举只把碎片列为
> "基态中性碎片"，没有显式把**解离激发 / 解离电离**当作独立的电子碰撞
> 通道去强制检索产物碎片。对多原子分子（NF3、SiH4、CH4、CF4、SF6…），
> **解离通道贡献的截面占比极大**，产物碎片必须作为一等检索 target。

**强制规则**：对目标气体的 `enumerate_comprehensive_species()` 结果，必须含
`dissoc_channels` 段，列出全部三类解离通道，**每一个产物碎片都是 Phase 2 强制
逐物种检索的 target**（绝不因其"已出现在 fragment_family"而跳过）：

1. **解离附着（dissociative attachment）** — `e + G → 阴离子 + 中性碎片`
   （弱 EA 母体；产物阴离子已在 Tier1 枚举，如 `e+NF3→F-+NF2`）
2. **解离激发（dissociative excitation）** — `e + G → e + 中性碎片 + 中性碎片`
   （产物中性碎片自由基：**必须逐物种检索其电子碰撞截面**，如 NF2/NF/SiH3/SiH2）
3. **解离电离（dissociative ionization）** — `e + G → 2e + 碎片阳离子 + 中性碎片`
   （产物碎片阳离子：如 NF2+/NF+/SiH3+/SiH2+；须与母分子直接电离的 1+ 区分，
   来源标注为「解离电离」）

CSE 在 `reaction_collector.py` 的 `CSE_PROFILES` 中以 `dissoc_excite` /
`dissoc_ionize` 键定义这两类通道（SiH4、NF3 已内置），枚举器会显式打印
「解离类通道」段。新增气体 profile 时**必须**补这两个键，否则视为 profile 不完整。

**Phase 2 检索时的强制动作**：遍历 `dissoc_channels`，对每个 `fragment`（解离激发）
与 `fragment` 离子（解离电离）执行完整检索序列（LXCat→NIST→文献）；在最终报告的
「逐物种检索状态表」中，这些碎片必须出现且标注入口通道（解离激发/解离电离），
不得与母分子简单电离产物混为一谈。
4. **多步（逐级）电离 → 多电荷阳离子** `{sp}++ / {sp}+++ / {sp}++++`：
   - 母体与关键碎片均可失去多个电子（SiH4 可达 4+；Si 可达 4+；碎片 2~3+）。
   - 多电荷离子由电子碰撞双电离、离子碰撞、或自 `{sp}+` 逐级电离产生，并参与电荷转移/表面反应。
5. **Penning 电离**：亚稳/电子激发物种 A*（如 SiH4xA、H(2s)、或背景稀有气体亚稳）撞击低电离能靶 B 时使其电离：
   `A* + B → A + B+ + e`。在重粒子反应搜索中**必须包含**此类通道。
6. **表面物种与表面反应**（对沉积/刻蚀气体如 SiH4 尤其关键）：
   - 吸附物种 `s{sp}`（sSiH3, sSiH2, sSi, sH）与体相薄膜 `aSiH`。
   - 表面反应：吸附、脱附、夺氢、复合、插入。激发态/负离子/多电荷离子都影响表面过程（如离子辅助沉积、负离子加速轰击）。

**★ 闸门 G2（强制）: 分层（Tiering）范围确认 — 选择题式，用户零打字**
把上述物种按包含优先级分层，**选择题式提问**——展示分层表，用户**点选组合**即可
（无需打字），**用户确认前不进入 Phase 2**:

| 层级 | 内容 | 默认 |
|---|---|---|
| **Tier0 核心（必含）** | e + 母体 + 全部碎片基态中性 + 各物种单电荷离子（+ 后缀） | 必选 |
| **Tier1 推荐** | + 母体/碎片的振动(v{n})/转动(r{n})/电子(x{descriptor})激发态（均须来自真实数据）+ 束缚负离子及解离附着碎片负离子 | 推荐 |
| **Tier2 进阶** | + 多步电离(++/+++/++++) + 亚稳态/Penning伙伴 + 表面物种(s-) | 按气体 |
| **Tier3 高级** | + 次级电子态、团簇高阶硅烷(Si3H8…) | 可选 |

> **⚠️ G0 联动**: Tier2 中的「多步电离」与「表面物种」两项是否出现，
> **取决于闸门 G0 的回答**——G0 问题①选"否"则多步电离项自动剔除；
> G0 问题②选"否"则表面物种项自动剔除。G2 提问时按 G0 结果呈现裁剪后的分层表。

**闸门流程（选择题，零打字）**: agent 展示分层表 + 每层物种数 →
用 AskUserQuestion 提供预设组合选项，用户**点击即可**:
  * [Tier0 + Tier1]（推荐默认组合）
  * [Tier0 仅核心]（最精简）
  * [Tier0 + Tier1 + Tier2]（完整含多电荷/表面，若 G0 允许）
  * [全选 Tier0–Tier3]（最全，含团簇/高阶）
→ 用户点选 → **确认前不继续**。

**自动化**：运行 `scripts/species_enumerator.py [GAS]`（默认 SiH4）即生成上述分层表，作为 Phase 1 确认前的基础清单。枚举逻辑在 `scripts/reaction_collector.py` 的 `enumerate_comprehensive_species()` 与 `CSE_PROFILES`（目前含 SiH4、NF3；其它气体按同一模板扩展）。

**⚠️ 关键约束**：Tier1/Tier2 中的激发态、负离子、多电荷离子**不是装饰**——它们在 Phase 2 的重粒子反应搜索与表面反应搜索中**绝不能因其"是激发态/离子"而被丢弃**。每条电子碰撞/重粒子/表面反应都要落到已确认物种集内的物种上。

### Phase 1.6: ★ 闸门 G3 — 次级 / 再合成 / 重组产物确认闸门（强制 — 绝不自作主张收录）

⚠️ **核心 scope ≠ 全部可能物种。** 母分子的直接碎片（基态中性 + 各级离子 + 真实数据支撑的激发态 + 表面种）自动收录；但重粒子机理里常会出现**非直接碎片**的物种，典型地来自三条路径：
- **再合成（re-synthesis）产物**：碎片之间二次反应生成的较大分子及其碎片
  （示例：某前体气体的乙硅烷系列 Si2Hx，由 SiH2+母体→二聚体再裂解而来）
- **离子-分子（ion-molecule）产物**：离子与中性碰撞生成的离子
  （示例：H3+，由 H2+ 与 H2 一类通道产生）
- **重组气体分子（recombination products）**：碎片复合生成的稳定分子，
  **如 NF3 放电中的 F2、N2（F+F→F2、N+N→N2），SiH4 放电中的 H2**。
  ⚠️ **MF bug fix**：这些**不是母分子的直接碎片**，过去曾被静默自动纳入核心
  scope 并直接检索；现改为必须经由本闸门（G3）确认后才检索，默认不自动纳入。
  CSE 在 `enumerate_comprehensive_species()` 结果中以 `recombination_candidates`
  返回，枚举器会显式打印「重组产物 (需用户确认是否检索)」段。

这些**都不是母分子的直接碎片**。把它们擅自收进物种集会无端扩大 scope——这是之前踩过的坑。

**闸门流程（选择题式，用户零打字）：**
1. 完成核心 scope 枚举（Phase 1.5）后，收集待确认物种 = `recombination_candidates`
   （重组气体分子：F2/N2/H2…）+ `secondary_candidates`（再合成/离子-分子产物）。
2. 调用 `identify_secondary_species(core_species, mechanism_species)`（或人工比对），
   找出**不在核心 scope 内**的物种（即重组 / 再合成 / 离子-分子产物）。
3. 展示待确认清单 → 用 AskUserQuestion 提供选择题选项，用户**点击即可**:
  * 选项 1: [全部纳入] — 收录清单中所有待确认物种（含重组产物 F2/N2/H2 等）
  * 选项 2: [全部排除] — 均不收录（默认，保持核心 scope，重组产物不检索）
  * 选项 3: [部分纳入] — 点选要纳入的物种（多选复选框，无需打字）
  - **打包提示**: 此确认与 G1/G1b/G2 合并为**第 2 轮一次 4 问**（见总览表打包策略），
    不单独开一轮打断用户。
  - ⚠️ **重组产物（F2/N2/H2）与再合成产物走同一确认流程**，不可因"常见"就跳过询问。
4. **用户确认前，绝不写入产物、绝不自动收录、绝不自动检索。** 用户拒绝的，保持排除。

> 示例清单呈现方式（具体物种随气体而变，仅作格式示例）：
> ```
> 以下物种非 {GAS} 直接碎片（重组 / 再合成 / 离子-分子产物），需确认是否检索：
>  - 重组产物：F2, N2  (碎片复合 F+F→F2, N+N→N2)
>  - 再合成产物：<二聚体及其碎片，例如某体系的乙硅烷系列>
>  - 离子-分子产物：<例如 H3+>
> 请选择: [全部纳入] [全部排除] [部分纳入]
> ```

### Phase 2: 反应数据采集

用户确认物种后，逐物种检索电子碰撞截面数据。

**⚠️ 关键：强制逐物种检索**

agent 必须为物种清单中的**每一个**物种检索电子碰撞截面数据：
- 母体分子（如 SiH4）
- 所有碎片自由基（如 SiH3、SiH2、SiH、Si、H）
- 所有离子（如 SiH4+、SiH3+、H+）
- 所有激发态（如 SiH4v24、SiHxA）
- **★ 解离类通道产物（强制）**：`enumerate_comprehensive_species()` 返回的
  `dissoc_channels` 中列出的**每一个**解离激发中性碎片与解离电离碎片阳离子，
  必须作为独立 target 逐物种检索（见上方「解离类通道强制检索」段）。
  ⚠️ 这些碎片可能同时出现在 `fragment_family`，但**身份不同**（解离产物 vs
  基态碎片），Phase 2 检索与报告必须按解离通道标注，不得合并省略。

**每个物种的检索顺序：**

1. **LXCat 检索（首选）**：
   - 首选（推荐）：`scripts/lxcat_downloader/lxcat_download_py.py` — **纯 Python 标准库**
     (urllib + http.cookiejar 模拟向导)，零依赖、任何环境可跑、无需安装浏览器。
     2026-08-23 实测成功（SiH4 MORGAN 原生截面）。
     ```bash
     python scripts/lxcat_downloader/lxcat_download_py.py --db MORGAN --species {species} --out <OUTPUT_DIR>/lxcat_raw/
     python scripts/lxcat_downloader/lxcat_download_py.py --list-dbs
     python scripts/lxcat_downloader/lxcat_download_py.py --list-species --db MORGAN
     ```
   - 备选（原方案）：`scripts/lxcat_downloader/lxcat_download.js` (Playwright) —
     仅在纯 HTTP 版不可用（如某库向导结构特殊）时使用，详见 Data Sources 段说明。
   - ⚠️ **缓存外置（强制）**：所有下载缓存（LXCat/NIST/literature 源文件）**必须写入工作/产物目录 `<OUTPUT_DIR>`，绝不写入 skill 文件夹**（即 `assets/lxcat_raw`、`assets/nist`、`assets/literature` 这些默认路径**不要使用**）。
   - **先读 `references/lxcat_download_guide.md`** — 完整方法论与坑点。
   - 尝试多个数据库：MORGAN、IST-LISBON、TRINITI、PHELPS、HAYASHI。
2. **NIST 检索（LXCat 无数据时）**：
   - 网址：https://physics.nist.gov/PhysRefData/Ionization/molTable.html
   - 若有则下载 BEB 截面数据，存至 `<OUTPUT_DIR>/nist/{species}_ionization.txt`。
3. **文献检索（LXCat 与 NIST 均无数据时）**：
   - 网络检索："{species} electron impact cross section experimental data"
   - 检索期刊：J. Chem. Phys.、Phys. Rev. A、J. Phys. B、Plasma Sources Sci. Technol.
   - 检索专著：Landolt-Börnstein、"Electron-Molecule Scattering" 综论
   - 下载并保存相关论文/数据至 `<OUTPUT_DIR>/literature/`
4. **源材料留存**：
   - 所有下载数据必须存为本地文件（在 `<OUTPUT_DIR>`，不在 skill 文件夹）：
     * LXCat 数据：`<OUTPUT_DIR>/lxcat_raw/{species}_{db}_xsecs.txt`
     * NIST 数据：`<OUTPUT_DIR>/nist/{species}_ionization.txt`
     * 文献：`<OUTPUT_DIR>/literature/{species}_{reference}.txt` 或 PDF
   - 绝不引用外部 URL 而不本地保存。源文件是产物的一部分，必须包含在交付物中。
5. **数据过滤（关键）**：
   - LXCat 下载可能包含多个物种的数据（如 H 下载里含 Ar）。
   - agent 必须过滤下载文件，只保留目标物种数据，在生成产物前删除所有非目标物种块。
   - 验证过滤后数据仅含预期物种，防止无关物种污染产物。
6. **★ 闸门 G4（强制）: 物种搜索失败时的处理确认**：
   - 当 LXCat/NIST/文献检索对某物种返回**无数据**时：
   - **闸门方式**：agent 必须停下提问，等用户拍板——绝不静默跳过：
     * 问题: "是否继续全网搜索{species}的碰撞反应截面或速率系数？"
     * 选项: [继续全网搜索] [跳过该物种]
   - 用户确认：执行全面网络检索（Google Scholar、期刊库等）。
   - 用户拒绝：在报告中标注"用户选择不搜索"。
   - **绝不静默跳过**——放弃某物种前必先问用户。
7. **★ 闸门 G5（强制）: 同一反应多来源冲突确认**：
   - 不同来源为同一反应提供不同数据时，**必须停下提问**，列出各来源及差异，
     等用户选择用哪个；**绝不自主决定**（来源冲突约束）。
   - 用户确认后，把所选项记录进查询报告（`{gas}_等离子体化学查询报告.md`）。
8. **自校验**：核对所有数据有来源标注，无编造数据。

### 🛡️ 防幻觉强约束（校验闸门，强制 — 先于一切产物写入）

> 本 skill 曾两度产出"看似正确、实则幻觉"的文件：
> (1) LXCat 原生写法 `N2 -> N2*(11.88eV)` 未转换就写入 COMSOL 截面文件；
> (2) 母体进气 NF3 被错误地作为重粒子反应的**产物**（逆向合成）。
> 二者均源于 agent 的"假设"而非"验证"——假设保存函数会自动转换、假设模板反应可直接套用。
> 以下约束把假设变成**必须通过的硬校验**，违反即中止、绝不写出文件。

**V1. 原生写法零容忍（LXCat→COMSOL 转换必须显式完成）**
- COMSOL 公式/截面块中**严禁**出现任何 LXCat 原生符号：`->`、`<->`、`(`、`)`、`*`、`eV)`。
- **强制入口**：载入 LXCat 文件**必须**调用 `comsol_formatter.load_lxcat_reactions(path, db_tag)`，
  该函数在解析时即调用 `lxcat_formula_to_comsol` 转换并**丢弃** raw `species_line`。
  **禁止**直接 `parse_lxcat_blocks` 后把 `b['species_line']` 原样存进 `formula`（这正是 V1 失效的根因）。
- `save_chemistry_files` 在写盘前会扫一遍化学文件与截面文件，命中任一原生符号即 `raise`、不写盘。

**V2. 物种白名单（防未知/未规范化物种泄漏）**
- 生成反应前，必须持有 `species_list` 导出的合法物种集合 `whitelist`。
- 每个反应式拆解出的物种（除 `e` 与第三体 `M`）**必须** ∈ `whitelist`。
- 任何 `N2*`、`F(2p^4...)`、`Xy` 等未规范化名会立即被抓出，逼 agent 先 `normalize_species_name` 再写。

**V3. 母体不可逆向合成（防 NF3 当产物）**
- `parent_species`（进料分子，CSE 中 `is_parent=True` 或 `role='parent'`）**只能出现在反应式左侧**。
- 任何重粒子反应若把母体写在 `=>` 右侧产物端，`save_chemistry_files` 直接拒绝。
- 调用 `save_chemistry_files(..., parent_species={...})` 显式传入；不传则从 species 推断。

**V4. 电子碰撞反应类型契约**
- 电离（IONIZATION）产物端**必须含 `2e`**（避免 `+` 符号歧义，COMSOL 官方写法 `e+A=>2e+A+`）。
- 附着（ATTACHMENT）产物端**必须含阴离子**且**不得含 `e`**（`e+A=>A-` 而非 `e+A=>e+A-`）。

**V5. 电荷守恒**
- 每个反应式左右净电荷（计 `e` 为 -1、`M` 为 0、离子按 `+/-` 计数）必须相等，否则拒绝。

**V6. 禁止伪造速率式（无真实数据不得写入 RATECONSTANT）**
- 一条电子碰撞反应只有满足 **`cross_section_data` 存在** 或 **`verified_literature=True`**（可信数值来源）**才**可进入 `RATECONSTANT`。
- 纯 agent 编造的速率表达式在 `generate_rateconstant_block` 阶段即 `raise`。
- 无数据的物种必须走 G6 缺失数据报告，**绝不**用编造速率式填充。

**调用契约（强制）**
```python
from comsol_formatter import load_lxcat_reactions, save_chemistry_files
# 1) 载入即转换
lxcat_rxns = load_lxcat_reactions('lxcat_raw/NF3_triniti_xsecs.txt', 'TRINITI')
# 2) 写盘（内部自动跑 V1–V5；RATECONSTANT 走 V6）
chem_path, cross_path = save_chemistry_files(
    'NF3', species_list, electron_reactions, heavy_reactions,
    output_dir=OUT, parent_species={'NF3'},
)
# 若校验失败 -> AssertionError，文件不会被写入，agent 必须修正后重跑
```

> 这些 gates 已固化在 `comsol_formatter.py`（`validate_reaction_format` /
> `validate_cross_section_content` / `validate_outputs` / `load_lxcat_reactions` /
> `generate_rateconstant_block` / `save_chemistry_files`），**改动产物生成逻辑时不得移除或降级**。

### Phase 3: 产物生成

生成产物文件：

1. **Excel 文件**（`{gas}_reactions.xlsx`）— **必须为真实 Excel 格式**：
   - 工作表 1：电子碰撞反应
   - 工作表 2：重粒子反应
   - 详见 Phase 4 第 6 点的文件检查要求（禁止 CSV 伪装）。
2. **COMSOL 等离子体化学文件**（`{gas}_plasma_chemistry.txt`）— **单一合并文件**：
   - SPECIES 块
   - ELECTRONIMPACTREACTIONS / CROSSSECTIONDATA（引用截面文件）
   - ELECTRONIMPACTREACTIONS / RATECONSTANT（无截面的反应用速率拟合）
   - REACTIONGROUP（重粒子反应）
3. **COMSOL 截面数据文件**（`{gas}_cross_sections.txt`）— **唯一独立文件**：
   - 所有物种的截面表合并，采用 COMSOL 格式
   - 由化学文件的 CROSSSECTIONDATA 引用
4. **0D 模型输入文件**（`{gas}_global.inp`）：
   - SECTION SPECIES
   - SECTION REACTIONS
   - 有截面的电子碰撞反应通过 BOLSIG 引用**原始 LXCat 文件**（相对路径，非转换后的 COMSOL 文件）：
     `e + SiH4 > e + SiH4 : BOLSIG : lxcat_raw/SiH4_xsecs.txt : 0.0 : ELASTIC/SiH4`
   - 无截面的反应用 E_DEPENDENT 速率拟合
5. **查询报告**（`{gas}_等离子体化学查询报告.md`）— **强制，记录完整执行过程**：
   - 调用 `scripts/report_generator.py` 生成
   - 内容必须包含：
     * **执行过程摘要**：Phase 1→4 时间线及每阶段状态
     * **完成/未完成项**：哪些完成、哪些未完成 + **原因**
     * **数据来源**：逐反应标注来源（数据库名 LXCat/NIST 或文献引用），区分「数据库」与「文献」两类来源
     * **单位说明**：每个来源的原始单位 -> COMSOL 单位 (eV, m²) 的转换记录
     * **物种检索状态**：每个物种有无截面数据
   - ⚠️ 未完成项必须写清原因（如「LXCat 无此碎片截面」「文献仅速率无逐点数据」），**绝不静默省略**

### Phase 4: 质量检查（强制）

生成全部产物文件后，必须执行以下检查：

1. **格式检查**：
   - 所有 COMSOL 文件**无注释**（# 或 %）
   - 截面数据文件仅含纯数值
   - 0D 模型 BOLSIG 条目按相对路径引用原始 LXCat 文件
2. **数据完备性检查（关键）**：
   - 列出全部物种及其是否找到电子碰撞截面数据
   - 对每个物种记录：数据来源（LXCat 库名、NIST、文献引用）、数据类型（完整集/部分集/仅电离等）
   - **数据缺失时**：生成"缺失数据报告"明确说明：
     * 哪些物种无截面数据
     * 执行过哪些检索（LXCat、NIST、文献）
     * 检查过哪些数据源
     * 给用户建议（用速率拟合，或手动提供数据）
   - **绝不静默跳过缺失数据**——必须报告给用户
   - **★ 闸门 G6（记录性闸门）**：缺失项以 [确认缺失] [换源/近似] 选项交用户拍板，
     用户选择如实记入查询报告；不阻塞产物生成但必须显式标注
3. **源材料验证（强制）**：
   - 验证所有源材料已本地保存
   - 检查以下目录存在且含文件（均在 `<OUTPUT_DIR>`，不在 skill 文件夹）：
     * `<OUTPUT_DIR>/lxcat_raw/` — LXCat 下载数据
     * `<OUTPUT_DIR>/nist/` — NIST 下载数据
     * `<OUTPUT_DIR>/literature/` — 文献下载
   - 验证文件大小合理（非空）
   - agent 必须在最终报告中列出所有源文件
4. **命名检查**：
   - 所有物种名遵循 COMSOL 命名规则
   - 无命名冲突
   - 离子用 `+`/`-` 表示电荷（无下划线，COMSOL 规则）
   - 激发态用 `x` 后缀
5. **产物文件检查**：
   - 5 个必需文件全部存在：
     * `{gas}_reactions.xlsx`（真实 Excel，非 CSV）
     * `{gas}_plasma_chemistry.txt`
     * `{gas}_cross_sections.txt`
     * `{gas}_global.inp`
     * `{gas}_等离子体化学查询报告.md`（含执行日志、来源、单位的查询报告）
   - 文件大小合理（非空）
   - **单位检查（强制）**：对所有电子反应运行 `unit_conversion.check_units()`；
     任何 Å²/cm²/J 残留必须在交付前修复
6. **最终报告**：向用户呈现摘要，包含：
   - 找到的反应总数（电子碰撞 + 重粒子）
   - 使用的数据源
   - **逐物种检索状态表**（显示每个物种的 LXCat/NIST/文献检索结果）
   - **源文件清单**（所有本地保存的下载材料）
   - **缺失数据表**（若有物种缺截面数据）
   - 任何警告或问题
   - 后续步骤建议

## COMSOL 物种命名规则

### 基本规则
- 基态：标准化学符号（`H`、`NH3`、`H2`）
- **离子：`+`/`-` 后缀，每电荷一个符号 — 严禁下划线**（COMSOL 官方规则）：
  - `H+`（单正）、`H++`（双正）、`H+++`（三正）…
  - `H-`（单负）、`O-`、`SF5-`…
  - ⚠️ `A2+` 在 COMSOL 中 = A 的二聚体带单电荷（如 Ar2+ = 氩分子离子），**不是**双电荷！
  - ⚠️ 物种名禁止 `_`、`()`、`*`、`#` 等特殊字符；首字符必须为字母
  - ❌ 旧约定 `_1p`/`_1m`/`_2p`/`_2m` 已废弃（COMSOL 非法）
- 电子：必须命名为 `e`
- 电离反应式产物写法（COMSOL 官方）：`e+Ar=>2e+Ar+`（`2e` 在前避免 `+` 歧义）

### 激发态命名
- **电子激发（electronic）**：`{base}x{descriptor}`，示例 `SiH4x7p5`、`Hx2p`、`Nx2p`
- **振动激发（vibrational）**：`{base}v{n}`，示例 `SiH4v24`、`NH3v1`
- **转动激发（rotational）**：`{base}r{n}`，示例 `SiH4r12`、`NH3r1`
- **冲突解决**：命名冲突时追加 `x` 字母
  - 示例：`Hx2s` → `Hxx2s` → `Hxxx2s`
- 组合态：`{base}x{state}v{n}` → `NH3xAv1`
- ⚠️ **只收真实数据态**：上面 `x{...}` / `v{n}` / `r{n}` 中的描述符必须是 LXCat / 文献里
  **真实存在且有数据** 的态（如 `x7p5`、`v24`）。**严禁生成 `xA`/`v1`/`r1` 这类泛型占位符**
  —— 没有真实数据的态就不收录。命名由 `scripts/reaction_collector.py` 的
  `make_excited_name(base, sid, kind)` 统一生成，确保遵循本约定。

### 表面物种命名（沉积 / 刻蚀）
- 表面吸附自由基：前缀 `s` → `sSiH3`、`sSiH2`、`sSi`、`sH`
- 体相薄膜 / 凝聚相汇：前缀 `a` → `aSiH`（氢化非晶硅）
- 表面物种是常规 COMSOL 物种（电荷 0），通过吸附 / 脱附 / 夺氢 / 复合 / 插入反应
  参与 REACTIONGROUP。它们在 CSE 工作流的 Tier2 中枚举（Phase 1.5）。

### 命名示例
| 物种 | COMSOL 物种名 |
|---|---|
| 氢原子基态 | H |
| 氢原子 n=2 激发 | Hx2n |
| 氢离子 | H+ |
| 氢负离子 | H- |
| 氢分子 | H2 |
| 氨 | NH3 |
| 氨离子 | NH3+ |
| 氨基自由基 | NH2 |
| 硅烷阳离子 | SiH4+ |
| 硅烷双电荷阳离子 | SiH4++ |
| 甲硅烷基负离子 | SiH3- |

## 产物文件格式

### Excel 格式

**工作表 1：电子碰撞反应**
| 编号 | 反应式 | 反应类型 | 能量阈值(eV) | 数据类型 | 数据来源 | 速率参数 |
|---|---|---|---|---|---|---|

**工作表 2：重粒子反应**
| 编号 | 反应式 | 能量阈值(eV) | 数据类型 | 数据来源 | 速率参数 |
|---|---|---|---|---|---|

### COMSOL 等离子体化学文件（单一合并文件）

主化学文件 `{gas}_plasma_chemistry.txt` 包含全部块：

```
%---------------------------------
% {gas} plasma chemistry
%---------------------------------

SPECIES
USERDEFINED
SiH4   ! 3.2138e-02 4.084e-10 207.6 0.0
H2     ! 3.348e-03 2.920e-10 38.0 0.0
SiH3+ ! 3.1168e-02 3.0e-10 100.0 0.0
END

ELECTRONIMPACTREACTIONS
CROSSSECTIONDATA
{gas}_cross_sections.txt
END

ELECTRONIMPACTREACTIONS
RATECONSTANT
e+SiH4=>e+SiH3+H  !  EXCITATION  4.0  4.0e-14[cm^3/s]*N_A_const*pow(TE/1[V],-0.5)
END

REACTIONGROUP
SiH4+H=>SiH3+H2  !  1.37e-10[cm^3/s]*N_A_const*exp(-1820[K]/TGAS) 0 0
END
```

**关键规则**：一个化学文件（species + electron + heavy）+ 一个由 CROSSSECTIONDATA 引用的独立截面数据文件。不拆分其他内容。

### COMSOL 截面数据文件（独立）

`{gas}_cross_sections.txt` — 所有物种的截面表以 COMSOL 格式合并：

```
ELASTIC
e+SiH4=>e+SiH4
1.700000e-5
1.0 1.0
---------------------------
9.400000e-03 3.277000e-19
1.380000e-02 2.994000e-19
---------------------------

EXCITATION
e+SiH4=>e+SiH4x7p5
7.500000e+0
1.0 1.0
---------------------------
8.000000e+00 2.000000e-21
---------------------------
```

规则：
- 无注释（# 或 %）
- 无单位标签（eV、m² 等）
- 碰撞类型：ELASTIC、EXCITATION、IONIZATION、ATTACHMENT
- LXCat 的 "EFFECTIVE" 映射为 ELASTIC（COMSOL 无 EFFECTIVE 类型）
- 激发态命名：按 skill 规则用 `x` 后缀，以能量消歧（如 `SiH4x7p5`、`SiH4x8p4`）

### 0D 模型格式（物种段）

```
SECTION SPECIES
e, -1, 9.10938356e-31, 1.0e16, ELECTRON
NH3, 0, 2.822e-26, 1.2e20, CONSTRAINT GROUND_STATE LJ SIGMA=3.5e-10 EPSILON=300
H, 0, 1.674e-27, 1.0e14, LJ SIGMA=2.5e-10 EPSILON=100
NH3+, 1, 2.822e-26, 1.0e16
NH3x_A, 0, 2.822e-26, 1.0e14, EXCITED g=3
END
```

格式：`name, charge, mass(kg), initial_density, type_flag`

### 0D 模型格式（反应段）

```
SECTION REACTIONS
e + SiH4 > e + SiH4 : BOLSIG : lxcat_raw/SiH4_xsecs.txt : 0.0 : ELASTIC/SiH4
e + SiH4 > e + SiH3 + H : E_DEPENDENT : 4.0e-14 * pow(Te,-0.5) * exp(-4.0/Te) : 4.0
SiH4 + H > SiH3 + H2 : CONSTANT : 1.37e-10 : 0.0
END
```

格式：`reactants > products : rate_type : rate_expr : energy_loss(eV)`

- **BOLSIG 类型**：用于有截面的电子碰撞反应。引用**原始 LXCat 文件（相对路径）**
  （非转换后的 COMSOL 文件）：`BOLSIG : lxcat_raw/SiH4_xsecs.txt : 0.0 : ELASTIC/SiH4`
- **E_DEPENDENT 类型**：速率拟合（仅当无截面时）

## 核心约束

1. **数据源约束**：所有反应数据必须来自文献或公开数据库（LXCat、NIST 等）。绝不编造数据。找不到数据时明确标注"无数据"。
2. **截面优先约束**（电子碰撞反应）：截面查表（来自 LXCat/NIST/文献）为**首要**；速率拟合（Arrhenius/多项式）**仅当无截面时**使用；二者皆有则**同时生成**（截面入 CROSSSECTIONDATA 文件，速率入 RATECONSTANT），截面为主。
3. **单位归一约束（强制）** — 所有数据必须统一为 COMSOL 标准单位：
   - **COMSOL 截面文件标准单位：能量 eV，截面 m²**（PlasmaModuleUsersGuide）
   - 常见来源原始单位必须转换：
     * NIST BEB 截面：**Å² → m²**（× 1e-20）
     * Lotz 公式等：**cm² → m²**（× 1e-4）
     * 能量 J → eV（× 6.2415e18）；V 作能量时 1:1（仅文本语境）
   - 用 `scripts/unit_conversion.py` 的 `normalize_cross_section_data()` 做转换，
     用 `check_units()` 做**输出前校验**（检测 Å²/cm² 残留、J 未转等）
   - ⚠️ 每个数据源的单位转换关系**必须记录进查询报告**（`{gas}_等离子体化学查询报告.md`）
   - 物种质量统一 kg（0D 模型）；amu 需转换（1 amu = 1.66054e-27 kg）
4. **单一化学文件约束**：COMSOL 化学产物为**一个合并文件**（`{gas}_plasma_chemistry.txt`），
   包含 SPECIES + ELECTRONIMPACTREACTIONS + REACTIONGROUP。截面数据文件
   （`{gas}_cross_sections.txt`）是**唯一独立文件**，由 CROSSSECTIONDATA 引用。
5. **碎片自动检索约束**：母体分子的碎片自由基（如 NH3 的 NH2、NH、N、H）**一律自动检索**
   其反应（电子碰撞 + 重粒子），含 LXCat 截面下载。新生成气体分子（H2、N2 等）需用户确认后才纳入。
6. **命名唯一性约束**：每个物种名必须唯一。命名冲突时（如两个激发态）追加 `x` 字母或能量标签区分。
7. **格式严格性约束**：
   - COMSOL 文件：无注释、无单位标签
   - 0D 模型文件：文件头允许 # 注释，反应段无注释
   - 截面数据文件：仅纯数值
   - 0D 模型 BOLSIG 条目引用**原始 LXCat 文件（相对路径）**
8. **来源冲突约束（闸门 G5）**：不同来源为同一反应提供数据时，必须停下请用户选择。绝不自主决定。
9. **自校验约束**：每阶段后 agent 必须核对：命名合规、数据来源可靠、格式达标，确认后才继续。
10. **产物同步约束**：COMSOL 与 0D 模型产物必须同步生成，反应清单一致。
11. **逐物种检索约束（强制）**：
    - agent 必须为物种清单中的**每一个**物种检索电子碰撞截面数据
    - 包括：母体分子、所有碎片自由基、所有单/多电荷离子（+ / ++ / +++ / ++++）、
      所有激发态（振动/转动/电子）、所有负离子（束缚 + 解离附着碎片）、所有亚稳态/Penning 伙伴、所有表面物种
    - 每个物种必须执行完整检索序列：LXCat 检索（尝试所有相关库）→ NIST 检索 → 文献检索
    - **绝不跳过任何物种**——即便"不太可能有数据"
    - 在最终报告中记录每个物种的检索尝试
12. **源材料留存约束（强制）**：
    - 所有下载数据必须存为本地文件：
      * LXCat 数据：`<OUTPUT_DIR>/lxcat_raw/{species}_{db}_xsecs.txt`
      * NIST 数据：`<OUTPUT_DIR>/nist/{species}_ionization.txt`
      * 文献：`<OUTPUT_DIR>/literature/{species}_{reference}.txt` 或 PDF
    - 绝不引用外部 URL 而不本地保存。源文件是产物的一部分，必须包含在交付物中
    - agent 生成最终报告前必须验证所有源文件存在
13. **扩展检索的用户确认约束（闸门 G4）（强制）**：
    - 当 skill 提供的数据库（LXCat、NIST、文献）检索返回**无数据**时
    - agent 必须停下询问用户："是否继续全网搜索{species}的碰撞反应截面或速率系数？"
    - 用户确认：执行全面网络检索（Google Scholar、期刊库等）
    - 用户拒绝：在最终报告中标注用户选择
    - **绝不静默跳过**任何物种而不问用户

## 数据源

**扩展数据库登记表** — 除 LXCat 与 NIST 外，Phase 2 期间参阅 `assets/database_registry.md`
（精选目录）与 `scripts/data_sources.py`（`PLASMA_DATABASES`、`recommended_sources(kind)`）：
按反应类型获取有序源列表用 `recommended_sources('electron'|'heavy'|'surface')`；
枚举某类目用 `list_databases(category)`。

- **LXCat**（www.lxcat.net）：电子碰撞截面 — **主要，自动化**
  - **自动化下载 — 首选（纯 Python 零依赖）**：`scripts/lxcat_downloader/lxcat_download_py.py`
    - `python lxcat_download_py.py --db MORGAN --species SiH4 --out <OUTPUT_DIR>/lxcat_raw/`
    - 仅需 Python 标准库（urllib + http.cookiejar 模拟 6 步向导），**无需浏览器/无需安装任何包**
    - 下载**原生 LXCat 格式**（能量 eV / 截面 m²）
    - 无需账号/登录。使用条款自动确认（会话标志）。
    - 常用库键：`MORGAN`、`IST-LISBON`/`ITM`、`TRINITI`、`PHELPS`、`HAYASHI`
    - LXCat 是**伞型平台**；其他贡献者数据集（Biagi、Bordage、BSR、CCC、Hayashi、
      Itikawa、Phelps、SIGLO、TRINITI 等）经其访问。
    - **完整方法论、向导步骤与经验教训：读 `references/lxcat_download_guide.md`**
  - **备选（原方案）**：`scripts/lxcat_downloader/lxcat_download.js` (Playwright)
    - `node lxcat_download.js --db MORGAN --species SiH4 --out <OUTPUT_DIR>/lxcat_raw/`
    - 需一次性：`npm install playwright && npx playwright install chromium`（在 `scripts/lxcat_downloader/`）
    - ⚠️ 仅当纯 HTTP 版不可用（如某库向导结构特殊）时使用；chromium 安装失败时回退纯 HTTP 版
- **NIST ASD / BEB**（physics.nist.gov）：原子能级、电子碰撞电离（BEB）
- **重粒子**（超出文献部分）：VAMDC/BASECOL、KIDA、UMIST(UDfA)、NIFS CHART、
  Quantemol QDB — 见登记表
- **表面/PSI**：IAEA PSIDB、IAEA ALADDIN(PSI)、Data Compendium for PSI (Langley 1984)、
  Quantemol QDB surface — 见登记表
- **文献**：速率系数、Arrhenius 参数（J. Phys. Chem.、Int. J. Chem. Kinet.、
  J. Chem. Phys.、Plasma Sources Sci. Technol.、Perrin/Kushner 综论）

⚠️ **明确不属于等离子体化学反应数据库**（勿浪费检索时间）：
- **KAPPA** — 基于 CHIANTI 的 κ 分布*天体物理光谱合成*包；非反应/化学数据库。

## 脚本

使用 `scripts/` 目录下的脚本：
- `species_naming.py` — 生成符合 COMSOL 的物种名
- `data_sources.py` — 精选的等离子化学数据源登记表（`PLASMA_DATABASES`、`recommended_sources(kind)`、`list_databases(category)`）；见 `assets/database_registry.md`
- `species_enumerator.py` — **CSE**：打印某气体的完整分层物种集（`python species_enumerator.py SiH4`）
- `reaction_collector.py` — 收集反应数据；`enumerate_comprehensive_species()`（核心 scope，含 `excited_from_data` + `secondary_candidates`）+ `CSE_PROFILES` 实现 CSE 工作流；`identify_secondary_species(core, mechanism)` 返回不在核心 scope 的再合成 / 离子-分子产物（确认闸门）；`make_excited_name(base, sid, kind)` 强制 x/v/r 激发态命名约定
- `excel_generator.py` — 生成 Excel 产物（2 个工作表）
- `comsol_formatter.py` — 生成合并 COMSOL 化学文件 + 截面文件；含 LXCat 原生→COMSOL 截面转换（`convert_lxcat_to_comsol_content`）；并含防幻觉校验（`validate_reaction_format` / `validate_cross_section_content` / `validate_outputs` / `load_lxcat_reactions` / `generate_rateconstant_block` / `save_chemistry_files`）
- `global_model_formatter.py` — 生成 0D 模型格式文件（BOLSIG 引用原始 LXCat 文件）
- `unit_conversion.py` — **单位归一化**：COMSOL 标准 (eV, m²) 转换与校验（`normalize_cross_section_data` Å²/cm²→m²、J→eV；`check_units` 输出前校验；`check_species_mass_units` kg 校验）
- `report_generator.py` — **查询报告生成器**：输出 `{gas}_等离子体化学查询报告.md`，记录执行过程、完成/未完成项及原因、数据来源（文献/数据库）、单位转换记录
- `lxcat_downloader/lxcat_download_py.py` — **LXCat 下载器（首选，纯 Python 标准库）**：urllib + http.cookiejar 模拟 6 步向导，零依赖、无需浏览器。`python lxcat_download_py.py --db MORGAN --species SiH4 --out <OUTPUT_DIR>/lxcat_raw/`（详见 `references/lxcat_download_guide.md`）
- `lxcat_downloader/lxcat_download.js` — LXCat 下载器（**备选**，Playwright，需 chromium；仅当纯 HTTP 版不可用时使用，见 `references/lxcat_download_guide.md`）
