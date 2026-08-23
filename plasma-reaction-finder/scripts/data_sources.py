#!/usr/bin/env python3
"""Curated registry of plasma-chemistry data sources (electron-impact,
heavy-particle, surface, bibliographic).

Populated from a web-wide survey on 2026-08-23. Use as a reference during
Phase 2 data collection: consult the relevant sources for each reaction kind
instead of relying only on LXCat + NIST.

Access levels:
  automated  - a downloader / API exists (e.g. LXCat Playwright script)
  web        - human browses a web form / UI and downloads
  member     - requires account / license (e.g. Quantemol QDB)
  reference  - static publication, cite only
"""

PLASMA_DATABASES = {
    # ---------------- ELECTRON IMPACT ----------------
    "LXCat": {
        "category": "electron",
        "url": "https://lxcat.net/",
        "access": "automated",
        "covers": "electron-scattering cross sections + swarm/transport parameters",
        "notes": "Umbrella for many contributor sets: Biagi, Bordage, BSR, CCC, "
                 "Hayashi, Itikawa, Morgan, Phelps, SIGLO, TRINITI, Christophorou, "
                 "COP, Flinders, NGFSRDW, Quantemol, UBC, Dutton, ETHZ, IST-Lisbon, "
                 "LAPLACE, UNAM, Viehland. Native .txt download. Playwright script in "
                 "scripts/lxcat_downloader/.",
    },
    "IAEA CollisionDB": {
        "category": "electron",
        "url": "https://db-amdis.org/collisiondb/",
        "access": "web",
        "covers": "curated published plasma collisional + plasma-surface datasets",
        "notes": "Maintained by IAEA Atomic & Molecular Data Unit. Good for "
                 "cross-checking / filling gaps when LXCat lacks a species.",
    },
    "NIFS AMDIS/MOL": {
        "category": "electron",
        "url": "https://dbshino.nifs.ac.jp/",
        "access": "web",
        "covers": "electron-impact ionization/excitation/dissociation cross sections "
                  "and rate coefficients; molecular collision processes (MOL)",
        "notes": "Japan NIFS. AMDIS (atomic/molecular collisions), CHART (heavy "
                 "particle), MOL (molecular), SPUTY (sputtering), BACKS (backscatter).",
    },
    "ESCS (UMK)": {
        "category": "electron",
        "url": "http://dydaktyka.fizyka.umk.pl/ESCS/index.html",
        "access": "web",
        "covers": "electron-atom and electron-molecule scattering cross sections",
        "notes": "Nicolaus Copernicus Univ. (Torun). Useful for atomic/molecular "
                 "electron scattering cross-checks.",
    },
    "IDEADB (Innsbruck)": {
        "category": "electron",
        "url": "http://ideadb.uibk.ac.at/",
        "access": "web",
        "covers": "dissociative electron attachment (DEA) cross sections",
        "notes": "Specialized DEA database. Use when LXCat lacks attachment data "
                 "for electronegative molecules.",
    },
    "OpenADAS": {
        "category": "electron",
        "url": "https://open.adas.ac.uk/",
        "access": "web",
        "covers": "atomic (fusion) collision cross sections + rate coefficients "
                  "(electron/ion impact, excitation, ionization, recombination)",
        "notes": "ADAS project core data. Heavier on atomic species; good for "
                 "fragment atoms/ions (H, C, N, O, Si...) electron-impact data.",
    },
    "NIST ASD / BEB": {
        "category": "electron",
        "url": "https://physics.nist.gov/PhysRefData/Ionization/molTable.html",
        "access": "web",
        "covers": "atomic energy levels, electron-impact ionization (BEB) cross sections",
        "notes": "Already integrated. Primary fallback when LXCat has no data.",
    },
    "TOPbase (via VAMDC)": {
        "category": "electron",
        "url": "https://vamdc.org/",
        "access": "web",
        "covers": "atomic photoionization / opacity / electron-impact data",
        "notes": "Opacity Project. Accessed through the VAMDC portal. Astrophysics-"
                 "oriented but useful for atomic electron-impact ionization.",
    },
    "KAERI PEARL": {
        "category": "electron",
        "url": "http://pearl.kaeri.re.kr/pearl/",
        "access": "web",
        "covers": "photoionization / electron-impact ionization / dielectronic "
                  "recombination cross sections & rate coeffs",
        "notes": "Korea Atomic Energy Research Institute. Fusion/atomic focus.",
    },
    # ---------------- HEAVY PARTICLE ----------------
    "VAMDC / BASECOL": {
        "category": "heavy",
        "url": "https://basecol.vamdc.eu/",
        "access": "web",
        "covers": "state-to-state ro-vibrational collisional excitation rate "
                  "coefficients (molecule-He/H2/electron, 1-3000 K)",
        "notes": "Virtual Atomic & Molecular Data Centre. BASECOL is the "
                 "ro-vibrational collisional rate-coefficient node. REST API + "
                 "SPECTCOL tool. Excellent for heavy-particle excitation rates.",
    },
    "KIDA": {
        "category": "heavy",
        "url": "https://kida.astrochem-tools.org/",
        "access": "web",
        "covers": "gas-phase + grain-surface reaction rate coefficients "
                  "(ion-molecule, neutral-neutral, radiative/dissociative recombination)",
        "notes": "Kinetic Database for Astrochemistry. Downloadable reaction "
                 "networks (kida.uva.*). Rich source of heavy-particle rate coeffs "
                 "for H/C/N/O/Si chemistry.",
    },
    "UMIST (UDfA, Rate12)": {
        "category": "heavy",
        "url": "https://umistdatabase.uk/database",
        "access": "web",
        "covers": "gas-phase astrochemistry rate coefficients (Rate12 network)",
        "notes": "UMIST Database for Astrochemistry. Rate12: ~6000+ gas-phase "
                 "reactions. Older mirror: udfa.ajmarkwick.net.",
    },
    "LAMDA": {
        "category": "heavy",
        "url": "https://home.strw.leidenuniv.nl/~moldata/",
        "access": "web",
        "covers": "energy levels, Einstein A, collisional rate coeffs (astrophysics)",
        "notes": "Leiden Atomic & Molecular Database. Reference use for "
                 "heavy-particle collisional excitation only.",
    },
    "NIFS CHART / IAEA ALADDIN (heavy)": {
        "category": "heavy",
        "url": "https://dbshino.nifs.ac.jp/",
        "access": "web",
        "covers": "heavy-particle collision cross sections (CHART) and evaluated "
                  "atomic/molecular/PSI data (ALADDIN)",
        "notes": "CHART = heavy-particle collisions; ALADDIN = IAEA evaluated data.",
    },
    "NIST Kinetics": {
        "category": "heavy",
        "url": "https://kinetics.nist.gov/kinetics/index.jsp",
        "access": "web",
        "covers": "neutral gas-phase reaction rate constants (bimolecular / "
                  "termolecular), Arrhenius parameters, thermodynamic data",
        "notes": "NIST Chemical Kinetics Database. NEUTRALS, not electron-impact; "
                 "good for heavy-particle neutral-neutral reactions "
                 "(disproportionation, recombination, termolecular) that LXCat / "
                 "KIDA / UMIST may under-cover. Distinct from NIST ASD (atomic "
                 "spectra) and NIST BEB (ionization cross sections).",
    },
    # ---------------- SURFACE / PSI ----------------
    "IAEA PSIDB": {
        "category": "surface",
        "url": "http://db-amdis.org/pwidb/",
        "access": "web",
        "covers": "plasma-surface interaction data: sputtering yields, reflection "
                  "coefficients, ranges, sticking/erosion for solids",
        "notes": "IAEA Plasma-Surface Interaction Database. Use for surface "
                 "reaction rate / sticking / sputter parameters in deposition/etch.",
    },
    "IAEA ALADDIN (PSI)": {
        "category": "surface",
        "url": "https://www-amdis.iaea.org/ALADDIN",
        "access": "web",
        "covers": "particle-surface interaction data (reflection, sputtering, "
                  "chemical sputtering, RES)",
        "notes": "IAEA evaluated PSI data interface.",
    },
    "Data Compendium for PSI (Langley 1984)": {
        "category": "surface",
        "url": "https://inis.iaea.org/records/zvxqp-w0195",
        "access": "reference",
        "covers": "recommended PSI data (reflection, trapping, sputtering, secondary "
                  "emission) for H/He/C/O on metals & C/TiC",
        "notes": "Static IAEA compendium (IPP Garching). Cite as reference for "
                 "surface parameters.",
    },
    # ---------------- COMMERCIAL (validated) ----------------
    "Quantemol QDB": {
        "category": "electron+heavy+surface",
        "url": "https://quantemol.com/qdb/",
        "access": "member",
        "covers": "validated plasma chemistries: electron scattering, heavy-particle "
                  "collisions, surface chemistry; pre-assembled sets; exports to "
                  "COMSOL / STAR-CCM+ / CHEMKIN / HPEM / VizGlow",
        "notes": "Commercial, validated. Membership + API (Q-VT). Use when open "
                 "sources are insufficient; respect licensing.",
    },
    # ---------------- THERMOPHYSICAL PROPERTIES ----------------
    "XJTU Gas Discharge DB": {
        "category": "properties",
        "url": "http://plasma-data.net/index",
        "access": "web",
        "covers": "thermal-plasma thermodynamic properties + transport coefficients "
                  "(composition, enthalpy, entropy, viscosity, thermal/electrical "
                  "conductivity, diffusion) for many gases",
        "notes": "Xi'an Jiaotong Univ. (电气工程学院). Complements reaction-rate "
                 "sources with thermophysical data for 0-D / fluid plasma models.",
    },
    # ---------------- BIBLIOGRAPHIC / META ----------------
    "IAEA AMBDAS": {
        "category": "bibliographic",
        "url": "https://www-amdis.iaea.org/AMBDAS",
        "access": "web",
        "covers": "molecular spectral-line / energy-level reference + bibliographic "
                  "entries (>47k) on atomic/molecular & PSI data",
        "notes": "Use for molecular spectral-line / energy-level lookups and to "
                 "search by process/reactants before deep-diving a species.",
    },
    "IAEA GENIE": {
        "category": "bibliographic",
        "url": "https://www-amdis.iaea.org/GENIE/",
        "access": "web",
        "covers": "common query interface across multiple A+M databases",
        "notes": "Meta-search engine for atomic data (structure, spectroscopy, "
                 "electron-atom collisions).",
    },
    "VAMDC portal": {
        "category": "bibliographic",
        "url": "https://vamdc.org/",
        "access": "web",
        "covers": "unified access to many A+M databases (BASECOL, KIDA, ...)",
        "notes": "Single entry point to the VAMDC consortium databases.",
    },
}

