# REINVENT + Schrödinger Glide Docking Integration

A production-ready Python integration between **REINVENT** (molecular generative models) and **Schrödinger Glide** (molecular docking) for structure-based drug design and optimization.

## Overview

This project enables using Glide docking scores as a reinforcement learning reward signal in REINVENT's Mol2Mol generative model to:

- Generate novel quinolone antibiotics
- Optimize for binding affinity to target proteins
- Preserve core chemical scaffolds (quinolone core structure)
- Fine-tune models using experimental activity data (MIC90 values)
- Batch process molecules with error handling and caching
- Parallelize docking jobs for increased throughput

## Features

✅ **Complete Integration**
- Custom REINVENT scoring component compatible with the official API
- Subprocess-based Glide docking with robust error handling
- RDKit-based SMILES to 3D structure conversion
- Configurable precision levels (SP/XP) and timeouts

✅ **Production Ready**
- Comprehensive logging and debugging support
- Temporary file management with automatic cleanup
- Score caching to avoid redundant calculations
- Batch processing of large molecular libraries
- Support for both standalone and REINVENT-integrated usage

✅ **Flexible Configuration**
- TOML-based configuration for flexibility
- Support for various Glide parameters (precision, timeout)
- Configurable score normalization and post-processing
- Multiple scoring component options

✅ **Scalable Design**
- Multiprocessing support for parallel docking (optional)
- Memory-efficient batch processing
- Checkpoint and result saving capabilities
- CSV and JSON output formats

## System Requirements

### Required Software
- **Python 3.8+** with pip/conda
- **RDKit** (for SMILES processing and 3D structure generation)
- **Schrödinger Suite 2024+** (with Glide and LigPrep)
  - Environment variable `$SCHRODINGER` must be set
- **REINVENT4** (for model fine-tuning and generation)

### Hardware Requirements
- **Minimum**: 4 GB RAM, 2+ CPU cores
- **Optimal**: 16+ GB RAM, 8+ CPU cores (for parallel docking)
- **GPU** (optional): NVIDIA GPU for REINVENT's transformer model

### Data Requirements
- **Glide Grid File**: Pre-computed receptor grid (`.zip` format)
- **Training Data**: SMILES strings with biological activity data
- **Optional**: Pre-trained Mol2Mol model

## File Structure

```
ahmed-gen-dockingScore/
├── README.md                            # Main documentation
│
├── src/                                 # Python source code
│   ├── glide_docking_scorer.py          # Core scoring module
│   ├── glide_docking_component.py       # REINVENT-compatible component
│   ├── quinolone_core.py                # Quinolone structure definitions
│   ├── quinolone_data_processor.py      # Data preparation & results processing
│   ├── example_usage.py                 # Usage examples
│   ├── workflow.py                      # Complete workflow orchestrator
│   ├── schrodinger_quickstart.py        # Quick setup demo
│   └── ...
│
├── data/                                # Data files
│   ├── quinolones_MIC_with_structures.xlsx      # Training data (Excel)
│   ├── quinolones_training_data.csv             # Exported training data
│   ├── fluoroquinolones_schrodinger_vs.sdf      # SDF molecule file
│   └── fluoroquinolones_dataset.csv             # Dataset files
│
├── configs/                             # Configuration files
│   ├── scoring_glide_docking.toml               # Glide scoring configuration
│   ├── mol2mol_quinolone_finetune.toml          # Mol2Mol fine-tuning config
│   ├── sampling_quinolone_glide.toml            # Generation/sampling config
│   ├── schrodinger_config.json                  # Schrödinger setup config
│   ├── quinolone_scaffolds.json                 # Extracted scaffolds
│   ├── *.prior                                  # REINVENT prior models
│   └── mol2mol_quinolone_*.json                 # Transfer learning configs
│
├── docs/                                # Documentation
│   ├── QUICKSTART.md                    # Quick start guide
│   ├── INSTALLATION_SUMMARY.md          # Installation instructions
│   ├── SCHRODINGER_INTEGRATION_GUIDE.md # Schrödinger setup guide
│   └── ...
│
├── presentation/                        # Research presentations
│   ├── sequence_alignment_presentation.pdf
│   └── ...
│
├── logs/                                # Application logs
│   ├── workflow.log
│   └── ...
│
├── docking-MFX-HRemoved/                # Glide grid directory
│   ├── docking-MFX-HRemoved.zip         # Grid file for docking
│   └── ...
│
├── docking_results/                     # Processed docking results
│   ├── results_sorted_*.csv             # Sorted by docking score
│   └── ...
│
├── generated_compounds/                 # Generated compounds
│   ├── generated_smiles_for_finetuning.csv
│   ├── docking_scores.json
│   └── ...
│
├── models/                              # Fine-tuned models
│   ├── mol2mol_quinolone_glide.pt       # Fine-tuned Mol2Mol model
│   └── checkpoints/                     # Training checkpoints
│
└── REINVENT4/                           # REINVENT4 framework (submodule)
    ├── reinvent/
    ├── configs/
    └── ...
```

