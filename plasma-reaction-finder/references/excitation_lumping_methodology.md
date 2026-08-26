# 激发态集总方法论（BOLSIG+ 方法）— 参考实现规范

> 配套 SKILL.md「激发态集总方法论（强制）」与核心约束 #14。
> agent 在执行任何激发态集总前**必须**先读本文件，严格按第 2 节的步骤实现，
> 禁止自创合并方式、禁止对不该集总的对象集总、禁止跳过物种爆炸提示。

---

## 1. 为什么集总（必要性）

低温等离子体模型（流体 / 全局 / 0D）里，一个原子或自由基在 LXCat
（尤其 BSR、IST-LISBON、ITM）中常带**数十个分立电子碰撞激发态**：
精细结构分裂、里德伯系列、连续带。典型例子：

- **C 原子（BSR）**：~50 个分立激发态（2p² 项、里德伯 np/nd、连续带）。
- **F 原子（BSR）**：多个 2p⁴ 精细结构激发态。
- **Ar / N / O / H**：Phelps 等库早已习惯性把全部激发揉成单条 `Ar*`（标注
  "TOTAL Excitation"）——集总不是事后补救，而是 LXCat 建库时就有的惯例
  （Pancheshnyi 2011, LXCat 项目论文; Boer D.J. MSc thesis, Eindhoven 2011）。

**逐态收录这些原子态的代价**：
- 引入数十个 `{base}x{...}` 激发态物种 → 物种总数暴涨（CF4 项目里 C 的 50 态
  把总物种从 ~25 推到 ~74）。
- COMSOL / 0D 求解变量与反应数线性上升 → 计算变慢、内存上升。
- **物理收益极低**：多数高能态纯辐射、快速级联、不参与重粒子化学；
  对不关心态分辨的全局/流体模型属严重过细。

**集总的好处**：合并为一条总激发截面 `Xx`，几乎无损保留 swarm 参数
（输运系数、总激发速率），物种数从数十砍到 1。

---

## 2. 强制计算步骤（BOLSIG+ 方法）

对选定集总的中性自由基/原子 **X**，按以下唯一标准流程合并。

### 步骤 1 — 同网格叠加总截面
把所有分立激发态截面在**统一能量网格**上求和：

$$
\sigma_{\text{exc,total}}(E) = \sum_{i} \sigma_i(E)
$$

- 产物统一记为 **`Xx`**（如 `Cx`、`Fx`、`Nx`）。
- 网格取各态能量的并集；某态在缺值点用该态已有数据的**线性插值**补齐。
- 若某些分立态实为**解离激发**（产物是中性碎片而非激发态，如
  `e + CF4 → e + CF3 + F`），则这些态**不并入 `Xx`**，按解离通道单独成条
  （产物写真实碎片）。只有**纯（非解离）激发态**才并入 `Xx`。

### 步骤 2 — 保留能量损失（守恒硬约束，不得省略）
合并绝不能让电子能量损失"蒸发"。总激发的代表阈值 $E_{\text{rep}}$
取**能量损失加权平均**，用于流体模型电子能量平衡方程与 0D `energy_loss` 字段：

$$
E_{\text{rep}} = \frac{\sum_i \int \sigma_i(E)\,\Delta E_i\,dE}
                    {\sum_i \int \sigma_i(E)\,dE}
$$

实现上可用离散求和近似：

$$
E_{\text{rep}} \approx \frac{\sum_{k} \sigma_{\text{tot}}(E_k)\,\langle\Delta E\rangle_k\,\Delta E_k}
                        {\sum_{k} \sigma_{\text{tot}}(E_k)\,\Delta E_k}
$$

其中 $\langle\Delta E\rangle_k$ 为该能量点各态阈值的权重平均。
若取主贡献态阈值或各态阈值质量加权均值，须在报告注明取法。
**守恒判据**：集总前后 $\int \sigma(E)\,dE$ 与总能量损失应一致（偏差 < 1%）。

### 步骤 3 — BOLSIG+ 校验（必做，禁止跳过）
将合并后的 `{base}x` 总激发 **+ 该物种的 ELASTIC + IONIZATION** 组成最小集，
送 **BOLSIG+** 或 **LoKI-B**（LisbOn KInetics Boltzmann, DOI:10.1088/1361-6595/ab0537）
求解，对比**集总前后**的 swarm 参数：

- 电子漂移速度 $v_d(E/N)$
- 纵向扩散系数 $D_L / \mu$
- 总激发速率系数 $k_{\text{exc}}(T_e) = \int \sigma_{\text{exc,total}}(E)\,f_0(E)\,v\,dE$
- （可选）有效电离速率

**容差约定**：若集总后任一项与逐态基准偏差 **> 5–10%**，须回退为
「部分合并」（步骤 4 变体）或保留逐态，并在报告中记录偏差值与回退原因。
偏差在容差内方可采用集总。

