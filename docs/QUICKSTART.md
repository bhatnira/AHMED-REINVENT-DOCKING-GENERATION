# Quick Start Guide - REINVENT + Glide Docking Integration

## 5-Minute Setup

This guide gets you started with the REINVENT + Glide docking integration in 5 minutes.

### Prerequisites

```bash
# Verify Python
python3 --version          # Should be 3.8+

# Verify Schrödinger
echo $SCHRODINGER          # Should show path
$SCHRODINGER/glide --help  # Should work without error

# Verify Glide grid exists
ls -lh grid-H-removed_2/grid-H-removed_2.zip
```

### 1. Install Dependencies (2 min)

```bash
# Install Python packages
pip install rdkit pandas numpy scipy scikit-learn

# Install REINVENT (if not already done)
cd REINVENT4
pip install -e .
cd ..
```

### 2. Prepare Data (1 min)

```bash
# Extract and validate quinolone training data
python quinolone_data_processor.py --mode prepare

# Output:
# - quinolones_training_data.csv     (training compounds)
# - quinolone_scaffolds.json          (scaffold analysis)
```

### 3. Test Glide Scorer (1 min)

```bash
# Score a test molecule
python glide_docking_scorer.py \
    --grid grid-H-removed_2/grid-H-removed_2.zip \
    --smiles "C[C@H]1COC2=C3N1C=C(C(=O)C3=CC(=C2N4CCN(CC4)C)F)C(=O)O" \
    --precision SP \
    --timeout 300
```

### 4. Run Full Workflow (1 min - to start)

```bash
# Start the complete pipeline
python workflow.py --step all

# Or run step-by-step:
python workflow.py --step validate      # Check setup
python workflow.py --step prepare       # Prepare data
python workflow.py --step train         # Fine-tune model (30+ min)
python workflow.py --step generate      # Generate molecules (20+ min)
python workflow.py --step process       # Organize results
```

### Check Results

```bash
# View prepared training data
head -20 quinolones_training_data.csv

# View scaffold analysis
cat quinolone_scaffolds.json | head -50

# View final results (after generation)
ls -lh docking_results/
head -20 docking_results/results_sorted_*.csv
```

## File Locations Reference

```
📁 Working Directory
├── 📄 glide_docking_scorer.py              ← Core scoring module
├── 📄 glide_docking_component.py           ← REINVENT adapter
├── 📄 quinolone_data_processor.py          ← Data prep & results
├── 📄 example_usage.py                     ← Code examples
├── 📄 workflow.py                          ← Orchestration script
│
├── ⚙️  CONFIG FILES
├── 📄 scoring_glide_docking.toml           ← Glide config
├── 📄 mol2mol_quinolone_finetune.toml      ← Training config
├── 📄 sampling_quinolone_glide.toml        ← Generation config
│
├── 📊 DATA FILES
├── 📄 quinolones_training_data.csv         ← Prepared training data
├── 📄 quinolone_scaffolds.json             ← Scaffold analysis
├── 📂 grid-H-removed_2/                    ← Glide grid
│   └── grid-H-removed_2.zip                ← Grid file (REQUIRED)
│
├── 🎯 OUTPUT
├── 📂 models/
│   └── mol2mol_quinolone_glide.pt          ← Fine-tuned model
├── 📂 docking_results/
│   └── results_sorted_*.csv                ← Final results
└── 📂 logs/
    └── workflow.log                        ← Execution log
```

## Common Commands

```bash
# Score SMILES from command line
python glide_docking_scorer.py \
    --grid grid-H-removed_2/grid-H-removed_2.zip \
    --input molecules.smi \
    --output results.json

# Prepare data only
python quinolone_data_processor.py --mode prepare

# Process generation results
python quinolone_data_processor.py --mode process --input generated.smi

# Run examples
python example_usage.py --example 1  # Basic scoring
python example_usage.py --example 2  # Batch processing
python example_usage.py --example 3  # REINVENT component
python example_usage.py --example 4  # Results aggregation

# View logs
tail -f logs/workflow.log
tail -f glide_scoring.log
```

