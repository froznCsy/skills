# LXCat 截面数据下载方法论（实战经验蒸馏）

> 本文档总结 LXCat (www.lxcat.net) 自动化下载的完整方法论，
> 包含下载步骤、所需软件、踩过的坑与解决方案。
> **请后续用户严格遵循本文档，避免重走弯路。**

---

## 1. 重要结论（先看这个）

| 结论 | 说明 |
|---|---|
| **LXCat 无需账号登录** | 下载数据不需要注册/登录，直接浏览器交互即可 |
| **LXCat 是可访问的** | 不要因为 curl/简单爬虫拿不到数据就判断"被 Cloudflare 拦截" |
| **LXCat 是分步向导** | 数据不是一次性 GET 端点，而是 6 步表单向导 + 条款确认 |
| **首选纯 HTTP 下载** | `lxcat_download_py.py`（纯 Python 标准库）可完整模拟向导，**无需浏览器**；Playwright 版为备选 |
| **必须同意使用条款** | 每次 session 都要点 "YES, I have read and understood"，否则无法下载 |
| **ITM = IST-Lisbon** | ITM 数据库已并入 IST-Lisbon（LXCat 团队自己的库），DB key 为 `IST-LISBON` |
| **基态物种通常隐式全选** | 数据库默认含所有基态物种；只有激发态/特定态需要单独勾选 |

---

## 2. 所需软件与环境

如果用户环境没有，先安装：

```bash
# Node.js（需要 >= 18）。检查：node --version
# 若无 Node.js：
#   Debian/Ubuntu: sudo apt install nodejs npm
#   nvm (推荐):    curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.39.7/install.sh | bash

# 进入 skill 的 lxcat_downloader 目录
cd <skill>/scripts/lxcat_downloader

# 安装 Playwright（一次性，~2MB）
npm install playwright

# 安装 Chromium 浏览器（一次性，~150MB，下载到 ~/.cache/ms-playwright/）
npx playwright install chromium
```

**验证安装**：运行测试脚本能打开页面即可。
```bash
node -e "const {chromium}=require('playwright'); (async()=>{const b=await chromium.launch({headless:true}); const p=await b.newPage(); await p.goto('https://www.lxcat.net/',{timeout:60000}); console.log('OK:',await p.title()); await b.close();})()"
```

---

## 3. 核心下载脚本

### 首选：`scripts/lxcat_downloader/lxcat_download_py.py`（纯 Python 标准库，零依赖）

```bash
# 下载指定物种截面（保存为 LXCat 原生格式）
python lxcat_download_py.py --db MORGAN --species SiH4 --out <OUTPUT_DIR>/lxcat_raw/

# 查看可用数据库
python lxcat_download_py.py --list-dbs

# 查看某数据库的物种列表
python lxcat_download_py.py --list-species --db MORGAN
```

无需浏览器 / npm / 任何第三方包。实现细节与踩坑见下方「坑11」。

### 备选：`scripts/lxcat_downloader/lxcat_download.js`（Playwright）

```bash
node lxcat_download.js --db MORGAN --species SiH4 --out <OUTPUT_DIR>/lxcat_raw/
node lxcat_download.js --list-dbs
node lxcat_download.js --list-species --db MORGAN
```
仅当纯 HTTP 版不可用时使用（需先 `npm install && npx playwright install chromium`）。

### 常用数据库 key（→ LXCat ID）
| Key | ID | 说明 |
|---|---|---|
| `MORGAN` | 16 | 30 年编译数据，含 SiH4/SF6/NH3 等分子，推荐优先 |
| `IST-LISBON` / `ITM` | 12 | LXCat 团队自己的库，swarm 校验过，稀有气体/简单分子 |
| `TRINITI` | 24 | H2/H 化学丰富，含振动激发态 `H2(v=1..9)`、`H(2S)` |
| `BIAGI` / `BIAGIV7.1` | 6 / 3 | 完整截面集，广泛用于 Boltzmann 求解 |
| `PHELPS` | 19 | 经典编译 |
| `HAYASHI` | 11 | 经典 |

