"""
REINVENT Custom Scoring Component for Glide Docking

This module provides a REINVENT-compatible custom scoring component that integrates
Glide docking as a reinforcement learning reward signal.

To use with REINVENT:
1. Place this file in REINVENT/reinvent_plugins/components/
2. Reference it in your scoring TOML configuration
3. Configure the grid path and other parameters in the TOML file

Example TOML configuration:
    [[scoring.components]]
    name = "glide_docking"
    weight = 1.0
    
    [scoring.components.parameters]
    grid_zip = "/path/to/grid.zip"
    schrodinger_path = "/opt/schrodinger/2024-3"
    precision = "SP"
    timeout = 300
"""

import logging
from typing import List, Dict, Optional, Any
from pathlib import Path
import sys
import os

# Import the Glide scorer
try:
    from glide_docking_scorer import GlideDockingScorer, GlideConfig
except ImportError:
    # Try relative import if in REINVENT plugins directory
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..')))
    from glide_docking_scorer import GlideDockingScorer, GlideConfig


class GlideDockingComponent:
    """
    REINVENT Custom Scoring Component for Glide Docking.
    
    This component evaluates molecules by docking them into a Glide grid and returning
    the docking score as a reward signal.
    
    Parameters:
        grid_zip (str): Path to the Glide grid file (.zip)
        schrodinger_path (str, optional): Path to Schrödinger installation
        precision (str): "SP" for Standard Precision or "XP" for Extra Precision (default: "SP")
        timeout (int): Timeout per molecule in seconds (default: 300)
        log_file (str, optional): Path to log file
        normalize_scores (bool): Whether to normalize scores (default: False)
        score_threshold (float, optional): Minimum acceptable score (default: None)
    """
    
    def __init__(self):
        """Initialize the component."""
        self.scorer = None
        self.name = "glide_docking"
        self.logger = logging.getLogger(self.name)
        self.parameters = {}
    
    def invoke(self, molecules: List[str], **kwargs) -> Dict[str, Any]:
        """
        Invoke the scoring component.
        
        This method is called by REINVENT for each batch of molecules.
        
        Args:
            molecules: List of SMILES strings
            **kwargs: Additional parameters (not used but accepted for compatibility)
            
        Returns:
            Dictionary with scoring results:
                {
                    'scores': List[float],  # One score per molecule
                    'metadata': {
                        'component': str,
                        'n_molecules': int,
                        'mean_score': float,
                        'min_score': float,
                        'max_score': float,
                    }
                }
        """
        if self.scorer is None:
            raise RuntimeError("Component not properly initialized. Call set_parameters() first.")
        
        self.logger.info(f"Scoring {len(molecules)} molecules")
        
        # Score molecules
        scores = self.scorer.score(molecules, cache_results=True)
        
        # Compute metadata
        import numpy as np
        scores_array = np.array(scores)
        
        metadata = {
            'component': self.name,
            'n_molecules': len(molecules),
            'mean_score': float(np.mean(scores_array)),
            'min_score': float(np.min(scores_array)),
            'max_score': float(np.max(scores_array)),
            'std_score': float(np.std(scores_array)),
        }
        
        self.logger.info(f"Scoring complete: mean={metadata['mean_score']:.4f}, "
                        f"min={metadata['min_score']:.4f}, max={metadata['max_score']:.4f}")
        
        return {
            'scores': scores,
            'metadata': metadata
        }
    
    def set_parameters(self, parameters: Dict[str, Any]) -> None:
        """
        Configure the component with parameters.
        
        This method is called by REINVENT during initialization.
        
        Args:
            parameters: Configuration dictionary with the following keys:
                - grid_zip (str): Required. Path to Glide grid file
                - schrodinger_path (str, optional): Path to Schrödinger
                - precision (str, optional): "SP" or "XP"
                - timeout (int, optional): Timeout per molecule
                - log_file (str, optional): Path to log file
                - normalize_scores (bool, optional): Normalize output
                - score_threshold (float, optional): Minimum score
        
        Raises:
            ValueError: If required parameters are missing or invalid
        """
        self.parameters = parameters
        
        # Validate required parameters
        if 'grid_zip' not in parameters:
            raise ValueError("Parameter 'grid_zip' is required")
        
        grid_zip = parameters['grid_zip']
        if not os.path.exists(grid_zip):
            raise ValueError(f"Grid file not found: {grid_zip}")
        
        # Create GlideConfig
        try:
            config = GlideConfig(
                grid_zip=grid_zip,
                schrodinger_path=parameters.get('schrodinger_path'),
                precision=parameters.get('precision', 'SP'),
                timeout=parameters.get('timeout', 300),
                keep_temp_files=parameters.get('keep_temp_files', False),
                num_processes=parameters.get('num_processes', 1),
            )
        except Exception as e:
            raise ValueError(f"Error creating GlideConfig: {str(e)}")
        
        # Create scorer
        try:
            log_file = parameters.get('log_file')
            self.scorer = GlideDockingScorer(config, log_file=log_file)
            self.logger.info(f"GlideDockingComponent initialized: grid={grid_zip}")
        except Exception as e:
            raise RuntimeError(f"Error initializing GlideDockingScorer: {str(e)}")
        
        # Store optional parameters
        self.normalize_scores = parameters.get('normalize_scores', False)
        self.score_threshold = parameters.get('score_threshold')
    
    def postprocess(self, scores: List[float]) -> List[float]:
        """
        Post-process scores (normalization, thresholding, etc.).
        
        Args:
            scores: Raw scores from docking
            
        Returns:
            Processed scores
        """
        import numpy as np
        
        scores = np.array(scores)
        
        # Apply threshold
        if self.score_threshold is not None:
            scores = np.maximum(scores, self.score_threshold)
        
        # Normalize
        if self.normalize_scores:
            scores = (scores - np.mean(scores)) / (np.std(scores) + 1e-8)
            scores = np.clip(scores, -3, 3)  # Clip extreme values
        
        return scores.tolist()


