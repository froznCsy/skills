---
name: plasma-reaction-finder
author: 冰封爱万俟
description: Find plasma chemistry reaction data (electron-impact cross sections and heavy-particle rate coefficients) for user-specified gases from web sources and databases (LXCat, NIST, and other curated databases such as VAMDC/BASECOL, KIDA, UMIST, IAEA CollisionDB/PSIDB, OpenADAS, ESCS, IDEADB, Quantemol QDB), then generate COMSOL-compatible and 0D-model-compatible output files. Trigger when user asks to find plasma reactions, electron cross sections, heavy-particle rate coefficients, or plasma chemistry for a specific gas (e.g. "find NH3 plasma reactions", "get CH4 electron impact data", "查找SF6等离子体反应").
---

# Plasma Reaction Finder

Find plasma reaction data for user-specified gases and generate COMSOL-compatible output files.

## Workflow

### Phase 1: Species Survey

When user specifies a target gas (e.g. "NH3"):

1. Search web for decomposition products of the gas in plasma environment
2. Identify possible species and **classify by origin**:
   - **Parent molecule** (SiH4) and its **single AND multi-charge ions** (SiH4+, SiH4_2p, SiH4_3p, SiH4_4p …)
   - **Fragment radicals** (SiH3, SiH2, SiH, Si, H) — direct decomposition products,
     **ALWAYS searched for reactions automatically** (electron-impact + heavy-particle)
   - **Each neutral's excited states** — vibrational (`v{n}`), rotational (`r{n}`),
     electronic (`x{descriptor}`), and metastables, for the **parent AND every fragment**
   - **Negative ions** (electronegative): bound anions (`H_1m`, `SiH3_1m` …) where
     electron affinity > 0; **dissociative attachment** fragments for weak-EA parents
   - **Newly formed gas molecules** (H2, Si2H6 …) — recombination/condensation products,
     **ASK user whether to search their reaction data separately**
   - **Surface species** (`sSiH3`, `sH`, `aSiH` …) for deposition/etching contexts
   - ⚠️ Use **Phase 1.5 (CSE)** for the automated, complete enumeration and tiering —
     do NOT stop at fragments + main ions.
   - Excited states — see **Phase 1.5 (CSE)** for the FULL enumeration: vibrational/rotational/electronic states must be generated for the **parent AND every fragment**, not just one or two species.
3. Generate species list with COMSOL-compliant names

4. **⚠️ MANDATORY: Present species list to user for FINAL confirmation** — This step CANNOT be skipped!
   - Show all species in a table format (see example below)
   - **User must verify ALL of the following before proceeding**:
     a. **Classification**: Each species correctly categorized (parent/radical/gas/ion/excited)
     b. **COMSOL naming**: All names follow the naming rules (ions: `_1p`/`_1m`, excited: `x` suffix)
     c. **Completeness**: No missing species (check all decomposition pathways)
     d. **Necessity**: No extra unnecessary species
   - For each newly formed gas molecule, ASK whether to include
   - **Wait for explicit user confirmation** before proceeding to Phase 2
   - Example confirmation format:
     ```
     请确认以下物种列表（检查分类、命名、完整性）：
     | 类型 | 物种 | COMSOL名称 | 命名正确? | 确认? |
     |------|------|-----------|----------|------|
     | 母体 | NH3 | NH3 | ✓ | ✓ |
     | 自由基 | NH2 | NH2 | ✓ | ✓ |
     | 自由基 | NH | NH | ✓ | ✓ |
     | 自由基 | N | N | ✓ | ✓ |
     | 自由基 | H | H | ✓ | ✓ |
     | 气体分子 | H2 | H2 | ✓ | ? (需确认) |
     | 离子 | NH3+ | NH3_1p | ✓ | ✓ |
     | 激发态 | NH3(A) | NH3xA | ✓ | ✓ |
     | ... | ... | ... | ... | ... |
     ```

### Phase 1.5: Comprehensive Species Enumeration (CSE) — MANDATORY (fixes the scope bug)

Phase 1 上方的"分解产物"清单是**错误/不完整的**：它把范围收窄成"母体的几个碎片 + 主离子 + 1~2 个激发态"，漏掉了母体与每个碎片能访问的**完整状态/电荷空间**。这是 skill 的逻辑 BUG。

