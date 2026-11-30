# Thông tin dữ liệu: Đề D (Day 16)

Nhóm: 184

## 1. Nguồn

| Mục | Nội dung |
| --- | --- |
| Tên | BDD100K (Berkeley DeepDrive) |
| Trang chủ | https://www.bdd100k.com/ |
| Phiên bản / gói | Ảnh 100K (`images-100k`), tệp tải về `bdd100k_images.tar` |
| Ngày truy cập |30/11/2026 |
| Người tải | Trần Như Thái - 2A202603184 |
| Gói thử | `bdd100k_sample.tar` (808 ảnh) chỉ dùng để chạy thử script, không dùng cho kết quả chính |

## 2. Giấy phép và quyền sử dụng

| Mục | Nội dung |
| --- | --- |
| Giấy phép / điều khoản | Xem tệp `LICENSE` trong gói dữ liệu và điều khoản trên trang chủ. [CẦN ĐIỀN: tên giấy phép hoặc điều khoản nhóm đã đọc] |
| Mục đích sử dụng đã duyệt | Bài lab học tập (Day 16, đề D): đếm độ phủ và kiểm tra ảnh gần trùng |
 
Quy tắc của nhóm: mẫu chưa rõ quyền thì xếp `role=excluded`. Chỉ đưa ảnh gốc lên repo hoặc đính kèm bài nộp khi `share_allowed=yes`.

Lưu ý quyền riêng tư: ảnh đường phố có thể chứa khuôn mặt hoặc biển số xe. Các tệp `evidence/review_sheet_*.png` chứa ảnh gốc, nên chỉ chia sẻ khi có quyền chia sẻ; nếu không, chỉ ghi vị trí bằng chứng (cột `reference` trong `pairs.csv`).

## 3. Quy mô và cách gán nhãn

- Tìm thấy **80.000 ảnh** có thư mục `train` và `val` trong gói đã giải nén. Tập `test` bị loại vì không có nhãn thời tiết hay thời điểm.
- Trong 80.000 ảnh này có **137 ảnh không tìm thấy nhãn**; các ảnh đó được ghi `undefined`.
- Nhãn dùng cho bài: `weather` (thời tiết), `timeofday` (thời điểm), `scene` (loại cảnh), đọc từ tệp chú thích đi kèm từng ảnh. Đây là nhãn có sẵn của bộ dữ liệu, nhóm không gán lại, nên có thể có nhiễu.
- Mã chuyến: tên ảnh có dạng `<mã video>-<mã khung hình>.jpg`; phần trước dấu `-` là mã video.

## 4. Cách chia tập

Đây là bài đếm độ phủ và so sánh hai cách đếm trên **cùng một tập ảnh**, nên không chia huấn luyện/kiểm tra.

| Bước | Quy tắc |
| --- | --- |
| Kho (pool) | 80.000 ảnh có nhãn thuộc `train` và `val` |
| Mẫu phân tích | 10.000 ảnh bốc ngẫu nhiên từ kho, `seed = 0` |
| `role` trong `data_manifest.csv` | `pool` cho cả 10.000 ảnh (hoặc `excluded` nếu chưa xác nhận quyền) |
| Phần kho còn lại (70.000 ảnh) | Không phân tích; chỉ đếm số ảnh theo ô để lập kế hoạch thu bù |

Hai cách đếm được so sánh trên cùng mẫu và cùng 18 ô (3 thời điểm × 6 thời tiết):
- Đối chứng: đếm số ảnh trước khi gộp.
- Đề xuất: đếm số cảnh (cụm pHash, khoảng cách Hamming ≤ 6) sau khi gộp.

## 5. ID mẫu

Toàn bộ 10.000 mã mẫu nằm trong cột `sample_id` của `data_manifest.csv`. Mã mẫu là tên ảnh bỏ đuôi `.jpg`, ví dụ dạng `xxxxxxxx-xxxxxxxx`; `source_item_id` là tên tệp gốc đầy đủ. Mã cảnh ước lượng có dạng `cum-<sample_id của ảnh đại diện>`.