### 步骤 4 — 区分解离激发（已在步骤 1 提及，此处强调）
多原子分子/自由基的解离激发必须识别并单列，禁止并入 `Xx`。
判据：LXCat 原始块若标注 "dissociative" 或产物为中性碎片（非 `X*`），
即为解离通道。CF4 实例：`e+CF4 → e+CF3+F`（8 eV / 12.5 eV 解离激发），
`e+CF4 → e+CF2+2F`（12.5 eV）。

### 步骤 5 — 可溯源（产物必须携带）
集总后的 `Xx` 在物种 `note` 与查询报告中注明：
- 被合并的态数 $N$
- 代表阈值 $E_{\text{rep}}$ 的取法
- 原始数据出处（如 `BSR`、`IST-LISBON`）
- BOLSIG+ 校验结果（偏差值 / "通过"）

---

## 3. 适用范围表（铁律 — 谁该集总、谁不该）

| 对象 | 集总？ | 原因 |
|---|---|---|
| 中性自由基 / 多激发态原子（C、F、N、O、H…） | **应集总（G1b 推荐）** | 态数可达数十，逐态对流体/全局模型过细 |
| 母分子（CF4、SiH4、NH3…） | **不集总（默认逐态）** | 真实态仅数个，且可能含解离激发通道，应保留态分辨 |
| 亚稳 / Penning 伙伴（Ar*、H(2s)…） | **强制单列** | 长寿命、走电荷转移/彭宁电离，合并丢失关键化学 |
| 电离通道 | **绝不并入** | 产物含 `2e`，单独成条 |

---

## 4. 触发条件（agent 必须主动提示用户）

当 G1 物种清单中**任一中性自由基/原子**满足 `LXCat 原始数据含 ≥ 10 个
分立电子碰撞激发态`，agent **必须在 G1b 闸门显式提示**：

> ⚠️ 注意：{物种} 在 LXCat 中带 {N} 个分立激发态。若逐态收录，将引入约 {N} 个
> `{base}x{...}` 激发态物种，显著增大物种总数与仿真计算量。建议采用
> 【集总合并（BOLSIG+ 方法）】，合并为一条总激发截面。

未提示而直接逐态收录 → 违反 SKILL.md 核心约束 #14。

---

## 5. 不可违反的守恒与格式约束

1. **电子能量平衡不破**：总激发能量损失 $\sum\sigma_i\Delta E_i$ 守恒（步骤 2）。
2. **电荷守恒**：集总只动中性激发态，产物中性，电荷不变。
3. **不制造母体重组**：集总产物 `Xx` 不得在其后续重粒子反应里逆向合成母分子
   （触发 V3 母体重组闸门）。
4. **亚稳/解离单列**：见第 3 节适用范围表，违反即错。
5. **命名**：集总态统一 `{base}x`（如 `Cx`、`Fx`）；若同物种既集总 `Xx` 又保留
   少量逐态 `Xx1`，靠描述符消歧。

---

## 6. 产物同步清单

集总结果须同步到全部产物：

| 产物 | 集总后写法 |
|---|---|
| COMSOL 截面文件 | 一条 `EXCITATION e+X=>e+Xx`，阈值填 $E_{\text{rep}}$，截面为合并总截面 |
| COMSOL 化学文件 | `RATECONSTANT` 或 `CROSSSECTIONDATA` 引用合并态 |
| 0D 模型 | species 段 `Xx, 0, mass, init, EXCITED g=1`；BOLSIG 条目引用**原始 LXCat 文件** + 合并态；`energy_loss` 填 $E_{\text{rep}}$ |
| Excel | 合并后单条（备注"集总 BOLSIG+ 方法，合并 N 态"）vs 逐态多条的标注 |
| 查询报告 | 集列说明 + BOLSIG+ 校验偏差 + 被合并态清单 |

---

## 7. 参考文献（agent 可据此核算法）

- Pancheshnyi, Biagi, Bordage, Hagelaar, Morgan, Phelps, Pitchford,
  *LXCat project*, Chem. Phys. 398, 148 (2011), DOI:10.1016/j.chemphys.2011.04.020
  —— LXCat 完整集概念、激发态聚合惯例、Phelps "TOTAL Excitation" 实例。
- Boer D.J., MSc thesis, Eindhoven Univ. Tech. (2011), pure.tue.nl 0870734
  —— LXCat/BOLSIG+ 格式、聚合激发态语义警示。
- Alves L.L. et al., *LoKI-B: The LisbOn KInetics Boltzmann solver*,
  Plasma Sources Sci. Technol. (2019), DOI:10.1088/1361-6595/ab0537
  —— Boltzmann 求解器、swarm 参数校验方法。
- Wünderlich et al., *Yacora H plasma guide*, Plasma Sources Sci. Technol. (2024),
  DOI:10.1088/1361-6595/ae6df8
  —— 高 n 里德伯态集总近似、按能带分桶的实例。
- Hagelaar & Pitchford, *Solving the Boltzmann equation*, Plasma Sources Sci.
  Technol. 14, 722 (2005) —— BOLSIG+ 两项式求解器原理。
