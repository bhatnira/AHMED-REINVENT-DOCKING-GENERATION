#!/usr/bin/env python3
"""
REINVENT Scoring Component for Schrödinger + Glide Docking

Integrates the Schrödinger pipeline scorer as a custom component for REINVENT.

This component receives SMILES strings from REINVENT and returns docking-based
rewards using Schrödinger tools (LigPrep + Glide).
"""

import json
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional, TYPE_CHECKING
import traceback

if TYPE_CHECKING:
    from flask import Flask

from schrodinger_glide_scorer import SchrodingerGlideDockingScorer


class SchrodingerDockingComponent:
    """REINVENT scoring component for Schrödinger docking."""
    
    def __init__(self, config: Dict[str, Any] = None):
        """
        Initialize component.
        
        Args:
            config: Configuration dict with:
                - grid_zip: Path to Glide grid file
                - schrodinger_path: Schrödinger installation path (optional)
                - precision: "SP" or "XP" (default: "SP")
                - log_file: Log file path (optional)
        """
        self.config = config or {}
        self.logger = logging.getLogger(self.__class__.__name__)
        
        # Initialize scorer
        try:
            self.scorer = SchrodingerGlideDockingScorer(
                grid_zip=self.config['grid_zip'],
                schrodinger_path=self.config.get('schrodinger_path'),
                log_file=self.config.get('log_file'),
                precision=self.config.get('precision', 'SP')
            )
            self.logger.info("Schrödinger Docking Component initialized")
        except Exception as e:
            self.logger.error(f"Failed to initialize scorer: {str(e)}")
            raise
    
    def score(self, smiles_list: List[str]) -> Dict[str, Any]:
        """
        Score molecules using Schrödinger docking.
        
        Args:
            smiles_list: List of SMILES strings
            
        Returns:
            Dict with:
                - scores: List of scores for each SMILES
                - scores_dict: Dict mapping SMILES to scores
        """
        try:
            scores = self.scorer.score(smiles_list)
            scores_dict = dict(zip(smiles_list, scores))
            
            return {
                'scores': scores,
                'scores_dict': scores_dict,
                'metadata': {
                    'num_molecules': len(smiles_list),
                    'mean_score': sum(scores) / len(scores) if scores else 0.0,
                    'max_score': max(scores) if scores else 0.0,
                    'min_score': min(scores) if scores else 0.0,
                }
            }
        except Exception as e:
            self.logger.error(f"Scoring failed: {str(e)}\n{traceback.format_exc()}")
            raise
    
    def save_state(self, output_file: str):
        """Save scorer state and results."""
        self.scorer.save_results(output_file)


