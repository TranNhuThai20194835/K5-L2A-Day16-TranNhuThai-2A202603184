# Mã và cách chạy: Đề D (Day 16), tìm lỗ hổng độ phủ do ảnh gần trùng

Nhóm: [CẦN ĐIỀN: mã nhóm]

Bài làm so sánh **số ảnh trước khi gộp** với **số cảnh sau khi gộp** (pHash) trên mẫu 10.000 ảnh BDD100K, rồi tìm các ô thời điểm × thời tiết còn thiếu.

## 1. Các tệp mã

| Tệp | Vai trò |
| --- | --- |
| `bdd_dedup_coverage_v2.py` | Khảo sát: tính pHash, gộp ảnh theo nhiều ngưỡng, vẽ ma trận trước/sau, xuất cặp ảnh mẫu để xem bằng mắt. |
| `make_submission.py` | Sinh bộ bài nộp: `data_manifest.csv`, `evidence/*.csv`, `submission.json`, `README.md`, ảnh `review_sheet_*.png`. Cũng có chế độ `--check-only` để kiểm tra định dạng. |

Hai tệp cần để chung một thư mục vì `make_submission.py` gọi lại hàm đọc dữ liệu của `bdd_dedup_coverage_v2.py`.

## 2. Môi trường và lệnh cài đặt

- Python 3.9 trở lên.
- Cài thư viện:

```
pip install imagehash pillow numpy pandas matplotlib
```

Phiên bản thư viện nhóm đã chạy (điền sau khi chạy lệnh `pip list | findstr /i "numpy pandas imagehash pillow matplotlib"` trên Windows, hoặc `pip list | grep -i -E "numpy|pandas|imagehash|pillow|matplotlib"` trên Linux/macOS):

| Thư viện | Phiên bản |
| --- | --- |
| Python | [CẦN ĐIỀN] |
| numpy | [CẦN ĐIỀN] |
| pandas | [CẦN ĐIỀN] |
| imagehash | [CẦN ĐIỀN] |
| pillow | [CẦN ĐIỀN] |
| matplotlib | [CẦN ĐIỀN] |

Ghi chú: `make_submission.py` cũng tự ghi các phiên bản này vào `README.md` nó sinh ra, nên có thể đối chiếu lại.

Không cần GPU. Chỉ dùng pHash, không có bước huấn luyện.

## 3. Dữ liệu đầu vào

- Tệp tải về: `bdd100k_images.tar` (nguồn và giấy phép xem `THONG_TIN_DU_LIEU.md`).
- Script tự giải nén tệp `.tar` vào `<thư mục --out>/_extracted` ở lần chạy đầu và dùng lại ở các lần sau. Có thể trỏ `--root` thẳng vào thư mục đã giải nén.
- Script tự dò ảnh và tệp nhãn (thời tiết, thời điểm, cảnh) trong thư mục, mặc định chỉ dùng `train` và `val` vì `test` không có nhãn.

## 4. Các bước chạy lại (thứ tự)

**Bước 1: khảo sát nhiều ngưỡng (đã dùng để chọn ngưỡng gộp).**

```
python bdd_dedup_coverage_v2.py --root "C:\Users\Admin\Desktop\bdd100k_images.tar" --splits train val --n 10000 --thresholds 2 4 6 8 10 12 14 16 20 --drop_undefined --min_cells 5 --out "C:\Users\Admin\Desktop\out_n10000"
```

**Bước 2: sinh bộ bài nộp.**

```
python make_submission.py --root "C:\Users\Admin\Desktop\out_n10000\_extracted" --readme "C:\Users\Admin\Desktop\README.md" --out "C:\Users\Admin\Desktop\nop_bai" --n 10000 --seed 0 --threshold 6 --target 50 --group-id "MA-NHOM" --checked-by "Tên người kiểm quyền" --rights-status allowed
```

Chỉ dùng `--rights-status allowed` sau khi đã đọc giấy phép của dữ liệu. Nếu bỏ tham số này, mọi mẫu được xếp `role=excluded`.

**Bước 3: kiểm bằng mắt.** Mở `nop_bai\evidence\review_sheet_*.png`, điền cột `near_duplicate` (`true` hoặc `false`) trong `nop_bai\evidence\pairs.csv`. Lưu CSV dạng UTF-8.

