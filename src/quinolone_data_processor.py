#!/usr/bin/env python3
"""
Quinolone Data Preparation and Results Processing Script

This script handles:
1. Extracting quinolone data from the Excel file with MIC90 filtering
2. Validating SMILES and structures
3. Extracting and analyzing quinolone scaffolds
4. Preparing training data for REINVENT
5. Processing and organizing results after generation
6. Sorting results by docking scores
"""

import os
import sys
import json
import logging
import argparse
import tempfile
from pathlib import Path
from dataclasses import dataclass, asdict
import pandas as pd
import numpy as np
from datetime import datetime

try:
    from rdkit import Chem
    from rdkit.Chem import AllChem, Scaffolds
    HAS_RDKIT = True
except ImportError:
    HAS_RDKIT = False
    print("Warning: RDKit not available. Some functionality will be limited.")


# ============================================================================
# Configuration
# ============================================================================

EXCEL_FILE = "quinolones_MIC_with_structures (1).xlsx"
MIC90_THRESHOLD = 50.0  # μM
CSV_OUTPUT = "quinolones_training_data.csv"
SCAFFOLD_OUTPUT = "quinolone_scaffolds.json"
RESULTS_OUTPUT_DIR = "docking_results"


@dataclass
class QuinoloneCompound:
    """Represents a quinolone compound with metadata."""
    compound_name: str
    smiles: str
    mic90: float
    scaffold: str = None
    is_valid: bool = True
    
    def to_dict(self):
        return asdict(self)


