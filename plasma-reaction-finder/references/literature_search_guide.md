# Literature Search Guide for Electron-Impact Cross Sections

When LXCat does not have data for a species, use the following resources to search for electron-impact cross-section data.

## Priority 1: NIST Databases

### NIST Electron-Impact Cross Section Database
- **URL**: https://physics.nist.gov/PhysRefData/Ionization/molTable.html
- **Content**: Total ionization cross sections for molecules
- **Format**: BEB (Binary-Encounter-Bethe) calculations
- **Species available**: SiH4, SiH3, SiH2, SiH, CH4, NH3, H2O, etc.
- **Usage**: Select molecule → Download cross-section data

### NIST Atomic Spectra Database
- **URL**: https://physics.nist.gov/PhysRefData/ASD/
- **Content**: Energy levels, transition rates, oscillator strengths
- **Usage**: For atoms (H, Si, etc.) - useful for excitation calculations

## Priority 2: Literature Search

### Web Search Keywords
- "{species} electron impact cross section"
- "{species} electron scattering cross section"
- "{species} electron momentum transfer cross section"
- "{species} ionization cross section experimental"
- "{species} electron collision data"

### Key Journals
- **Journal of Chemical Physics** (J. Chem. Phys.)
- **Physical Review A** (Phys. Rev. A)
- **Journal of Physics B** (J. Phys. B)
- **Plasma Sources Science and Technology** (Plasma Sources Sci. Technol.)
- **Chemical Physics Letters** (Chem. Phys. Lett.)

### Common Authors in Plasma Chemistry
- **Itikawa**: Comprehensive cross-section compilations
- **Morgan**: LXCat database contributor
- **Hayashi**: Electron scattering data
- **Biagi**: Magboltz database

## Priority 3: Compilations and Books

### Landolt-Börnstein
- **Volume**: "Atomic and Molecular Physics"
- **Content**: Extensive cross-section data compilations
- **Access**: University libraries, online via Springer

### "Electron-Molecule Scattering" by G. H. Wannier
- **Content**: Theoretical and experimental cross sections

### "Fundamentals of Plasma Physics" by J. A. Bittencourt
- **Content**: Cross-section data for common gases

## Priority 4: Theoretical Calculations

### When experimental data is unavailable:
- **BEB (Binary-Encounter-Bethe) model**: Good for ionization cross sections
- **R-matrix method**: Accurate for low-energy scattering
- **SCOP (Spherical Complex Optical Potential)**: Total cross sections

### Key References for BEB Calculations
- Kim, Y.-K., & Rudd, M. E. (1994). J. Chem. Phys. 100, 8843.
- Hwang, W., et al. (1996). J. Chem. Phys. 105, 3013.

## Search Workflow

1. **Start with NIST**: Check if BEB data is available
2. **Web search**: Use keywords above
3. **Search journal databases**: Google Scholar, Web of Science
4. **Check LXCat again**: Sometimes data is in different databases
5. **If no data found**: Use rate fit and note "no cross-section data found"

## Common Species Cross-Section Sources

| Species | Primary Source | Secondary Source |
|---------|---------------|------------------|
| H | LXCat (Biagi) | NIST ASD |
| H2 | LXCat (Morgan) | Itikawa (1978) |
| N2 | LXCat (Biagi) | Itikawa (2006) |
| O2 | LXCat (Morgan) | Itikawa (2009) |
| CH4 | LXCat (Morgan) | Itikawa (2000) |
| NH3 | LXCat (Morgan) | Itikawa (2000) |
| SiH4 | LXCat (Morgan) | Vinodkumar (2008) |
| SF6 | LXCat (Morgan) | Christophorou (1984) |
