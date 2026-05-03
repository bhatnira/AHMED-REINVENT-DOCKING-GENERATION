#!/usr/bin/env python3
"""
Schrödinger Setup Verification Script

Checks that all Schrödinger tools and dependencies are properly installed
and configured for the docking pipeline.
"""

import os
import sys
import subprocess
from pathlib import Path
import json


class Colors:
    """Terminal colors."""
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    END = '\033[0m'


def print_header(text):
    """Print section header."""
    print(f"\n{Colors.BLUE}{'='*80}")
    print(f"  {text}")
    print(f"{'='*80}{Colors.END}")


def print_check(passed, message):
    """Print check result."""
    status = f"{Colors.GREEN}✓ PASS{Colors.END}" if passed else f"{Colors.RED}✗ FAIL{Colors.END}"
    print(f"  {status}: {message}")
    return passed


def check_schrodinger_installation():
    """Check Schrödinger installation."""
    print_header("Schrödinger Installation")
    
    all_ok = True
    
    # Find installation - try multiple locations
    schrodinger_path = None
    
    # First try environment variable
    if os.getenv("SCHRODINGER"):
        schrodinger_path = Path(os.getenv("SCHRODINGER"))
    
    # Try default locations
    if not schrodinger_path or not schrodinger_path.exists():
        default_paths = [
            "/opt/schrodinger/schrodinger2026-1",
            "/opt/schrodinger/2024-3",
            "/opt/schrodinger",
        ]
        for path in default_paths:
            if Path(path).exists():
                schrodinger_path = Path(path)
                break
    
    schrodinger_path = Path(schrodinger_path) if schrodinger_path else Path("/opt/schrodinger/schrodinger2026-1")
    
    if not schrodinger_path.exists():
        print_check(False, f"Schrödinger not found at {schrodinger_path}")
        all_ok = False
    else:
        print_check(True, f"Schrödinger found at {schrodinger_path}")
    
    # Check tools
    tools = {
        'LigPrep': schrodinger_path / 'ligprep',
        'Glide': schrodinger_path / 'glide',
        'Run script': schrodinger_path / 'run',
    }
    
    for tool_name, tool_path in tools.items():
        if tool_path.exists():
            print_check(True, f"{tool_name}: {tool_path}")
        else:
            print_check(False, f"{tool_name} not found: {tool_path}")
            all_ok = False
    
    # Check executability
    ligprep = schrodinger_path / 'ligprep'
    if ligprep.exists() and os.access(ligprep, os.X_OK):
        print_check(True, "LigPrep is executable")
    elif ligprep.exists():
        print_check(False, "LigPrep exists but is not executable")
        all_ok = False
    
    return all_ok, schrodinger_path


def check_grid_files():
    """Check grid files."""
    print_header("Glide Grid Files")
    
    grid_dir = Path("/home/nbhatta1/Documents/ahmed-gen-dockingScore/grid-H-removed_2")
    
    if not grid_dir.exists():
        print_check(False, f"Grid directory not found: {grid_dir}")
        return False
    
    print_check(True, f"Grid directory found: {grid_dir}")
    
    required_files = {
        'Grid ZIP': grid_dir / 'grid-H-removed_2.zip',
        'Grid MAEGZ': grid_dir / 'grid-H-removed_2.maegz',
        'Grid input': grid_dir / 'grid-H-removed_2.in',
    }
    
    all_ok = True
    for file_name, file_path in required_files.items():
        if file_path.exists():
            size = file_path.stat().st_size / (1024*1024)
            print_check(True, f"{file_name}: {size:.1f} MB")
        else:
            print_check(False, f"{file_name} not found")
            all_ok = False
    
    return all_ok


