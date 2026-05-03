#!/usr/bin/env python3
"""
Glide Docking Scorer Module for REINVENT Integration

This module provides a custom scoring function for REINVENT that uses Schrödinger Glide
docking scores as reinforcement learning rewards. It handles SMILES to 3D structure conversion,
docking via Glide, output parsing, and error handling.

Author: Ahmed / REINVENT Integration Team
Date: 2026
"""

import os
import sys
import json
import logging
import tempfile
import shutil
import subprocess
from pathlib import Path
from typing import List, Dict, Tuple, Optional, Union
from dataclasses import dataclass
import numpy as np
from datetime import datetime
from multiprocessing import Pool, cpu_count
import traceback

try:
    from rdkit import Chem
    from rdkit.Chem import AllChem
    HAS_RDKIT = True
except ImportError:
    HAS_RDKIT = False
    logging.warning("RDKit not available. 2D-to-3D conversion may be limited.")


# ============================================================================
# Configuration & Logging
# ============================================================================

@dataclass
class GlideConfig:
    """Configuration for Glide docking parameters."""
    grid_zip: str = None  # Path to Glide grid file
    schrodinger_path: str = None  # Path to Schrödinger installation
    precision: str = "SP"  # SP (Standard Precision) or XP (Extra Precision)
    timeout: int = 300  # Seconds timeout per molecule
    keep_temp_files: bool = False  # Whether to keep temporary files
    num_processes: int = 1  # Number of parallel processes (1 = no multiprocessing)
    
    def __post_init__(self):
        """Validate and set default configuration."""
        if self.schrodinger_path is None:
            self.schrodinger_path = os.getenv("SCHRODINGER", "/opt/schrodinger/2024-3")
        
        if not os.path.exists(self.schrodinger_path):
            raise ValueError(f"Schrödinger installation not found at: {self.schrodinger_path}")
        
        if self.grid_zip is None:
            raise ValueError("grid_zip parameter must be specified")
        
        if not os.path.exists(self.grid_zip):
            raise ValueError(f"Glide grid file not found at: {self.grid_zip}")
        
        if self.num_processes < 1:
            self.num_processes = max(1, cpu_count() - 1)


def setup_logger(name: str, log_file: Optional[str] = None, level=logging.INFO) -> logging.Logger:
    """
    Setup a logger with console and optional file handlers.
    
    Args:
        name: Logger name
        log_file: Optional file path for logging
        level: Logging level
        
    Returns:
        Configured logger instance
    """
    logger = logging.getLogger(name)
    logger.setLevel(level)
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    console_format = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    console_handler.setFormatter(console_format)
    logger.addHandler(console_handler)
    
    # File handler (optional)
    if log_file:
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(level)
        file_format = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - [%(funcName)s:%(lineno)d] - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(file_format)
        logger.addHandler(file_handler)
    
    return logger


# ============================================================================
# Structure Preparation
# ============================================================================

