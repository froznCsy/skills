# 等离子体化学反应数据库清单（LXCat / NIST 之外）

> 由全网检索整理（2026-08-23），配合 `scripts/data_sources.py`（`PLASMA_DATABASES`、
> `recommended_sources(kind)`、`list_databases(category)`）使用。
> Phase 2 搜集数据时，按反应类型优先查阅对应类别，**不要只盯 LXCat + NIST**。

## 一、电子碰撞截面 / 输运参数（低温等离子体）

| 数据库 | URL | 访问 | 覆盖 | 备注 |
|---|---|---|---|---|
| **LXCat** | https://lxcat.net/ | 自动化(Playwright) | 电子散射截面 + 漂移/扩散等输运参数 | 总入口，含 Biagi/Bordage/BSR/CCC/Hayashi/Itikawa/Morgan/Phelps/SIGLO/TRINITI 等贡献者集 |
| IAEA CollisionDB | https://db-amdis.org/collisiondb/ | Web | 精选已发表碰撞 + 等离子体-表面数据集 | IAEA 原子分子数据组；LXCat 缺物种时交叉核对/补漏 |
| NIFS AMDIS/MOL | https://dbshino.nifs.ac.jp/ | Web | 电子碰撞电离/激发/解离截面与速率；分子碰撞(MOL) | 日本 NIFS。AMDIS(原子分子碰撞)/CHART(重粒子)/MOL/SPUTY(溅射)/BACKS(反散射) |
| ESCS (UMK) | http://dydaktyka.fizyka.umk.pl/ESCS/index.html | Web | 电子-原子/分子散射截面 | 波兰 Toruń 哥白尼大学；原子/分子电子散射交叉核对 |
| IDEADB (Innsbruck) | http://ideadb.uibk.ac.at/ | Web | 解离电子附着(DEA)截面 | 专精 DEA；LXCat 缺附着数据时首选 |
| OpenADAS | https://open.adas.ac.uk/ | Web | 原子(聚变)碰撞截面 + 速率系数 | 碎片原子/离子(H,C,N,O,Si…)电子碰撞数据好来源 |
| NIST ASD / BEB | https://physics.nist.gov/PhysRefData/Ionization/molTable.html | Web | 原子能级、电子碰撞电离(BEB)截面 | 已集成；LXCat 无数据时的首要回退 |
| TOPbase (经 VAMDC) | https://vamdc.org/ | Web | 原子光电离/不透明度/电子碰撞 | Opacity Project；经 VAMDC 入口访问 |
| KAERI PEARL | http://pearl.kaeri.re.kr/pearl/ | Web | 光电离/电子碰撞电离/双电子复合截面与速率 | 韩国原子能研究院；聚变/原子方向 |

## 二、重粒子反应速率系数

| 数据库 | URL | 访问 | 覆盖 | 备注 |
|---|---|---|---|---|
| **VAMDC / BASECOL** | https://basecol.vamdc.eu/ | Web(REST API) | 态-态转-振动碰撞激发速率系数(1–3000 K) | 虚拟原子分子数据中心；BASECOL 是碰撞速率节点；REST API + SPECTCOL |
| **KIDA** | https://kida.astrochem-tools.org/ | Web | 气相 + 颗粒表面反应速率系数(离子-分子/中性-中性/复合) | 天体化学动力学库；可下载反应网络(kida.uva.*)；H/C/N/O/Si 重粒子速率丰富 |
| **UMIST (UDfA, Rate12)** | https://umistdatabase.uk/database | Web | 气相天体化学速率系数网络 | Rate12：6000+ 气相反应；旧镜像 udfa.ajmarkwick.net |
| LAMDA | https://home.strw.leidenuniv.nl/~moldata/ | Web | 能级/Einstein A/碰撞速率(天体) | 仅作重粒子碰撞激发的参考 |
| NIFS CHART / IAEA ALADDIN(重粒子) | https://dbshino.nifs.ac.jp/ | Web | 重粒子碰撞截面(CHART) + 评估数据(ALADDIN) | CHART=重粒子碰撞；ALADDIN=IAEA 评估数据 |
| **NIST Kinetics** | https://kinetics.nist.gov/kinetics/index.jsp | Web | 中性气相反应速率常数(双/三分子)、Arrhenius 参数、热力学数据 | NIST 化学动力学库；**中性**，非电子碰撞；补 LXCat/KIDA/UMIST 覆盖不足的中性-中性反应(歧化/复合)；区别于 NIST ASD(原子光谱)与 NIST BEB(电离截面) |

