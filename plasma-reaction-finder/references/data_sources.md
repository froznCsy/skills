# Data Sources for Plasma Reaction Data

## LXCat Database

**URL**: www.lxcat.net

**Data available**:
- Electron-neutral scattering cross-sections
- Elastic, excitation, ionization, attachment cross-sections
- Complete sets for Boltzmann solvers
- Ion-neutral scattering cross-sections
- Swarm/transport parameters

**Key databases** (DB key → LXCat ID):
- **Biagi** (`BIAGI`=6, `BIAGIV7.1`=3) - Complete sets, widely used
- **IST-Lisbon** (`IST-LISBON`=12, alias `ITM`) - LXCat team's own DB, validated against swarm data
- **Morgan** (`MORGAN`=16) - 30 years of compiled data, good for Boltzmann solvers
- **TRINITI** (`TRINITI`=24) - Rich H2/H chemistry, vibration states
- **BSR** (`BSR`=2) - Ab initio calculations
- **Phelps** (`PHELPS`=19) - Classic compilations
- **Hayashi** (`HAYASHI`=11) - Classic

**Data format**: Energy (eV) vs. cross-section (m²) tables

### Automated Download — 首选（纯 Python 零依赖）

LXCat is a step-by-step wizard (not a simple GET endpoint). Use
`scripts/lxcat_downloader/lxcat_download_py.py` (**纯 Python 标准库**，
urllib + http.cookiejar 模拟向导，无需浏览器/无需安装任何包):

```bash
python scripts/lxcat_downloader/lxcat_download_py.py --db MORGAN --species SiH4 --out <OUTPUT_DIR>/lxcat_raw/
python scripts/lxcat_downloader/lxcat_download_py.py --list-dbs
python scripts/lxcat_downloader/lxcat_download_py.py --list-species --db MORGAN
```

### 备选（原方案，Playwright）

仅当纯 HTTP 版不可用（如某库向导结构特殊）时使用
`scripts/lxcat_downloader/lxcat_download.js`:

```bash
cd scripts/lxcat_downloader
npm install playwright          # once
npx playwright install chromium # once（受限环境可能失败，失败时回退纯 HTTP 版）
node lxcat_download.js --db MORGAN --species SiH4 --out <OUTPUT_DIR>/lxcat_raw/
```

**Wizard steps handled automatically**:
1. `set_type.php` - cross-section type + species class
2. `set_databases.php` - database selection
3. `set_specB.php` - species selection
4. `set_groups.php` - data groups (elastic/excitation/ionization/attachment)
5. `set_processes.php` - individual processes
6. `how_reference.php` - **terms of use** (click YES, sets session flag)
7. resubmit processes → redirect to `/cache/<id>/` output page
8. fetch `Cross section.txt`

**Important notes**:
- No account/login needed. Terms-of-use must be acknowledged per session.
- Some queries produce an async "Please wait, we are preparing data..." page
  (`/data/output.php`) that redirects to `/cache/` after generation — the script
  polls until it appears.
- Ground-state species of a database are often **implicit** (database-wide,
  selected via the grouped checkbox). State-specific species use explicit labels:
  - `H2(p)`, `H2(s)` (Morgan)
  - `H(2S)`, `H2(v=1)` ... `H2(v=9)`, `H2(+)` (TRINITI)
- Use `--list-species --db MORGAN` to see available species IDs.
- Download returns **native LXCat format** (contains format documentation header +
  per-process blocks). This is NOT yet COMSOL format — convert afterwards.

## NIST Atomic Spectra Database

**URL**: physics.nist.gov/PhysRefData/ASD/

**Data available**:
- Energy levels for atoms and ions
- Spectral lines with wavelengths
- Transition probabilities
- Ground states and ionization energies

**Key uses**:
- Excitation energies for excited states
- Statistical weights (g = 2J+1)
- Ionization energies

## Literature Sources

Common references for rate coefficients:
- **Janev-Langer (1987)** - H2 plasma rate coefficients
- **AMJUEL/EIRENE** - Rate coefficient compilations
- **Phelps database** - Ion-neutral scattering data

## Data Search Strategy

1. **First**: Search LXCat for electron-impact cross-sections
2. **Second**: Search literature for heavy-particle rate coefficients
3. **Third**: Use NIST for energy levels and statistical weights

## Web Search Patterns

For electron-impact data:
- `{gas} electron impact cross section LXCat`
- `{gas} electron neutral scattering cross section`

For heavy-particle data:
- `{gas} ion neutral reaction rate coefficient`
- `{gas} radical recombination rate`
- `{species1} + {species2} reaction rate coefficient literature`