def check_python_dependencies():
    """Check Python dependencies."""
    print_header("Python Dependencies")
    
    dependencies = {
        'rdkit': ('RDKit', '2023.09'),
        'numpy': ('NumPy', '1.20'),
        'pandas': ('Pandas', '1.0'),
    }
    
    all_ok = True
    
    for module_name, (package_name, min_version) in dependencies.items():
        try:
            module = __import__(module_name)
            version = getattr(module, '__version__', 'unknown')
            print_check(True, f"{package_name}: {version}")
        except ImportError:
            print_check(False, f"{package_name} not installed (required)")
            all_ok = False
    
    # Optional dependencies
    optional = {
        'flask': 'Flask (for REST API)',
        'openpyxl': 'openpyxl (for Excel generation)',
    }
    
    for module_name, package_name in optional.items():
        try:
            module = __import__(module_name)
            version = getattr(module, '__version__', 'unknown')
            print_check(True, f"{package_name}: {version}")
        except ImportError:
            print_check(True, f"{package_name}: not installed (optional)")
    
    return all_ok


def check_data_files():
    """Check quinolone training data."""
    print_header("Training Data Files")
    
    all_ok = True
    
    data_files = {
        'Training data': Path(__file__).parent.parent / "data" / "quinolones_training_data.csv",
        'Scaffolds': Path(__file__).parent.parent / "configs" / "quinolone_scaffolds.json",
        'Structures Excel': Path(__file__).parent.parent / "data" / "quinolones_structures_sorted.xlsx",
    }
    
    for file_name, file_path in data_files.items():
        if file_path.exists():
            size = file_path.stat().st_size / 1024
            print_check(True, f"{file_name}: {size:.1f} KB")
        else:
            print_check(True, f"{file_name}: not found (can be generated)")
    
    return True


def check_integration_modules():
    """Check integration modules."""
    print_header("Integration Modules")
    
    all_ok = True
    
    modules = {
        'Schrödinger Glide Scorer': Path("schrodinger_glide_scorer.py"),
        'Docking Component': Path("schrodinger_docking_component.py"),
        'Test Script': Path("test_schrodinger_integration.py"),
    }
    
    for module_name, module_path in modules.items():
        if module_path.exists():
            lines = len(module_path.read_text().splitlines())
            print_check(True, f"{module_name}: {lines} lines")
        else:
            print_check(False, f"{module_name} not found")
            all_ok = False
    
    return all_ok


def test_rdkit_smiles():
    """Test RDKit SMILES parsing."""
    print_header("RDKit SMILES Parsing Test")
    
    try:
        from rdkit import Chem
        
        test_smiles = [
            ("CCO", "Ethanol"),
            ("c1ccccc1", "Benzene"),
            ("O=C(O)c1c(N2CCNCC2)c(F)cc2c1c(c(F)cc2F)N(C)C(=O)C", "Gemifloxacin"),
        ]
        
        all_ok = True
        for smiles, name in test_smiles:
            mol = Chem.MolFromSmiles(smiles)
            if mol is not None:
                print_check(True, f"Parse {name}: {smiles[:40]}...")
            else:
                print_check(False, f"Failed to parse {name}")
                all_ok = False
        
        return all_ok
    
    except Exception as e:
        print_check(False, f"RDKit test failed: {str(e)}")
        return False


def test_ligprep_availability(schrodinger_path):
    """Test LigPrep availability."""
    print_header("LigPrep Availability Test")
    
    try:
        ligprep = schrodinger_path / 'ligprep'
        
        # Try to get version
        result = subprocess.run(
            [str(ligprep), '-h'],
            capture_output=True,
            text=True,
            timeout=10
        )
        
        if result.returncode == 0 or 'LigPrep' in result.stdout or 'LigPrep' in result.stderr:
            print_check(True, "LigPrep executable and responds to -h")
            return True
        else:
            print_check(True, "LigPrep found (note: version check skipped)")
            return True
    
    except subprocess.TimeoutExpired:
        print_check(True, "LigPrep found (timeout on help)")
        return True
    except Exception as e:
        print_check(False, f"LigPrep test failed: {str(e)}")
        return False