## 三、热等离子体物性（热力学 + 输运）

| 数据库 | URL | 访问 | 覆盖 | 备注 |
|---|---|---|---|---|
| **XJTU Gas Discharge DB**（西安交大 气体放电基础数据库） | http://plasma-data.net/index | Web | 热等离子体热力学属性 + 输运系数（组分、焓、熵、粘度、热/电导率、扩散） | 西安交大电气工程学院；为 0-D / 流体等离子体模型补充反应库之外的热物理数据 |

## 四、表面 / 等离子体-材料相互作用（沉积/刻蚀）

| 数据库 | URL | 访问 | 覆盖 | 备注 |
|---|---|---|---|---|
| **IAEA PSIDB** | http://db-amdis.org/pwidb/ | Web | 等离子体-表面相互作用：溅射产额/反射系数/射程/粘附 | IAEA PSI 数据库；表面反应速率/粘附/溅射参数首选 |
| IAEA ALADDIN (PSI) | https://www-amdis.iaea.org/ALADDIN | Web | 粒子-表面相互作用(反射/溅射/化学溅射/RES) | IAEA 评估 PSI 数据接口 |
| Data Compendium for PSI (Langley 1984) | https://inis.iaea.org/records/zvxqp-w0195 | 文献 | H/He/C/O 在金属与 C/TiC 上的推荐 PSI 数据 | IAEA 静态汇编(IPP Garching)；作表面参数参考文献 |

## 五、文献检索 / 元数据库 / 搜索引擎

| 数据库 | URL | 访问 | 覆盖 | 备注 |
|---|---|---|---|---|
| IAEA AMBDAS | https://www-amdis.iaea.org/AMBDAS | Web | 分子谱线 / 能级参考 + 原子/分子 & PSI 题录(>47k) | 用于分子谱线/能级查表，并按过程/反应物检索后再深挖某物种 |
| IAEA GENIE | https://www-amdis.iaea.org/GENIE/ | Web | 跨多库的统一查询接口 | 原子数据元搜索引擎 |
| VAMDC portal | https://vamdc.org/ | Web | 统一访问多个 A+M 库(BASECOL, KIDA…) | VAMDC 联盟单一入口 |

## 六、商业（已验证，可导出）

| 数据库 | URL | 访问 | 覆盖 | 备注 |
|---|---|---|---|---|
| **Quantemol QDB** | https://quantemol.com/qdb/ | 会员(API) | 已验证等离子体化学集：电子散射/重粒子碰撞/表面化学；预装配集；导出 COMSOL/STAR-CCM+/CHEMKIN/HPEM/VizGlow | 商业、已验证；会员 + Q-VT API；开源不足时使用，遵守许可 |

## 七、⚠️ 明确排除（不要浪费检索时间）

- **KAPPA**：CHIANTI 系的 κ-分布**天体光谱合成**包，**不是**等离子体化学反应/速率库。
- **LAMDA（作为主源）**：偏天体，重粒子碰撞数据仅限少数物种，仅作参考。

## 八、访问方式与自动化程度小结

- **可程序化/已有下载器**：LXCat（Playwright 脚本已集成）、VAMDC/BASECOL（REST API）、KIDA/UMIST（可下载网络文件）。
- **需人工 Web 浏览下载**：IAEA CollisionDB/PSIDB/ALADDIN、NIFS、ESCS、IDEADB、OpenADAS、TOPbase、AMBDAS/GENIE。
- **会员/许可**：Quantemol QDB。
- **纯文献参考**：Data Compendium for PSI (Langley 1984)。

## 九、Phase 2 推荐查阅顺序（按反应类型）

- 电子碰撞：LXCat → NIST BEB → IAEA CollisionDB → NIFS AMDIS/MOL → ESCS/IDEADB/OpenADAS/TOPbase/KAERI PEARL → Quantemol QDB → 文献。
- 重粒子：VAMDC/BASECOL → KIDA → UMIST(UDfA) → **NIST Kinetics(中性)** → NIFS CHART/IAEA ALADDIN(重) → LAMDA → Quantemol QDB → 文献(Perrin/Kushner 汇编)。
- 表面：IAEA PSIDB → IAEA ALADDIN(PSI) → Data Compendium for PSI → Quantemol QDB 表面。
- 热物性(热力学/输运)：**XJTU Gas Discharge DB(西安交大 plasma-data.net)**。