## Installation

### 1. Clone or Download REINVENT4

```bash
cd /home/nbhatta1/Documents/ahmed-gen-dockingScore
# If not already cloned:
# git clone https://github.com/MolecularAI/REINVENT4.git
```

### 2. Install Python Dependencies

```bash
# Create a Python environment (optional but recommended)
python3 -m venv reinvent_env
source reinvent_env/bin/activate

# Install dependencies
pip install rdkit pandas numpy scipy scikit-learn

# Install REINVENT (from the downloaded repo)
cd REINVENT4
pip install -e .
cd ..
```

### 3. Verify Schrödinger Installation

```bash
# Check if SCHRODINGER environment variable is set
echo $SCHRODINGER

# If not set, add to your ~/.bashrc or ~/.zshrc:
export SCHRODINGER=/opt/schrodinger/2024-3

# Verify Glide is available
$SCHRODINGER/glide --help
```

### 4. Prepare Glide Grid

Ensure your grid file is ready:

```bash
# Check grid file exists
ls -lh grid-H-removed_2/grid-H-removed_2.zip

# Verify it's a valid Glide grid
unzip -l grid-H-removed_2/grid-H-removed_2.zip | head -20
```

## Quick Start

### Running Scripts from the New Structure

All Python scripts are now located in the `src/` directory. Run them from the project root:

```bash
# Run from project root
cd /path/to/ahmed-gen-dockingScore
python src/script_name.py

# Or navigate to src/ first
cd src/
python script_name.py
```

### Step 1: Prepare Training Data

Extract and validate quinolone compounds from the Excel file:

```bash
python src/quinolone_data_processor.py --mode prepare --mic90-threshold 50
```

This will:
- Load the Excel file with quinolone structures
- Filter for compounds with MIC90 ≤ 50 µM
- Validate SMILES strings
- Extract quinolone scaffolds
- Save to `data/quinolones_training_data.csv`

### Step 2: Fine-tune Mol2Mol Model

Fine-tune REINVENT's Mol2Mol model for quinolone generation:

```bash
python -m reinvent --config configs/mol2mol_quinolone_finetune.toml
```

This will:
- Load the pre-trained Mol2Mol model
- Use Glide docking scores as RL rewards
- Preserve quinolone core scaffold
- Save the fine-tuned model to `models/mol2mol_quinolone_glide.pt`

### Step 3: Generate Novel Quinolones

Use the fine-tuned model to generate quinolones optimized for docking:

```bash
python -m reinvent --config configs/sampling_quinolone_glide.toml
```

This will:
- Generate 1000 novel quinolone structures
- Score each with Glide docking
- Sort by docking score
- Save to `generated_compounds/generated_quinolones.smi`

### Step 4: Process and Analyze Results

```bash
python src/quinolone_data_processor.py --mode process --input generated_compounds/generated_quinolones.smi
```

This will:
- Load generated molecules
- Sort by docking score
- Create summary statistics
- Save sorted results to `docking_results/`

## Detailed Usage

### Using the Glide Scorer Standalone

Score SMILES from command line:

```bash
# Score single SMILES
python src/glide_docking_scorer.py \
    --grid docking-MFX-HRemoved/docking-MFX-HRemoved.zip \
    --smiles "CCO" "CC(C)O" \
    --precision SP \
    --timeout 300

# Score from file
python src/glide_docking_scorer.py \
    --grid docking-MFX-HRemoved/docking-MFX-HRemoved.zip \
    --input data/molecules.smi \
    --output docking_results/results.json \
    --log-file logs/docking.log
```

### Using the REINVENT Component in Python

```python
import sys
sys.path.insert(0, 'src')
from glide_docking_component import GlideDockingComponent

# Create component
component = GlideDockingComponent()

# Configure
parameters = {
    'grid_zip': 'docking-MFX-HRemoved/docking-MFX-HRemoved.zip',
    'schrodinger_path': '/opt/schrodinger/2024-3',
    'precision': 'SP',
    'timeout': 300,
    'log_file': 'glide_scoring.log',
}
component.set_parameters(parameters)

# Score molecules
molecules = [
    "C[C@H]1COC2=C3N1C=C(C(=O)C3=CC(=C2N4CCN(CC4)C)F)C(=O)O",  # Levofloxacin
    "COC1=C2C(=CC(=C1N3C[C@@H]4CCCN[C@@H]4C3)F)C(=O)C(=C(N2)C)C(=O)O"  # Moxifloxacin
]

result = component.invoke(molecules)
print(f"Scores: {result['scores']}")
print(f"Statistics: {result['metadata']}")
```

