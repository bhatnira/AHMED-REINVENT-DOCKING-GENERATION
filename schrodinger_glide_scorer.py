#!/usr/bin/env python3
"""
Schrödinger Pipeline Integration for REINVENT + Glide Docking

This module integrates Schrödinger's tools:
- LigPrep: For ligand structure preparation and protonation
- Glide: For molecular docking

Features:
- SMILES to 3D conversion using RDKit
- LigPrep for professional ligand preparation
- Glide docking with pre-computed grid
- Score parsing and conversion to RL rewards
- Production-ready error handling and logging
"""

import os
import sys
import json
import logging
import tempfile
import shutil
import subprocess
from pathlib import Path
from typing import List, Dict, Optional, Tuple
import numpy as np
from datetime import datetime

try:
    from rdkit import Chem
    from rdkit.Chem import AllChem
    HAS_RDKIT = True
except ImportError:
    HAS_RDKIT = False


# ============================================================================
# Configuration
# ============================================================================

class SchrodingerConfig:
    """Configuration for Schrödinger tools."""
    
    def __init__(self, schrodinger_path: str = None, grid_zip: str = None):
        """
        Initialize configuration.
        
        Args:
            schrodinger_path: Path to Schrödinger installation
            grid_zip: Path to Glide grid file
        """
        # Find Schrödinger installation
        if schrodinger_path is None:
            schrodinger_path = os.getenv("SCHRODINGER")
        
        if schrodinger_path is None:
            # Default locations
            default_paths = [
                "/opt/schrodinger/schrodinger2026-1",
                "/opt/schrodinger/2024-3",
                "/opt/schrodinger",
                os.path.expanduser("~/schrodinger2026-1"),
            ]
            for path in default_paths:
                if os.path.exists(path):
                    schrodinger_path = path
                    break
        
        if schrodinger_path is None or not os.path.exists(schrodinger_path):
            raise ValueError(
                f"Schrödinger installation not found. "
                f"Set SCHRODINGER environment variable or provide schrodinger_path"
            )
        
        self.schrodinger_path = Path(schrodinger_path)
        
        # Find tools
        self.ligprep = self.schrodinger_path / "ligprep"
        self.glide = self.schrodinger_path / "glide"
        self.prepwizard = self.schrodinger_path / "utilities" / "prepwizard"
        
        # Verify tools exist
        if not self.ligprep.exists():
            raise FileNotFoundError(f"LigPrep not found at: {self.ligprep}")
        
        if not self.glide.exists():
            raise FileNotFoundError(f"Glide not found at: {self.glide}")
        
        # Grid file
        if grid_zip is None:
            raise ValueError("grid_zip parameter is required")
        
        if not os.path.exists(grid_zip):
            raise FileNotFoundError(f"Glide grid file not found: {grid_zip}")
        
        self.grid_zip = Path(grid_zip)
    
    def __str__(self):
        return (
            f"SchrodingerConfig:\n"
            f"  Path: {self.schrodinger_path}\n"
            f"  LigPrep: {self.ligprep}\n"
            f"  Glide: {self.glide}\n"
            f"  Grid: {self.grid_zip}"
        )


def setup_logger(name: str, log_file: Optional[str] = None) -> logging.Logger:
    """Setup logger."""
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)
    
    # Console
    console = logging.StreamHandler(sys.stdout)
    console.setLevel(logging.INFO)
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    console.setFormatter(formatter)
    logger.addHandler(console)
    
    # File
    if log_file:
        fh = logging.FileHandler(log_file)
        fh.setLevel(logging.DEBUG)
        file_formatter = logging.Formatter(
            '%(asctime)s [%(levelname)s] %(message)s'
        )
        fh.setFormatter(file_formatter)
        logger.addHandler(fh)
    
    return logger


# ============================================================================
# Ligand Preparation
# ============================================================================

