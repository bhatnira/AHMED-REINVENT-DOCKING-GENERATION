#!/usr/bin/env python3
"""
REINVENT + Glide Docking Integration - Complete Workflow Orchestrator

This script orchestrates the full pipeline:
1. Extract and validate quinolone training data
2. Fine-tune Mol2Mol model with Glide docking scoring
3. Generate novel quinolones
4. Score and organize results

Usage:
    python workflow.py --step all                    # Run entire pipeline
    python workflow.py --step prepare                # Only prepare data
    python workflow.py --step train                  # Only train model
    python workflow.py --step generate               # Only generate molecules
    python workflow.py --step process                # Only process results
"""

import os
import sys
import json
import argparse
import subprocess
import logging
from pathlib import Path
from datetime import datetime
import time


# ============================================================================
# Configuration
# ============================================================================

class WorkflowConfig:
    """Workflow configuration and paths."""
    
    BASE_DIR = Path(__file__).parent.parent.absolute()
    DATA_DIR = BASE_DIR / "data"
    CONFIGS_DIR = BASE_DIR / "configs"
    
    # Data files
    EXCEL_FILE = DATA_DIR / "quinolones_MIC_with_structures (1).xlsx"
    TRAINING_CSV = DATA_DIR / "quinolones_training_data.csv"
    SCAFFOLDS_JSON = CONFIGS_DIR / "quinolone_scaffolds.json"
    
    # Grid
    GRID_ZIP = BASE_DIR / "grid-H-removed_2/grid-H-removed_2.zip"
    
    # Models
    MODELS_DIR = BASE_DIR / "models"
    FINE_TUNED_MODEL = MODELS_DIR / "mol2mol_quinolone_glide.pt"
    PRIOR_MODEL = "mol2mol.prior"
    
    # Configs
    DATA_PREP_SCRIPT = BASE_DIR / "src" / "quinolone_data_processor.py"
    SCORING_CONFIG = CONFIGS_DIR / "scoring_glide_docking.toml"
    TRAIN_CONFIG = CONFIGS_DIR / "mol2mol_quinolone_finetune.toml"
    SAMPLE_CONFIG = CONFIGS_DIR / "sampling_quinolone_glide.toml"
    
    # Results
    RESULTS_DIR = BASE_DIR / "docking_results"
    GENERATED_SMILES = BASE_DIR / "generated_quinolones.smi"
    GENERATED_CSV = BASE_DIR / "generated_quinolones.csv"
    FINAL_RESULTS = RESULTS_DIR / "final_results.csv"
    
    # Logs
    LOGS_DIR = BASE_DIR / "logs"
    WORKFLOW_LOG = LOGS_DIR / "workflow.log"
    
    @classmethod
    def validate(cls):
        """Validate configuration."""
        # Create necessary directories
        cls.MODELS_DIR.mkdir(parents=True, exist_ok=True)
        cls.RESULTS_DIR.mkdir(parents=True, exist_ok=True)
        cls.LOGS_DIR.mkdir(parents=True, exist_ok=True)
        
        # Check critical files
        if not cls.EXCEL_FILE.exists():
            raise FileNotFoundError(f"Excel file not found: {cls.EXCEL_FILE}")
        if not cls.GRID_ZIP.exists():
            raise FileNotFoundError(f"Grid file not found: {cls.GRID_ZIP}")
        
        return True


# ============================================================================
# Logging
# ============================================================================

