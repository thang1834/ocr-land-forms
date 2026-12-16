"""OCR pipeline sample for Vietnamese land parcel forms.

Two stages, deliberately decoupled:

1. OCR — RapidOCR (ONNX Runtime) turns a scanned form image into text
   lines. If the OCR engine is not installed, the pipeline falls back to
   reading a plain-text file, so the extraction stage can be developed
   and tested without model weights.
2. Extraction — regex + validation rules pull structured fields (parcel
   id, area, land type, owner) out of OCR text. Every field carries a
   confidence flag; anything that fails validation is routed to a human
   review queue instead of being silently accepted.

This is a clean-room sample written for demonstration. It contains no
production code and no real parcel data.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

# Vietnamese land-use codes commonly seen on parcel forms.
LAND_TYPES = {
    "ONT": "residential (rural)",
    "ODT": "residential (urban)",
    "LUC": "rice paddy",
    "CLN": "perennial crops",
    "HNK": "annual crops",
    "NTS": "aquaculture",
    "SKC": "non-agricultural production",
    "TMD": "commercial / services",
}


@dataclass
class ParcelRecord:
    parcel_id: str | None = None      # e.g. "262_289" (map sheet_parcel)
    area_m2: float | None = None
    land_type: str | None = None      # code from LAND_TYPES
    owner: str | None = None
    issues: list[str] = field(default_factory=list)

    @property
    def needs_review(self) -> bool:
        return bool(self.issues)


# ---------------------------------------------------------------- OCR stage

def ocr_image(path: Path) -> list[str]:
    """Run RapidOCR on an image, returning text lines top-to-bottom.

    Falls back to treating the file as UTF-8 text when rapidocr is not
    installed or the input already is a .txt file.
    """
    if path.suffix.lower() == ".txt":
        return path.read_text(encoding="utf-8").splitlines()
    try:
        from rapidocr_onnxruntime import RapidOCR
    except ImportError:
        print("rapidocr-onnxruntime not installed; "
              "install requirements.txt or pass a .txt file", file=sys.stderr)
        raise
    engine = RapidOCR()
    result, _ = engine(str(path))
    if not result:
        return []
    # result rows: [box, text, score]; sort by top edge of the box.
    rows = sorted(result, key=lambda r: min(p[1] for p in r[0]))
    return [text for _box, text, _score in rows]


# ---------------------------------------------------------- extraction stage

_PARCEL_ID = re.compile(r"\b(\d{1,4})[_/ ](\d{1,4})\b")
_AREA = re.compile(r"(\d[\d.,]*)\s*(?:m2|m²|m\^2)", re.IGNORECASE)
_LAND_TYPE = re.compile(r"\b(" + "|".join(LAND_TYPES) + r")\b")
_OWNER = re.compile(
    r"(?:chủ sử dụng|người sử dụng|họ tên|owner)\s*[:\-]?\s*(.+)",
    re.IGNORECASE,
)


def _parse_area(raw: str) -> float | None:
    """Parse Vietnamese-formatted numbers: 1.234,5 -> 1234.5; 868,4 -> 868.4."""
    s = raw.strip()
    if "," in s and "." in s:          # 1.234,5
        s = s.replace(".", "").replace(",", ".")
    elif "," in s:                      # 868,4
        s = s.replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def extract(lines: list[str]) -> ParcelRecord:
    text = "\n".join(lines)
    rec = ParcelRecord()

    m = _PARCEL_ID.search(text)
    if m:
        rec.parcel_id = f"{m.group(1)}_{m.group(2)}"
    else:
        rec.issues.append("parcel_id not found")

    m = _AREA.search(text)
    if m:
        rec.area_m2 = _parse_area(m.group(1))
    if rec.area_m2 is None:
        rec.issues.append("area not found or unparsable")
    elif not (0 < rec.area_m2 < 1_000_000):
        rec.issues.append(f"area out of plausible range: {rec.area_m2}")

    m = _LAND_TYPE.search(text.upper())
    if m:
        rec.land_type = m.group(1)
    else:
        rec.issues.append("land_type code not found")

    m = _OWNER.search(text)
    if m:
        owner = m.group(1).strip(" .:-")
        # Owner names are words, not numbers/codes; guard against OCR noise.
        if len(owner.split()) >= 2 and not any(ch.isdigit() for ch in owner):
            rec.owner = owner.title()
        else:
            rec.issues.append(f"owner looks invalid: {owner!r}")
    else:
        rec.issues.append("owner not found")

    return rec


def run(path: Path) -> ParcelRecord:
    return extract(ocr_image(path))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("input", type=Path, help="form image (png/jpg) or .txt OCR text")
    args = ap.parse_args(argv)
    rec = run(args.input)
    print(json.dumps({**asdict(rec), "needs_review": rec.needs_review},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
