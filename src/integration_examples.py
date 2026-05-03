#!/usr/bin/env python3
"""
Complete REINVENT + Schrödinger Docking Integration Example

This example demonstrates the complete workflow:
1. Verify Schrödinger setup
2. Score quinolone training data
3. Create REINVENT scoring configuration
4. Run transfer learning on quinolone data
5. Run RL with docking-based rewards
6. Generate and analyze results

Run this script to walk through the entire process.
"""

import json
import sys
from pathlib import Path
from schrodinger_glide_scorer import SchrodingerGlideDockingScorer
from schrodinger_docking_component import SchrodingerDockingComponent


def print_section(title):
    """Print section header."""
    print(f"\n{'='*80}")
    print(f"  {title}")
    print(f"{'='*80}\n")


def example_1_basic_scoring():
    """Example 1: Basic scoring of single molecules."""
    print_section("EXAMPLE 1: Basic Scoring")
    
    print("Creating scorer with pre-computed grid...")
    scorer = SchrodingerGlideDockingScorer(
        grid_zip="/home/nbhatta1/Documents/ahmed-gen-dockingScore/grid-H-removed_2/grid-H-removed_2.zip"
    )
    
    # Sample quinolones
    test_smiles = [
        "O=C(O)c1c(N2CCNCC2)c(F)cc2c1c(c(F)cc2F)N(C)C(=O)C",  # Gemifloxacin
        "CCN1CCN(c2c(F)cc3c(c2F)c(c(F)cc3F)C(=O)O)CC1",       # Levofloxacin
    ]
    
    print(f"Scoring {len(test_smiles)} quinolones...\n")
    
    scores = scorer.score(test_smiles)
    
    print("\nRESULTS:")
    for smiles, score in zip(test_smiles, scores):
        print(f"  {smiles[:50]}... -> {score:.4f}")
    
    return scorer


def example_2_component_interface():
    """Example 2: Using REINVENT component interface."""
    print_section("EXAMPLE 2: REINVENT Component Interface")
    
    print("Creating component for REINVENT integration...")
    component = SchrodingerDockingComponent({
        'grid_zip': '/home/nbhatta1/Documents/ahmed-gen-dockingScore/grid-H-removed_2/grid-H-removed_2.zip',
        'precision': 'SP'
    })
    
    test_smiles = ['CCO', 'CC(C)O', 'c1ccccc1']
    
    print(f"Scoring {len(test_smiles)} test molecules...\n")
    
    result = component.score(test_smiles)
    
    print("SCORES:")
    for smiles, score in result['scores_dict'].items():
        print(f"  {smiles:20s} -> {score:.4f}")
    
    print(f"\nMETADATA:")
    print(f"  Mean score: {result['metadata']['mean_score']:.4f}")
    print(f"  Max score:  {result['metadata']['max_score']:.4f}")
    print(f"  Min score:  {result['metadata']['min_score']:.4f}")


def example_3_batch_processing():
    """Example 3: Batch processing from file."""
    print_section("EXAMPLE 3: Batch Processing")
    
    # Create sample input file
    input_file = "example_smiles.txt"
    smiles_list = [
        "CCO",
        "CC(C)O",
        "c1ccccc1",
        "C1CCCCC1",
    ]
    
    with open(input_file, 'w') as f:
        for smiles in smiles_list:
            f.write(f"{smiles}\n")
    
    print(f"Created input file: {input_file}")
    print(f"Processing {len(smiles_list)} SMILES...\n")
    
    component = SchrodingerDockingComponent({
        'grid_zip': '/home/nbhatta1/Documents/ahmed-gen-dockingScore/grid-H-removed_2/grid-H-removed_2.zip'
    })
    
    result = component.score(smiles_list)
    
    print("RESULTS:")
    for smiles, score in zip(smiles_list, result['scores']):
        print(f"  {smiles:20s} -> {score:.4f}")
    
    # Save results
    output_file = "example_scores.json"
    with open(output_file, 'w') as f:
        json.dump(result['scores_dict'], f, indent=2)
    
    print(f"\nResults saved to: {output_file}")