class LigandPreparator:
    """Prepare ligands using Schrödinger tools."""
    
    def __init__(self, config: SchrodingerConfig, logger: logging.Logger = None):
        """
        Initialize preparator.
        
        Args:
            config: SchrodingerConfig instance
            logger: Logger instance
        """
        self.config = config
        self.logger = logger or setup_logger('LigandPreparator')
    
    def smiles_to_sdf(self, smiles: str, output_sdf: str) -> bool:
        """
        Convert SMILES to SDF using RDKit.
        
        Args:
            smiles: SMILES string
            output_sdf: Output SDF file path
            
        Returns:
            True if successful
        """
        if not HAS_RDKIT:
            self.logger.error("RDKit not available for SMILES conversion")
            return False
        
        try:
            mol = Chem.MolFromSmiles(smiles)
            if mol is None:
                self.logger.warning(f"Invalid SMILES: {smiles}")
                return False
            
            # Add hydrogens
            mol = Chem.AddHs(mol)
            
            # Generate 3D coordinates
            AllChem.EmbedMolecule(mol, randomSeed=42)
            # Use modern MMFF force field
            try:
                AllChem.MMFFOptimizeMolecule(mol)
            except:
                # Fallback: if MMFF fails, try simpler approach
                try:
                    AllChem.UFFOptimizeMolecule(mol)
                except:
                    pass  # Continue even if optimization fails
            
            # Remove hydrogens for LigPrep
            mol = Chem.RemoveHs(mol)
            
            # Write SDF
            writer = Chem.SDWriter(output_sdf)
            writer.write(mol)
            writer.close()
            
            return True
        
        except Exception as e:
            self.logger.error(f"Error converting SMILES to SDF: {str(e)}")
            return False
    
    def ligprep_prepare(self, input_sdf: str, output_mae: str) -> bool:
        """
        Prepare ligand using LigPrep.
        
        LigPrep adds hydrogens, generates ionization states, and optimizes geometry.
        
        Args:
            input_sdf: Input SDF file
            output_mae: Output MAE file
            
        Returns:
            True if successful
        """
        try:
            # Get output directory - LigPrep 2026-1 requires output file in cwd
            output_dir = os.path.dirname(os.path.abspath(output_mae))
            output_file = os.path.basename(output_mae)
            input_file = os.path.basename(input_sdf) if os.path.dirname(input_sdf) == output_dir else input_sdf
            
            # Create command with relative paths
            cmd = [
                str(self.config.ligprep),
                "-isd", input_file if os.path.dirname(input_sdf) == output_dir else input_sdf,
                "-omae", output_file,
                "-ph", "7.4",  # Effective pH
                "-epik",  # Use Epik for ionization
                "-s", "1",  # Keep single best ionization state
                "-bff", "14",  # OPLS_2005 force field (numeric code)
                "-WAIT",  # Wait for completion
            ]
            
            self.logger.debug(f"Running LigPrep in {output_dir}: {' '.join(cmd)}")
            
            # Run in output directory to avoid path issues
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=300,
                cwd=output_dir  # Important: run in the output directory
            )
            
            if result.returncode != 0:
                self.logger.error(f"LigPrep failed: {result.stderr}")
                return False
            
            return True
        
        except subprocess.TimeoutExpired:
            self.logger.error("LigPrep timed out")
            return False
        except Exception as e:
            self.logger.error(f"Error running LigPrep: {str(e)}")
            return False
    
    def prepare_ligand(self, smiles: str, work_dir: str) -> Optional[str]:
        """
        Full ligand preparation pipeline.
        
        Args:
            smiles: SMILES string
            work_dir: Working directory
            
        Returns:
            Path to prepared MAE file, or None if failed
        """
        try:
            work_path = Path(work_dir)
            work_path.mkdir(parents=True, exist_ok=True)
            
            # Convert SMILES to SDF
            sdf_file = work_path / "ligand.sdf"
            if not self.smiles_to_sdf(smiles, str(sdf_file)):
                return None
            
            # Prepare with LigPrep
            mae_file = work_path / "ligand_prepared.mae"
            if not self.ligprep_prepare(str(sdf_file), str(mae_file)):
                return None
            
            if not mae_file.exists():
                self.logger.error(f"LigPrep output not found: {mae_file}")
                return None
            
            return str(mae_file)
        
        except Exception as e:
            self.logger.error(f"Error preparing ligand: {str(e)}")
            return None


# ============================================================================
# Glide Docking
# ============================================================================