**核心原则：物种范围 ≠ 分解碎片。**
SiH4（以及任意目标气体）相关的物种，必须包含母体 G 与**每一个**碎片能访问的全部状态/电荷，因为它们**全都参与电子碰撞、重粒子反应、以及表面反应**：

1. **中性家族（基态）**：母体 G；逐级 H 脱除碎片 G−H, G−2H … 直到裸原子（SiH4→SiH3→SiH2→SiH→Si）；重组/加成产物（H2, Si2H6 …）；H 原子。
2. **每个中性物种的激发态 — 命名约定与"只收真实数据态"铁律**
   - 命名约定（用户约定，详见下方「COMSOL 物种命名规则 → 激发态命名」）：
     * 电子激发 `{base}x{descriptor}`（示例：`SiH4x7p5`、`SiHx_a`）
     * 振动激发 `{base}v{n}`（示例：`SiH4v24`）
     * 转动激发 `{base}r{n}`（示例：`SiH4r12`）
   - ⚠️ **严禁自动枚举泛型占位态**（如 `xA`/`v1`/`r1` 这类占位符）。
     激发态只能来自 **LXCat / 文献中真实存在且有数据** 的态，并按 `x` 约定命名。
     对母体 **和每个碎片**，应尽力从数据中收集其真实激发态；没有真实数据的态，**不要编造**。
   - 亚稳态（在 note 中标明），它们是 **Penning 电离伙伴**与能量转移载体（示例：`H(2s)`、`SiH(a)`、`H2(b)`）
3. **负离子（电负性粒子）**：
   - 仅对**电子亲和势 EA > 0** 的物种生成束缚负离子 `{sp}_1m`（如 H_1m, Si_1m, SiH_1m, SiH2_1m, SiH3_1m）。
   - **电子亲和势弱的母体（如 SiH4, EA≈−0.5 eV）不形成束缚负离子**，其附着是**解离附着**，产生碎片负离子：
     `e + SiH4 → SiH3_1m + H`、`e + SiH4 → H_1m + SiH3`、`e + SiH4 → SiH2_1m + H2`。
4. **多步（逐级）电离 → 多电荷阳离子** `{sp}_2p / _3p / _4p`：
   - 母体与关键碎片均可失去多个电子（SiH4 可达 4+；Si 可达 4+；碎片 2~3+）。
   - 多电荷离子由电子碰撞双电离、离子碰撞、或自 _1p 逐级电离产生，并参与电荷转移/表面反应。
5. **Penning 电离**：亚稳/电子激发物种 A*（如 SiH4xA、H(2s)、或背景稀有气体亚稳）撞击低电离能靶 B 时使其电离：
   `A* + B → A + B_1p + e`。在重粒子反应搜索中**必须包含**此类通道。
6. **表面物种与表面反应**（对沉积/刻蚀气体如 SiH4 尤其关键）：
   - 吸附物种 `s{sp}`（sSiH3, sSiH2, sSiH, sSi, sH）与体相薄膜 `aSiH`。
   - 表面反应：吸附、脱附、夺氢、复合、插入。激发态/负离子/多电荷离子都影响表面过程（如离子辅助沉积、负离子加速轰击）。

**分层（Tiering）——交给用户确认范围**
把上述物种按包含优先级分层，用 AskUserQuestion 让用户选择范围（参照 NH3 那次的"核心集+关键激发态"交互）：

| 层级 | 内容 | 默认 |
|---|---|---|
| **Tier0 核心（必含）** | e + 母体 + 全部碎片基态中性 + 各物种单电荷离子（_1p） | 必选 |
| **Tier1 推荐** | + 母体/碎片的振动(v{n})/转动(r{n})/电子(x{descriptor})激发态（均须来自真实数据）+ 束缚负离子及解离附着碎片负离子 | 推荐 |
| **Tier2 进阶** | + 多步电离(_2p/_3p/_4p) + 亚稳态/Penning伙伴 + 表面物种(s-) | 按气体 |
| **Tier3 高级** | + 次级电子态、团簇高阶硅烷(Si3H8…) | 可选 |

**自动化**：运行 `scripts/species_enumerator.py [GAS]`（默认 SiH4）即生成上述分层表，作为 Phase 1 确认前的基础清单。枚举逻辑在 `scripts/reaction_collector.py` 的 `enumerate_comprehensive_species()` 与 `CSE_PROFILES`（目前含 SiH4；其它气体按同一模板扩展）。

