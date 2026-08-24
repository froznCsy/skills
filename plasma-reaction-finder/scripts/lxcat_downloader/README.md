# lxcat_downloader

LXCat (www.lxcat.net) cross-section data downloaders.

> **IMPORTANT**: Read `references/lxcat_download_guide.md` (in the skill root's
> `references/` directory) for the full methodology, wizard structure, and
> lessons learned. This README is a quick reference.

## 首选：lxcat_download_py.py（纯 Python 标准库，零依赖）

**推荐使用。** 仅需 Python 标准库（urllib + http.cookiejar 模拟 LXCat 6 步向导），
**无需浏览器、无需 npm、无需安装任何包**。任何有 Python 3 的环境可跑
（2026-08-23 实测成功：SiH4 MORGAN 原生截面）。

```bash
python lxcat_download_py.py --db MORGAN --species SiH4 [--out DIR]
python lxcat_download_py.py --list-dbs
python lxcat_download_py.py --list-species --db MORGAN
```

### Options

| Option | Description |
|---|---|
| `--db` | Database key. See `DB_IDS` map or use `--list-dbs`. Common: `MORGAN`, `IST-LISBON`/`ITM`, `TRINITI`, `PHELPS`, `HAYASHI` |
| `--species` | Species name (e.g. `SiH4`). For single-token species labels. |
| `--out` | Output directory (**缓存外置**：写入产物目录 `<OUTPUT_DIR>/lxcat_raw/`，勿写 skill 内) |

## 备选：lxcat_download.js（Playwright，原方案）

仅当纯 HTTP 版不可用（如某库向导结构特殊）时使用。

```bash
cd scripts/lxcat_downloader
npm install playwright
npx playwright install chromium   # 受限环境可能静默失败，失败时回退纯 HTTP 版
node lxcat_download.js --db MORGAN --species SiH4 [--out DIR]
```

## How it works (两种版本共用同一向导结构)

LXCat uses a step-by-step wizard:

1. `set_type.php` - select data type (cross-section) + species class
2. `set_databases.php` - select database(s)
3. `set_specB.php` - select target species
4. `set_groups.php` - select data groups (elastic/excitation/ionization/attachment)
5. `set_processes.php` - select individual processes
6. `how_reference.php` - **terms of use agreement** (click "YES" sets a session flag)
7. Resubmit processes -> redirect to `/cache/<id>/` output page
8. Fetch `Cross section.txt`

## Output

Downloads the native LXCat text format (energy in eV, cross-section in m²),
saved as `{species}_{db}_xsecs.txt`. This is the raw format, NOT yet converted
to COMSOL format. Use `comsol_formatter.py` (`convert_lxcat_to_comsol_content`)
for conversion.

## Notes / Pitfalls (see full guide for details)

- **No account/login needed** for download.
- The terms-of-use page must be acknowledged each session (session flag);
  after clicking "YES", you MUST resubmit the processes form.
- **Must visit homepage first** to establish PHPSESSID before accessing `/data/`.
- Ground-state species in a database are often implicit (database-wide);
  single-token species labels (like `SiH4`) are directly selectable.
  State-specific species use labels like `H2(p)`, `H2(s)`, `H(2S)`.
- Some queries produce async "Please wait, preparing data..." (`/data/output.php`)
  that redirects to `/cache/` — the script polls for it.
- 纯 HTTP 版关键实现细节（详见 guide 坑11）：
  表单检测用子串匹配、默认超时 180s、条款 YES 链接匹配带 `ref\d?=` 参数、
  txt 相对路径用 urljoin + 空格 quote 编码。
- PHELPS 等库物种页结构不同（`first species`），纯 HTTP 版暂未适配（坑12）。