### 物种名注意事项
- **单 token 物种**（如 `SiH4`, `H2(p)`, `H2(s)`, `H(2S)`, `H2(v=1)`）可直接匹配。
- **基态物种**（如 H2、H、N2 基态）在多数库是**分组/隐式**的，标签是一长串列表
  （如 `Ar CH4 CO CO2 H2 He N2 O2`），没有独立复选框 → 无法单独选择基态，
  数据由库级默认提供。
- 用 `--list-species --db X` 先查看确切物种名和 ID。

---

## 4. LXCat 分步向导结构（脚本自动处理）

```
Step 1: set_type.php      选数据类型（cs=截面）+ 物种类（elec/ions）
Step 2: set_databases.php 选数据库（勾选 db[]）
Step 3: set_specB.php     选目标物种（勾选 spec[]，即"第二物种"）
Step 4: set_groups.php    选数据组（gr[]：Cross section/Attachment/Effective/Excitation/Ionization）
Step 5: set_processes.php 选具体过程（proc[]）
Step 6: how_reference.php 条款确认页（点 YES，设 session flag）
Step 7: 重新提交 set_processes.php → 跳转到 /cache/<id>/ 输出页
Step 8: 抓取 Cross section.txt
```

**注意**：条款确认页可能出现在**不同步骤之后**（常见于 Step 3 或 Step 5 之后），
脚本通过 `agreeTermsIfNeeded()` 在每一步后检测并自动处理。

---

## 5. 经验教训（踩过的坑 & 解决方案）

### 坑1：以为 LXCat "上不了" / "被 Cloudflare 拦截"
- **症状**：curl/webfetch 拿 `/data/`、`/common.js` 都返回首页模板或重定向。
- **真相**：LXCat 是 PHP + session 应用，所有路径**统一返回新闻页模板**，
  但**真实页面需要浏览器交互 + PHPSESSID cookie** 才能访问。
- **解决**：用 Playwright 真实浏览器访问，先访问首页建立 session，再点击
  `Browse and download` 链接（不是直接 goto `/data/`）。

### 坑2：直接 goto /data/ 被重定向回首页
- **症状**：`page.goto('/data/')` 返回 `nl.lxcat.net/home/news.php`。
- **解决**：必须**先访问首页**建立 PHPSESSID，然后**点击页面上的链接**
  `a[href="/data/"]`（带 referer），不能直接 goto。脚本里用
  `page.locator('a[href="/data/"]').first().click()`。

### 坑3：radio/checkbox 不可见导致 click 失败
- **症状**：`page.check()` 报 "element is not visible"，CSS 隐藏了原生控件。
- **解决**：用 `page.evaluate()` 直接设置 `checked = true` 再 `form.submit()`，
  绕过可见性检查。脚本中的 `setRadioChecked()` / `setCheckboxes()` 实现此逻辑。

### 坑4：提交表单用 click 按钮找不到
- **症状**：submit 按钮 value 为空字符串，选择器难定位。
- **解决**：用 `form.submit()`（JavaScript 原生提交），通过 `form[action=...]`
  精确定位目标表单。

### 坑5：同意条款后不生效
- **症状**：点了 YES 链接后回到 Step6，没有到输出页。
- **真相**：YES 链接（`how_reference.php?ref1=...`）只设置 session 标记，
  **必须重新提交一次 processes 表单**才能进入输出页。
- **解决**：脚本流程是 `提交processes → 检测条款页 → 点YES → 重新提交processes`。

### 坑6：output.php 异步 "preparing data"
- **症状**：某些物种（如 H(2S)）提交后进入 `/data/output.php?<id>`，
  页面显示 "Please wait, we are preparing data for you…"，没有 txt 链接。
- **真相**：数据在服务端**异步生成**，生成后自动跳转到 `/cache/<id>/`。
- **解决**：`page.waitForURL(/\/cache\//, {timeout:60000})` 轮询等待，
  超时后 reload 再等。**不要**在 output.php 页找 txt 链接（找不到是正常的）。