class QuinoloneDataProcessor:
    """Handles quinolone data extraction, validation, and processing."""
    
    def __init__(self, log_file="data_processing.log"):
        self.logger = self._setup_logger(log_file)
        self.compounds = []
        self.scaffolds = {}
        self.has_rdkit = HAS_RDKIT
    
    def _setup_logger(self, log_file):
        """Setup logging."""
        logger = logging.getLogger("QuinoloneDataProcessor")
        logger.setLevel(logging.INFO)
        
        formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)
        
        if log_file:
            file_handler = logging.FileHandler(log_file)
            file_handler.setFormatter(formatter)
            logger.addHandler(file_handler)
        
        return logger
    
    def load_excel(self, excel_file: str) -> pd.DataFrame:
        """Load and parse the Excel file."""
        self.logger.info(f"Loading Excel file: {excel_file}")
        
        try:
            df = pd.read_excel(excel_file, sheet_name=0)
            self.logger.info(f"Loaded {len(df)} rows from Excel")
            return df
        except Exception as e:
            self.logger.error(f"Error loading Excel: {str(e)}")
            raise
    
    def filter_by_mic90(self, df: pd.DataFrame, threshold: float) -> pd.DataFrame:
        """Filter compounds by MIC90 threshold (numeric values only)."""
        self.logger.info(f"Filtering compounds by MIC90 <= {threshold} μM")
        
        # Convert to numeric
        df['MIC90_numeric'] = pd.to_numeric(df['MIC90 (μM)'], errors='coerce')
        
        # Filter for numeric and <= threshold
        filtered = df[
            (df['MIC90_numeric'] <= threshold) &
            (df['MIC90_numeric'].notna()) &
            (df['SMILES'].notna()) &
            (df['Compound'].notna())
        ].copy()
        
        self.logger.info(f"Filtered to {len(filtered)} compounds with MIC90 <= {threshold} μM")
        return filtered
    
    def validate_smiles(self, smiles: str) -> bool:
        """Validate a SMILES string."""
        if not self.has_rdkit:
            return True
        
        try:
            mol = Chem.MolFromSmiles(smiles)
            return mol is not None
        except Exception:
            return False
    
    def extract_scaffold(self, smiles: str) -> str:
        """Extract Murcko scaffold from SMILES."""
        if not self.has_rdkit:
            return None
        
        try:
            mol = Chem.MolFromSmiles(smiles)
            if mol is None:
                return None
            
            # Get Murcko scaffold using correct import
            try:
                from rdkit.Chem.Scaffolds import MurckoScaffold
                scaffold = MurckoScaffold.GetScaffoldForMol(mol)
            except (ImportError, AttributeError):
                # Fallback: use generic scaffold approach
                from rdkit.Chem import RemoveAllHs
                mol_no_h = RemoveAllHs(mol)
                # Return original molecule as fallback
                scaffold = mol_no_h
            
            scaffold_smiles = Chem.MolToSmiles(scaffold)
            return scaffold_smiles
        except Exception as e:
            self.logger.warning(f"Error extracting scaffold: {str(e)}")
            return None
    
    def process_compounds(self, df: pd.DataFrame) -> list:
        """Process and validate all compounds."""
        self.logger.info(f"Processing {len(df)} compounds")
        
        compounds = []
        invalid_count = 0
        
        for idx, row in df.iterrows():
            compound = QuinoloneCompound(
                compound_name=row['Compound'],
                smiles=row['SMILES'],
                mic90=row['MIC90_numeric'],
            )
            
            # Validate SMILES
            if self.validate_smiles(compound.smiles):
                # Extract scaffold
                compound.scaffold = self.extract_scaffold(compound.smiles)
                compound.is_valid = True
                self.logger.debug(f"✓ {compound.compound_name}: valid")
            else:
                compound.is_valid = False
                invalid_count += 1
                self.logger.warning(f"✗ {compound.compound_name}: invalid SMILES")
            
            compounds.append(compound)
        
        self.compounds = compounds
        self.logger.info(f"Processing complete: {len(compounds) - invalid_count} valid, {invalid_count} invalid")
        return compounds
    
    def extract_scaffolds(self) -> dict:
        """Extract and count unique scaffolds."""
        self.logger.info("Extracting unique scaffolds")
        
        scaffolds = {}
        for compound in self.compounds:
            if compound.is_valid and compound.scaffold:
                if compound.scaffold not in scaffolds:
                    scaffolds[compound.scaffold] = []
                scaffolds[compound.scaffold].append(compound.compound_name)
        
        self.logger.info(f"Found {len(scaffolds)} unique scaffolds")
        for scaffold, compounds in sorted(scaffolds.items(), key=lambda x: -len(x[1]))[:5]:
            self.logger.info(f"  {scaffold[:50]}... ({len(compounds)} compounds)")
        
        self.scaffolds = scaffolds
        return scaffolds
    
    def save_training_data(self, output_file: str) -> None:
        """Save processed data to CSV."""
        self.logger.info(f"Saving training data to {output_file}")
        
        data = [
            {
                'Compound': c.compound_name,
                'SMILES': c.smiles,
                'MIC90 (μM)': c.mic90,
                'MIC90_numeric': c.mic90,
                'Scaffold': c.scaffold,
                'Valid': c.is_valid,
            }
            for c in self.compounds if c.is_valid
        ]
        
        df = pd.DataFrame(data)
        df.to_csv(output_file, index=False)
        self.logger.info(f"Saved {len(df)} compounds to {output_file}")
    
    def save_scaffolds(self, output_file: str) -> None:
        """Save scaffold analysis to JSON."""
        self.logger.info(f"Saving scaffold analysis to {output_file}")
        
        scaffold_data = {
            'unique_scaffolds': len(self.scaffolds),
            'total_compounds': len(self.compounds),
            'scaffolds': {
                scaffold: {
                    'count': len(compounds),
                    'compounds': compounds,
                    'smiles': scaffold,
                }
                for scaffold, compounds in self.scaffolds.items()
            }
        }
        
        with open(output_file, 'w') as f:
            json.dump(scaffold_data, f, indent=2)
        self.logger.info(f"Saved scaffold analysis to {output_file}")
    
    def generate_summary_report(self) -> str:
        """Generate a summary report of the data."""
        valid_compounds = [c for c in self.compounds if c.is_valid]
        
        report = f"""
╔════════════════════════════════════════════════════════════════════════════════╗
║                    QUINOLONE DATA SUMMARY REPORT                              ║
╚════════════════════════════════════════════════════════════════════════════════╝

Data Source: {EXCEL_FILE}
Filter Criteria: MIC90 (μM) ≤ {MIC90_THRESHOLD}

COMPOUNDS:
  Total loaded:           {len(self.compounds)}
  Valid (MIC90 ≤ {MIC90_THRESHOLD}): {len(valid_compounds)}
  Invalid SMILES:         {len(self.compounds) - len(valid_compounds)}

MIC90 STATISTICS (Valid Compounds):
  Minimum:                {min([c.mic90 for c in valid_compounds]):.2f} μM
  Maximum:                {max([c.mic90 for c in valid_compounds]):.2f} μM
  Mean:                   {np.mean([c.mic90 for c in valid_compounds]):.2f} μM
  Median:                 {np.median([c.mic90 for c in valid_compounds]):.2f} μM

SCAFFOLD ANALYSIS:
  Unique scaffolds:       {len(self.scaffolds)}
  Most common scaffold:   {self._get_most_common_scaffold()}

VALID COMPOUNDS (SMILES):
"""
        
        for compound in sorted(valid_compounds, key=lambda x: x.mic90):
            report += f"\n  {compound.compound_name:30s} MIC90={compound.mic90:6.2f} μM"
        
        report += f"""

OUTPUT FILES:
  Training data:  {CSV_OUTPUT}
  Scaffolds:      {SCAFFOLD_OUTPUT}
  Results dir:    {RESULTS_OUTPUT_DIR}

NEXT STEPS:
  1. Fine-tune REINVENT Mol2Mol model: 
     python -m reinvent --config mol2mol_quinolone_finetune.toml
  
  2. Generate novel quinolones with Glide docking:
     python -m reinvent --config sampling_quinolone_glide.toml
  
  3. Analyze results:
     python process_results.py --input generated_quinolones.smi --output {RESULTS_OUTPUT_DIR}

╔════════════════════════════════════════════════════════════════════════════════╗
"""
        return report
    
    def _get_most_common_scaffold(self):
        """Get the most common scaffold."""
        if not self.scaffolds:
            return "N/A"
        most_common = max(self.scaffolds.items(), key=lambda x: len(x[1]))
        return f"{most_common[0][:40]}... ({len(most_common[1])} compounds)"


