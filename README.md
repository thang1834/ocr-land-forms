**English** | [Tiếng Việt](README-vi.md)

# OCR Land Forms — Vietnamese Parcel Form Pipeline (Sample)

A clean, runnable sample of the OCR pipeline pattern used for Vietnamese
land parcel forms (phiếu kê thửa): scan → OCR → structured fields →
validation → human review queue for anything uncertain.

> Sample code written for demonstration. All names and parcels in the
> examples are fictional; no production code or real data is included.

<!-- TODO: add demo screenshot / terminal recording -->

## Features

- **OCR stage** — RapidOCR on ONNX Runtime (CPU-friendly, no GPU needed),
  lines sorted top-to-bottom. Graceful fallback: pass a `.txt` file and
  the extraction stage runs without model weights, which keeps tests fast.
- **Field extraction** — parcel id (`262_289` = map sheet_parcel), area
  with Vietnamese number formats (`6.868,4 m²` → `6868.4`), land-use code
  (ONT, LUC, CLN, …), and owner name.
- **Validation** — every record carries an `issues` list; missing or
  implausible fields set `needs_review` instead of being silently
  accepted. In production this feeds a human review queue.
- **CLI** — one command, JSON out, easy to pipe into a spreadsheet or DB.

## Architecture

```
form image ──► ocr_image() ──► text lines ──► extract() ──► ParcelRecord
                  │                              │
           RapidOCR / .txt fallback        regex + validation
                                                 │
                                        issues ──► review queue
```

The two stages are decoupled on purpose: OCR engines can be swapped
(RapidOCR was benchmarked against PaddleOCR-VL on these forms and won on
speed/accuracy for this workload) without touching extraction rules, and
extraction is unit-testable on synthetic text.

## Getting Started

```bash
pip install -r requirements.txt

# Try it on the synthetic sample (no OCR weights needed):
python src/ocr_pipeline.py examples/sample_form.txt

# Real scan:
python src/ocr_pipeline.py path/to/scan.png
```

Output:

```json
{
  "parcel_id": "262_289",
  "area_m2": 868.4,
  "land_type": "ONT",
  "owner": "Nguyễn Văn Mẫu",
  "issues": [],
  "needs_review": false
}
```

## Tests

```bash
python -m pytest tests/
```

## License

MITNC-1.0 (source-available, not OSI-approved; earlier releases keep old license) - see [LICENSE](LICENSE).