### 坑7：物种匹配误匹配到整行列表
- **症状**：`--species SiH4` 匹配到 29 个结果（所有含 SiH4 token 的整行标签）。
- **解决**：精确匹配 `text === speciesName`（大小写不敏感）优先；
  失败才回退 token 匹配，且优先选择**单 token 标签**（`text.split(/\s+/).length===1`）。

### 坑8：species 选择后直接跳条款页（无 set_groups）
- **症状**：选择单激发态（如 H2(v=1)）后，直接到条款页，跳过 set_groups。
- **解决**：脚本在每步后检测 `set_groups`/`set_processes` 表单是否存在，
  不存在则跳过（`hasGroupsForm` / `hasProcsForm` 判断）。

### 坑9：下载保存
- **症状**：点 txt 链接不触发 Playwright `download` 事件。
- **真相**：txt 是直接导航打开（非附件下载）。
- **解决**：先拿到 txt 链接 href，再用 `page.evaluate(fetch(url))` 在页面
  context（带 cookie）抓取文本内容，写入文件。

### 坑10：打包 skill 时 node_modules 体积爆炸
- **症状**：skill 包从 18KB 变 4MB（因为 node_modules）。
- **解决**：打包前**移走 node_modules**，用户安装后自行 `npm install`。
  package.json 已声明 playwright 依赖。

### 坑11：Playwright chromium 装不上时——用纯 HTTP 版（零依赖）
- **症状**：`npx playwright install chromium` 静默退出（退出码1、零输出），
  或 `chromium.launch()` 报 `Executable doesn't exist`。
- **真相**：默认缓存目录 `%LOCALAPPDATA%\ms-playwright` 写入被拦，或 CDN 太慢
  （~32KB/s，191MB 需 90 分钟）超时。**这不是 LXCat 网络问题**——curl/urllib
  直连 LXCat 主页/向导均 200 正常。
- **解决（2026-08-23 实测成功）**：用 `scripts/lxcat_downloader/lxcat_download_py.py`
  ——**纯 Python 标准库（urllib + http.cookiejar）模拟向导**，零依赖，任何环境可跑：
  ```bash
  python lxcat_download_py.py --db MORGAN --species SiH4 --out <OUTPUT_DIR>/lxcat_raw/
  python lxcat_download_py.py --list-dbs
  python lxcat_download_py.py --list-species --db MORGAN
  ```
  已成功下载 SiH4 MORGAN 原生截面（含 ATTACHMENT/EFFECTIVE/4×EXCITATION/IONIZATION）。
- **关键实现细节**（写进脚本的教训）：
  * 表单检测用**子串匹配**（`any('set_groups.php' in f for f in forms)`），
    不能 `'set_groups.php' in forms`（列表是 `/data/set_groups.php` 全路径，精确匹配恒 False）。
  * LXCat 服务端生成数据慢，**默认超时 180s**（30s 会 TimeoutError）。
  * 条款 YES 链接要匹配**带 `ref\d?=` 参数的** how_reference 链接
    （`how_reference.php?ref1=...`），不能匹配普通 `/instructions/how_reference.php`。
  * output.php 用 `<meta refresh content="1">` 每秒自刷新，轮询直到 `/cache/<id>/`。
  * txt 链接是相对路径（`Cross section.txt` 含空格）——用 `urljoin` + 空格 quote 编码。

### 坑12：PHELPS 等库物种页结构不同
- `--list-species --db PHELPS` 报 `set_databases did not advance (got: first species)`。
- 某些库（PHELPS）选完数据库直接进 "first species" 页（单物种选择），
  没有第二物种列表——脚本需按该结构单独适配，暂未支持。

### 坑13：LXCat 原生文件关键字后有空行，comsol_formatter 解析会偏移
- **症状**：`convert_lxcat_to_comsol_content()` 转换后物种名丢失（`e+=>e+`）、
  参数行错位（ELASTIC 第三行变成 `SiH4` 而非 m/M）。