class ResultsProcessor:
    """Process and organize results from REINVENT generation."""
    
    def __init__(self, output_dir: str = RESULTS_OUTPUT_DIR, log_file: str = "results_processing.log"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.logger = self._setup_logger(log_file)
    
    def _setup_logger(self, log_file):
        """Setup logging."""
        logger = logging.getLogger("ResultsProcessor")
        logger.setLevel(logging.INFO)
        
        formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)
        
        if log_file:
            file_handler = logging.FileHandler(log_file)
            file_handler.setFormatter(formatter)
            logger.addHandler(file_handler)
        
        return logger
    
    def process_generation_results(self, input_file: str, score_bounds: tuple = (None, None)):
        """
        Process REINVENT generation results.
        
        Args:
            input_file: Path to generated SMILES file
            score_bounds: Tuple of (min_score, max_score) for filtering
        """
        self.logger.info(f"Processing results from {input_file}")
        
        # Load results
        if input_file.endswith('.csv'):
            df = pd.read_csv(input_file)
        elif input_file.endswith('.smi'):
            df = pd.read_csv(input_file, sep=' ', header=None, names=['SMILES', 'ID'])
        else:
            self.logger.error(f"Unsupported file format: {input_file}")
            return None
        
        self.logger.info(f"Loaded {len(df)} molecules")
        
        # Apply filters
        if score_bounds[0] is not None and 'score' in df.columns:
            df = df[df['score'] >= score_bounds[0]]
        if score_bounds[1] is not None and 'score' in df.columns:
            df = df[df['score'] <= score_bounds[1]]
        
        # Sort by score
        if 'score' in df.columns or 'docking_score' in df.columns:
            score_col = 'score' if 'score' in df.columns else 'docking_score'
            df = df.sort_values(score_col, ascending=False)
        
        return df
    
    def create_sorted_results_file(self, df: pd.DataFrame, output_suffix: str = "sorted"):
        """Create a sorted results file."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_file = self.output_dir / f"results_{output_suffix}_{timestamp}.csv"
        
        df.to_csv(output_file, index=False)
        self.logger.info(f"Saved sorted results to {output_file}")
        return output_file
    
    def generate_results_report(self, df: pd.DataFrame) -> str:
        """Generate a summary report of results."""
        report = f"""