def example_4_reinforcement_learning_config():
    """Example 4: Create REINVENT RL configuration."""
    print_section("EXAMPLE 4: REINVENT Configuration")
    
    print("Creating scoring configuration for REINVENT...\n")
    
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
    
    # Save as JSON
    config_file = "scoring_schrodinger.json"
    with open(config_file, 'w') as f:
        json.dump(scoring_config, f, indent=2)
    
    print(f"Scoring configuration saved to: {config_file}")
    print("\nConfiguration contents:")
    print(json.dumps(scoring_config, indent=2))
    
    # RL configuration
    rl_config = {
        "reinforcement_learning": {
            "model_type": "mol2mol",
            "input_model_path": "transfer_learned_quinolone_model.pt",
            "scoring_function": config_file,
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
    
    print(f"\nRL configuration saved to: {rl_file}")


def example_5_quinolone_data():
    """Example 5: Working with quinolone training data."""
    print_section("EXAMPLE 5: Quinolone Training Data")
    
    data_file = "quinolones_training_data.csv"
    
    if Path(data_file).exists():
        print(f"Loading quinolone training data from: {data_file}\n")
        
        with open(data_file) as f:
            lines = f.readlines()
        
        print(f"Total compounds: {len(lines) - 1}")  # Exclude header
        
        # Parse header
        header = lines[0].strip().split(',')
        print(f"Columns: {', '.join(header)}\n")
        
        # Show first 5
        print("First 5 compounds:")
        for line in lines[1:6]:
            parts = line.strip().split(',')
            smiles = parts[0]
            mic90 = parts[1] if len(parts) > 1 else "N/A"
            print(f"  {smiles[:50]:<50s} | MIC90: {mic90}")
        
        # Score quinolones
        print("\nScoring quinolones with Schrödinger docking...\n")
        
        component = SchrodingerDockingComponent({
            'grid_zip': '/home/nbhatta1/Documents/ahmed-gen-dockingScore/grid-H-removed_2/grid-H-removed_2.zip'
        })
        
        smiles_list = [lines[i].strip().split(',')[0] for i in range(1, min(4, len(lines)))]
        scores = component.score(smiles_list)
        
        print("Docking Scores:")
        for smiles, score in zip(smiles_list, scores):
            print(f"  {smiles[:50]:<50s} -> {score:.4f}")
    
    else:
        print(f"Data file not found: {data_file}")


def example_6_complete_workflow():
    """Example 6: Complete workflow summary."""
    print_section("EXAMPLE 6: Complete Workflow Summary")
    
    workflow = """
STEP 1: TRANSFER LEARNING
  Input: quinolones_training_data.csv (16 compounds)
  Base Model: reinvent/models/mol2mol_generic.pt
  Command:
    python reinvent/Reinvent.py \\
      --mode transfer_learning \\
      --input_smiles quinolones_training_data.csv \\
      --input_model reinvent/models/mol2mol_generic.pt \\
      --output_model transfer_learned_quinolone.pt \\
      --epochs 10
  Output: transfer_learned_quinolone.pt

STEP 2: REINFORCEMENT LEARNING WITH DOCKING
  Input: transfer_learned_quinolone.pt
  Scoring: scoring_schrodinger.json (docking-based rewards)
  Command:
    python reinvent/Reinvent.py \\
      --mode reinforcement_learning \\
      --input_model transfer_learned_quinolone.pt \\
      --scoring_file scoring_schrodinger.json \\
      --num_steps 100 \\
      --batch_size 32 \\
      --learning_rate 0.001
  Output: refined_quinolone_model.pt

STEP 3: GENERATE NEW COMPOUNDS
  Input: refined_quinolone_model.pt
  Command:
    python workflow.py generate \\
      --model refined_quinolone_model.pt \\
      --num-compounds 100 \\
      --output generated_smiles.txt
  Output: generated_smiles.txt (100 new molecules)

STEP 4: SCORE GENERATED COMPOUNDS
  Input: generated_smiles.txt
  Command:
    python test_schrodinger_integration.py --input generated_smiles.txt
  Output: docking_scores.json

STEP 5: VISUALIZE RESULTS
  Input: docking_scores.json
  Command:
    python generate_structures_excel.py \\
      --smiles-file generated_smiles.txt \\
      --docking-scores docking_scores.json \\
      --output generated_quinolones_sorted.xlsx
  Output: generated_quinolones_sorted.xlsx (structures + scores)
"""
    
    print(workflow)
    
    steps = [
        ("Transfer Learning", "Fine-tune Mol2Mol on quinolone scaffold"),
        ("Reinforcement Learning", "Optimize with Schrödinger docking rewards"),
        ("Generation", "Generate novel compounds using refined model"),
        ("Scoring", "Dock generated compounds and score"),
        ("Visualization", "Create Excel with structures and scores"),
    ]
    
    print("\nQUICK REFERENCE:")
    for i, (step, desc) in enumerate(steps, 1):
        print(f"  {i}. {step:<25s} - {desc}")


def main():
    """Run all examples."""
    print("\n" + "="*80)
    print("  REINVENT + SCHRÖDINGER DOCKING - COMPLETE INTEGRATION EXAMPLES")
    print("="*80)
    
    try:
        # Example 1: Basic scoring
        example_1_basic_scoring()
        
        # Example 2: Component interface
        example_2_component_interface()
        
        # Example 3: Batch processing
        example_3_batch_processing()
        
        # Example 4: Configuration
        example_4_reinforcement_learning_config()
        
        # Example 5: Quinolone data
        example_5_quinolone_data()
        
        # Example 6: Complete workflow
        example_6_complete_workflow()
        
        print_section("SETUP COMPLETE")
        
        print("✓ All examples completed successfully!")
        print("""
Next Steps:
1. Review the generated configuration files
2. Run: python verify_schrodinger_setup.py
3. Run: python test_schrodinger_integration.py
4. Begin transfer learning with quinolone data
5. Launch RL with docking-based rewards

For detailed information, see:
- SCHRODINGER_README.md
- SCHRODINGER_INTEGRATION_GUIDE.md
""")
        
        return 0
    
    except Exception as e:
        print(f"\n✗ Error: {str(e)}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
