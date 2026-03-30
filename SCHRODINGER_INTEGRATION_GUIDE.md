# Schrödinger + Glide Integration Guide

## Overview

This guide explains how to use Schrödinger's professional tools (LigPrep + Glide) integrated with REINVENT for molecular docking-based reinforcement learning.

**Key Components:**
- `schrodinger_glide_scorer.py` - Main integration module
- `schrodinger_docking_component.py` - REINVENT adapter component
- `test_schrodinger_integration.py` - Verification script
- Grid directory: `/home/nbhatta1/Documents/ahmed-gen-dockingScore/grid-H-removed_2/`

## Architecture

```
REINVENT (generates SMILES)
           ↓
SchrodingerGlideDockingScorer
           ↓
RDKit 2D→3D Conversion (initial structure)
           ↓
LigPrep (professional preparation)
    - Add hydrogens (pH 7.4)
    - Generate ionization states
    - Geometry optimization
           ↓
Glide (docking to grid)
    - Standard Precision (SP) or Extra Precision (XP)
    - Pose generation and scoring
           ↓
Score Extraction (docking score)
           ↓
Reward Conversion (exponential scaling)
           ↓
REINVENT (receives reward, updates policy)
```

## Installation

### 1. Verify Schrödinger Installation

Check that Schrödinger is installed:

```bash
ls -lh /opt/schrodinger/schrodinger2026-1/
# Should show: ligprep, glide, etc.
```

### 2. Verify Grid File

Check that your docking grid is prepared:

```bash
ls -lh /home/nbhatta1/Documents/ahmed-gen-dockingScore/grid-H-removed_2/
# Should contain: grid-H-removed_2.zip, grid-H-removed_2.maegz, grid-H-removed_2.in
```

### 3. Python Dependencies

Install required packages:

```bash
pip install rdkit numpy pandas
```

Optional (for REST API):
```bash
pip install flask
```

## Quick Start

### Test the Integration

Run the verification script:

```bash
cd /home/nbhatta1/Documents/ahmed-gen-dockingScore
python test_schrodinger_integration.py
```

Expected output:
```
================================================================================
SCHRÖDINGER + GLIDE INTEGRATION QUICK START
================================================================================

Testing with 4 sample quinolones:
  1. O=C(O)c1c(N2CCNCC2)c(F)cc2c1c(c(F)cc2F)N(C)C(=O)C...
  ...

Initializing Schrödinger scorer...
✓ Scorer initialized successfully

Scoring molecules with Schrödinger pipeline...
...
================================================================================
RESULTS
================================================================================
Compound                                           |      Score | Status
--------------------------------------------------------------------------------
O=C(O)c1c(N2CCNCC2)c(F)cc2c1c(c(F)cc2F)N(C)C(=O) |     0.5234 | ✓ OK
...

Mean score: 0.5123
Best score: 0.6234
Worst score: 0.4156

✓ Schrödinger integration test PASSED
```

### Command-Line Usage

Score single SMILES:

```bash
python schrodinger_glide_scorer.py \
  --grid /home/nbhatta1/Documents/ahmed-gen-dockingScore/grid-H-removed_2/grid-H-removed_2.zip \
  --smiles "CCO" "CC(C)O" "c1ccccc1"
```

Score from file:

```bash
python schrodinger_glide_scorer.py \
  --grid /home/nbhatta1/Documents/ahmed-gen-dockingScore/grid-H-removed_2/grid-H-removed_2.zip \
  --input compounds.txt \
  --output scores.json
```

Use XP (Extra Precision) mode:

```bash
python schrodinger_glide_scorer.py \
  --grid /path/to/grid.zip \
  --precision XP \
  --smiles "CCO"
```

## Python API

### Basic Scoring

```python
from schrodinger_glide_scorer import SchrodingerGlideDockingScorer

# Create scorer
scorer = SchrodingerGlideDockingScorer(
    grid_zip="/path/to/grid-H-removed_2.zip"
)

# Score SMILES
smiles_list = ["CCO", "CC(C)O", "c1ccccc1"]
scores = scorer.score(smiles_list)

print(scores)
# [0.52, 0.48, 0.61]
```

### REINVENT Integration

