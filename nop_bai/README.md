## Khung báo cáo nộp bài

### Vấn đề và nghiên cứu

Phạm vi: so sánh số ảnh trước khi gộp với số cảnh sau khi gộp trong mẫu 10000 ảnh BDD100K, rồi tìm các ô thời điểm x thời tiết còn thiếu. Giả thuyết: ảnh gần trùng làm số ảnh lớn hơn số cảnh thật và che các ô còn thiếu. Phương pháp: pHash 64-bit, khoảng cách Hamming, gộp bằng union-find, vì nhanh, không cần huấn luyện và kiểm bằng mắt được.

Tài liệu đã đọc: bdd100k license

### Dữ liệu và quyền sử dụng

Nguồn: BDD100K (https://www.bdd100k.com/), phiên bản images-100k, truy cập 2026-11-30. Lấy 80000 ảnh có nhãn thuộc train/val, rồi chọn ngẫu nhiên 10000 ảnh (seed=0). Không dùng tập test vì không có nhãn. Toàn bộ mẫu có role=`pool`; đây là bài đếm độ phủ nên không có tập huấn luyện hay kiểm tra.

Ô độ phủ: 3 thời điểm x 6 thời tiết = 18 ô; 1184 ảnh (11.8%) có nhãn `undefined` được ghi `cell_id=unknown` và báo riêng. Quyền: giấy phép `LICENSE trong goi du lieu BDD100K`, rights_status=`allowed`, người kiểm `Tên người kiểm quyền`, share_allowed=`no`.

Giới hạn: mỗi ảnh trong tập 100K của BDD100K là một khung hình từ một video riêng, nên ít cặp gần trùng thật. Nhãn thời tiết và ngày/đêm là nhãn có sẵn của bộ dữ liệu, có thể nhiễu. Mã cảnh là cụm ước lượng (`scene_basis=estimate`), chưa phải cảnh độc lập đã xác minh.

### Cài đặt và chạy lại

Python 3.12.10; thư viện: numpy 2.5.5, pandas 3.1.1, imagehash 4.3.2, pillow 13.0.0.

Lệnh đã chạy: `python make_submission.py --root C:\Users\Admin\Desktop\out_n10000\_extracted --readme C:\Users\Admin\Desktop\README.md --out C:\Users\Admin\Desktop\nop_bai --n 10000 --seed 0 --threshold 6 --target 50 --group-id MA-NHOM --checked-by "Tên người kiểm quyền" --rights-status allowed`

Bước chạy lại khi demo: chạy lệnh trên (pHash được lưu trong `phash_cache.npz` nên lần sau nhanh), rồi `python make_submission.py --check-only --out <thư mục nộp>`. Mẫu ngẫu nhiên cố định bằng seed=0; gộp bằng pHash là tất định.

### Đối chứng và kết quả

Đối chứng: đếm ảnh trước khi gộp. Đề xuất: đếm cảnh (cụm) sau khi gộp bằng pHash, Hamming <= 6. Cùng tập ảnh, cùng 18 ô. Đơn vị đếm: cảnh trong ô.

Tổng: 10000 ảnh -> 9990 cảnh sau gộp (10 ảnh bị gộp, 0.10%). Ở ngưỡng này có 9 cụm gộp từ 2 ảnh trở lên, trong đó 4 cụm có nhãn thời tiết hoặc ngày/đêm không đồng nhất.

Bảng theo ô (đầy đủ ở `bang_truoc_sau.csv`):

| ô | ảnh trước gộp | cảnh sau gộp | mục tiêu | kho còn lại (ảnh) | thiếu |
|---|---|---|---|---|---|
| daytime_clear | 1795 | 1795 | 50 | 12423 | 0 |
| daytime_overcast | 1030 | 1030 | 50 | 7560 | 0 |
| daytime_partly_cloudy | 598 | 598 | 50 | 4302 | 0 |
| daytime_rainy | 385 | 385 | 50 | 2533 | 0 |
| daytime_snowy | 394 | 394 | 50 | 2890 | 0 |
| daytime_foggy | 5 | 5 | 50 | 48 | 45 |
| night_clear | 3301 | 3296 | 50 | 22857 | 0 |
| night_overcast | 8 | 8 | 50 | 82 | 42 |
| night_partly_cloudy | 10 | 10 | 50 | 44 | 40 |
| night_rainy | 320 | 319 | 50 | 2174 | 0 |
| night_snowy | 320 | 320 | 50 | 2202 | 0 |
| night_foggy | 8 | 8 | 50 | 66 | 42 |
| dawn_dusk_clear | 280 | 280 | 50 | 2031 | 0 |
| dawn_dusk_overcast | 161 | 161 | 50 | 1168 | 0 |
| dawn_dusk_partly_cloudy | 80 | 80 | 50 | 585 | 0 |
| dawn_dusk_rainy | 53 | 53 | 50 | 330 | 0 |
| dawn_dusk_snowy | 67 | 67 | 50 | 443 | 0 |
| dawn_dusk_foggy | 1 | 1 | 50 | 15 | 49 |

Ảnh `unknown`: 1184 ảnh, 1184 cảnh ước lượng.

Ô còn thiếu so với mục tiêu 50 cảnh/ô (tổng thiếu tính theo lượt cảnh trong ô = 218):

| ô | cảnh sau gộp | mục tiêu | thiếu | kho còn lại (ảnh) | còn thiếu sau khi bù |
|---|---|---|---|---|---|
| daytime_foggy | 5 | 50 | 45 | 48 | 0 |
| night_overcast | 8 | 50 | 42 | 82 | 0 |
| night_partly_cloudy | 10 | 50 | 40 | 44 | 0 |
| night_foggy | 8 | 50 | 42 | 66 | 0 |
| dawn_dusk_foggy | 1 | 50 | 49 | 15 | 34 |


Ảnh hưởng của ngưỡng gộp (số cụm trên 10000 ảnh):

| ngưỡng Hamming | số cụm | cụm ≥2 ảnh | cụm khác nhãn |
|---|---|---|---|
| 2 | 9999 | 1 | 1 |
| 4 | 9997 | 3 | 2 |
| 6 | 9990 | 9 | 4 |
| 8 | 9907 | 65 | 33 |
| 10 | 9498 | 229 | 150 |
| 12 | 7982 | 523 | 348 |
| 14 | 3789 | 346 | 262 |
| 16 | 505 | 21 | 18 |
| 20 | 1 | 1 | 1 |

Bằng chứng: `evidence/quota.csv`, `evidence/observations.csv`, `evidence/pairs.csv`, `evidence/review_sheet_*.png`.

Kiểm bằng mắt: xem 30 cặp trong `evidence/review_sheet_01.png` đến `review_sheet_03.png` (10 cặp đã gộp ở ngưỡng Hamming ≤ 6 và 20 cặp chưa gộp có khoảng cách 7 đến 10). Cặp đã gộp: gộp đúng 2/10 (#06 d=2, #07 d=4), gộp sai 8/10 (#01–#05, #08–#10); cả 7 cặp có d=6 đều gộp sai, còn ở d ≤ 4 có 2/3 cặp đúng. Cặp chưa gộp: bỏ sót 0/20. Giới hạn: chỉ kiểm 20 cặp chưa gộp, chọn ngẫu nhiên trong khoảng d từ 7 đến 10, nên chưa loại trừ được ảnh trùng bị bỏ sót ở khoảng cách lớn hơn; việc đánh giá do nhóm thực hiện bằng mắt và có thể có sai lệch ở các cặp giống nhau về kiểu cảnh (#01, #08, #19, #25, #28).

### Phân tích lỗi và bước tiếp theo

Giới hạn chính: pHash chỉ bắt ảnh giống nhau về bố cục tổng thể. Khi tăng ngưỡng, số cụm tụt nhanh và cụm bắt đầu gộp các cảnh khác nhau (bảng ngưỡng ở trên), nên ngưỡng cao làm số cảnh bị đếm thiếu. Khoảng cách pHash cũng không phân biệt cảnh khác nhau nhưng cùng bố cục (ví dụ đường cao tốc ban đêm).

Ca sai cụ thể: cặp #03 (Hamming = 6, grouped=true, near_duplicate=false). Hai ảnh chụp ban đêm, mỗi ảnh có một chiếc xe khác nhau ở giữa khung với đèn hậu sáng, nhưng thuộc hai chuyến và hai địa điểm khác nhau. pHash chỉ so các thành phần tần số thấp của ảnh xám thu nhỏ, nên ảnh đêm tối có một vùng sáng ở giữa cho dấu băm gần nhau dù nội dung khác (đây là giải thích của nhóm, chưa kiểm chứng bằng thử nghiệm riêng). Cặp #10 (d=4) cũng sai: ảnh đại diện bị ghép với một phố có biển đèn neon. Hệ quả: ở ngưỡng 6 chỉ 2/10 cặp đã gộp là đúng, nên 9.990 cảnh sau gộp bị đếm thiếu tối đa khoảng 8 cảnh; ảnh hưởng đến ma trận độ phủ rất nhỏ nhưng cho thấy ngưỡng 6 quá cao. Bước tiếp theo: hạ ngưỡng xuống 4 (còn 3 cụm, trong đó 2 đúng), thử embedding (CLIP) và kiểm trên nguồn có khung hình liên tiếp.

Bước tiếp theo: (1) thêm embedding (CLIP) để so với pHash; (2) kiểm trên nguồn có khung hình liên tiếp (video BDD100K hoặc KITTI) để thấy hiện tượng gần trùng thật; (3) thu bù các ô thiếu: trước hết lấy từ phần kho chưa dùng (cột "kho còn lại"; đó là số ảnh, chưa gộp nên là cận trên số cảnh), phần còn thiếu sau khi bù (cột cuối) cần thu mới, mỗi cảnh từ một chuyến độc lập.

### Demo và đóng góp
Nhóm 184 chỉ có 1 thành viên là Trần Như Thái - 2A202603184 hoàn thành tất cả