Ba ID mẫu thật:

- '133a443d-013025ee'
- '08fd4409-68bb4760'
- '4e66a482-d195605d'


## 6. Phân bố nhãn của mẫu 10.000 ảnh

| Thời tiết | Số ảnh |
| --- | --- |
| clear | 5.376 |
| overcast | 1.199 |
| partly cloudy | 688 |
| rainy | 758 |
| snowy | 781 |
| foggy | 14 |
| undefined | 1.184 |

| Thời điểm | Số ảnh |
| --- | --- |
| daytime | 5.203 |
| night | 4.040 |
| dawn/dusk | 721 |
| undefined | 36 |

Ảnh có nhãn `undefined` được ghi `cell_id=unknown` và báo riêng, không tính vào ô nào. Số ảnh và số cảnh theo từng ô đầy đủ nằm trong `bang_truoc_sau.csv` và `README.md` do `make_submission.py` sinh.

## 7. Lý do chọn dữ liệu

- BDD100K có sẵn nhãn thời tiết, thời điểm và loại cảnh, đủ để định nghĩa các ô độ phủ thời điểm × thời tiết mà không cần tự gán nhãn.
- Bộ dữ liệu lớn và đa dạng điều kiện lái xe (ngày/đêm, mưa, tuyết, sương mù), phù hợp để tìm ô còn thiếu.
- Đề D gợi ý KITTI, BDD100K và dữ liệu đã học; BDD100K có metadata phong phú hơn KITTI cho bài toán này.
- Chọn mẫu 10.000 ảnh vì ma trận khoảng cách pHash cỡ 10.000 × 10.000 vừa với RAM máy thường (khoảng 400 MB), còn đủ lớn để các ô có số ảnh có ý nghĩa.

## 8. Giới hạn của dữ liệu

- Mỗi ảnh trong tập 100K của BDD100K là **một khung hình từ một video riêng**, nên rất ít ảnh gần trùng thật. Khảo sát trên bản mẫu 808 ảnh và trên 10.000 ảnh đều cho thấy pHash gần như không gộp được ảnh nào ở ngưỡng thấp, còn ngưỡng cao thì gộp nhầm các cảnh khác nhau.
- Một số ô rất hiếm (ví dụ sương mù có 14 ảnh trong mẫu; ban đêm với trời âm u hoặc ít mây chỉ có vài ảnh), nên kết luận về các ô đó có độ bất định lớn.
- Khoảng 12% ảnh trong mẫu có `weather = undefined`.
- Nhãn có thể nhiễu; số cảnh chỉ là **cụm ước lượng**, chưa phải số cảnh độc lập đã xác minh.
- Kết luận chỉ áp dụng cho mẫu 10.000 ảnh này, không đại diện cho toàn bộ BDD100K.
- Để thấy hiện tượng khung hình liên tiếp, cần nguồn khác (video hoặc tập theo dõi của BDD100K, hoặc KITTI).

## 9. Quyền của mô hình

Phiên bản hiện tại **không dùng mô hình học máy đã huấn luyện**: pHash là thuật toán băm ảnh (thư viện `imagehash`), nên không có trọng số hay giấy phép mô hình cần ghi.

Nếu nhóm bổ sung embedding (ví dụ CLIP) để so sánh với pHash, cần ghi thêm vào mục này: tên mô hình, phiên bản trọng số, nguồn tải, giấy phép của mã và của trọng số, ngày kiểm.

## 10. Biến đổi đã áp dụng cho dữ liệu

- Không chỉnh sửa điểm ảnh. Mỗi ảnh được đọc, chuyển sang RGB và tính pHash 64-bit.
- Mã băm SHA-256 của từng tệp ảnh được ghi trong cột `checksum` của `data_manifest.csv`.
- Giá trị nhãn được chuẩn hóa thành mã ô, ví dụ `night_rainy` (thời điểm, rồi thời tiết); `partly cloudy` thành `partly_cloudy`, `dawn/dusk` thành `dawn_dusk`.