**⚠️ 关键约束**：Tier1/Tier2 中的激发态、负离子、多电荷离子**不是装饰**——它们在 Phase 2 的重粒子反应搜索与表面反应搜索中**绝不能因其"是激发态/离子"而被丢弃**。每条电子碰撞/重粒子/表面反应都要落到已确认物种集内的物种上。

### Phase 1.6: 次级 / 再合成物种确认闸门（MANDATORY — 绝不自作主张收录）

⚠️ **核心 scope ≠ 全部可能物种。** 母分子的直接碎片（基态中性 + 各级离子 + 真实数据支撑的激发态 + 表面种）自动收录；但重粒子机理里常会出现**非直接碎片**的物种，典型地来自两条路径：
- **再合成（re-synthesis）产物**：碎片之间二次反应生成的较大分子及其碎片
  （示例：某前体气体的乙硅烷系列 Si2Hx，由 SiH2+母体→二聚体再裂解而来）
- **离子-分子（ion-molecule）产物**：离子与中性碰撞生成的离子
  （示例：H3+，由 H2+ 与 H2 一类通道产生）

这些**都不是母分子的直接碎片**。把它们擅自收进物种集会无端扩大 scope——这是之前踩过的坑。

**闸门流程（必须执行）：**
1. 完成核心 scope 枚举（Phase 1.5）后，收集重粒子机理中出现的全部物种。
2. 调用 `identify_secondary_species(core_species, mechanism_species)`（或人工比对），
   找出**不在核心 scope 内**的物种（即再合成 / 离子-分子产物）。
3. 将这份清单**明确交给用户确认**：是否搜集这些次级物种的化学信息、纳入产物。
4. **用户确认前，绝不写入产物、绝不自动收录。** 用户拒绝的，保持排除。

> 示例清单呈现方式（具体物种随气体而变，仅作格式示例）：
> ```
> 以下物种出现在重粒子机理中、但非 {GAS} 直接碎片（再合成 / 离子-分子产物），
> 是否纳入？（需您确认，默认不收录）
>  - 再合成产物：<二聚体及其碎片，例如某体系的乙硅烷系列>
>  - 离子-分子产物：<例如 H3+>
> ```

### Phase 2: Reaction Data Collection

After user confirms species:

**⚠️ CRITICAL: MANDATORY Per-Species Search**

Agent MUST search for electron-impact cross-section data for **EVERY species** in the species list:
- Parent molecule (e.g., SiH4)
- All fragment radicals (e.g., SiH3, SiH2, SiH, Si, H)
- All ions (e.g., SiH4+, SiH3+, H+)
- All excited states (e.g., SiH4v24, SiHxA)

**For EACH species, perform the following search sequence:**

1. **LXCat Search (first priority)**:
   - Use `scripts/lxcat_downloader/lxcat_download.js` (Playwright)
   - First ensure dependencies: `cd scripts/lxcat_downloader && npm install && npx playwright install chromium`
   - `node lxcat_download.js --db MORGAN --species {species} --out assets/lxcat_raw/`
   - **Read `references/lxcat_download_guide.md` FIRST** — full methodology and pitfalls
   - Try multiple databases: MORGAN, IST-LISBON, TRINITI, PHELPS, HAYASHI

2. **NIST Search (if LXCat has no data)**:
   - URL: https://physics.nist.gov/PhysRefData/Ionization/molTable.html
   - Download BEB cross-section data if available
   - Save to `assets/nist/{species}_ionization.txt`

3. **Literature Search (if LXCat and NIST have no data)**:
   - Web search: "{species} electron impact cross section experimental data"
   - Search journals: J. Chem. Phys., Phys. Rev. A, J. Phys. B, Plasma Sources Sci. Technol.
   - Search books: Landolt-Börnstein, "Electron-Molecule Scattering" compilations
   - Download and save relevant papers/data to `assets/literature/`

4. **Source Material Preservation**:
   - ALL downloaded data MUST be saved to local files:
     * LXCat data: `assets/lxcat_raw/{species}_{db}_xsecs.txt`
     * NIST data: `assets/nist/{species}_ionization.txt`
     * Literature: `assets/literature/{species}_{reference}.txt` or PDF
   - NEVER reference external URLs without saving locally
   - Source files are part of the output and must be included in deliverables