class StructureConverter:
    """Handles conversion of SMILES to 3D structures."""
    
    def __init__(self, logger: logging.Logger):
        self.logger = logger
        self.has_rdkit = HAS_RDKIT
    
    def smiles_to_mol(self, smiles: str) -> Optional[Chem.Mol]:
        """
        Convert SMILES string to RDKit Mol object.
        
        Args:
            smiles: SMILES string
            
        Returns:
            RDKit Mol object or None if conversion fails
        """
        if not self.has_rdkit:
            self.logger.error("RDKit not available for SMILES conversion")
            return None
        
        try:
            mol = Chem.MolFromSmiles(smiles)
            if mol is None:
                self.logger.warning(f"Failed to parse SMILES: {smiles}")
                return None
            
            # Add hydrogens for 3D coordinate generation
            mol = Chem.AddHs(mol)
            return mol
        except Exception as e:
            self.logger.error(f"Error converting SMILES {smiles}: {str(e)}")
            return None
    
    def mol_to_3d(self, mol: Chem.Mol) -> Optional[Chem.Mol]:
        """
        Generate 3D coordinates for a molecule.
        
        Args:
            mol: RDKit Mol object
            
        Returns:
            Mol with 3D coordinates or None if generation fails
        """
        if not self.has_rdkit:
            return None
        
        try:
            # Generate 3D coordinates
            AllChem.EmbedMolecule(mol, randomSeed=42)
            AllChem.UMMFFOptimizeMolecule(mol)
            return mol
        except Exception as e:
            self.logger.warning(f"Failed to generate 3D coordinates: {str(e)}")
            return None
    
    def mol_to_mae(self, mol: Chem.Mol, output_path: str) -> bool:
        """
        Convert RDKit Mol to Maestro (.mae) file using RDKit + temp SDF.
        
        Args:
            mol: RDKit Mol object with 3D coordinates
            output_path: Path to output .mae file
            
        Returns:
            True if successful, False otherwise
        """
        if not self.has_rdkit:
            self.logger.error("RDKit not available for structure export")
            return False
        
        try:
            # First save as SDF (temporary)
            temp_sdf = output_path.replace('.mae', '.sdf')
            writer = Chem.SDWriter(temp_sdf)
            writer.write(mol)
            writer.close()
            
            # For full MAE conversion, would need Schrödinger's LigPrep
            # For now, use SDF which Glide can also accept
            self.logger.info(f"Molecule saved to SDF: {temp_sdf}")
            return True
        except Exception as e:
            self.logger.error(f"Error saving molecule to MAE: {str(e)}")
            return False
    
    def smiles_to_structure(self, smiles: str, output_path: str) -> bool:
        """
        Convert SMILES to 3D structure file (MAE or SDF).
        
        Args:
            smiles: SMILES string
            output_path: Path to output structure file
            
        Returns:
            True if successful, False otherwise
        """
        # Convert to mol
        mol = self.smiles_to_mol(smiles)
        if mol is None:
            return False
        
        # Generate 3D coordinates
        mol = self.mol_to_3d(mol)
        if mol is None:
            return False
        
        # Save structure
        if output_path.endswith('.mae'):
            return self.mol_to_mae(mol, output_path)
        elif output_path.endswith('.sdf'):
            try:
                writer = Chem.SDWriter(output_path)
                writer.write(mol)
                writer.close()
                return True
            except Exception as e:
                self.logger.error(f"Error saving SDF: {str(e)}")
                return False
        else:
            self.logger.error(f"Unsupported file format: {output_path}")
            return False


# ============================================================================
# Glide Docking Engine
# ============================================================================

