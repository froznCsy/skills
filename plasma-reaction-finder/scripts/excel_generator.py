#!/usr/bin/env python3
"""Generate Excel output for plasma reactions."""
from typing import List, Dict


def save_excel(gas: str, electron_reactions: List[Dict], heavy_reactions: List[Dict], output_dir: str = '.'):
    """Save reactions to Excel file with two sheets.
    
    Args:
        gas: Gas formula (e.g., 'SiH4')
        electron_reactions: List of electron-impact reaction dictionaries
        heavy_reactions: List of heavy-particle reaction dictionaries
        output_dir: Output directory path
        
    Returns:
        Path to generated Excel file
    """
    import os
    from openpyxl import Workbook
    
    wb = Workbook()
    
    # Sheet 1: Electron-impact reactions
    ws1 = wb.active
    ws1.title = "Electron-impact reactions"
    ws1.append(["编号", "反应式", "反应类型", "能量阈值(eV)", "数据类型", "数据来源", "速率参数"])
    
    for i, rxn in enumerate(electron_reactions, 1):
        ws1.append([
            i,
            rxn.get('formula', ''),
            rxn.get('type', ''),
            rxn.get('threshold', 0),
            rxn.get('data_type', ''),
            rxn.get('source', ''),
            rxn.get('rate_params', '')
        ])
    
    # Sheet 2: Heavy-particle reactions
    ws2 = wb.create_sheet(title="Heavy-particle reactions")
    ws2.append(["编号", "反应式", "能量阈值(eV)", "数据类型", "数据来源", "速率参数"])
    
    for i, rxn in enumerate(heavy_reactions, 1):
        ws2.append([
            i,
            rxn.get('formula', ''),
            rxn.get('threshold', 0),
            rxn.get('data_type', ''),
            rxn.get('source', ''),
            rxn.get('rate_params', '')
        ])
    
    # Save file
    filepath = os.path.join(output_dir, f"{gas}_reactions.xlsx")
    wb.save(filepath)
    return filepath


if __name__ == "__main__":
    # Test
    test_electron = [
        {'formula': 'e+NH3=>e+NH3', 'type': 'ELASTIC', 'threshold': 0, 'data_type': 'cross_section', 'source': 'LXCat', 'rate_params': ''},
        {'formula': 'e+NH3=>e+NH3x_A', 'type': 'EXCITATION', 'threshold': 5.5, 'data_type': 'cross_section', 'source': 'LXCat', 'rate_params': ''},
    ]
    test_heavy = [
        {'formula': 'NH3+NH3=>NH4++NH2', 'threshold': 0, 'data_type': 'arrhenius', 'source': 'literature', 'rate_params': '1.2e-10, 0, 0'},
    ]
    
    filepath = save_excel('NH3', test_electron, test_heavy, '/tmp')
    print(f'Excel file saved to: {filepath}')