5. **Data Filtering** (CRITICAL):
   - LXCat downloads may contain data for multiple species (e.g., H download includes Ar)
   - Agent MUST filter downloaded files to keep ONLY target species data
   - Remove all non-target species blocks from LXCat files before generating output
   - Verify filtered data contains only intended species
   - This prevents contamination of output with unrelated species

6. **User Confirmation for Extended Search** (MANDATORY):
   - When LXCat/NIST/literature searches return NO DATA for a species
   - Agent MUST ask user before giving up:
     "是否继续全网搜索{species}的碰撞反应截面或速率系数？"
   - Options: [继续全网搜索] [跳过该物种]
   - If user confirms: Perform comprehensive web search (Google Scholar, journal databases, etc.)
   - If user declines: Document "用户选择不搜索" in report
   - **NEVER silently skip** - always ask user before giving up on a species

7. **Heavy-Particle Reactions** (use the **Extended Database Registry**, not just literature):
   - **First consult `assets/database_registry.md` (and `scripts/data_sources.py`)** for
     heavy-particle sources. Recommended order:
     1. **VAMDC / BASECOL** — state-to-state ro-vibrational collisional excitation rate coeffs
     2. **KIDA** — gas-phase + grain-surface rate coeffs (ion-molecule, neutral-neutral,
        dissociative/radiative recombination)
     3. **UMIST (UDfA, Rate12)** — gas-phase astrochemistry rate network
     4. **NIFS CHART / IAEA ALADDIN (heavy)** — heavy-particle collision cross sections
     5. **Quantemol QDB** (member) — validated heavy-particle + surface, COMSOL/CHEMKIN export
   - Then fill remaining gaps from literature (J. Phys. Chem., Int. J. Chem. Kinet.,
     J. Chem. Phys., Plasma Sources Sci. Technol., Perrin/Kushner compilations).
   - Save source data to `assets/literature/` (or `assets/lxcat_raw/`/`assets/nist/` by type).

7b. **Surface Reactions** (deposition/etching gases such as SiH4):
   - Consult **IAEA PSIDB** (`http://db-amdis.org/pwidb/`) for sputtering/reflection/sticking;
     **IAEA ALADDIN (PSI)** and the **Data Compendium for PSI (Langley 1984, IPP Garching)**
     for reference sticking/sputter parameters; **Quantemol QDB surface** for sticking coefficients.
   - Parameterize surface rates with sticking coefficients β (from Perrin / literature),
     not fabricated numbers.

8. **Search Result Documentation**:
   - For each species, document:
     * What searches were performed (LXCat, NIST, literature)
     * What data was found (or not found)
     * Source file location (if data was found)
   - If data is not found, explicitly state "no data found after exhaustive search"

9. **Cross-section is the FIRST priority** for electron-impact reactions:
   - Lookup tables (查表) from LXCat/NIST/literature preferred
   - Rate fits (Arrhenius/polynomial) are used ONLY when no cross-section data exists
   - **NEVER leave electron-impact reactions empty** — always search literature

10. For each reaction found:
    - Record source (database/literature citation)
    - Record data type (cross-section table, Arrhenius fit, etc.)
11. **Both cross-section AND fit generated when both exist** (cross-section is primary)
12. If different sources provide data for same reaction, **ask user to choose**
13. **Self-check**: Verify all data has source attribution, no fabricated data

### Phase 3: Output Generation

Generate output files:

1. **Excel file** (`{gas}_reactions.xlsx`) — **MUST be actual Excel format**:
   - Sheet 1: Electron-impact reactions
   - Sheet 2: Heavy-particle reactions
   - **Requires openpyxl library** (install: `pip install openpyxl`)
   - CSV format is NOT acceptable - must generate real .xlsx files with two sheets

2. **COMSOL plasma chemistry file** (`{gas}_plasma_chemistry.txt`) — **SINGLE combined file**:
   - SPECIES block
   - ELECTRONIMPACTREACTIONS / CROSSSECTIONDATA (references the cross-section file)
   - ELECTRONIMPACTREACTIONS / RATECONSTANT (rate fits for reactions without cross-sections)
   - REACTIONGROUP (heavy-particle reactions)

3. **COMSOL cross-section data file** (`{gas}_cross_sections.txt`) — **the only independent file**:
   - All species' cross-section tables merged, in COMSOL format
   - Referenced by CROSSSECTIONDATA in the chemistry file