# Explicitly NOT plasma-chemistry reaction databases (avoid wasting search time)
EXCLUDED = {
    "KAPPA": "CHIANTI-based kappa-distribution astrophysical spectral-synthesis "
             "package; not a plasma reaction/chemistry database.",
    "LAMDA (as primary)": "Astrophysics-only; heavy-particle collisional data is "
                          "limited to a few species. Reference only.",
}


def list_databases(category=None):
    """Return list of (name, info) for a category or all."""
    items = [(k, v) for k, v in PLASMA_DATABASES.items()]
    if category:
        items = [(k, v) for k, v in items if category in v["category"]]
    return items


def recommended_sources(kind):
    """Return ordered database names recommended for a reaction kind.

    kind in {'electron', 'heavy', 'surface', 'any'}
    """
    mapping = {
        'electron': ['LXCat', 'NIST ASD / BEB', 'IAEA CollisionDB',
                     'NIFS AMDIS/MOL', 'ESCS (UMK)', 'IDEADB (Innsbruck)',
                     'OpenADAS', 'TOPbase (via VAMDC)', 'KAERI PEARL', 'Quantemol QDB'],
        'heavy': ['VAMDC / BASECOL', 'KIDA', 'UMIST (UDfA, Rate12)',
                  'NIST Kinetics', 'NIFS CHART / IAEA ALADDIN (heavy)',
                  'LAMDA', 'Quantemol QDB'],
        'surface': ['IAEA PSIDB', 'IAEA ALADDIN (PSI)',
                    'Data Compendium for PSI (Langley 1984)', 'Quantemol QDB'],
    }
    if kind == 'any':
        return list(PLASMA_DATABASES.keys())
    return mapping.get(kind, [])


if __name__ == "__main__":
    import sys
    cat = sys.argv[1] if len(sys.argv) > 1 else None
    for name, info in list_databases(cat):
        print(f"[{info['category']}] {name}: {info['url']} ({info['access']})")