class SchrodingerDockingBatchProcessor:
    """Process batches of REINVENT-generated molecules."""
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize batch processor.
        
        Args:
            config: Component configuration
        """
        self.component = SchrodingerDockingComponent(config)
        self.logger = logging.getLogger(self.__class__.__name__)
    
    def process_batch(self, smiles_list: List[str]) -> List[Dict]:
        """
        Process a batch of molecules.
        
        Args:
            smiles_list: List of SMILES strings
            
        Returns:
            List of results dicts with scores
        """
        result = self.component.score(smiles_list)
        
        return [
            {
                'smiles': smiles,
                'score': score,
                'reward': score  # REINVENT expects 'reward'
            }
            for smiles, score in zip(smiles_list, result['scores'])
        ]
    
    def process_file(self, input_file: str, output_file: str):
        """
        Process SMILES from file.
        
        Args:
            input_file: File with one SMILES per line
            output_file: Output JSON file
        """
        # Read SMILES
        with open(input_file) as f:
            smiles_list = [line.strip() for line in f if line.strip()]
        
        self.logger.info(f"Processing {len(smiles_list)} SMILES from {input_file}")
        
        # Score
        result = self.component.score(smiles_list)
        
        # Prepare output
        output_data = {
            'timestamp': Path(output_file).parent.name,
            'total_molecules': len(smiles_list),
            'results': result['scores_dict'],
            'statistics': result['metadata']
        }
        
        # Save
        with open(output_file, 'w') as f:
            json.dump(output_data, f, indent=2)
        
        self.logger.info(f"Results saved to {output_file}")
        self.logger.info(f"Statistics: {output_data['statistics']}")


# ============================================================================
# REST API Interface (if running as service)
# ============================================================================

try:
    from flask import Flask, jsonify, request
    HAS_FLASK = True
except ImportError:
    HAS_FLASK = False
    Flask = None


def create_flask_app(config: Dict[str, Any]) -> Optional["Flask"]:
    """Create Flask app for REST API."""
    if not HAS_FLASK:
        return None
    
    app = Flask(__name__)
    component = SchrodingerDockingComponent(config)
    logger = logging.getLogger('SchrodingerAPI')
    
    @app.route('/health', methods=['GET'])
    def health():
        return jsonify({'status': 'ok', 'service': 'schrodinger-docking'})
    
    @app.route('/score', methods=['POST'])
    def score():
        """Score molecules."""
        try:
            data = request.json or {}
            smiles_list = data.get('smiles', [])
            
            if not smiles_list:
                return jsonify({'error': 'No SMILES provided'}), 400
            
            result = component.score(smiles_list)
            return jsonify(result)
        
        except Exception as e:
            logger.error(f"Scoring error: {str(e)}")
            return jsonify({'error': str(e)}), 500
    
    return app


# ============================================================================
# CLI Interface
# ============================================================================

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(
        description="REINVENT Scoring Component for Schrödinger Docking",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Score single molecules
  python schrodinger_docking_component.py \\
    --grid /path/to/grid.zip \\
    score "CCO" "CC(C)O"
  
  # Process file
  python schrodinger_docking_component.py \\
    --grid /path/to/grid.zip \\
    batch --input smiles.txt --output results.json
  
  # Start REST API server
  python schrodinger_docking_component.py \\
    --grid /path/to/grid.zip \\
    serve --port 5000
        """)
    
    parser.add_argument('--grid', type=str, required=True,
                        help='Path to Glide grid file')
    parser.add_argument('--schrodinger-path', type=str,
                        help='Path to Schrödinger installation')
    parser.add_argument('--precision', type=str, choices=['SP', 'XP'],
                        default='SP', help='Glide precision')
    parser.add_argument('--log-file', type=str,
                        help='Log file path')
    parser.add_argument('-v', '--verbose', action='store_true',
                        help='Verbose logging')
    
    subparsers = parser.add_subparsers(dest='command', help='Command')
    
    # Score command
    score_parser = subparsers.add_parser('score', help='Score SMILES')
    score_parser.add_argument('smiles', nargs='+', help='SMILES strings')
    
    # Batch command
    batch_parser = subparsers.add_parser('batch', help='Process batch file')
    batch_parser.add_argument('--input', type=str, required=True,
                              help='Input file with SMILES')
    batch_parser.add_argument('--output', type=str, required=True,
                              help='Output JSON file')
    
    # Server command
    server_parser = subparsers.add_parser('serve', help='Start REST API')
    server_parser.add_argument('--port', type=int, default=5000,
                               help='Server port')
    server_parser.add_argument('--host', type=str, default='127.0.0.1',
                               help='Server host')
    
    args = parser.parse_args()
    
    # Setup logging
    log_level = logging.DEBUG if args.verbose else logging.INFO
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Create config
    config = {
        'grid_zip': args.grid,
        'schrodinger_path': args.schrodinger_path,
        'precision': args.precision,
        'log_file': args.log_file,
    }
    
    if args.command == 'score':
        component = SchrodingerDockingComponent(config)
        result = component.score(args.smiles)
        print(json.dumps(result, indent=2))
    
    elif args.command == 'batch':
        processor = SchrodingerDockingBatchProcessor(config)
        processor.process_file(args.input, args.output)
    
    elif args.command == 'serve':
        if not HAS_FLASK:
            print("Flask not installed. Install with: pip install flask")
            exit(1)
        
        app = create_flask_app(config)
        app.run(host=args.host, port=args.port, debug=args.verbose)
    
    else:
        parser.print_help()