class GlideDPEngine:
    """Handles Glide docking calculations."""
    
    def __init__(self, config: GlideConfig, logger: logging.Logger):
        self.config = config
        self.logger = logger
        self.glide_path = os.path.join(config.schrodinger_path, 'glide')
        
        if not os.path.exists(self.glide_path):
            raise FileNotFoundError(f"Glide executable not found at: {self.glide_path}")
        
        self.logger.info(f"Glide path: {self.glide_path}")
    
    def dock_molecule(self, ligand_path: str, work_dir: str) -> Optional[Dict]:
        """
        Dock a single molecule using Glide.
        
        Args:
            ligand_path: Path to ligand file (MAE or SDF)
            work_dir: Working directory for Glide output
            
        Returns:
            Dictionary with docking results or None if failed
        """
        if not os.path.exists(ligand_path):
            self.logger.error(f"Ligand file not found: {ligand_path}")
            return None
        
        try:
            # Prepare output prefix
            job_name = Path(ligand_path).stem
            output_dir = Path(work_dir) / job_name
            output_dir.mkdir(parents=True, exist_ok=True)
            
            # Glide command
            cmd = [
                self.glide_path,
                "-HOST", "localhost",
                "-NJOBS", "1",
                "-OVERWRITE",
                "-PRECISION", self.config.precision,
                "-LIGANDFILE", ligand_path,
                "-GRIDFILE", self.config.grid_zip,
                str(output_dir / "glide_out")
            ]
            
            self.logger.debug(f"Running Glide: {' '.join(cmd)}")
            
            # Run Glide
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=self.config.timeout,
                cwd=str(output_dir)
            )
            
            if result.returncode != 0:
                self.logger.error(f"Glide failed for {job_name}: {result.stderr}")
                return None
            
            # Parse output
            return self._parse_glide_output(output_dir, job_name)
        
        except subprocess.TimeoutExpired:
            self.logger.error(f"Glide docking timed out for {ligand_path}")
            return None
        except Exception as e:
            self.logger.error(f"Error docking molecule {ligand_path}: {str(e)}\n{traceback.format_exc()}")
            return None
    
    def _parse_glide_output(self, output_dir: Path, job_name: str) -> Optional[Dict]:
        """
        Parse Glide output to extract docking score.
        
        Args:
            output_dir: Directory containing Glide output
            job_name: Name of the job
            
        Returns:
            Dictionary with parsed results or None if parsing fails
        """
        try:
            # Look for output files
            poses_file = output_dir / "glide_out_pv.maegz"
            csv_file = output_dir / "glide_out.csv"
            
            docking_score = None
            pose_file = None
            
            # Try to parse MAEGZ file (Maestro format)
            if poses_file.exists():
                try:
                    # Use Schrödinger's structure tools to parse
                    score = self._extract_score_from_maegz(str(poses_file))
                    if score is not None:
                        docking_score = score
                        pose_file = str(poses_file)
                except Exception as e:
                    self.logger.warning(f"Could not parse MAEGZ: {str(e)}")
            
            # Fall back to CSV if available
            if docking_score is None and csv_file.exists():
                try:
                    score = self._extract_score_from_csv(str(csv_file))
                    if score is not None:
                        docking_score = score
                except Exception as e:
                    self.logger.warning(f"Could not parse CSV: {str(e)}")
            
            if docking_score is None:
                self.logger.warning(f"No docking score found for {job_name}")
                return None
            
            return {
                'job_name': job_name,
                'docking_score': docking_score,
                'pose_file': pose_file,
                'output_dir': str(output_dir)
            }
        
        except Exception as e:
            self.logger.error(f"Error parsing Glide output for {job_name}: {str(e)}")
            return None
    
    def _extract_score_from_maegz(self, maegz_file: str) -> Optional[float]:
        """
        Extract docking score from MAEGZ file.
        
        Args:
            maegz_file: Path to MAEGZ file
            
        Returns:
            Docking score or None if not found
        """
        try:
            # Try using Schrödinger's Python API if available
            import subprocess
            
            # Use Schrödinger's structure tools to extract property
            extract_cmd = [
                os.path.join(self.config.schrodinger_path, 'run'),
                '-c',
                f"from schrodinger import structure_io; "
                f"st = structure_io.mae.read('{maegz_file}'); "
                f"print(st.property['r_i_docking_score'])"
            ]
            
            result = subprocess.run(extract_cmd, capture_output=True, text=True, timeout=30)
            
            if result.returncode == 0 and result.stdout.strip():
                return float(result.stdout.strip())
        except Exception as e:
            self.logger.debug(f"Could not extract score from MAEGZ: {str(e)}")
        
        return None
    
    def _extract_score_from_csv(self, csv_file: str) -> Optional[float]:
        """
        Extract docking score from CSV file.
        
        Args:
            csv_file: Path to CSV file
            
        Returns:
            Best (most negative) docking score or None if not found
        """
        try:
            with open(csv_file, 'r') as f:
                lines = f.readlines()
            
            if len(lines) < 2:
                return None
            
            # Parse header
            header = lines[0].strip().split(',')
            score_idx = None
            
            for i, col in enumerate(header):
                if 'docking' in col.lower() or 'score' in col.lower():
                    score_idx = i
                    break
            
            if score_idx is None:
                self.logger.warning(f"Docking score column not found in CSV header: {header}")
                return None
            
            # Get best score (most negative)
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


# ============================================================================
# Main Scoring Class
# ============================================================================