# ============================================================================
# Alternative: Standard Function Interface
# ============================================================================

def glide_docking_score(molecules: List[str], parameters: Dict[str, Any]) -> List[float]:
    """
    Standard scoring function interface for REINVENT.
    
    This function can be used as a drop-in replacement for custom scoring in REINVENT.
    
    Args:
        molecules: List of SMILES strings
        parameters: Configuration dictionary (see set_parameters docs)
        
    Returns:
        List of scores (one per molecule)
    
    Usage in REINVENT config:
        [scoring.custom_component]
        name = "glide_docking"
        module = "glide_docking_component"
        function = "glide_docking_score"
        
        [scoring.custom_component.parameters]
        grid_zip = "/path/to/grid.zip"
    """
    component = GlideDockingComponent()
    component.set_parameters(parameters)
    result = component.invoke(molecules)
    return result['scores']


# ============================================================================
# Batch Processing Wrapper
# ============================================================================

class GlideDockingBatchProcessor:
    """
    Batch processor for scoring large molecular libraries with Glide.
    
    Handles chunking, progress tracking, and result aggregation.
    """
    
    def __init__(self, component: GlideDockingComponent, batch_size: int = 32):
        """
        Initialize the batch processor.
        
        Args:
            component: GlideDockingComponent instance
            batch_size: Number of molecules per batch
        """
        self.component = component
        self.batch_size = batch_size
        self.logger = logging.getLogger('GlideDockingBatchProcessor')
    
    def process(self, molecules: List[str], smiles_ids: Optional[List[str]] = None) -> List[Dict]:
        """
        Process a large batch of molecules.
        
        Args:
            molecules: List of SMILES strings
            smiles_ids: Optional list of identifiers for molecules
            
        Returns:
            List of result dictionaries with 'smiles', 'id', and 'score'
        """
        if smiles_ids is None:
            smiles_ids = [f"mol_{i}" for i in range(len(molecules))]
        
        results = []
        n_batches = (len(molecules) + self.batch_size - 1) // self.batch_size
        
        for batch_idx in range(n_batches):
            start = batch_idx * self.batch_size
            end = min(start + self.batch_size, len(molecules))
            
            batch_smiles = molecules[start:end]
            batch_ids = smiles_ids[start:end]
            
            self.logger.info(f"Processing batch {batch_idx + 1}/{n_batches} ({len(batch_smiles)} molecules)")
            
            # Score batch
            batch_result = self.component.invoke(batch_smiles)
            scores = batch_result['scores']
            
            # Aggregate results
            for smiles, mol_id, score in zip(batch_smiles, batch_ids, scores):
                results.append({
                    'id': mol_id,
                    'smiles': smiles,
                    'score': score,
                })
        
        return results


if __name__ == "__main__":
    # Simple test
    logging.basicConfig(level=logging.INFO)
    
    # Create component
    component = GlideDockingComponent()
    
    # This would need actual parameters:
    # component.set_parameters({
    #     'grid_zip': '/path/to/grid.zip',
    #     'schrodinger_path': '/opt/schrodinger/2024-3',
    # })
    #
    # # Test
    # scores = component.invoke(['CCO', 'CC(C)O'])
    # print(scores)
    
    print("GlideDockingComponent ready for use in REINVENT")