4. **0D model input file** (`{gas}_global.inp`)
   - SECTION SPECIES
   - SECTION REACTIONS
   - Electron-impact reactions WITH cross-sections reference the raw LXCat file
     via BOLSIG: `e + SiH4 > e + SiH4 : BOLSIG : lxcat_raw/SiH4_xsecs.txt : 0.0 : ELASTIC/SiH4`
     (relative path to raw LXCat file, NOT the converted COMSOL file)
   - Reactions without cross-sections use E_DEPENDENT rate fits

### Phase 4: Quality Check (MANDATORY)

After generating all output files, MUST perform the following checks:

1. **Format Check**:
   - All COMSOL files have NO comments (# or %)
   - Cross-section data files contain pure numeric data only
   - 0D model BOLSIG entries reference raw LXCat files by relative path

2. **Data Completeness Check** (CRITICAL):
   - List ALL species and whether electron-impact cross-section data was found
   - For each species, document:
     * Source of data (LXCat database name, NIST, literature citation)
     * Data type (complete set, partial set, ionization only, etc.)
   - **If data is missing**: Generate a "Missing Data Report" clearly stating:
     * Which species have no cross-section data
     * What searches were performed (LXCat, NIST, literature)
     * What data sources were checked
     * Recommendation for user (use rate fit, or provide data manually)
   - **NEVER silently skip missing data** - MUST report it to user

3. **Per-species Search Verification** (NEW - MANDATORY):
   - Verify that agent searched for **EVERY species** in the species list
   - Generate a table showing search status for each species:
     ```
     | Species | LXCat | NIST | Literature | Data Type | Conclusion | Source File |
     |---------|-------|------|------------|-----------|------------|-------------|
     | SiH4    | ✓     | ✓    | -          | Complete  | 数据完整，包含弹性/激发/电离/附着 | assets/lxcat_raw/SiH4_morgan_xsecs.txt |
     | SiH3    | ✗     | ✓    | ✓          | Ionization only | **仅有电离截面，无弹性/激发截面** | assets/nist/SiH3_ionization.txt |
     | SiH4x7p5 | ✗     | ✗    | ✗          | None      | **无数据，用户选择不搜索** | - |
     ```
   - **Data Type definitions**:
     * Complete: 有弹性散射、激发、电离等完整截面数据
     * Ionization only: 仅有电离截面数据（BEB或实验）
     * Partial: 有部分截面数据（如仅有弹性+电离）
     * None: 无任何截面数据
   - **Conclusion column**: 明确说明该物种数据状态和用户选择：
     * "数据完整"
     * "仅有电离截面，无弹性/激发截面"
     * "无数据，用户选择不搜索"
     * "无数据，全网搜索后仍无数据"
   - **If any species was NOT searched**: This is a FAIL - must go back and search
   - **If any species has no data**: Must have documented all search attempts AND user confirmation

4. **Source Material Verification** (NEW - MANDATORY):
   - Verify all source materials are saved locally
   - Check that these directories exist and contain files:
     * `assets/lxcat_raw/` - LXCat downloaded data
     * `assets/nist/` - NIST downloaded data
     * `assets/literature/` - Literature downloads
   - Verify file sizes are reasonable (not empty)
   - Agent must list all source files in the final report

5. **Naming Check**:
   - All species names follow COMSOL naming rules
   - No naming conflicts
   - Ions use `_1p`/`_1m` suffix
   - Excited states use `x` suffix

6. **Output File Check**:
   - All 4 required files exist:
     * `{gas}_reactions.xlsx` (actual Excel, not CSV)
     * `{gas}_plasma_chemistry.txt`
     * `{gas}_cross_sections.txt`
     * `{gas}_global.inp`
   - File sizes are reasonable (not empty)

7. **Final Report**: Present summary to user including:
   - Total reactions found (electron-impact + heavy-particle)
   - Data sources used
   - **Per-species search status table** (showing LXCat/NIST/Literature search results for each species)
   - **Source files list** (all downloaded materials saved locally)
   - **Missing data table** (if any species lack cross-section data)
   - Any warnings or issues
   - Recommendations for next steps

## COMSOL Species Naming Rules

### Basic Rules
- Ground state: Standard chemical symbols (`H`, `NH3`, `H2`)
- Ions: Append `_1p`, `_2p` for positive; `_1m`, `_2m` for negative
- Electron: Must be named `e`

### Excited State Naming
- **电子激发（electronic）**：`{base}x{descriptor}`，示例 `SiH4x7p5`、`Hx2p`、`Nx2p`
- **振动激发（vibrational）**：`{base}v{n}`，示例 `SiH4v24`、`NH3v1`
- **转动激发（rotational）**：`{base}r{n}`，示例 `SiH4r12`、`NH3r1`
- **Conflict resolution**: When naming conflicts, add extra `x` letters
  - Example: `Hx2s` → `Hxx2s` → `Hxxx2s`
- Combined states: `{base}x{state}v{n}` → `NH3x_Av1`
- ⚠️ **只收真实数据态**：上面 `x{...}` / `v{n}` / `r{n}` 中的描述符必须是 LXCat / 文献里
  **真实存在且有数据** 的态（如 `x7p5`、`v24`）。**严禁生成 `xA`/`v1`/`r1` 这类泛型占位符**
  —— 没有真实数据的态就不收录。命名由 `scripts/reaction_collector.py` 的
  `make_excited_name(base, sid, kind)` 统一生成，确保遵循本约定。

### Surface Species Naming (deposition / etching)
- Adsorbed radical on a surface: prefix `s` → `sSiH3`, `sSiH2`, `sSi`, `sH`
- Bulk film / condensed-phase sink: prefix `a` → `aSiH` (amorphous silicon hydride)
- Surface species are normal COMSOL species (charge 0) and participate in
  REACTIONGROUP via adsorption / desorption / abstraction / recombination / insertion
  reactions. They are enumerated in Tier2 of the CSE workflow (Phase 1.5).

### Naming Examples
| Species | GUI Name | Internal Tag |
|---|---|---|
| Hydrogen atom ground | H | H |
| Hydrogen n=2 excited | H(2n) | Hx2n |
| Hydrogen ion | H+ | H_1p |
| Hydrogen molecule | H2 | H2 |
| Ammonia | NH3 | NH3 |
| Ammonia ion | NH3+ | NH3_1p |
| Ammonia radical | NH2 | NH2 |

## Output File Formats

### Excel Format

**Sheet 1: Electron-impact reactions**
| 编号 | 反应式 | 反应类型 | 能量阈值(eV) | 数据类型 | 数据来源 | 速率参数 |
|---|---|---|---|---|---|---|

**Sheet 2: Heavy-particle reactions**
| 编号 | 反应式 | 能量阈值(eV) | 数据类型 | 数据来源 | 速率参数 |
|---|---|---|---|---|---|

### COMSOL Plasma Chemistry File (single combined file)

The main chemistry file `{gas}_plasma_chemistry.txt` contains ALL blocks:

```
%---------------------------------
% {gas} plasma chemistry
%---------------------------------

SPECIES
USERDEFINED
SiH4   ! 3.2138e-02 4.084e-10 207.6 0.0
H2     ! 3.348e-03 2.920e-10 38.0 0.0
SiH3_1p ! 3.1168e-02 3.0e-10 100.0 0.0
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

**Key rule**: ONE chemistry file (species + electron + heavy) + ONE independent
cross-section data file referenced by CROSSSECTIONDATA. Nothing else is split.

### COMSOL Cross-Section Data File (independent)

`{gas}_cross_sections.txt` — all species' cross-section tables merged in COMSOL format:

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

Rules:
- No comments (# or %)
- No unit labels (eV, m^2, etc.)
- Collision types: ELASTIC, EXCITATION, IONIZATION, ATTACHMENT
- LXCat "EFFECTIVE" mapped to ELASTIC (COMSOL has no EFFECTIVE type)
- Excited-state naming: `x` suffix per skill rules, disambiguated by energy
  (e.g. `SiH4x7p5`, `SiH4x8p4`)

### 0D Model Format (Species Section)

```
SECTION SPECIES
e, -1, 9.10938356e-31, 1.0e16, ELECTRON
NH3, 0, 2.822e-26, 1.2e20, CONSTRAINT GROUND_STATE LJ SIGMA=3.5e-10 EPSILON=300
H, 0, 1.674e-27, 1.0e14, LJ SIGMA=2.5e-10 EPSILON=100
NH3+, 1, 2.822e-26, 1.0e16
NH3x_A, 0, 2.822e-26, 1.0e14, EXCITED g=3
END
```

Format: `name, charge, mass(kg), initial_density, type_flag`

### 0D Model Format (Reactions Section)

```
SECTION REACTIONS
e + SiH4 > e + SiH4 : BOLSIG : lxcat_raw/SiH4_xsecs.txt : 0.0 : ELASTIC/SiH4
e + SiH4 > e + SiH3 + H : E_DEPENDENT : 4.0e-14 * pow(Te,-0.5) * exp(-4.0/Te) : 4.0
SiH4 + H > SiH3 + H2 : CONSTANT : 1.37e-10 : 0.0
END
```

Format: `reactants > products : rate_type : rate_expr : energy_loss(eV)`

- **BOLSIG type**: for electron-impact reactions WITH cross-sections. References
  the **raw LXCat file by relative path** (NOT the converted COMSOL file):
  `BOLSIG : lxcat_raw/SiH4_xsecs.txt : 0.0 : ELASTIC/SiH4`
- **E_DEPENDENT type**: rate fit (only when no cross-section available)

## Core Constraints

1. **Data source constraint**: All reaction data MUST come from literature or public databases (LXCat, NIST, etc.). NEVER fabricate data. When data cannot be found, explicitly state "no data found".

2. **Cross-section priority constraint** (electron-impact reactions):
   - Cross-section lookup tables (from LXCat/NIST/literature) are the **FIRST priority**
   - Rate fits (Arrhenius/polynomial) are used **ONLY when no cross-section exists**
   - **When both exist, generate BOTH** (cross-section in CROSSSECTIONDATA file;
     rate fit in RATECONSTANT). Cross-section is primary.

3. **Single chemistry file constraint**: COMSOL chemistry output is ONE combined
   file (`{gas}_plasma_chemistry.txt`) containing SPECIES + ELECTRONIMPACTREACTIONS
   + REACTIONGROUP. The cross-section data file (`{gas}_cross_sections.txt`) is the
   ONLY independent file, referenced by CROSSSECTIONDATA.

4. **Fragment auto-search constraint**: Fragment radicals of the parent molecule
   (e.g. NH2, NH, N, H from NH3) are ALWAYS searched for reactions automatically
   (electron-impact + heavy-particle), including LXCat cross-section download.
   Newly formed gas molecules (H2, N2, ...) are only included after user confirmation.

5. **Naming uniqueness constraint**: Each species name must be unique. When naming
   conflicts occur (e.g. two excited states), add extra "x" letters or energy-based
   tags to distinguish.

6. **Format strictness constraint**:
   - COMSOL files: NO comments, NO unit labels
   - 0D model files: Allow # comments in header, reactions section has no comments
   - Cross-section data files: Pure numeric data only
   - 0D model BOLSIG entries reference the **raw LXCat file by relative path**

7. **Source conflict constraint**: When different sources provide data for the same reaction, MUST ask user to choose. Never decide autonomously.

8. **Self-check constraint**: After each phase, agent must verify:
   - Naming follows rules
   - All data has reliable sources
   - Format meets requirements
   - Only proceed after confirmation

9. **Output sync constraint**: COMSOL and 0D model outputs must be generated simultaneously with consistent reaction lists.

10. **Per-species search constraint** (MANDATORY):
    - Agent MUST search electron-impact cross-section data for **EVERY species** in the species list
    - This includes: parent molecule, all fragment radicals, all single/multi-charge ions (_1p.._4p), all excited states (vibrational/rotational/electronic), all negative ions (bound + dissociative-attachment fragments), all metastables/Penning partners, and all surface species
    - For each species, MUST perform the full search sequence:
      * LXCat search (try all relevant databases)
      * NIST search
      * Literature search
    - **NEVER skip a species** - even if "unlikely to have data"
    - Document search attempts for each species in the final report

11. **Source material preservation constraint** (MANDATORY):
    - All downloaded data MUST be saved to local files:
      * LXCat data: `assets/lxcat_raw/{species}_{db}_xsecs.txt`
      * NIST data: `assets/nist/{species}_ionization.txt`
      * Literature: `assets/literature/{species}_{reference}.txt` or PDF
    - NEVER reference external URLs without saving locally
    - Source files are part of the output and must be included in deliverables
    - Agent must verify all source files exist before generating final report

12. **Data filtering constraint** (MANDATORY):
    - LXCat downloads may contain data for multiple species in a single file
    - Agent MUST filter downloaded LXCat files to keep ONLY target species data
    - Remove all non-target species blocks before generating output files
    - Verify filtered data contains only species from the confirmed species list
    - This prevents contamination of output with unrelated species (e.g., Ar in H data)

13. **User confirmation for extended search constraint** (MANDATORY):
    - When searches in skill-provided databases (LXCat, NIST, literature) return NO DATA
    - Agent MUST ask user before giving up: "是否继续全网搜索{species}的碰撞反应截面或速率系数？"
    - If user confirms: Perform comprehensive web search (Google Scholar, journal databases, etc.)
    - If user declines: Document user's choice in final report
    - **NEVER silently skip** a species without asking user

## Data Sources

**Extended Database Registry** — beyond LXCat & NIST, consult `assets/database_registry.md`
(curated catalog) and `scripts/data_sources.py` (`PLASMA_DATABASES`, `recommended_sources(kind)`)
during Phase 2. Categories: electron-impact, heavy-particle, surface/PSI, bibliographic/meta,
commercial(validated). Use `recommended_sources('electron'|'heavy'|'surface')` to get the
ordered source list for each reaction kind; `list_databases(category)` to enumerate a category.

- **LXCat** (www.lxcat.net): Electron-impact cross-sections — **primary, automated**
  - **Automated download**: Use `scripts/lxcat_downloader/lxcat_download.js` (Playwright)
    - `node lxcat_download.js --db MORGAN --species SiH4 --out assets/lxcat_raw/`
    - Requires once: `npm install playwright && npx playwright install chromium` in `scripts/lxcat_downloader/`
    - Downloads **native LXCat format** (energy eV / cross-section m²), saved as assets
    - No account/login needed. Terms-of-use acknowledged automatically (session flag).
    - Common DB keys: `MORGAN`, `IST-LISBON`/`ITM`, `TRINITI`, `PHELPS`, `HAYASHI`
    - LXCat is an **umbrella**; other contributor sets (Biagi, Bordage, BSR, CCC, Hayashi,
      Itikawa, Phelps, SIGLO, TRINITI, ...) are reached through it.
    - **Full methodology, wizard steps, and lessons learned: read `references/lxcat_download_guide.md`**
- **NIST ASD / BEB** (physics.nist.gov): Atomic energy levels, electron-impact ionization (BEB)
- **Heavy-particle** (beyond literature): VAMDC/BASECOL, KIDA, UMIST(UDfA), NIFS CHART,
  Quantemol QDB — see registry.
- **Surface/PSI**: IAEA PSIDB, IAEA ALADDIN(PSI), Data Compendium for PSI (Langley 1984),
  Quantemol QDB surface — see registry.
- **Literature**: Rate coefficients, Arrhenius parameters (J. Phys. Chem., Int. J. Chem. Kinet.,
  J. Chem. Phys., Plasma Sources Sci. Technol., Perrin/Kushner compilations)

⚠️ **Explicitly NOT plasma-chemistry reaction databases** (do not waste search time):
- **KAPPA** — CHIANTI-based κ-distribution *astrophysical spectral-synthesis* package; not a
  reaction/chemistry database.

## Scripts

Use scripts in `scripts/` directory:
- `species_naming.py` - Generate COMSOL-compliant species names
- `data_sources.py` - Curated registry of plasma-chemistry data sources (`PLASMA_DATABASES`, `recommended_sources(kind)`, `list_databases(category)`); see `assets/database_registry.md`
- `species_enumerator.py` - **CSE**: print the full tiered species set for a gas (`python species_enumerator.py SiH4`)
- `reaction_collector.py` - Collect reaction data; `enumerate_comprehensive_species()` (core scope, with `excited_from_data` + `secondary_candidates`) + `CSE_PROFILES` implement the CSE workflow; `identify_secondary_species(core, mechanism)` returns re-synthesis / ion-molecule products NOT in core scope (confirmation gate); `make_excited_name(base, sid, kind)` enforces the x/v/r excited-state naming convention
- `excel_generator.py` - Generate Excel output (2 sheets)
- `comsol_formatter.py` - Generate combined COMSOL chemistry file + cross-section file;
  contains LXCat-native→COMSOL cross-section conversion (`convert_lxcat_to_comsol_content`)
- `global_model_formatter.py` - Generate 0D model format file (BOLSIG references to raw LXCat files)
- `lxcat_downloader/lxcat_download.js` - Playwright LXCat cross-section downloader (see `references/lxcat_download_guide.md` for full guide)
