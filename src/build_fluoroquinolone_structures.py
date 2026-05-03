#!/usr/bin/env python3
"""
Build canonical SMILES and structure images for fluoroquinolones dataset.

Outputs:
1) Updated CSV with Canonical_SMILES
2) Excel file with embedded structure images
"""

import argparse
import csv
import tempfile
import urllib.parse
import urllib.request
from io import BytesIO
from pathlib import Path

from openpyxl import Workbook
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment, Font
from rdkit import Chem
from rdkit.Chem import AllChem, Draw


PUBCHEM_URL = (
    "https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/"
    "{name}/property/CanonicalSMILES/TXT"
)


def normalize_name(name: str) -> str:
    return " ".join((name or "").strip().split())


def pubchem_name_candidates(drug_name: str) -> list[str]:
    base = normalize_name(drug_name)
    lowered = base.lower()

    candidates = [base]
    if " (" in base:
        candidates.append(base.split(" (")[0].strip())
    if lowered.endswith(" hydrochloride"):
        candidates.append(base[: -len(" hydrochloride")].strip())
    if lowered.endswith(" mesylate"):
        candidates.append(base[: -len(" mesylate")].strip())
    if lowered.endswith(" hydrate"):
        candidates.append(base[: -len(" hydrate")].strip())

    dedup = []
    seen = set()
    for entry in candidates:
        key = entry.lower()
        if entry and key not in seen:
            seen.add(key)
            dedup.append(entry)
    return dedup


def fetch_pubchem_smiles(drug_name: str, timeout: int = 10) -> str | None:
    for candidate in pubchem_name_candidates(drug_name):
        url = PUBCHEM_URL.format(name=urllib.parse.quote(candidate))
        try:
            with urllib.request.urlopen(url, timeout=timeout) as response:
                text = response.read().decode("utf-8").strip()
                if text:
                    return text.splitlines()[0].strip()
        except Exception:
            continue
    return None


def canonicalize_smiles(smiles: str) -> str | None:
    if not smiles:
        return None
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        return None
    return Chem.MolToSmiles(mol, canonical=True)


def smiles_to_png_bytes(smiles: str, size: tuple[int, int] = (250, 180)) -> bytes | None:
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        return None
    AllChem.Compute2DCoords(mol)
    image = Draw.MolToImage(mol, size=size)
    output = BytesIO()
    image.save(output, format="PNG")
    output.seek(0)
    return output.getvalue()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Create canonical smiles and embedded structure images for fluoroquinolone dataset"
    )
    parser.add_argument(
        "--input",
        default="fluoroquinolones_dataset.csv",
        help="Input CSV path",
    )
    parser.add_argument(
        "--output-csv",
        default="fluoroquinolones_dataset_with_canonical_smiles.csv",
        help="Output CSV path",
    )
    parser.add_argument(
        "--output-xlsx",
        default="fluoroquinolones_structures.xlsx",
        help="Output Excel path",
    )
    return parser.parse_args()


def enrich_rows(rows: list[dict]) -> tuple[list[dict], int, int]:
    resolved = 0
    unresolved = 0

    for row in rows:
        drug = normalize_name(row.get("Drug", ""))
        row["Drug"] = drug

        raw_smiles = (row.get("SMILES") or "").strip()
        canonical = canonicalize_smiles(raw_smiles)

        if canonical is None:
            fetched = fetch_pubchem_smiles(drug)
            canonical = canonicalize_smiles(fetched or "")
            if canonical:
                row["SMILES"] = canonical

        if canonical:
            row["Canonical_SMILES"] = canonical
            resolved += 1
        else:
            row["Canonical_SMILES"] = ""
            unresolved += 1

        row.pop("Structure", None)

    return rows, resolved, unresolved


def write_csv(rows: list[dict], output_csv: Path) -> None:
    preferred = ["Drug", "SMILES", "Canonical_SMILES"]
    remaining = [
        col for col in rows[0].keys() if col not in preferred
    ]
    fieldnames = preferred + remaining

    with output_csv.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def write_excel(rows: list[dict], output_xlsx: Path) -> None:
    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = "Fluoroquinolones"

    headers = ["Drug", "Canonical_SMILES", "Structure"] + [
        h for h in rows[0].keys() if h not in {"Drug", "SMILES", "Canonical_SMILES"}
    ]

    for col_idx, header in enumerate(headers, start=1):
        cell = worksheet.cell(row=1, column=col_idx, value=header)
        cell.font = Font(bold=True)
        cell.alignment = Alignment(horizontal="center", vertical="center")

    worksheet.column_dimensions["A"].width = 24
    worksheet.column_dimensions["B"].width = 70
    worksheet.column_dimensions["C"].width = 28

    temp_files: list[Path] = []
    try:
        for row_idx, row in enumerate(rows, start=2):
            worksheet.cell(row=row_idx, column=1, value=row.get("Drug", ""))
            worksheet.cell(row=row_idx, column=2, value=row.get("Canonical_SMILES", ""))
            worksheet.row_dimensions[row_idx].height = 120

            canonical = (row.get("Canonical_SMILES") or "").strip()
            image_bytes = smiles_to_png_bytes(canonical)
            if image_bytes:
                temp_path = Path(tempfile.gettempdir()) / f"fq_struct_{row_idx}.png"
                with temp_path.open("wb") as image_file:
                    image_file.write(image_bytes)
                temp_files.append(temp_path)
                img = XLImage(str(temp_path))
                img.width = 200
                img.height = 120
                worksheet.add_image(img, f"C{row_idx}")

            target_col = 4
            for key, value in row.items():
                if key in {"Drug", "SMILES", "Canonical_SMILES"}:
                    continue
                worksheet.cell(row=row_idx, column=target_col, value=value)
                target_col += 1

        workbook.save(output_xlsx)
    finally:
        for temp_file in temp_files:
            try:
                temp_file.unlink(missing_ok=True)
            except Exception:
                pass


def main() -> None:
    args = parse_args()
    input_path = Path(args.input)
    output_csv = Path(args.output_csv)
    output_xlsx = Path(args.output_xlsx)

    with input_path.open("r", newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))

    if not rows:
        raise SystemExit("Input CSV has no rows")

    enriched_rows, resolved, unresolved = enrich_rows(rows)
    write_csv(enriched_rows, output_csv)
    write_excel(enriched_rows, output_xlsx)

    print(f"Resolved canonical SMILES: {resolved}")
    print(f"Unresolved entries: {unresolved}")
    print(f"CSV written: {output_csv}")
    print(f"Excel written: {output_xlsx}")


if __name__ == "__main__":
    main()
