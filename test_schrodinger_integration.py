#!/usr/bin/env python3
"""
Schrödinger Docking Quick Start Example

Tests the Schrödinger + Glide integration with quinolone training data.
Run this to verify everything is working before integrating with REINVENT.
"""

import sys
import json
from pathlib import Path
from schrodinger_glide_scorer import SchrodingerGlideDockingScorer


def main():
    """Run quick start example."""
    
    # Configuration
    grid_zip = "/home/nbhatta1/Documents/ahmed-gen-dockingScore/grid-H-removed_2/grid-H-removed_2.zip"
    
    # Verify grid exists
    if not Path(grid_zip).exists():
        print(f"ERROR: Grid file not found: {grid_zip}")
        return False
    
    print("="*80)
    print("SCHRÖDINGER + GLIDE INTEGRATION QUICK START")
    print("="*80)
    print()
    
    # Sample quinolones to test
    test_smiles = [
        "O=C(O)c1c(N2CCNCC2)c(F)cc2c1c(c(F)cc2F)N(C)C(=O)C",  # Gemifloxacin
        "O=C(O)c1c(N2CC3CCC2CC3)c(F)cc2c1c(c(F)cc2F)N(C)C",   # Moxifloxacin
        "O=C(O)c1c(N2CCCC2)c(F)cc2c1c(c(F)cc2Cl)N(C)C",       # Gatifloxacin
        "CCN1CCN(c2c(F)cc3c(c2F)c(c(F)cc3F)C(=O)O)CC1",       # Levofloxacin
    ]
    
    print(f"Testing with {len(test_smiles)} sample quinolones:")
    for i, smiles in enumerate(test_smiles, 1):
        print(f"  {i}. {smiles[:60]}...")
    print()
    
    # Create scorer
    try:
        print("Initializing Schrödinger scorer...")
        scorer = SchrodingerGlideDockingScorer(
            grid_zip=grid_zip,
            precision="SP",
            log_file=None
        )
        print("✓ Scorer initialized successfully")
        print()
    except Exception as e:
        print(f"✗ Failed to initialize scorer: {str(e)}")
        return False
    
    # Score molecules
    print("Scoring molecules with Schrödinger pipeline...")
    print("-" * 80)
    
    try:
        scores = scorer.score(test_smiles)
        
        print()
        print("="*80)
        print("RESULTS")
        print("="*80)
        print(f"{'Compound':<50} | {'Score':>10} | {'Status':<10}")
        print("-"*80)
        
        for smiles, score in zip(test_smiles, scores):
            status = "✓ OK" if score > 0 else "✗ Failed"
            print(f"{smiles[:48]:50s} | {score:10.4f} | {status}")
        
        print()
        print(f"Mean score: {sum(scores)/len(scores):.4f}")
        print(f"Best score: {max(scores):.4f}")
        print(f"Worst score: {min(scores):.4f}")
        
        # Save results
        results_file = "/home/nbhatta1/Documents/ahmed-gen-dockingScore/schrodinger_test_results.json"
        with open(results_file, 'w') as f:
            json.dump({
                'timestamp': '2024',
                'grid': grid_zip,
                'molecules': len(test_smiles),
                'results': dict(zip(test_smiles, scores))
            }, f, indent=2)
        
        print(f"Results saved to {results_file}")
        print()
        print("✓ Schrödinger integration test PASSED")
        return True
    
    except Exception as e:
        print(f"✗ Scoring failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