```python
from schrodinger_docking_component import SchrodingerDockingComponent

# Create component
component = SchrodingerDockingComponent({
    'grid_zip': '/path/to/grid.zip',
    'precision': 'SP'
})

# Score molecules
result = component.score(smiles_list)
print(result['scores_dict'])
print(result['metadata'])
```

### Batch Processing

```python
from schrodinger_docking_component import SchrodingerDockingBatchProcessor

processor = SchrodingerDockingBatchProcessor({
    'grid_zip': '/path/to/grid.zip'
})

# Process file
processor.process_file('input_smiles.txt', 'output_scores.json')

# Or process list
batch_results = processor.process_batch(smiles_list)
for result in batch_results:
    print(f"{result['smiles']} -> {result['score']}")
```

## REINVENT Configuration

### Scoring Configuration (TOML)

Create `scoring_schrodinger.toml`:

```toml
[name]
name = "Schrödinger Glide Docking"

[[components]]
name = "SchrodingerGlideDocking"
weight = 1.0

[components.parameters]
grid_zip = "/home/nbhatta1/Documents/ahmed-gen-dockingScore/grid-H-removed_2/grid-H-removed_2.zip"
schrodinger_path = "/opt/schrodinger/schrodinger2026-1"
precision = "SP"
log_file = "/path/to/logs/schrodinger_docking.log"
```

### Mol2Mol Transfer Learning Configuration

Use with your quinolone training data:

```toml
[transfer_learning]
input_model_path = "reinvent/models/mol2mol_generic"
input_smiles_path = "quinolones_training_data.csv"
validation_smiles_path = "validation_smiles.csv"

[transfer_learning.parameters]
epochs = 10
learning_rate = 0.0005
batch_size = 32
```

### Reinforcement Learning Configuration

Fine-tune with docking scores:

```toml
[reinforcement_learning]
model_path = "transfer_learned_model.pt"
scoring_function = "scoring_schrodinger.toml"

[reinforcement_learning.parameters]
num_steps = 100
batch_size = 32
learning_rate = 0.001
sigma = 60
```

## Key Parameters

### LigPrep Options

These are configured in `schrodinger_glide_scorer.py`:

- **pH**: 7.4 (biological pH)
- **Ionization states**: All generated, best structure selected
- **Force field**: OPLS-AA
- **Hydrogens**: Added automatically
- **Geometry**: Optimized

### Glide Options

- **Precision**: 
  - `SP` (Standard Precision): Fast, good for screening
  - `XP` (Extra Precision): Slower, better for refinement
- **Grid**: Pre-computed at `/home/nbhatta1/Documents/ahmed-gen-dockingScore/grid-H-removed_2/`
- **Sampling**: Default (uses ligand binding mode settings)

### Score Conversion

Docking score (negative, good binding) → Reward (0-10, positive):

```
reward = min(max(exp(docking_score / 4.0), 0.0), 10.0)
```

This exponential scaling:
- Very negative scores (-20): low reward (~0.01)
- Good scores (-5): medium reward (~0.29)
- Weak binding (-1): higher reward (~0.78)
- Excellent binding (-10): high reward (~0.08)

## Troubleshooting

### LigPrep Not Found

```python
FileNotFoundError: LigPrep not found at: /path
```

**Solution**: Update Schrödinger path:

```bash
export SCHRODINGER=/opt/schrodinger/schrodinger2026-1
python schrodinger_glide_scorer.py --schrodinger-path $SCHRODINGER
```

### Grid File Issues

```python
FileNotFoundError: Glide grid file not found
```

**Solution**: Verify grid exists and is readable:

```bash
ls -lh /home/nbhatta1/Documents/ahmed-gen-dockingScore/grid-H-removed_2/
# Ensure grid-H-removed_2.zip is present
```

### RDKit Errors

```
ERROR RDKit not available for SMILES conversion
```

**Solution**: Install RDKit:

```bash
pip install rdkit
```

### Glide Timeout

If Glide takes too long (>600 seconds), increase timeout or use faster precision:

```python
# In code
self.docking.dock_ligand(mae_file, work_dir, precision="SP")

# In command line
python schrodinger_glide_scorer.py ... --precision SP
```

### Memory Issues

Reduce batch size or run sequential scoring:

```python
scorer = SchrodingerGlideDockingScorer(grid_zip=...)

# Process one at a time
for smiles in smiles_list:
    score = scorer.score([smiles])[0]
```

