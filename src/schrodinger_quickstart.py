#!/usr/bin/env python3
"""
Quick Start: Schrödinger Integration Verification

This script demonstrates:
1. Loading the integration modules
2. Creating configurations
3. Preparing input files
4. Creating REINVENT scoring configuration

This is a QUICK demo - for actual docking, use test_schrodinger_integration.py
"""

import json
from pathlib import Path


def demo_1_module_imports():
    """Demo 1: Import and verify modules."""
    print("\n" + "="*80)
    print("  DEMO 1: Module Imports and Verification")
    print("="*80 + "\n")
    
    try:
        from schrodinger_glide_scorer import SchrodingerGlideDockingScorer, SchrodingerConfig
        print("✓ schrodinger_glide_scorer imported successfully")
        print(f"  - SchrodingerGlideDockingScorer class loaded")
        print(f"  - SchrodingerConfig class loaded")
    except ImportError as e:
        print(f"✗ Failed to import: {e}")
        return False
    
    try:
        from schrodinger_docking_component import SchrodingerDockingComponent
        print("✓ schrodinger_docking_component imported successfully")
        print(f"  - SchrodingerDockingComponent class loaded")
    except ImportError as e:
        print(f"✗ Failed to import: {e}")
        return False
    
    return True


def demo_2_verify_configuration():
    """Demo 2: Verify configuration files."""
    print("\n" + "="*80)
    print("  DEMO 2: Configuration Verification")
    print("="*80 + "\n")
    
    # Check Schrödinger config
    config_file = Path(__file__).parent.parent / "configs" / "schrodinger_config.json"
    if config_file.exists():
        with open(config_file) as f:
            config = json.load(f)
        
        print(f"✓ Configuration file found: {config_file}")
        print(f"\n  Schrödinger Path: {config['schrodinger']['path']}")
        print(f"  Grid File: {config['grid']['path']}")
        print(f"  Precision: {config['schrodinger']['precision']}")
        
        # Verify paths exist
        try:
            import os
            sch_path = Path(config['schrodinger']['path'])
            grid_path = Path(config['grid']['path'])
            
            sch_ok = sch_path.exists()
            grid_ok = grid_path.exists()
            
            print(f"\n  Schrödinger exists: {'✓ YES' if sch_ok else '✗ NO'}")
            print(f"  Grid file exists: {'✓ YES' if grid_ok else '✗ NO'}")
            
            return sch_ok and grid_ok
        
        except Exception as e:
            print(f"✗ Error: {e}")
            return False
    else:
        print(f"✗ Configuration not found: {config_file}")
        return False


def demo_3_data_files():
    """Demo 3: Check data files."""
    print("\n" + "="*80)
    print("  DEMO 3: Training Data Files")
    print("="*80 + "\n")
    
    data_file = Path(__file__).parent.parent / "data" / "quinolones_training_data.csv"
    
    if data_file.exists():
        with open(data_file) as f:
            lines = f.readlines()
        
        print(f"✓ Training data file found: {data_file}")
        print(f"  Total compounds: {len(lines) - 1}")
        
        # Show sample
        if len(lines) > 1:
            print(f"\n  Sample compounds:")
            for line in lines[1:min(4, len(lines))]:
                parts = line.strip().split(',')
                smiles = parts[0]
                print(f"    - {smiles[:50]}")
        
        return True
    else:
        print(f"✗ Data file not found: {data_file}")
        return False


def demo_4_create_configurations():
    """Demo 4: Create REINVENT configurations."""
    print("\n" + "="*80)
    print("  DEMO 4: Create REINVENT Configurations")
    print("="*80 + "\n")
    
    # Scoring configuration
    scoring_config = {
        "name": "Schrödinger Glide Docking",
        "components": [
            {
                "name": "SchrodingerGlideDocking",
                "weight": 1.0,
                "parameters": {
                    "grid_zip": "/home/nbhatta1/Documents/ahmed-gen-dockingScore/grid-H-removed_2/grid-H-removed_2.zip",
                    "schrodinger_path": "/opt/schrodinger/schrodinger2026-1",
                    "precision": "SP",
                    "log_file": "logs/docking.log"
                }
            }
        ]
    }
    
    scoring_file = Path(__file__).parent.parent / "configs" / "scoring_schrodinger_config.json"
    with open(scoring_file, 'w') as f:
        json.dump(scoring_config, f, indent=2)
    
    print(f"✓ Created scoring configuration: {scoring_file}")
    print(f"\n  Configuration:")
    print(f"    Name: {scoring_config['name']}")
    print(f"    Component: {scoring_config['components'][0]['name']}")
    print(f"    Weight: {scoring_config['components'][0]['weight']}")
    print(f"    Precision: {scoring_config['components'][0]['parameters']['precision']}")
    
    # Transfer learning configuration
    transfer_config = {
        "transfer_learning": {
            "input_model_path": "reinvent/models/mol2mol_generic.pt",
            "input_smiles_path": str(Path(__file__).parent.parent / "data" / "quinolones_training_data.csv"),
            "output_model_path": "transfer_learned_quinolone.pt",
            "parameters": {
                "epochs": 10,
                "learning_rate": 0.0005,
                "batch_size": 32
            }
        }
    }
    
    transfer_file = str(Path(__file__).parent.parent / "configs" / "mol2mol_quinolone_transfer.json")
    with open(transfer_file, 'w') as f:
        json.dump(transfer_config, f, indent=2)
    
    print(f"\n✓ Created transfer learning config: {transfer_file}")
    print(f"  Input: quinolones_training_data.csv (16 compounds)")
    print(f"  Output: transfer_learned_quinolone.pt")
    print(f"  Epochs: 10")
    
    # RL configuration
    rl_config = {
        "reinforcement_learning": {
            "input_model_path": "transfer_learned_quinolone.pt",
            "scoring_config": scoring_file,
            "parameters": {
                "num_steps": 100,
                "batch_size": 32,
                "learning_rate": 0.001,
                "sigma": 60
            }
        }
    }
    
    rl_file = "mol2mol_quinolone_RL.json"
    with open(rl_file, 'w') as f:
        json.dump(rl_config, f, indent=2)
    
    print(f"\n✓ Created RL configuration: {rl_file}")
    print(f"  Model: transfer_learned_quinolone.pt")
    print(f"  Scoring: {scoring_file}")
    print(f"  Steps: 100")
    
    return True


