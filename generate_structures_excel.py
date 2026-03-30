#!/usr/bin/env python3
"""
Generate Structure Images in Excel File with Docking Scores

This script creates an Excel file with:
- Molecular structure images (2D depictions)
- SMILES strings
- Docking scores
- Other properties
- Sorted by docking score (best to worst)

Requirements:
- RDKit for structure generation
- openpyxl for Excel manipulation
- pandas for data handling
"""

import os
import sys
import logging
import argparse
import tempfile
from pathlib import Path
from io import BytesIO
import pandas as pd
import numpy as np

try:
    from rdkit import Chem
    from rdkit.Chem import AllChem, Draw
    HAS_RDKIT = True
except ImportError:
    HAS_RDKIT = False
    print("Error: RDKit not available. Install with: pip install rdkit")
    sys.exit(1)

try:
    from openpyxl import Workbook
    from openpyxl.drawing.image import Image as XLImage
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
    HAS_OPENPYXL = True
except ImportError:
    HAS_OPENPYXL = False
    print("Error: openpyxl not available. Install with: pip install openpyxl")
    sys.exit(1)


# ============================================================================
# Logging Setup
# ============================================================================

def setup_logger(name: str, log_file: str = None) -> logging.Logger:
    """Setup logger for the module."""
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    formatter = logging.Formatter(
        '%(asctime)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # File handler
    if log_file:
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(logging.DEBUG)
        file_formatter = logging.Formatter(
            '%(asctime)s [%(levelname)s] %(message)s'
        )
        file_handler.setFormatter(file_formatter)
        logger.addHandler(file_handler)
    
    return logger


logger = setup_logger('StructuresExcel', 'generate_structures_excel.log')


# ============================================================================
# Structure Generation
# ============================================================================

class StructureImageGenerator:
    """Generate 2D structure images from SMILES."""
    
    def __init__(self, image_size: tuple = (300, 300)):
        """
        Initialize the generator.
        
        Args:
            image_size: Tuple of (width, height) for images
        """
        self.image_size = image_size
        self.logger = logger
    
    def smiles_to_image(self, smiles: str) -> bytes:
        """
        Convert SMILES to image bytes (PNG).
        
        Args:
            smiles: SMILES string
            
        Returns:
            PNG image as bytes, or None if failed
        """
        try:
            mol = Chem.MolFromSmiles(smiles)
            if mol is None:
                self.logger.warning(f"Failed to parse SMILES: {smiles}")
                return None
            
            # Generate 2D coordinates
            AllChem.Compute2DCoords(mol)
            
            # Draw molecule
            img = Draw.MolToImage(mol, size=self.image_size)
            
            # Convert to bytes
            img_bytes = BytesIO()
            img.save(img_bytes, format='PNG')
            img_bytes.seek(0)
            
            return img_bytes.getvalue()
        
        except Exception as e:
            self.logger.error(f"Error generating image for {smiles}: {str(e)}")
            return None
    
    def generate_images_batch(self, smiles_list: list) -> dict:
        """
        Generate images for a batch of SMILES.
        
        Args:
            smiles_list: List of SMILES strings
            
        Returns:
            Dictionary mapping SMILES to image bytes
        """
        images = {}
        
        for i, smiles in enumerate(smiles_list):
            if i % 10 == 0:
                self.logger.info(f"Generating images: {i+1}/{len(smiles_list)}")
            
            img_bytes = self.smiles_to_image(smiles)
            if img_bytes:
                images[smiles] = img_bytes
        
        return images


# ============================================================================
# Excel Generation
# ============================================================================

class StructuresExcelWriter:
    """Write structures to Excel file with formatting."""
    
    def __init__(self, logger: logging.Logger = None):
        """
        Initialize the writer.
        
        Args:
            logger: Logger instance
        """
        self.logger = logger or logging.getLogger('StructuresExcelWriter')
        self.wb = None
        self.ws = None
    
    def create_workbook(self, title: str = "Structures"):
        """Create a new workbook."""
        self.wb = Workbook()
        self.ws = self.wb.active
        self.ws.title = title
    
    def setup_columns(self):
        """Setup column headers and widths."""
        headers = ['Index', 'SMILES', 'Structure', 'Docking Score', 'Reward', 'MIC90 (μM)']
        
        for col, header in enumerate(headers, 1):
            cell = self.ws.cell(row=1, column=col)
            cell.value = header
            cell.font = Font(bold=True, size=12)
            cell.fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
            cell.font = Font(bold=True, color="FFFFFF", size=12)
            cell.alignment = Alignment(horizontal="center", vertical="center")
        
        # Set column widths
        self.ws.column_dimensions['A'].width = 8    # Index
        self.ws.column_dimensions['B'].width = 60   # SMILES
        self.ws.column_dimensions['C'].width = 25   # Structure (image)
        self.ws.column_dimensions['D'].width = 15   # Docking Score
        self.ws.column_dimensions['E'].width = 12   # Reward
        self.ws.column_dimensions['F'].width = 12   # MIC90
        
        # Set row height for header
        self.ws.row_dimensions[1].height = 25
    
    def add_row(self, row_num: int, index: int, smiles: str, image_bytes: bytes,
                docking_score: float = None, reward: float = None, mic90: float = None,
                temp_files: list = None):
        """
        Add a row with data and image.
        
        Args:
            row_num: Excel row number
            index: Molecule index
            smiles: SMILES string
            image_bytes: PNG image as bytes
            docking_score: Docking score value
            reward: Reward value
            mic90: MIC90 value
            temp_files: List to store temporary files (for cleanup)
        """
        # Index
        self.ws.cell(row=row_num, column=1).value = index
        self.ws.cell(row=row_num, column=1).alignment = Alignment(horizontal="center")
        
        # SMILES
        smiles_cell = self.ws.cell(row=row_num, column=2)
        smiles_cell.value = smiles
        smiles_cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
        
        # Structure image
        if image_bytes:
            try:
                # Save image to temporary file
                img_path = Path(tempfile.gettempdir()) / f"mol_{row_num}_{id(image_bytes)}.png"
                with open(img_path, 'wb') as f:
                    f.write(image_bytes)
                
                # Keep track for cleanup later
                if temp_files is not None:
                    temp_files.append(img_path)
                
                # Add image to Excel
                img = XLImage(str(img_path))
                img.width = 200
                img.height = 150
                self.ws.add_image(img, f"C{row_num}")
            except Exception as e:
                self.logger.warning(f"Could not add image for row {row_num}: {str(e)}")
        
        # Docking score
        if docking_score is not None:
            score_cell = self.ws.cell(row=row_num, column=4)
            score_cell.value = round(docking_score, 4)
            score_cell.number_format = '0.0000'
            score_cell.alignment = Alignment(horizontal="right")
            
            # Color code: green for better (more negative), red for worse
            if docking_score < -8:
                score_cell.fill = PatternFill(start_color="92D050", end_color="92D050", fill_type="solid")
            elif docking_score < -6:
                score_cell.fill = PatternFill(start_color="FFC000", end_color="FFC000", fill_type="solid")
            elif docking_score < -4:
                score_cell.fill = PatternFill(start_color="FF6B6B", end_color="FF6B6B", fill_type="solid")
        
        # Reward
        if reward is not None:
            reward_cell = self.ws.cell(row=row_num, column=5)
            reward_cell.value = round(reward, 4)
            reward_cell.number_format = '0.0000'
            reward_cell.alignment = Alignment(horizontal="right")
        
        # MIC90
        if mic90 is not None:
            mic90_cell = self.ws.cell(row=row_num, column=6)
            mic90_cell.value = round(mic90, 2) if isinstance(mic90, (int, float)) else mic90
            mic90_cell.alignment = Alignment(horizontal="right")
        
        # Set row height for structure image
        self.ws.row_dimensions[row_num].height = 120
    
    def save(self, output_file: str):
        """Save workbook to file."""
        self.wb.save(output_file)
        self.logger.info(f"Excel file saved: {output_file}")


# ============================================================================
# Main Processing
# ============================================================================

class StructuresProcessor:
    """Process molecules and generate Excel with structures."""
    
    def __init__(self):
        self.logger = logger
        self.image_generator = StructureImageGenerator(image_size=(300, 300))
        self.excel_writer = None
    
    def load_data(self, input_file: str) -> pd.DataFrame:
        """
        Load data from CSV or SMILES file.
        
        Args:
            input_file: Path to input file
            
        Returns:
            DataFrame with SMILES and scores
        """
        self.logger.info(f"Loading data from: {input_file}")
        
        if input_file.endswith('.csv'):
            df = pd.read_csv(input_file)
        elif input_file.endswith('.smi'):
            df = pd.read_csv(input_file, sep=' ', header=None, names=['SMILES', 'ID'])
        else:
            raise ValueError(f"Unsupported file format: {input_file}")
        
        self.logger.info(f"Loaded {len(df)} molecules")
        return df
    
    def prepare_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Prepare and sort data.
        
        Args:
            df: Input DataFrame
            
        Returns:
            Sorted DataFrame
        """
        # Ensure SMILES column
        if 'SMILES' not in df.columns:
            if len(df.columns) > 0:
                df.rename(columns={df.columns[0]: 'SMILES'}, inplace=True)
        
        # Look for score columns
        score_col = None
        for col in ['score', 'docking_score', 'glide_score', 'Docking_Score']:
            if col in df.columns:
                score_col = col
                break
        
        # Sort by docking score if available (more negative = better)
        if score_col:
            df = df.sort_values(score_col)
            self.logger.info(f"Data sorted by {score_col}")
            
            # Rename for consistency
            if score_col != 'docking_score':
                df['docking_score'] = df[score_col]
        
        return df.reset_index(drop=True)
    
    def generate_excel(self, df: pd.DataFrame, output_file: str):
        """
        Generate Excel file with structures.
        
        Args:
            df: DataFrame with SMILES and scores
            output_file: Output Excel file path
        """
        self.logger.info(f"Generating Excel file: {output_file}")
        
        # Generate images
        self.logger.info("Generating structure images...")
        smiles_list = df['SMILES'].tolist()
        images = self.image_generator.generate_images_batch(smiles_list)
        
        # Create Excel workbook
        self.excel_writer = StructuresExcelWriter(self.logger)
        self.excel_writer.create_workbook(title="Generated Structures")
        self.excel_writer.setup_columns()
        
        # Track temporary files
        temp_files = []
        
        # Add data rows
        self.logger.info("Adding molecules to Excel...")
        for idx, (i, row) in enumerate(df.iterrows(), 1):
            smiles = row['SMILES']
            image_bytes = images.get(smiles)
            
            docking_score = row.get('docking_score') or row.get('score')
            reward = row.get('Reward') or row.get('reward')
            mic90 = row.get('MIC90 (μM)') or row.get('MIC90_numeric')
            
            self.excel_writer.add_row(
                row_num=idx + 1,
                index=idx,
                smiles=smiles,
                image_bytes=image_bytes,
                docking_score=docking_score,
                reward=reward,
                mic90=mic90,
                temp_files=temp_files
            )
            
            if idx % 10 == 0:
                self.logger.info(f"Added {idx} molecules")
        
        # Save workbook (files must exist during save)
        self.excel_writer.save(output_file)
        
        # Clean up temporary files
        self.logger.info("Cleaning up temporary files...")
        for temp_file in temp_files:
            try:
                Path(temp_file).unlink()
            except Exception as e:
                self.logger.warning(f"Could not delete {temp_file}: {str(e)}")
        
        self.logger.info(f"Completed! Total molecules: {len(df)}")


# ============================================================================
# CLI Interface
# ============================================================================

def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Generate Excel file with molecular structures and docking scores",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Generate from generated SMILES file
  python generate_structures_excel.py --input generated_quinolones.smi \\
    --output structures_with_docking.xlsx
  
  # Generate from CSV with docking scores
  python generate_structures_excel.py --input results.csv \\
    --output structures_results.xlsx
  
  # From training data
  python generate_structures_excel.py \\
    --input docking_results/results_sorted_*.csv \\
    --output final_structures.xlsx
        """)
    
    parser.add_argument('--input', type=str, required=True,
                        help='Input SMILES file (CSV or .smi)')
    parser.add_argument('--output', type=str, required=True,
                        help='Output Excel file path')
    parser.add_argument('--limit', type=int, default=None,
                        help='Limit number of molecules (for testing)')
    parser.add_argument('--verbose', action='store_true',
                        help='Verbose logging')
    
    args = parser.parse_args()
    
    # Setup logging
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # Check RDKit and openpyxl
    if not HAS_RDKIT:
        logger.error("RDKit not available. Install with: pip install rdkit")
        sys.exit(1)
    
    if not HAS_OPENPYXL:
        logger.error("openpyxl not available. Install with: pip install openpyxl")
        sys.exit(1)
    
    # Process
    try:
        processor = StructuresProcessor()
        
        # Load and prepare data
        df = processor.load_data(args.input)
        
        # Apply limit if specified
        if args.limit:
            df = df.head(args.limit)
            logger.info(f"Limited to {args.limit} molecules")
        
        # Prepare data (sort by docking score)
        df = processor.prepare_data(df)
        
        # Generate Excel
        processor.generate_excel(df, args.output)
        
        logger.info(f"\n✅ Success! Excel file created: {args.output}")
        
    except Exception as e:
        logger.error(f"Error: {str(e)}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