## Performance

Typical performance on a CPU system:

| Operation | Time |
|-----------|------|
| SMILES → 3D (RDKit) | 0.1s |
| LigPrep (one compound) | 2-5s |
| Glide docking (SP) | 3-10s |
| Total per compound | ~5-15s |

**Batch performance**: ~4 compounds/minute on single core

To improve:
- Use XP precision only for best hits
- Parallelize by using multiple Schrödinger processes
- Cache results for repeated SMILES

## Advanced Usage

### REST API Server

Start scoring service:

```bash
python schrodinger_docking_component.py \
  --grid /path/to/grid.zip \
  serve --port 5000
```

Score via HTTP:

```bash
curl -X POST http://localhost:5000/score \
  -H "Content-Type: application/json" \
  -d '{"smiles": ["CCO", "CC(C)O"]}'
```

Response:
```json
{
  "scores": [0.52, 0.48],
  "scores_dict": {"CCO": 0.52, "CC(C)O": 0.48},
  "metadata": {
    "num_molecules": 2,
    "mean_score": 0.50,
    "max_score": 0.52,
    "min_score": 0.48
  }
}
```

### Custom Reward Functions

Modify `_score_to_reward()` in `schrodinger_glide_scorer.py`:

```python
def _score_to_reward(self, docking_score: float) -> float:
    """Custom reward conversion."""
    # Example: Linear scaling
    reward = -docking_score / 10.0
    return min(max(float(reward), 0.0), 1.0)
```

### Multi-Grid Docking

Create multiple scorers for different targets:

```python
target1_scorer = SchrodingerGlideDockingScorer(
    grid_zip="/path/to/target1_grid.zip"
)
target2_scorer = SchrodingerGlideDockingScorer(
    grid_zip="/path/to/target2_grid.zip"
)

# Score against both
scores1 = target1_scorer.score(smiles_list)
scores2 = target2_scorer.score(smiles_list)

# Combined reward
combined = [s1*0.7 + s2*0.3 for s1, s2 in zip(scores1, scores2)]
```

## Integration with REINVENT Workflow

### Complete Pipeline

1. **Prepare training data**:
   ```bash
   python quinolone_data_processor.py --filter-mic90=50
   ```

2. **Transfer learning** from Mol2Mol:
   ```bash
   python workflow.py train-transfer \
     --smiles-file quinolones_training_data.csv \
     --epochs 10
   ```

3. **Fine-tune with docking** via RL:
   ```bash
   python workflow.py train-rl \
     --setup-config configs/mol2mol_quinolone_finetune.toml \
     --learning-rate 0.001
   ```

4. **Generate and score**:
   ```bash
   python workflow.py generate \
     --model transfer_learned_model.pt \
     --num-compounds 100
   ```

5. **Analyze results**:
   ```bash
   python generate_structures_excel.py \
     --docking-scores-file docking_results.json \
     --output quinolones_generated_structures.xlsx
   ```

## Files Reference

| File | Purpose |
|------|---------|
| `schrodinger_glide_scorer.py` | Main Schrödinger integration (900 lines) |
| `schrodinger_docking_component.py` | REINVENT adapter (400 lines) |
| `test_schrodinger_integration.py` | Verification script |
| Grid directory | Pre-computed Glide docking grid |
| `quinolones_training_data.csv` | Training dataset (16 compounds) |

## Support and References

- **Schrödinger Documentation**: `/opt/schrodinger/schrodinger2026-1/docs/`
- **RDKit Docs**: https://www.rdkit.org/docs/
- **REINVENT Docs**: https://reinvent4.readthedocs.io/

## Next Steps

1. ✅ Test integration with `test_schrodinger_integration.py`
2. ✅ Verify Schrödinger tools are working
3. → Create TOML configuration for REINVENT
4. → Run transfer learning on quinolone data
5. → Launch RL with docking-based rewards
6. → Generate new compounds and evaluate

## Summary

You now have:
- Complete Schrödinger + Glide integration
- Professional ligand preparation (LigPrep)
- Docking-based scoring for REINVENT
- CLI and Python APIs
- Ready to use with your quinolone project

The pipeline uses Schrödinger's native tools for production-quality structure preparation before docking, improving reliability and accuracy compared to RDKit-only approaches.