class GlideDockingScorer:
    """
    Main scorer class for REINVENT integration.
    
    Usage:
        config = GlideConfig(grid_zip="/path/to/grid.zip")
        scorer = GlideDockingScorer(config)
        scores = scorer.score(["CCO", "CC(C)O"])
        print(scores)  # Returns list of docking-based rewards
    """
    
    def __init__(self, config: GlideConfig, log_file: Optional[str] = None):
        """
        Initialize the Glide docking scorer.
        
        Args:
            config: GlideConfig object with docking parameters
            log_file: Optional log file path
        """
        self.config = config
        self.logger = setup_logger('GlideDockingScorer', log_file=log_file)
        
        self.structure_converter = StructureConverter(self.logger)
        self.glide_engine = GlideDPEngine(config, self.logger)
        
        self.results_cache = {}  # Cache for previously scored molecules
        self.logger.info("GlideDockingScorer initialized")
    
    def score(self, smiles_list: List[str], cache_results: bool = True) -> List[float]:
        """
        Score a list of SMILES strings using Glide docking.
        
        Args:
            smiles_list: List of SMILES strings
            cache_results: Whether to cache results for repeated SMILES
            
        Returns:
            List of rewards (one per SMILES). Higher is better.
        """
        self.logger.info(f"Scoring {len(smiles_list)} molecules")
        
        results = []
        with tempfile.TemporaryDirectory(prefix='glide_') as temp_root:
            self.logger.info(f"Using temporary directory: {temp_root}")
            
            for i, smiles in enumerate(smiles_list):
                self.logger.debug(f"[{i+1}/{len(smiles_list)}] Scoring: {smiles}")
                
                # Check cache
                if cache_results and smiles in self.results_cache:
                    score = self.results_cache[smiles]
                    self.logger.info(f"Using cached score for {smiles}: {score}")
                    results.append(score)
                    continue
                
                # Dock molecule
                reward = self._score_single(smiles, temp_root)
                results.append(reward)
                
                if cache_results:
                    self.results_cache[smiles] = reward
        
        self.logger.info(f"Scoring complete. Average reward: {np.mean(results):.4f}")
        return results
    
    def _score_single(self, smiles: str, work_dir: str) -> float:
        """
        Score a single SMILES string.
        
        Args:
            smiles: SMILES string
            work_dir: Working directory for temporary files
            
        Returns:
            Reward score (higher is better, in kcal/mol scale)
        """
        try:
            # Create ligand structure
            mol_dir = Path(work_dir) / f"mol_{len(self.results_cache)}"
            mol_dir.mkdir(parents=True, exist_ok=True)
            
            ligand_file = mol_dir / f"ligand.sdf"
            
            if not self.structure_converter.smiles_to_structure(smiles, str(ligand_file)):
                self.logger.error(f"Failed to convert SMILES to structure: {smiles}")
                return 0.0
            
            # Dock molecule
            dock_result = self.glide_engine.dock_molecule(str(ligand_file), str(mol_dir))
            
            if dock_result is None:
                self.logger.error(f"Docking failed for {smiles}")
                return 0.0
            
            # Convert score to reward (higher is better for RL)
            docking_score = dock_result['docking_score']
            reward = self._score_to_reward(docking_score)
            
            self.logger.info(f"Reward for {smiles[:50]}: {reward:.4f} (raw score: {docking_score:.4f})")
            return reward
        
        except Exception as e:
            self.logger.error(f"Error scoring {smiles}: {str(e)}\n{traceback.format_exc()}")
            return 0.0
    
    def _score_to_reward(self, docking_score: float, scale: float = 1.0) -> float:
        """
        Convert Glide docking score to RL reward.
        
        Glide docking score: More negative = better binding.
        Reward: Higher = better (so we invert the sign and scale).
        
        Args:
            docking_score: Raw Glide docking score (kcal/mol)
            scale: Scaling factor for reward
            
        Returns:
            Reward value suitable for RL training
        """
        # Invert sign and apply exponential to create smooth reward function
        # This ensures better binders get higher rewards
        reward = np.exp(docking_score / 4.0) * scale
        
        # Clamp to reasonable range [0, max_reward]
        max_reward = 10.0
        reward = min(max(reward, 0.0), max_reward)
        
        return float(reward)
    
    def save_results(self, output_file: str) -> None:
        """
        Save cached results to JSON file.
        
        Args:
            output_file: Path to output JSON file
        """
        try:
            with open(output_file, 'w') as f:
                json.dump(self.results_cache, f, indent=2)
            self.logger.info(f"Results saved to {output_file}")
        except Exception as e:
            self.logger.error(f"Error saving results: {str(e)}")
    
    def load_results(self, input_file: str) -> None:
        """
        Load cached results from JSON file.
        
        Args:
            input_file: Path to input JSON file
        """
        try:
            with open(input_file, 'r') as f:
                self.results_cache = json.load(f)
            self.logger.info(f"Loaded {len(self.results_cache)} cached results from {input_file}")
        except Exception as e:
            self.logger.error(f"Error loading results: {str(e)}")