╔════════════════════════════════════════════════════════════════════════════════╗
║                         GENERATION RESULTS SUMMARY                            ║
╚════════════════════════════════════════════════════════════════════════════════╝

Generated Molecules: {len(df)}
Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

TOP 10 MOLECULES (by docking score):
"""
        
        # Find score column
        score_col = None
        for col in ['score', 'docking_score', 'glide_score']:
            if col in df.columns:
                score_col = col
                break
        
        if score_col:
            for idx, row in df.head(10).iterrows():
                report += f"\n  {idx+1:2d}. Score: {row[score_col]:8.4f} | SMILES: {row['SMILES'][:60]}..."
        else:
            for idx, row in df.head(10).iterrows():
                report += f"\n  {idx+1:2d}. {row['SMILES'][:70]}"
        
        report += """

STATISTICS:
"""
        if score_col:
            report += f"  Mean score:     {df[score_col].mean():.4f}\n"
            report += f"  Median score:   {df[score_col].median():.4f}\n"
            report += f"  Std dev:        {df[score_col].std():.4f}\n"
            report += f"  Min score:      {df[score_col].min():.4f}\n"
            report += f"  Max score:      {df[score_col].max():.4f}\n"
        
        report += f"""

╔════════════════════════════════════════════════════════════════════════════════╗
"""
        return report


# ============================================================================
# Main workflow
# ============================================================================

def main():
    """Main processing workflow."""
    parser = argparse.ArgumentParser(
        description="Quinolone Data Preparation and Results Processing",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Prepare training data
  python quinolone_data_processor.py --mode prepare
  
  # Process generation results
  python quinolone_data_processor.py --mode process --input generated_quinolones.smi
  
  # Full workflow
  python quinolone_data_processor.py --mode all
        """)
    
    parser.add_argument('--mode', type=str, choices=['prepare', 'process', 'all'], 
                        default='all', help='Processing mode')
    parser.add_argument('--input', type=str, help='Input file for results processing')
    parser.add_argument('--output-dir', type=str, default=RESULTS_OUTPUT_DIR,
                        help='Output directory for results')
    parser.add_argument('--mic90-threshold', type=float, default=MIC90_THRESHOLD,
                        help='MIC90 threshold (μM)')
    parser.add_argument('--verbose', action='store_true', help='Verbose logging')
    
    args = parser.parse_args()
    
    # Setup logging
    log_level = logging.DEBUG if args.verbose else logging.INFO
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Data preparation
    if args.mode in ['prepare', 'all']:
        print("\n" + "="*80)
        print("DATA PREPARATION")
        print("="*80)
        
        processor = QuinoloneDataProcessor()
        
        # Load and process data
        df = processor.load_excel(EXCEL_FILE)
        filtered = processor.filter_by_mic90(df, args.mic90_threshold)
        compounds = processor.process_compounds(filtered)
        scaffolds = processor.extract_scaffolds()
        
        # Save outputs
        processor.save_training_data(CSV_OUTPUT)
        processor.save_scaffolds(SCAFFOLD_OUTPUT)
        
        # Print report
        report = processor.generate_summary_report()
        print(report)
    
    # Results processing
    if args.mode in ['process', 'all']:
        if args.input:
            print("\n" + "="*80)
            print("RESULTS PROCESSING")
            print("="*80)
            
            results_processor = ResultsProcessor(args.output_dir)
            
            # Process results
            df = results_processor.process_generation_results(args.input)
            if df is not None:
                # Save sorted results
                output_file = results_processor.create_sorted_results_file(df)
                
                # Print report
                report = results_processor.generate_results_report(df)
                print(report)
        elif args.mode == 'process':
            print("Error: --input required for 'process' mode")
            sys.exit(1)


if __name__ == "__main__":
    main()
