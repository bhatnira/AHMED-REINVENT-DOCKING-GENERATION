#!/usr/bin/env python3
"""
Example usage of the Glide Docking Scorer with REINVENT integration.

This script demonstrates:
1. Basic usage of the GlideDockingScorer
2. Batch processing of SMILES
3. Caching and result saving
4. Integration with REINVENT custom scoring
"""

import os
import sys
import json
import logging
import argparse
import pandas as pd
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from glide_docking_scorer import GlideDockingScorer, GlideConfig
from glide_docking_component import GlideDockingComponent


def example_1_basic_scoring():
    """Example 1: Basic scoring of a few SMILES."""
    print("\n" + "="*80)
    print("Example 1: Basic Scoring of SMILES")
    print("="*80)
    
    # Configuration
    grid_zip = "/home/nbhatta1/Documents/ahmed-gen-dockingScore/grid-H-removed_2/grid-H-removed_2.zip"
    
    # Create config and scorer
    config = GlideConfig(
        grid_zip=grid_zip,
        precision="SP",
        timeout=300,
    )
    
    scorer = GlideDockingScorer(config, log_file="example1.log")
    
    # Score some quinolones
    test_smiles = [
        "C[C@H]1COC2=C3N1C=C(C(=O)C3=CC(=C2N4CCN(CC4)C)F)C(=O)O",  # Levofloxacin
        "COC1=C2C(=CC(=C1N3C[C@@H]4CCCN[C@@H]4C3)F)C(=O)C(=C(N2)C)C(=O)O",  # Moxifloxacin
    ]
    
    scores = scorer.score(test_smiles)
    
    print("\nResults:")
    for smiles, score in zip(test_smiles, scores):
        print(f"  SMILES: {smiles[:60]}...")
        print(f"  Reward: {score:.4f}\n")


def example_2_batch_processing():
    """Example 2: Batch processing from CSV file."""
    print("\n" + "="*80)
    print("Example 2: Batch Processing from CSV")
    print("="*80)
    
    # Load data
    csv_file = "quinolones_training_data.csv"
    if not os.path.exists(csv_file):
        print(f"File {csv_file} not found. Skipping this example.")
        return
    
    df = pd.read_csv(csv_file)
    smiles_list = df['SMILES'].tolist()[:3]  # Use first 3 for demo
    
    # Score
    grid_zip = "/home/nbhatta1/Documents/ahmed-gen-dockingScore/grid-H-removed_2/grid-H-removed_2.zip"
    config = GlideConfig(grid_zip=grid_zip, precision="SP")
    scorer = GlideDockingScorer(config, log_file="example2.log")
    
    scores = scorer.score(smiles_list)
    
    # Save results
    results_df = pd.DataFrame({
        'SMILES': smiles_list,
        'Docking_Score': scores,
    })
    
    results_df.to_csv("example2_results.csv", index=False)
    print(f"\nResults saved to example2_results.csv")
    print(results_df)


def example_3_reinvent_integration():
    """Example 3: REINVENT custom scoring component."""
    print("\n" + "="*80)
    print("Example 3: REINVENT Custom Scoring Component")
    print("="*80)
    
    # Create component
    component = GlideDockingComponent()
    
    # Configure with parameters
    parameters = {
        'grid_zip': '/home/nbhatta1/Documents/ahmed-gen-dockingScore/grid-H-removed_2/grid-H-removed_2.zip',
        'precision': 'SP',
        'timeout': 300,
        'log_file': 'example3.log',
    }
    
    component.set_parameters(parameters)
    
    # Example molecules (these would come from REINVENT)
    molecules = [
        "C[C@H]1COC2=C3N1C=C(C(=O)C3=CC(=C2N4CCN(CC4)C)F)C(=O)O",
        "COC1=C2C(=CC(=C1N3C[C@@H]4CCCN[C@@H]4C3)F)C(=O)C(=C(N2)C)C(=O)O",
    ]
    
    # Invoke scoring
    print(f"Scoring {len(molecules)} molecules with REINVENT component...")
    result = component.invoke(molecules)
    
    print(f"Scores: {result['scores']}")
    print(f"Metadata: {json.dumps(result['metadata'], indent=2)}")


def example_4_results_aggregation():
    """Example 4: Aggregate results from multiple runs."""
    print("\n" + "="*80)
    print("Example 4: Results Aggregation and Sorting")
    print("="*80)
    
    # Simulate multiple docking runs
    csv_file = "quinolones_training_data.csv"
    if not os.path.exists(csv_file):
        print(f"File {csv_file} not found. Skipping this example.")
        return
    
    df = pd.read_csv(csv_file)
    
    # Create dummy scores (in real scenario, these would come from glide_docking_scorer)
    import numpy as np
    np.random.seed(42)
    docking_scores = np.random.normal(-8.0, 2.0, len(df))  # Typical range for good binders
    
    # Create results
    results = pd.DataFrame({
        'Compound': df['Compound'],
        'SMILES': df['SMILES'],
        'MIC90': df['MIC90_numeric'],
        'Docking_Score': docking_scores,
        'Reward': -docking_scores / 10.0,  # Convert to reward
    })
    
    # Sort by docking score (more negative is better)
    results_sorted = results.sort_values('Docking_Score')
    
    # Save
    results_sorted.to_csv("example4_aggregated_results.csv", index=False)
    
    print("\nTop 5 compounds by docking score:")
    print(results_sorted.head()[['Compound', 'MIC90', 'Docking_Score', 'Reward']].to_string())
    print(f"\nFull results saved to example4_aggregated_results.csv")


def main():
    """Run all examples."""
    parser = argparse.ArgumentParser(description="Run example usage demonstrations")
    parser.add_argument('--example', type=int, choices=[1, 2, 3, 4, 0],
                        default=0, help="Which example to run (0=all, 1-4=specific)")
    parser.add_argument('--verbose', action='store_true', help="Verbose logging")
    
    args = parser.parse_args()
    
    # Setup logging
    log_level = logging.DEBUG if args.verbose else logging.INFO
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    print("REINVENT + Glide Docking Integration Examples")
    print("="*80)
    print("\nNote: These examples require:")
    print("  - Schrödinger installation with Glide")
    print("  - Grid file at: /home/nbhatta1/Documents/ahmed-gen-dockingScore/grid-H-removed_2/grid-H-removed_2.zip")
    print("  - RDKit for SMILES processing")
    
    # Run selected examples
    examples = {
        1: example_1_basic_scoring,
        2: example_2_batch_processing,
        3: example_3_reinvent_integration,
        4: example_4_results_aggregation,
    }
    
    if args.example == 0:
        # Run all
        for i in [1, 2, 3, 4]:
            try:
                examples[i]()
            except Exception as e:
                print(f"Error in example {i}: {str(e)}")
                if args.verbose:
                    import traceback
                    traceback.print_exc()
    else:
        # Run specific
        try:
            examples[args.example]()
        except Exception as e:
            print(f"Error in example {args.example}: {str(e)}")
            if args.verbose:
                import traceback
                traceback.print_exc()
    
    print("\n" + "="*80)
    print("Examples completed!")
    print("="*80)


if __name__ == "__main__":
    main()