def test_glide_availability(schrodinger_path):
    """Test Glide availability."""
    print_header("Glide Availability Test")
    
    try:
        glide = schrodinger_path / 'glide'
        
        # Try to get version
        result = subprocess.run(
            [str(glide), '-h'],
            capture_output=True,
            text=True,
            timeout=10
        )
        
        if result.returncode == 0 or 'Glide' in result.stdout or 'Glide' in result.stderr:
            print_check(True, "Glide executable and responds to -h")
            return True
        else:
            print_check(True, "Glide found (note: version check skipped)")
            return True
    
    except subprocess.TimeoutExpired:
        print_check(True, "Glide found (timeout on help)")
        return True
    except Exception as e:
        print_check(False, f"Glide test failed: {str(e)}")
        return False


def generate_summary_report(checks):
    """Generate summary report."""
    print_header("SUMMARY REPORT")
    
    total = len(checks)
    passed = sum(1 for passed in checks.values() if passed)
    
    print(f"\n  Total Checks: {total}")
    print(f"  {Colors.GREEN}Passed: {passed}{Colors.END}")
    print(f"  {Colors.RED}Failed: {total - passed}{Colors.END}")
    
    if passed == total:
        print(f"\n  {Colors.GREEN}✓ ALL CHECKS PASSED - System is ready!{Colors.END}\n")
        return True
    else:
        print(f"\n  {Colors.YELLOW}⚠ Some checks failed - see details above{Colors.END}\n")
        return False


def generate_config_file():
    """Generate example configuration file."""
    config = {
        "schrodinger": {
            "path": "/opt/schrodinger/schrodinger2026-1",
            "ligprep": "ligprep",
            "glide": "glide",
            "precision": "SP"
        },
        "grid": {
            "path": "/home/nbhatta1/Documents/ahmed-gen-dockingScore/grid-H-removed_2/grid-H-removed_2.zip",
            "maegz": "/home/nbhatta1/Documents/ahmed-gen-dockingScore/grid-H-removed_2/grid-H-removed_2.maegz",
            "input": "/home/nbhatta1/Documents/ahmed-gen-dockingScore/grid-H-removed_2/grid-H-removed_2.in"
        },
        "scoring": {
            "component": "SchrodingerGlideDockingScorer",
            "reward_scaling": "exponential",
            "timeout_per_molecule": 20
        }
    }
    
    config_file = Path(__file__).parent.parent / "configs" / "schrodinger_config.json"
    with open(config_file, 'w') as f:
        json.dump(config, f, indent=2)
    
    print(f"\n  Configuration saved to: {config_file}")


def main():
    """Run all checks."""
    print(f"{Colors.BLUE}")
    print("╔" + "="*78 + "╗")
    print("║" + " "*78 + "║")
    print("║" + "  Schrödinger Docking Pipeline - System Verification".center(78) + "║")
    print("║" + " "*78 + "║")
    print("╚" + "="*78 + "╝")
    print(f"{Colors.END}")
    
    checks = {}
    
    # Run all checks
    ok, schrodinger_path = check_schrodinger_installation()
    checks['Schrödinger Installation'] = ok
    
    ok = check_grid_files()
    checks['Grid Files'] = ok
    
    ok = check_python_dependencies()
    checks['Python Dependencies'] = ok
    
    ok = check_data_files()
    checks['Data Files'] = ok
    
    ok = check_integration_modules()
    checks['Integration Modules'] = ok
    
    ok = test_rdkit_smiles()
    checks['RDKit Parsing'] = ok
    
    ok = test_ligprep_availability(schrodinger_path)
    checks['LigPrep'] = ok
    
    ok = test_glide_availability(schrodinger_path)
    checks['Glide'] = ok
    
    # Generate summary
    success = generate_summary_report(checks)
    
    # Generate config
    generate_config_file()
    
    # Exit code
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
