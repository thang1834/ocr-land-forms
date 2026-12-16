import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ocr_pipeline import extract, run  # noqa: E402

SAMPLE = Path(__file__).resolve().parents[1] / "examples" / "sample_form.txt"


def test_sample_form():
    rec = run(SAMPLE)
    assert rec.parcel_id == "262_289"
    assert rec.area_m2 == 868.4
    assert rec.land_type == "ONT"
    assert rec.owner == "Nguyễn Văn Mẫu"
    assert not rec.needs_review


def test_area_vietnamese_thousands():
    rec = extract(["Thửa 15_42", "Diện tích: 6.868,4 m²", "LUC",
                   "Chủ sử dụng: Trần Thị Ví Dụ"])
    assert rec.area_m2 == 6868.4
    assert rec.land_type == "LUC"


def test_missing_fields_go_to_review():
    rec = extract(["some unrelated OCR noise"])
    assert rec.needs_review
    assert rec.parcel_id is None
    assert len(rec.issues) == 4


def test_invalid_owner_flagged():
    rec = extract(["Thửa 1_2", "100 m2", "CLN", "Chủ sử dụng: 12345"])
    assert rec.owner is None
    assert any("owner" in i for i in rec.issues)