class GlideDocking:
    """Run Glide docking calculations."""
    
    def __init__(self, config: SchrodingerConfig, logger: logging.Logger = None):
        """
        Initialize docking engine.
        
        Args:
            config: SchrodingerConfig instance
            logger: Logger instance
        """
        self.config = config
        self.logger = logger or setup_logger('GlideDocking')
    
    def dock_ligand(self, ligand_mae: str, work_dir: str, precision: str = "SP") -> Optional[Dict]:
        """
        Dock a ligand into the Glide grid.
        
        Args:
            ligand_mae: Path to prepared ligand MAE file
            work_dir: Working directory for Glide output
            precision: "SP" (Standard) or "XP" (Extra Precision)
            
        Returns:
            Dictionary with docking results, or None if failed
        """
        try:
            work_path = Path(work_dir)
            work_path.mkdir(parents=True, exist_ok=True)
            
            job_name = "glide_dock"
            
            # Create Glide input file (.in format)
            # This is the proper way to call Glide in 2026-1
            glide_in = work_path / f"{job_name}.in"
            
            with open(glide_in, 'w') as f:
                # Glide input file format - use UPPERCASE keywords without underscores
                f.write(f"GRIDFILE {os.path.abspath(self.config.grid_zip)}\n")
                f.write(f"LIGANDFILE {os.path.abspath(ligand_mae)}\n")
                f.write(f"PRECISION {precision}\n")
                f.write("DOCKING_METHOD confgen\n")
                f.write("POSTDOCK true\n")
                f.write("WRITE_CSV true\n")
            
            self.logger.debug(f"Created Glide input file: {glide_in}")
            
            # Run Glide with input file
            cmd = [
                str(self.config.glide),
                "-WAIT",
                "-NOJOBID",  # Run without job server (compatible with 2026-1)
                "-OVERWRITE",  # Overwrite if output exists
                str(glide_in.name),  # Use just the filename, not full path
            ]
            
            self.logger.debug(f"Running Glide: {' '.join(cmd)}")
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=600,
                cwd=str(work_path)
            )
            
            if result.returncode != 0:
                self.logger.error(f"Glide failed (rc={result.returncode})")
                if result.stderr:
                    self.logger.error(f"STDERR: {result.stderr[:500]}")
                if result.stdout:
                    self.logger.debug(f"STDOUT: {result.stdout[:500]}")
                return None
            
            # Parse output
            return self._parse_glide_output(work_path, job_name)
        
        except subprocess.TimeoutExpired:
            self.logger.error("Glide docking timed out")
            return None
        except Exception as e:
            self.logger.error(f"Error running Glide: {str(e)}")
            return None
    
    def _parse_glide_output(self, work_dir: Path, job_name: str) -> Optional[Dict]:
        """Parse Glide output files."""
        try:
            # Look for output files
            poses_file = work_dir / f"{job_name}_pv.maegz"
            csv_file = work_dir / f"{job_name}.csv"
            
            docking_score = None
            
            # Try CSV first (faster)
            if csv_file.exists():
                docking_score = self._extract_score_from_csv(str(csv_file))
            
            if docking_score is None and poses_file.exists():
                # Try MAEGZ
                docking_score = self._extract_score_from_maegz(str(poses_file))
            
            if docking_score is None:
                self.logger.warning(f"No docking score found in {work_dir}")
                return None
            
            return {
                'docking_score': docking_score,
                'poses_file': str(poses_file) if poses_file.exists() else None,
                'output_dir': str(work_dir)
            }
        
        except Exception as e:
            self.logger.error(f"Error parsing Glide output: {str(e)}")
            return None
    
    def _extract_score_from_csv(self, csv_file: str) -> Optional[float]:
        """Extract docking score from CSV file."""
        try:
            with open(csv_file, 'r') as f:
                lines = f.readlines()
            
            if len(lines) < 2:
                return None
            
            # Parse header
            header = lines[0].strip().split(',')
            score_idx = None
            
            for i, col in enumerate(header):
                if 'docking' in col.lower() and 'score' in col.lower():
                    score_idx = i
                    break
            
            if score_idx is None:
                self.logger.debug(f"Docking score column not found. Header: {header}")
                return None
            
            # Get best (most negative) score
            scores = []
            for line in lines[1:]:
                try:
                    score = float(line.strip().split(',')[score_idx])
                    scores.append(score)
                except (ValueError, IndexError):
                    continue
            
            if scores:
                return min(scores)  # Most negative is best
        
        except Exception as e:
            self.logger.warning(f"Error parsing CSV: {str(e)}")
        
        return None
    
    def _extract_score_from_maegz(self, maegz_file: str) -> Optional[float]:
        """Extract docking score from MAEGZ file."""
        try:
            import subprocess
            
            # Use Python script to extract property
            script = f"""
from schrodinger import structure
st = structure.StructureReader('{maegz_file}').next()
if 'r_i_docking_score' in st.property:
    print(st.property['r_i_docking_score'])
"""
            
            result = subprocess.run(
                [str(self.config.schrodinger_path / "run"), "-c", script],
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode == 0 and result.stdout.strip():
                return float(result.stdout.strip())
        
        except Exception as e:
            self.logger.debug(f"Could not extract MAEGZ score: {str(e)}")
        
        return None


# ============================================================================
# Integrated Scorer
# ============================================================================

class SchrodingerGlideDockingScorer:
    """
    Integrated Schrödinger pipeline for docking and scoring.
    
    Uses LigPrep for ligand preparation and Glide for docking.
    """
    
    def __init__(self, grid_zip: str, schrodinger_path: str = None, 
                 log_file: str = None, precision: str = "SP"):
        """
        Initialize scorer.
        
        Args:
            grid_zip: Path to Glide grid file
            schrodinger_path: Path to Schrödinger installation
            log_file: Log file path
            precision: "SP" or "XP"
        """
        self.config = SchrodingerConfig(schrodinger_path, grid_zip)
        self.logger = setup_logger('SchrodingerGlideDockingScorer', log_file)
        
        self.preparator = LigandPreparator(self.config, self.logger)
        self.docking = GlideDocking(self.config, self.logger)
        self.precision = precision
        
        self.results_cache = {}
        
        self.logger.info(f"Initialized Schrödinger Glide Scorer")
        self.logger.info(str(self.config))
    
    def score(self, smiles_list: List[str]) -> List[float]:
        """
        Score a list of SMILES using Schrödinger pipeline.
        
        Args:
            smiles_list: List of SMILES strings
            
        Returns:
            List of docking-based scores
        """
        self.logger.info(f"Scoring {len(smiles_list)} molecules using Schrödinger pipeline")
        
        scores = []
        
        with tempfile.TemporaryDirectory(prefix='schrodinger_') as temp_root:
            for i, smiles in enumerate(smiles_list):
                self.logger.info(f"[{i+1}/{len(smiles_list)}] Scoring: {smiles[:50]}")
                
                # Check cache
                if smiles in self.results_cache:
                    score = self.results_cache[smiles]
                    self.logger.info(f"Using cached score: {score:.4f}")
                    scores.append(score)
                    continue
                
                # Score molecule
                mol_dir = Path(temp_root) / f"mol_{i}"
                score = self._score_molecule(smiles, str(mol_dir))
                scores.append(score)
                self.results_cache[smiles] = score
        
        self.logger.info(f"Scoring complete. Mean score: {np.mean(scores):.4f}")
        return scores
    
    def _score_molecule(self, smiles: str, work_dir: str) -> float:
        """Score a single molecule."""
        try:
            # Prepare ligand with LigPrep
            mae_file = self.preparator.prepare_ligand(smiles, work_dir)
            if mae_file is None:
                self.logger.error(f"Ligand preparation failed: {smiles}")
                return 0.0
            
            # Dock with Glide
            dock_result = self.docking.dock_ligand(mae_file, work_dir, self.precision)
            if dock_result is None:
                self.logger.error(f"Docking failed: {smiles}")
                return 0.0
            
            # Convert to reward
            docking_score = dock_result['docking_score']
            reward = self._score_to_reward(docking_score)
            
            self.logger.info(f"Score: {reward:.4f} (docking: {docking_score:.4f})")
            return reward
        
        except Exception as e:
            self.logger.error(f"Error scoring {smiles}: {str(e)}")
            return 0.0
    
    def _score_to_reward(self, docking_score: float) -> float:
        """Convert docking score to RL reward."""
        # More negative = better binding
        # Convert to reward where higher is better
        reward = np.exp(docking_score / 4.0)
        return min(max(float(reward), 0.0), 10.0)
    
    def save_results(self, output_file: str):
        """Save results to JSON."""
        with open(output_file, 'w') as f:
            json.dump(self.results_cache, f, indent=2)
        self.logger.info(f"Results saved to {output_file}")


# ============================================================================
# CLI Interface
# ============================================================================

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Schrödinger + Glide Docking Scorer",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python schrodinger_glide_scorer.py \\
    --grid /path/to/grid.zip \\
    --smiles "CCO" "CC(C)O"
  
  python schrodinger_glide_scorer.py \\
    --grid /path/to/grid.zip \\
    --input smiles.txt \\
    --output results.json
        """)
    
    parser.add_argument('--grid', type=str, required=True,
                        help='Path to Glide grid file')
    parser.add_argument('--smiles', type=str, nargs='+',
                        help='SMILES strings to score')
    parser.add_argument('--input', type=str,
                        help='Input file with SMILES')
    parser.add_argument('--output', type=str,
                        help='Output JSON file')
    parser.add_argument('--schrodinger-path', type=str,
                        help='Path to Schrödinger installation')
    parser.add_argument('--precision', type=str, choices=['SP', 'XP'],
                        default='SP', help='Glide precision')
    parser.add_argument('--log-file', type=str,
                        help='Log file path')
    
    args = parser.parse_args()
    
    # Get SMILES list
    smiles_list = []
    if args.smiles:
        smiles_list.extend(args.smiles)
    if args.input:
        with open(args.input) as f:
            smiles_list.extend(line.strip() for line in f if line.strip())
    
    if not smiles_list:
        parser.error("No SMILES provided")
    
    # Create scorer
    scorer = SchrodingerGlideDockingScorer(
        grid_zip=args.grid,
        schrodinger_path=args.schrodinger_path,
        log_file=args.log_file,
        precision=args.precision
    )
    
    # Score
    scores = scorer.score(smiles_list)
    
    # Output
    print("\n" + "="*80)
    print("SCORING RESULTS")
    print("="*80)
    for smiles, score in zip(smiles_list, scores):
        print(f"{smiles:60s} -> {score:8.4f}")
    
    # Save if requested
    if args.output:
        scorer.save_results(args.output)