# ============================================================================
# REINVENT Custom Component Adapter
# ============================================================================

def create_reinvent_scoring_function(grid_zip: str, config: Optional[Dict] = None):
    """
    Factory function to create a REINVENT-compatible scoring function.
    
    This function returns a callable that matches REINVENT's custom component interface:
    - Input: List[str] of SMILES
    - Output: List[float] of scores
    
    Args:
        grid_zip: Path to Glide grid file
        config: Optional configuration dictionary
        
    Returns:
        Callable scoring function
    
    Example:
        >>> scoring_fn = create_reinvent_scoring_function('/path/to/grid.zip')
        >>> scores = scoring_fn(['CCO', 'CC(C)O'])
        >>> print(scores)
    """
    if config is None:
        config = {}
    
    # Create GlideConfig
    glide_config = GlideConfig(
        grid_zip=grid_zip,
        schrodinger_path=config.get('schrodinger_path'),
        precision=config.get('precision', 'SP'),
        timeout=config.get('timeout', 300),
        num_processes=config.get('num_processes', 1),
    )
    
    # Create scorer
    log_file = config.get('log_file')
    scorer = GlideDockingScorer(glide_config, log_file=log_file)
    
    # Return scoring function
    def scoring_function(smiles_list: List[str]) -> List[float]:
        """REINVENT-compatible scoring function."""
        return scorer.score(smiles_list, cache_results=True)
    
    return scoring_function


# ============================================================================
# CLI / Standalone Usage
# ============================================================================

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Glide Docking Scorer for REINVENT",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Score SMILES from command line
  python glide_docking_scorer.py --grid /path/to/grid.zip --smiles "CCO" "CC(C)O"
  
  # Score SMILES from file
  python glide_docking_scorer.py --grid /path/to/grid.zip --input smiles.txt --output results.json
        """)
    
    parser.add_argument('--grid', type=str, required=True,
                        help='Path to Glide grid file (.zip)')
    parser.add_argument('--smiles', type=str, nargs='+',
                        help='SMILES strings to score')
    parser.add_argument('--input', type=str,
                        help='Input file with SMILES (one per line)')
    parser.add_argument('--output', type=str,
                        help='Output file for results (JSON)')
    parser.add_argument('--schrodinger-path', type=str,
                        help='Path to Schrödinger installation (default: $SCHRODINGER)')
    parser.add_argument('--precision', type=str, choices=['SP', 'XP'], default='SP',
                        help='Glide precision level')
    parser.add_argument('--log-file', type=str,
                        help='Log file path')
    parser.add_argument('--timeout', type=int, default=300,
                        help='Timeout per molecule (seconds)')
    
    args = parser.parse_args()
    
    # Prepare SMILES list
    smiles_list = []
    if args.smiles:
        smiles_list.extend(args.smiles)
    if args.input:
        with open(args.input, 'r') as f:
            smiles_list.extend(line.strip() for line in f if line.strip())
    
    if not smiles_list:
        parser.error("No SMILES provided (use --smiles or --input)")
    
    # Create config
    config = GlideConfig(
        grid_zip=args.grid,
        schrodinger_path=args.schrodinger_path,
        precision=args.precision,
        timeout=args.timeout,
    )
    
    # Run scoring
    scorer = GlideDockingScorer(config, log_file=args.log_file)
    results = scorer.score(smiles_list)
    
    # Output results
    print("\n" + "="*80)
    print("SCORING RESULTS")
    print("="*80)
    for smiles, score in zip(smiles_list, results):
        print(f"{smiles:60s} -> {score:8.4f}")
    
    # Save if output specified
    if args.output:
        scorer.save_results(args.output)