- **真相**：LXCat 下载的原生文件格式是
  ```
  ATTACHMENT
  <空行>
  SiH4 -> SiH4^-
  SPECIES: e / SiH4
  ```
  关键字与物种行之间**有空行**（不同导出版本格式不同，也可能无空行）。
  旧版 `parse_lxcat_blocks` 假设"关键字行→物种行→参数行"三行紧邻，空行导致
  species_line 读到空、param_line 读到物种行。
- **解决（2026-08-23 已修复 comsol_formatter.py）**：读 species_line / param_line
  前先**跳过空行**（`while not lines[i].strip(): i += 1`），兼容有/无空行两种格式。
- **ATTACHMENT 无第三行参数**：param_line 会读到 `SPECIES: e / SiH4` 注释行，
  但 `lxcat_param_to_comsol` 对 ATTACHMENT 恒返回 `0`，COMSOL 输出正确，无需额外处理。
- **验证**：修复后 MORGAN/HAYASHI 两库 14 块全部正确
  （`e+SiH4=>SiH4-`、`e+SiH4=>e+SiH4`、`e+SiH4=>e+SiH4v24`、`e+SiH4=>2e+SiH4+`，
  EXCITATION 第三行 `阈值 1.0 1` 符合 COMSOL PDF 规范）。

---

## 6. 下载后的数据处理流程

1. 下载产物 = **LXCat 原生格式**（含格式说明头 + 每个过程的块）。
2. 原生格式与 COMSOL CROSSSECTIONDATA 格式**几乎一致**，但：
   - LXCat 用 `PROCESS:` 注释行、`COLUMNS:` 单位说明 → COMSOL 需要去掉。
   - LXCat 碰撞类型有 `EFFECTIVE` → COMSOL 没有，需归为 `ELASTIC`。
   - LXCat 反应式用 `->` → COMSOL 用 `=>`。
   - LXCat 阈值在 3rd line，单位 eV；质量比用于 ELASTIC/EFFECTIVE。
   - 物种名需规范化：`SiH4^+`→`SiH4+`（COMSOL 离子用 +/- 后缀，禁止下划线），`SiH4*`→`SiH4x`，
     `SiH4*(7.5eV)`→`SiH4x7p5`（能量区分激发态，避免命名冲突）。
3. 转换用 `scripts/comsol_formatter.py` 的 `convert_lxcat_to_comsol_content()`。
4. **输出合并原则**：
   - COMSOL 化学反应文件 = **一个文件** `{gas}_plasma_chemistry.txt`
     （SPECIES + ELECTRONIMPACTREACTIONS + REACTIONGROUP 全部在内）。
   - 唯一独立的文件 = `{gas}_cross_sections.txt`（所有物种截面合并，
     COMSOL 格式），被 CROSSSECTIONDATA 引用。
   - 0D 模型 `{gas}_global.inp` 中，有截面的电子碰撞反应用
     `BOLSIG : lxcat_raw/xxx.txt` 引用**LXCat 原始文件**（相对路径）。
5. **截面优先原则**：
   - 电子碰撞反应第一优先级 = 截面查表数据（LXCat/NIST/文献）。
   - 仅当无任何截面时，才用速率拟合（Arrhenius/多项式）。
   - 截面和拟合都有 → 两者都生成（截面进 CROSSSECTIONDATA，拟合进 RATECONSTANT）。

---

## 7. 快速故障排查

| 问题 | 检查 |
|---|---|
| 脚本报 chromium 未安装 | 运行 `npx playwright install chromium` |
| 打开页面空白/超时 | 检查网络；改用 `waitUntil:'domcontentloaded'` 而非 `networkidle` |
| `--species` 报 not found | 用 `--list-species --db X` 查看确切名称 |
| 停在 output.php 无 txt | 正常现象，脚本会自动轮询到 /cache/ |
| 条款页反复出现 | 每步后都要点 YES 并重新提交，脚本已处理 |