def demo_5_workflow_instructions():
    """Demo 5: Show workflow instructions."""
    print("\n" + "="*80)
    print("  DEMO 5: Complete Workflow Instructions")
    print("="*80 + "\n")
    
    workflow = """
STEP 1: VERIFY SETUP
  Command: python verify_schrodinger_setup.py
  Expected: "✓ ALL CHECKS PASSED"

STEP 2: TEST INTEGRATION
  Command: python test_schrodinger_integration.py
  Expected: "✓ Schrödinger integration test PASSED"
           Scores for 4 quinolones printed

STEP 3: TRANSFER LEARNING
  Train Mol2Mol on quinolone scaffold:
  
  python reinvent/Reinvent.py \\
    --mode transfer_learning \\
    --input_smiles quinolones_training_data.csv \\
    --input_model reinvent/models/mol2mol_generic.pt \\
    --output_model transfer_learned_quinolone.pt \\
    --epochs 10
  
  Output: transfer_learned_quinolone.pt

STEP 4: REINFORCEMENT LEARNING
  Fine-tune with Schrödinger docking rewards:
  
  python reinvent/Reinvent.py \\
    --mode reinforcement_learning \\
    --input_model transfer_learned_quinolone.pt \\
    --scoring_file scoring_schrodinger_config.json \\
    --num_steps 100 \\
    --batch_size 32
  
  Output: reinforced_quinolone_model.pt

STEP 5: GENERATE NEW COMPOUNDS
  Generate with refined model:
  
  python workflow.py generate \\
    --model reinforced_quinolone_model.pt \\
    --num-compounds 100 \\
    --output generated_compounds.txt
  
  Output: generated_compounds.txt (100 SMILES)

STEP 6: SCORE AND VISUALIZE
  Create Excel with structures and docking scores:
  
  python schrodinger_glide_scorer.py \\
    --grid /path/to/grid.zip \\
    --input generated_compounds.txt \\
    --output docking_scores.json
  
  python generate_structures_excel.py \\
    --smiles-file generated_compounds.txt \\
    --docking-scores docking_scores.json \\
    --output generated_quinolones_docked.xlsx
  
  Output: generated_quinolones_docked.xlsx

KEY FILES CREATED:
  ✓ scoring_schrodinger_config.json - Scoring component config
  ✓ mol2mol_quinolone_transfer.json - Transfer learning config
  ✓ mol2mol_quinolone_RL.json - RL training config
  ✓ schrodinger_config.json - System configuration
  
REFERENCE FILES:
  ✓ SCHRODINGER_README.md - Complete documentation
  ✓ SCHRODINGER_INTEGRATION_GUIDE.md - Detailed guide
  ✓ verify_schrodinger_setup.py - Setup verification
  ✓ test_schrodinger_integration.py - Integration test
"""
    
    print(workflow)
    return True


def main():
    """Run all demos."""
    print("\n" + "╔" + "="*78 + "╗")
    print("║" + " "*78 + "║")
    print("║" + "  SCHRÖDINGER + GLIDE INTEGRATION - QUICK START".center(78) + "║")
    print("║" + " "*78 + "║")
    print("╚" + "="*78 + "╝")
    
    results = []
    
    # Run demos
    results.append(("Module Imports", demo_1_module_imports()))
    results.append(("Configuration", demo_2_verify_configuration()))
    results.append(("Data Files", demo_3_data_files()))
    results.append(("Create Configs", demo_4_create_configurations()))
    results.append(("Workflow", demo_5_workflow_instructions()))
    
    # Summary
    print("\n" + "="*80)
    print("  SUMMARY")
    print("="*80 + "\n")
    
    for name, passed in results:
        status = "✓ OK" if passed else "✗ FAILED"
        print(f"  {status}: {name}")
    
    all_ok = all(p for _, p in results)
    
    print("\n" + "="*80)
    if all_ok:
        print("  ✓ ALL DEMOS COMPLETED SUCCESSFULLY!")
        print("\n  Next Steps:")
        print("    1. python verify_schrodinger_setup.py")
        print("    2. python test_schrodinger_integration.py")
        print("    3. Follow the workflow instructions above")
    else:
        print("  ✗ Some demos did not complete")
    print("="*80 + "\n")
    
    return 0 if all_ok else 1


if __name__ == "__main__":
    import sys
    sys.exit(main())
