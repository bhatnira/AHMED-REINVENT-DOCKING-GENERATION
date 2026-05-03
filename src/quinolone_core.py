"""
Quinolone Core Structure Definition and Analysis

Defines the quinolone core structure for scaffold-based generation in REINVENT.
Quinolones are a class of synthetic broad-spectrum antibacterial agents with a 
4-quinolone core structure (bicyclic aromatic ring system with ketone).

Reference: https://en.wikipedia.org/wiki/Quinolone
"""

# Quinolone core SMARTS patterns
# Pattern 1: Generic quinolone core (4-quinolone + carboxylic acid)
QUINOLONE_CORE_SMARTS_1 = "[#6]1:[#6]:[#6]:[#6]2:[#6](:[#6]:1):[#6](=[#8]):[#6]:[#6](:[#7]:2)"

# Pattern 2: More flexible quinolone core (allows various substituents)
QUINOLONE_CORE_SMARTS_2 = "[#6]1:[#6]:[#6]:[#6]2:[#6](:[#6]:1):[#6](=[#8]):[#6]:[#6]:[#7]:2"

# Pattern 3: Just the 4-quinolone ring system (6,5-bicyclic)
QUINOLONE_RING_SYSTEM = "c1ccc2c(c1)C(=O)C=CN2"

# Pattern 4: Fluoroquinolone core (includes fluorine requirement)
# This is the most common antibiotic quinolone type
FLUOROQUINOLONE_CORE = "[F]c1cc(c2c(c1)c(c[nH]2)C(=O)O)"

# List of example quinolone scaffolds from the training data
QUINOLONE_SCAFFOLDS = {
    "avarofloxacin": "O=C(C1=CN(C2CC2)C3=C(C=C(F)C(N4C/C(CCC4)=C(F)\\CN)=C3)C=C1)",
    "levofloxacin": "C[C@H]1COC2=C3N1C=C(C(=O)C3=CC(=C2N4CCN(CC4)C)F)C(=O)O",
    "moxifloxacin": "COC1=C2C(=CC(=C1N3C[C@@H]4CCCN[C@@H]4C3)F)C(=O)C(=C(N2)C)C(=O)O",
    "clinafloxacin": "C1CC1N2C=C(C(=O)C3=CC(=C(C(=C32)Cl)N4CCC(C4)N)F)C(=O)O",
    "sitafloxacin": "C1CC12CN(C[C@H]2N)C3=C(C=C4C(=C3Cl)N(C=C(C4=O)C(=O)O)[C@@H]5C[C@H]6[C@H]5O6)",
}

# Quinolone-like structures that can be generated
QUINOLONE_SUBSTRUCTURES = {
    "basic_ring": "c1ccc2c(c1)c(c[nH]2)=O",  # Basic 4-quinolone ring
    "fluorinated": "c1c(F)cc2c(c1)c(c[nH]2)=O",  # Fluorine at position 6
    "carboxylic_acid": "C(=O)O",  # Carboxylic acid substituent
    "cyclopropyl_amine": "C1CC1N",  # Cyclopropyl amine at position 1
    "piperidine": "C1CCNCC1",  # Piperidine ring
    "methyl": "C",  # Methyl group
}

# Common substituent positions in quinolones (by numbering)
# Position 1: usually has nitrogen-containing group (amine, alkylamino, cycloalkylamino)
# Position 3: carboxylic acid or ester
# Position 5: often unsubstituted or has small alkyl/aryl
# Position 6: frequently fluorine
# Position 7: various groups (methoxy, methyl, cyano, etc.)
# Position 8: often methoxy or hydroxyl

SUBSTITUENT_POSITIONS = {
    1: ["N", "NH", "N-alkyl", "N-cycloalkyl"],  # N-position
    3: ["COOH", "COOR"],  # Carboxylic acid/ester
    5: ["H", "alkyl", "aryl", "CN"],  # Various
    6: ["F", "H"],  # Often fluorine
    7: ["H", "OCH3", "CH3", "CN"],  # Various
    8: ["H", "OCH3", "OH"],  # Various
}

if __name__ == "__main__":
    from rdkit import Chem
    
    print("Quinolone Core Structures")
    print("="*80)
    
    print("\nScaffolds from training data:")
    for name, smiles in QUINOLONE_SCAFFOLDS.items():
        mol = Chem.MolFromSmiles(smiles)
        if mol:
            print(f"  {name:30s}: {Chem.MolToSmiles(mol)}")
        else:
            print(f"  {name:30s}: Invalid SMILES")
    
    print("\nCommon substructures:")
    for name, smarts in QUINOLONE_SUBSTRUCTURES.items():
        print(f"  {name:20s}: {smarts}")
    
    print("\nSubstituent positions and common groups")
    for pos, groups in SUBSTITUENT_POSITIONS.items():
        print(f"  Position {pos}: {', '.join(groups)}")