## Expected Output

### After `--step prepare`

```
✓ Data Preparation
- 16 valid quinolone compounds with MIC90 ≤ 50 μM
- 8 unique scaffolds identified
- Files created:
  * quinolones_training_data.csv
  * quinolone_scaffolds.json
```

### After Glide Scoring

```
SCORING RESULTS
==================================================
SMILES                       Score    Reward
C[C@H]1COC2=C3N1C=C...    -8.5432    2.1234
COC1=C2C(=CC(=C1N3...     -7.9123    1.9876
...
```

### After `--step generate`

```
Generated 1000 molecules with Glide docking scores
Average docking score: -7.8 kcal/mol
Top scoring quinolone:
  SMILES: CCN1C2=...
  Score: -10.2 kcal/mol
  Reward: 3.45
```

## Troubleshooting

| Issue | Solution |
|-------|----------|
| `SCHRODINGER not found` | Export SCHRODINGER=/path/to/schrodinger in your shell |
| `Grid file not found` | Check path in config files is correct |
| `RDKit not available` | `pip install rdkit` |
| `Glide timeout` | Increase timeout in config, try SP precision |
| `Permission denied on glide` | Check $SCHRODINGER/glide is executable |
| `No SMILES from Excel` | Check Excel file format, SMILES column name |

## Next Steps

1. **Review Results**: Check `docking_results/results_sorted_*.csv`
2. **Validate Structures**: Verify generated molecules are chemically valid
3. **Run ADMET**: Predict drug-like properties
4. **Experimental Design**: Plan synthesis of top candidates
5. **Fine-tune Further**: Use experimental feedback to retrain model

## Key Parameters to Tune

### For Faster Docking
```bash
# Use Standard Precision (SP) instead of Extra Precision (XP)
precision = "SP"
timeout = 180  # Reduce timeout
num_processes = 1  # Keep single-threaded for stability
```

### For Better Quality
```bash
# Use Extra Precision (XP) for better accuracy
precision = "XP"
timeout = 600  # Give more time
```

### For More Molecules
```bash
# In sampling_quinolone_glide.toml
[sampling]
n_to_generate = 5000  # Generate more
batch_size = 128      # Larger batches
```

## Performance Tips

1. **Cache Results**: Enable score caching to avoid rescoring
2. **Parallel Processing**: Use multiple workers if available
3. **Batch Processing**: Process molecules in batches, not individually
4. **Checkpoint Often**: Save progress regularly during training
5. **Monitor Memory**: Watch memory usage during large runs

## Documentation

- Full documentation: [README.md](README.md)
- Quinolone chemistry: [quinolone_core.py](quinolone_core.py)
- Python API reference: See docstrings in source files
- Example code: [example_usage.py](example_usage.py)

## Getting Help

1. Check logs in `logs/` directory
2. Review relevant `.log` files for detailed errors
3. Verify configuration in TOML files
4. Run example_usage.py to test components
5. Check Glide output in working directories

## Key Differences from Standard REINVENT

### Scoring
- Uses **Glide docking** instead of pre-computed properties
- Docking performed **on-the-fly** during generation
- Scores are converted to RL **rewards** (higher = better)

### Data
- **Filtered quinolones** by MIC90 ≤ 50 µM
- **Scaffold constraint** preserves core structure
- **SMILES-to-3D** conversion via RDKit

### Output
- **Docking scores** included in results
- **Sorted by binding affinity** (most negative)
- **Results organized** in timestamped folders

## Citation

If you publish results using this integration, please cite:
- REINVENT: MolecularAI/REINVENT4
- Glide: Schrödinger Suite
- Your work: [Your Institution]

---

**Last Updated**: March 2026  
**Questions?** Check README.md for detailed documentation
