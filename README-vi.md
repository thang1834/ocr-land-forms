[English](README.md) | **Tiếng Việt**

# OCR Land Forms — Pipeline OCR phiếu kê thửa đất (bản mẫu)

Bản mẫu chạy được của mô hình pipeline OCR dùng cho phiếu kê thửa đất Việt
Nam: quét → OCR → trường dữ liệu có cấu trúc → kiểm tra hợp lệ → hàng đợi
người duyệt cho mọi trường hợp chưa chắc chắn.

> Code mẫu phục vụ trình diễn. Mọi tên người và thửa đất trong ví dụ đều là
> hư cấu; không kèm code production hay dữ liệu thật.

<!-- TODO: add demo screenshot / terminal recording -->

## Tính năng

- **Tầng OCR** — RapidOCR trên ONNX Runtime (chạy tốt trên CPU, không cần
  GPU), các dòng được sắp xếp từ trên xuống. Có đường dự phòng: truyền file
  `.txt` thì tầng trích xuất chạy không cần trọng số mô hình, giúp test nhanh.
- **Trích xuất trường** — mã thửa (`262_289` = tờ bản đồ_thửa), diện tích
  theo định dạng số Việt Nam (`6.868,4 m²` → `6868.4`), mã loại đất
  (ONT, LUC, CLN, …) và tên chủ sử dụng.
- **Kiểm tra hợp lệ** — mỗi bản ghi có danh sách `issues`; trường thiếu hoặc
  bất hợp lý sẽ đặt `needs_review` thay vì âm thầm chấp nhận. Trong
  production, các bản ghi này vào hàng đợi người duyệt.
- **CLI** — một lệnh, xuất JSON, dễ nối vào bảng tính hoặc cơ sở dữ liệu.

## Kiến trúc

```
ảnh phiếu ──► ocr_image() ──► các dòng text ──► extract() ──► ParcelRecord
                  │                              │
           RapidOCR / dự phòng .txt        regex + kiểm tra
                                                 │
                                        issues ──► hàng đợi duyệt
```

Hai tầng tách rời có chủ đích: đổi engine OCR (RapidOCR đã được đo đối đầu
PaddleOCR-VL trên loại phiếu này và thắng về tốc độ/độ chính xác cho khối
lượng công việc này) mà không đụng quy tắc trích xuất, và phần trích xuất
test được bằng text giả lập.

## Bắt đầu

```bash
pip install -r requirements.txt

# Thử trên mẫu giả lập (không cần trọng số OCR):
python src/ocr_pipeline.py examples/sample_form.txt

# Ảnh quét thật:
python src/ocr_pipeline.py path/to/scan.png
```

Kết quả:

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

## Test

```bash
python -m pytest tests/
```

## Giấy phép

MIT — xem [LICENSE](LICENSE).
