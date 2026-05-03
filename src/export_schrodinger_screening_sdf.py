#!/usr/bin/env python3
"""Export fluoroquinolone structures + IC50 into a single SDF for Schrödinger VS."""

import argparse
import csv
import re
from pathlib import Path

from rdkit import Chem


def parse_ic50_numeric(ic50_value: str):
    if ic50_value is None:
        return None
    text = str(ic50_value).strip()
    if not text:
        return None
    if text.upper() in {"NC", "N/A", "NA"}:
        return None
    cleaned = text.replace(",", "")
    match = re.search(r"[-+]?\d*\.?\d+", cleaned)
    if not match:
        return None
    try:
        return float(match.group(0))
    except ValueError:
        return None


def choose_smiles(row: dict) -> str:
    canonical = (row.get("Canonical_SMILES") or "").strip()
    if canonical:
        return canonical
    return (row.get("SMILES") or "").strip()


def export_sdf(input_csv: Path, output_sdf: Path) -> tuple[int, int]:
    with input_csv.open("r", newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        rows = list(reader)

    if not rows:
        raise ValueError("Input CSV is empty")

    writer = Chem.SDWriter(str(output_sdf))
    written = 0
    skipped = 0

    try:
        for row in rows:
            smiles = choose_smiles(row)
            if not smiles:
                skipped += 1
                continue

            mol = Chem.MolFromSmiles(smiles)
            if mol is None:
                skipped += 1
                continue

            drug = (row.get("Drug") or "").strip()
            ic50_raw = (row.get("IC50") or "").strip()
            ic50_numeric = parse_ic50_numeric(ic50_raw)

            title = drug if drug else f"Molecule_{written + 1}"
            mol.SetProp("_Name", title)
            mol.SetProp("s_m_title", title)
            mol.SetProp("Drug", title)
            mol.SetProp("SMILES", smiles)
            mol.SetProp("IC50_raw", ic50_raw)
            if ic50_numeric is not None:
                mol.SetProp("IC50_uM", f"{ic50_numeric:g}")

            writer.write(mol)
            written += 1
    finally:
        writer.close()

    return written, skipped


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Create a single SDF file with fluoroquinolone structures and IC50 for Schrödinger virtual screening"
    )
    parser.add_argument(
        "--input",
        default="fluoroquinolones_dataset_with_canonical_smiles.csv",
        help="Input CSV with SMILES/Canonical_SMILES and IC50 columns",
    )
    parser.add_argument(
        "--output",
        default="fluoroquinolones_schrodinger_vs.sdf",
        help="Output SDF path",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    input_csv = Path(args.input)
    output_sdf = Path(args.output)

    written, skipped = export_sdf(input_csv=input_csv, output_sdf=output_sdf)
    print(f"SDF written: {output_sdf}")
    print(f"Molecules exported: {written}")
    print(f"Rows skipped: {skipped}")


if __name__ == "__main__":
    main()