### Using the Core GlideDockingScorer

```python
from glide_docking_scorer import GlideDockingScorer, GlideConfig

# Configure
config = GlideConfig(
    grid_zip='grid-H-removed_2/grid-H-removed_2.zip',
    schrodinger_path='/opt/schrodinger/2024-3',
    precision='SP',
    timeout=300,
)

# Create scorer
scorer = GlideDockingScorer(config, log_file='glide.log')

# Score molecules
smiles_list = ["CCO", "CC(C)O", "c1ccccc1"]
scores = scorer.score(smiles_list)

# Save results
scorer.save_results('scores.json')

# Next time, load cached scores
scorer.load_results('scores.json')
```

## Configuration Files

### `scoring_glide_docking.toml`

Main scoring configuration for Glide docking:

```toml
[scoring.components]
name = "glide_docking"
weight = 1.0
parameters = """
{
    "grid_zip": "path/to/grid.zip",
    "precision": "SP",
    "timeout": 300
}
"""
```

### `mol2mol_quinolone_finetune.toml`

Fine-tuning configuration:

- **Input**: Pre-trained Mol2Mol model + quinolone training data
- **Scoring**: Glide docking + scaffold constraint
- **Output**: Fine-tuned model
- **Staging**: 3-stage training (reconstruction → balanced → RL focus)

### `sampling_quinolone_glide.toml`

Generation configuration:

- **Model**: Fine-tuned Mol2Mol model
- **Generation**: 1000 molecules with temperature sampling
- **Scoring**: Glide docking + diversity
- **Filtering**: Drug-like properties (Lipinski's rule of five)
- **Output**: Sorted by docking score

## Data Formats

### Input: `quinolones_training_data.csv`

```csv
Compound,SMILES,MIC90 (μM),MIC90_numeric,Scaffold,Valid
Levofloxacin,"C[C@H]1COC2=C3N1C=C(...)",10.0,10.0,"c1ccc2c(c1)c(...)",True
Moxifloxacin,"COC1=C2C(=CC(=C1N3C(...)",4.0,4.0,"c1ccc2c(c1F)c(...)",True
...
```

### Output: `docking_results/results_sorted_TIMESTAMP.csv`

```csv
Compound,SMILES,MIC90 (μM),Docking_Score,Reward
Generated_001,"CCN1C2=...","N/A",-9.45,2.34
Generated_002,"C[C@H]1=...","N/A",-8.92,2.15
...
```

## Logging and Debugging

All modules include comprehensive logging:

```python
# Set log level
import logging
logging.basicConfig(level=logging.DEBUG)

# Check logs
tail -f glide_scoring.log
tail -f mol2mol_training.log
tail -f sampling_generation.log
```

Common log locations:
- `glide_scoring.log` - Glide docking operations
- `glide_docking_scorer.log` - Scorer module
- `mol2mol_quinolone_training.log` - Fine-tuning training
- `sampling_quinolone_generation.log` - Generation/sampling
- `data_processing.log` - Data preparation
- `results_processing.log` - Results processing

## Troubleshooting

### 1. "Schrödinger installation not found"

```bash
# Set SCHRODINGER environment variable
export SCHRODINGER=/path/to/schrodinger
# or add to ~/.bashrc
echo 'export SCHRODINGER=/opt/schrodinger/2024-3' >> ~/.bashrc
source ~/.bashrc
```

### 2. "Grid file not found"

```bash
# Verify grid file path
ls -l grid-H-removed_2/grid-H-removed_2.zip

# Update in configuration files
# Change grid_zip path in all TOML files
```

### 3. "RDKit not available"

```bash
# Install RDKit
pip install rdkit
# or via conda
conda install -c conda-forge rdkit
```

### 4. Docking times out

- Increase `timeout` parameter in config
- Use "SP" precision instead of "XP" (faster but less accurate)
- Check if Glide process is running: `ps aux | grep glide`

### 5. "Invalid SMILES" errors

- Verify SMILES strings are valid: `python -c "from rdkit import Chem; Chem.MolFromSmiles('your_smiles')"`
- Check CSV encoding (should be UTF-8)
- Ensure no special characters in SMILES

## Performance Optimization

### Single-threaded (Default)
```toml
[scoring]
parallel = 1
```

### Multi-threaded Processing
```toml
[scoring]
parallel = 4
```

### Multi-GPU (if available)
```toml
[transfer_learning]
gpu_ids = [0, 1]
```

### Result Caching

Automatically enabled - re-scoring the same SMILES uses cached results:

```python
scorer.score(molecules, cache_results=True)
scorer.save_results('cache.json')
scorer.load_results('cache.json')  # Load on next run
```

## API Reference

### `GlideDockingScorer`

```python
class GlideDockingScorer:
    def __init__(config: GlideConfig, log_file: Optional[str] = None)
    def score(smiles_list: List[str], cache_results: bool = True) -> List[float]
    def save_results(output_file: str) -> None
    def load_results(input_file: str) -> None
```

### `GlideDockingComponent`

```python
class GlideDockingComponent:
    def invoke(molecules: List[str], **kwargs) -> Dict[str, Any]
    def set_parameters(parameters: Dict[str, Any]) -> None
    def postprocess(scores: List[float]) -> List[float]
```

### `QuinoloneDataProcessor`

```python
class QuinoloneDataProcessor:
    def load_excel(excel_file: str) -> pd.DataFrame
    def filter_by_mic90(df: pd.DataFrame, threshold: float) -> pd.DataFrame
    def process_compounds(df: pd.DataFrame) -> List[QuinoloneCompound]
    def extract_scaffolds() -> Dict[str, List[str]]
    def save_training_data(output_file: str) -> None
```

## Quinolone Chemistry

The integration focuses on **fluoroquinolones**, a class of synthetic antibacterial agents with:

- **Core Structure**: 4-quinolone bicyclic ring system with:
  - 6-membered benzene ring
  - 5-membered pyridone ring
  - Ketone at position 4
  - Carboxylic acid at position 3

- **Typical Substituents**:
  - Position 1: Cyclopropyl-amine or N-alkyl groups
  - Position 6: Fluorine (for enhanced activity)
  - Position 7: Various groups (methoxy, methyl, cyano)
  - Position 8: Methoxy or hydroxyl

- **Examples in Training Data**:
  - Levofloxacin (MIC90: 10 µM)
  - Moxifloxacin (MIC90: 4 µM)
  - Clinafloxacin (MIC90: 4 µM)
  - Sitafloxacin (MIC90: 0.4 µM)

See `quinolone_core.py` for detailed structure definitions and SMARTS patterns.

## Example Usage

### Example 1: Score a Few Molecules

```bash
python src/example_usage.py --example 1
```

### Example 2: Batch Process CSV

```bash
python src/example_usage.py --example 2
```

### Example 3: REINVENT Integration

```bash
python src/example_usage.py --example 3
```

### Example 4: Aggregate Results

```bash
python src/example_usage.py --example 4
```

### Run All Examples

```bash
python src/example_usage.py --example 0 --verbose
```

## Performance Benchmarks

On typical hardware (16 GB RAM, 8 CPU cores):

| Task | Time | Notes |
|------|------|-------|
| Prepare training data | < 1 min | 16 compounds |
| Fine-tune Mol2Mol (5 epochs) | 30-120 min | Depends on model size |
| Score 100 molecules | 5-15 min | Glide SP precision |
| Generate 1000 molecules | 20-60 min | Scoring included |
| Process results | < 1 min | Sorting/filtering |

## Best Practices

1. **Validate SMILES** before scoring
2. **Use appropriate precision** (SP for speed, XP for accuracy)
3. **Cache results** to avoid rescoring
4. **Monitor logs** during long runs
5. **Start with small batches** to test configuration
6. **Use scaffolds** to constrain generation space
7. **Normalize scores** for stable RL training
8. **Validate generated structures** chemically

## Known Limitations

1. **Glide Docking**: Requires pre-computed receptor grid
2. **3D Structure**: RDKit generates reasonable 3D structures but not optimized
3. **Docking Speed**: ~5-30 seconds per molecule (Glide SP)
4. **Memory**: Large molecular libraries (10k+) may require batching
5. **Scaffold Matching**: Requires valid SMARTS patterns

## Contributing

Contributions are welcome! Areas for improvement:

- [ ] Integrate with OpenEye toolkit for better 3D structure preparation
- [ ] Add support for other docking software (AutoDock, Smina, etc.)
- [ ] Implement parallel docking with job scheduling
- [ ] Add more scoring components (ADMET, similarity, etc.)
- [ ] Create web interface for results visualization
- [ ] Add unit tests and CI/CD pipeline

## References

- REINVENT: https://github.com/MolecularAI/REINVENT4
- Glide: https://www.schrodinger.com/products/glide
- Quinolones: https://en.wikipedia.org/wiki/Quinolone
- RDKit: https://www.rdkit.org/

## License

GNU Affero General Public License v3.0 (AGPL-3.0)

## Contact & Support

For issues or questions:
1. Check the troubleshooting section above
2. Review log files for error details
3. Check Glide output in working directories
4. Verify Schrödinger installation

## Citation

If you use this integration in published work, please cite:

```
Ahmed et al., 2026. REINVENT + Glide Docking Integration for 
Structure-Based Quinolone Generation. [Your Institution]
```

---

**Last Updated**: March 2026  
**Version**: 1.0  
**Tested with**: REINVENT4, Schrödinger 2024-3, RDKit 2023.09, Python 3.10+