def setup_logging(log_file=None):
    """Setup logging for the workflow."""
    logger = logging.getLogger("Workflow")
    logger.setLevel(logging.INFO)
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_format = logging.Formatter(
        '%(asctime)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    console_handler.setFormatter(console_format)
    logger.addHandler(console_handler)
    
    # File handler
    if log_file is None:
        log_file = WorkflowConfig.WORKFLOW_LOG
    
    file_handler = logging.FileHandler(log_file)
    file_handler.setLevel(logging.DEBUG)
    file_format = logging.Formatter(
        '%(asctime)s [%(levelname)s] %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    file_handler.setFormatter(file_format)
    logger.addHandler(file_handler)
    
    return logger


# ============================================================================
# Workflow Steps
# ============================================================================

class WorkflowExecutor:
    """Executes workflow steps."""
    
    def __init__(self, logger=None):
        self.logger = logger or logging.getLogger("Workflow")
        self.config = WorkflowConfig
        self.step_times = {}
    
    def run_command(self, cmd, description, cwd=None):
        """
        Run a command and track execution time.
        
        Args:
            cmd: Command to run (list or string)
            description: Description of the step
            cwd: Working directory
            
        Returns:
            True if successful, False otherwise
        """
        self.logger.info(f"{'='*80}")
        self.logger.info(f"Step: {description}")
        self.logger.info(f"{'='*80}")
        
        start_time = time.time()
        
        try:
            if isinstance(cmd, str):
                cmd = cmd.split()
            
            self.logger.debug(f"Running: {' '.join(cmd)}")
            
            result = subprocess.run(
                cmd,
                cwd=cwd or self.config.BASE_DIR,
                capture_output=True,
                text=True,
                timeout=3600  # 1 hour timeout
            )
            
            elapsed = time.time() - start_time
            self.step_times[description] = elapsed
            
            if result.returncode == 0:
                self.logger.info(f"✓ {description} completed in {elapsed:.1f}s")
                if result.stdout:
                    self.logger.debug(f"Output:\n{result.stdout}")
                return True
            else:
                self.logger.error(f"✗ {description} failed (exit code: {result.returncode})")
                self.logger.error(f"Error output:\n{result.stderr}")
                return False
        
        except subprocess.TimeoutExpired:
            self.logger.error(f"✗ {description} timed out after 1 hour")
            return False
        except Exception as e:
            self.logger.error(f"✗ {description} error: {str(e)}")
            return False
    
    def step_0_validate(self):
        """Validate configuration and requirements."""
        self.logger.info("\n" + "="*80)
        self.logger.info("STEP 0: VALIDATE CONFIGURATION")
        self.logger.info("="*80)
        
        try:
            WorkflowConfig.validate()
            
            # Check SCHRODINGER
            if not os.getenv("SCHRODINGER"):
                self.logger.warning("SCHRODINGER environment variable not set")
                self.logger.info("Set with: export SCHRODINGER=/path/to/schrodinger")
            else:
                self.logger.info(f"SCHRODINGER: {os.getenv('SCHRODINGER')}")
            
            # Check Python packages
            packages = ["rdkit", "pandas", "numpy"]
            missing = []
            for pkg in packages:
                try:
                    __import__(pkg)
                    self.logger.info(f"✓ {pkg}")
                except ImportError:
                    missing.append(pkg)
                    self.logger.warning(f"✗ {pkg} not installed")
            
            if missing:
                self.logger.error(f"Missing packages: {', '.join(missing)}")
                self.logger.info("Install with: pip install " + " ".join(missing))
                return False
            
            self.logger.info("✓ Configuration validation complete")
            return True
        
        except Exception as e:
            self.logger.error(f"Configuration validation failed: {str(e)}")
            return False
    
    def step_1_prepare_data(self):
        """Prepare and validate training data."""
        self.logger.info("\n" + "="*80)
        self.logger.info("STEP 1: PREPARE TRAINING DATA")
        self.logger.info("="*80)
        
        cmd = [
            "python", str(self.config.DATA_PREP_SCRIPT),
            "--mode", "prepare",
            "--mic90-threshold", "50"
        ]
        
        return self.run_command(cmd, "Prepare quinolone training data")
    
    def step_2_finetune_model(self):
        """Fine-tune Mol2Mol model."""
        self.logger.info("\n" + "="*80)
        self.logger.info("STEP 2: FINE-TUNE MOL2MOL MODEL")
        self.logger.info("="*80)
        
        # Check if model is available
        if not Path(self.config.PRIOR_MODEL).exists():
            self.logger.warning(f"Prior model not found: {self.config.PRIOR_MODEL}")
            self.logger.info("Attempting to use default Mol2Mol model from REINVENT")
        
        cmd = [
            "python", "-m", "reinvent",
            "--config", str(self.config.TRAIN_CONFIG)
        ]
        
        result = self.run_command(
            cmd,
            "Fine-tune Mol2Mol model with Glide scoring",
            cwd=str(self.config.BASE_DIR)
        )
        
        if result and self.config.FINE_TUNED_MODEL.exists():
            self.logger.info(f"Fine-tuned model saved to: {self.config.FINE_TUNED_MODEL}")
        
        return result
    
    def step_3_generate_molecules(self):
        """Generate novel quinolones."""
        self.logger.info("\n" + "="*80)
        self.logger.info("STEP 3: GENERATE NOVEL QUINOLONES")
        self.logger.info("="*80)
        
        # Check if fine-tuned model exists
        if not self.config.FINE_TUNED_MODEL.exists():
            self.logger.warning(f"Fine-tuned model not found: {self.config.FINE_TUNED_MODEL}")
            self.logger.info("Using default Mol2Mol prior model")
        
        cmd = [
            "python", "-m", "reinvent",
            "--config", str(self.config.SAMPLE_CONFIG)
        ]
        
        result = self.run_command(
            cmd,
            "Generate quinolones with Glide scoring",
            cwd=str(self.config.BASE_DIR)
        )
        
        if result and self.config.GENERATED_SMILES.exists():
            self.logger.info(f"Generated molecules saved to: {self.config.GENERATED_SMILES}")
        
        return result
    
    def step_4_process_results(self):
        """Process and organize results."""
        self.logger.info("\n" + "="*80)
        self.logger.info("STEP 4: PROCESS AND ORGANIZE RESULTS")
        self.logger.info("="*80)
        
        # Check if generated file exists
        if not self.config.GENERATED_SMILES.exists():
            self.logger.warning(f"Generated SMILES file not found: {self.config.GENERATED_SMILES}")
            self.logger.info("Skipping results processing")
            return False
        
        cmd = [
            "python", str(self.config.DATA_PREP_SCRIPT),
            "--mode", "process",
            "--input", str(self.config.GENERATED_SMILES),
            "--output-dir", str(self.config.RESULTS_DIR)
        ]
        
        return self.run_command(cmd, "Process generation results")
    
    def run_full_workflow(self):
        """Run the complete workflow."""
        self.logger.info("\n" + "╔" + "="*78 + "╗")
        self.logger.info("║" + " "*78 + "║")
        self.logger.info("║" + "REINVENT + GLIDE DOCKING INTEGRATION - COMPLETE WORKFLOW".center(78) + "║")
        self.logger.info("║" + " "*78 + "║")
        self.logger.info("╚" + "="*78 + "╝")
        
        start_time = time.time()
        steps_completed = 0
        
        # Step 0: Validate
        if not self.step_0_validate():
            self.logger.error("Configuration validation failed. Aborting.")
            return False
        steps_completed += 1
        
        # Step 1: Prepare data
        if not self.step_1_prepare_data():
            self.logger.error("Data preparation failed. Aborting.")
            return False
        steps_completed += 1
        
        # Step 2: Fine-tune model
        if not self.step_2_finetune_model():
            self.logger.warning("Model fine-tuning failed. Continuing with prior model...")
        else:
            steps_completed += 1
        
        # Step 3: Generate molecules
        if not self.step_3_generate_molecules():
            self.logger.error("Molecule generation failed. Aborting.")
            return False
        steps_completed += 1
        
        # Step 4: Process results
        if not self.step_4_process_results():
            self.logger.warning("Results processing had issues, but continuing...")
        else:
            steps_completed += 1
        
        # Summary
        elapsed = time.time() - start_time
        self._print_summary(steps_completed, elapsed)
        
        return True
    
    def _print_summary(self, steps_completed, total_time):
        """Print workflow summary."""
        self.logger.info("\n" + "="*80)
        self.logger.info("WORKFLOW SUMMARY")
        self.logger.info("="*80)
        
        self.logger.info(f"\nCompleted {steps_completed}/5 steps in {total_time/60:.1f} minutes")
        
        if self.step_times:
            self.logger.info("\nStep timings:")
            for step, elapsed in self.step_times.items():
                self.logger.info(f"  - {step}: {elapsed:.1f}s")
        
        # Check output files
        output_files = [
            (self.config.TRAINING_CSV, "Training data"),
            (self.config.SCAFFOLDS_JSON, "Scaffolds"),
            (self.config.GENERATED_SMILES, "Generated SMILES"),
            (self.config.FINAL_RESULTS, "Final results"),
        ]
        
        self.logger.info("\nOutput files:")
        for filepath, description in output_files:
            if filepath.exists():
                size = filepath.stat().st_size
                self.logger.info(f"  ✓ {description}: {filepath} ({size} bytes)")
            else:
                self.logger.info(f"  - {description}: not found")
        
        self.logger.info("\n" + "="*80)
        self.logger.info("Next steps:")
        self.logger.info("  1. Review results in: " + str(self.config.RESULTS_DIR))
        self.logger.info("  2. Validate generated structures chemically")
        self.logger.info("  3. Run additional docking or ADMET predictions")
        self.logger.info("  4. Perform experimental validation (if available)")
        self.logger.info("="*80 + "\n")


# ============================================================================
# Main
# ============================================================================

def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="REINVENT + Glide Docking Integration Workflow",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run complete workflow
  python workflow.py --step all
  
  # Run specific steps
  python workflow.py --step prepare
  python workflow.py --step train
  python workflow.py --step generate
  python workflow.py --step process
  
  # Run with verbose logging
  python workflow.py --step all --verbose
        """)
    
    parser.add_argument('--step', type=str, 
                        choices=['all', 'validate', 'prepare', 'train', 'generate', 'process'],
                        default='all',
                        help='Workflow step to run')
    parser.add_argument('--verbose', action='store_true', help='Verbose logging')
    
    args = parser.parse_args()
    
    # Setup logging
    logger = setup_logging()
    
    if args.verbose:
        for handler in logger.handlers:
            handler.setLevel(logging.DEBUG)
        logger.setLevel(logging.DEBUG)
    
    # Create executor
    executor = WorkflowExecutor(logger)
    
    # Run workflow
    try:
        if args.step == 'all':
            success = executor.run_full_workflow()
        
        elif args.step == 'validate':
            success = executor.step_0_validate()
        
        elif args.step == 'prepare':
            success = executor.step_1_prepare_data()
        
        elif args.step == 'train':
            if executor.step_0_validate():
                success = executor.step_2_finetune_model()
            else:
                success = False
        
        elif args.step == 'generate':
            if executor.step_0_validate():
                success = executor.step_3_generate_molecules()
            else:
                success = False
        
        elif args.step == 'process':
            success = executor.step_4_process_results()
        
        else:
            parser.print_help()
            sys.exit(1)
        
        # Exit
        sys.exit(0 if success else 1)
    
    except KeyboardInterrupt:
        logger.warning("Workflow interrupted by user")
        sys.exit(130)
    
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