**Bước 4: kiểm tra định dạng và thống kê cặp.**

```
python make_submission.py --check-only --out "C:\Users\Admin\Desktop\nop_bai"
```

**Bước chạy nhanh khi demo:** chạy Bước 2 (pHash đã lưu trong `phash_cache.npz` nên lần sau chỉ mất chừng một phút), rồi Bước 4, rồi mở `review_sheet_01.png` để giải thích một ca sai.

## 5. Tham số và seed

| Tham số | Giá trị đã dùng | Ý nghĩa |
| --- | --- | --- |
| `--splits` | `train val` | Tập dùng; không dùng `test` vì không có nhãn. |
| `--n` | `10000` | Số ảnh bốc ngẫu nhiên làm mẫu. |
| `--seed` | `0` | Seed cố định cách bốc mẫu và cách chọn cặp ảnh để xem. |
| `--threshold` | `6` | Ngưỡng khoảng cách Hamming của pHash: cặp có khoảng cách ≤ 6 bị gộp. |
| `--thresholds` (Bước 1) | `2 4 6 8 10 12 14 16 20` | Các ngưỡng khảo sát để chọn `--threshold`. |
| `--target` | `50` | Số cảnh mục tiêu mỗi ô. Lý do chọn: [CẦN ĐIỀN]. |
| `--drop_undefined` (Bước 1) | bật | Bỏ ảnh có nhãn `undefined` khỏi ma trận khảo sát. |
| `--min_cells` (Bước 1) | `5` | Ngưỡng báo ô thiếu ở bước khảo sát. |
| `--max-grouped-pairs` | `60` (mặc định) | Số cặp đã gộp tối đa đưa vào kiểm bằng mắt. |
| `--n-ungrouped-pairs` | `20` (mặc định) | Số cặp chưa gộp nhưng sát ngưỡng, dùng để tìm cặp bị bỏ sót. |

Về seed: chỉ có hai bước ngẫu nhiên là **bốc mẫu 10.000 ảnh** và **chọn cặp để xem bằng mắt**, cả hai dùng `seed = 0`. Phần còn lại (pHash, gộp bằng union-find, đếm) là **tất định**. Vì vậy trong `submission.json` hai trường `baseline.seed` và `proposed.seed` có thể để `null`, còn seed bốc mẫu được ghi trong `split_rule`. Nếu nhóm muốn ghi rõ hơn thì đặt cả hai thành `0`.

## 6. Tính lặp lại và giới hạn

- Cùng dữ liệu, cùng `--seed`, cùng phiên bản thư viện thì cho cùng mẫu và cùng kết quả gộp.
- Thứ tự ảnh phụ thuộc cách hệ điều hành liệt kê tệp trong thư mục. Nếu giải nén sang máy khác mà thứ tự khác, mẫu bốc ra có thể khác. Khi đó nên dùng `data_manifest.csv` (đã liệt kê toàn bộ `sample_id` của mẫu) làm danh sách chuẩn.
- Số cảnh là **cụm ước lượng bằng pHash**, chưa phải số cảnh độc lập đã xác minh.

## 7. Thời gian và bộ nhớ

- Tính pHash cho 10.000 ảnh: vài phút đến mười mấy phút tùy ổ đĩa. Kết quả được lưu trong `phash_cache.npz`.
- RAM: ma trận khoảng cách khoảng 400 MB, đỉnh có thể khoảng 1,5 GB. Không nên đặt `--n` quá khoảng 10.000.

## 8. Lỗi thường gặp

| Hiện tượng | Cách xử lý |
| --- | --- |
| `python` không được nhận ra | Thử lệnh `py` thay cho `python`. |
| "Không đọc được metadata nào" | Định dạng tệp nhãn khác dự kiến; xem một tệp nhãn mẫu và chỉnh hàm `parse_attrs()` trong `bdd_dedup_coverage_v2.py`. |
| Mọi mẫu có `role=excluded` | Chưa truyền `--rights-status allowed`; chỉ làm sau khi đã kiểm giấy phép. |
| `--check-only` báo còn dòng chưa điền `near_duplicate` | Hoàn thành bước kiểm bằng mắt (Bước 3). |
