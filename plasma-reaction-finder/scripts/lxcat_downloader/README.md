# lxcat_downloader

Playwright-based downloader for LXCat (www.lxcat.net) cross-section data.

> **IMPORTANT**: Read `references/lxcat_download_guide.md` (in the skill root's
> `references/` directory) for the full methodology, wizard structure, and
> lessons learned. This README is a quick reference.

## Requirements (once)

```bash
cd scripts/lxcat_downloader
npm install playwright
npx playwright install chromium
```

## Usage

```bash
node lxcat_download.js --db MORGAN --species SiH4 [--out DIR]
node lxcat_download.js --list-dbs
node lxcat_download.js --list-species --db MORGAN
```

### Options

| Option | Description |
|---|---|
| `--db` | Database key. See `DB_IDS` map or use `--list-dbs`. Common: `MORGAN`, `IST-LISBON`/`ITM`, `TRINITI`, `PHELPS` |
| `--species` | Species name (e.g. `SiH4`). For single-token species labels. |
| `--out` | Output directory (default: `assets/lxcat_raw`) |

## How it works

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
to COMSOL format. Use `convert_to_comsol.py` for conversion.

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
- The `--species` matcher tries exact label match first, then falls back to
  single-token label match on the species list.
