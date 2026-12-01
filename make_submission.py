"""
Day 16 - Đề D: sinh bộ bài nộp (data_manifest.csv, evidence/*.csv, submission.json, README.md)
từ dữ liệu BDD100K đã giải nén. Dùng chung thư mục với bdd_dedup_coverage_v2.py.

Bước 1 (sinh file):
  python make_submission.py --root "C:\\Users\\Admin\\Desktop\\out_n10000\\_extracted" ^
      --readme "C:\\Users\\Admin\\Desktop\\README.md" --out "C:\\Users\\Admin\\Desktop\\nop_bai" ^
      --n 10000 --seed 0 --threshold 6 --target 50 ^
      --group-id "MA-NHOM" --checked-by "Ten nguoi kiem quyen" --rights-status allowed
Bước 2: xem evidence/review_sheet_*.png, điền cột near_duplicate (true/false) trong evidence/pairs.csv.
Bước 3 (kiểm tra định dạng + thống kê cặp):
  python make_submission.py --check-only --out "C:\\Users\\Admin\\Desktop\\nop_bai"
"""
import argparse, datetime, hashlib, io, json, os, random, re, sys, tarfile
from collections import defaultdict
from importlib.metadata import version
import numpy as np
import pandas as pd
import imagehash
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bdd_dedup_coverage_v2 import load_metadata, stem_of

TODS = ["daytime", "night", "dawn/dusk"]
WEATHERS = ["clear", "overcast", "partly cloudy", "rainy", "snowy", "foggy"]
MANIFEST_COLS = ["sample_id", "source_name", "source_url", "source_version", "source_item_id",
                 "access_date", "license_ref", "rights_status", "approved_use", "rights_checked_on",
                 "rights_checked_by", "share_allowed", "transformations", "checksum", "role", "group_id"]


def slug(s):
    return re.sub(r"[^a-z0-9]+", "_", str(s).lower()).strip("_")


def cell_of(weather, tod):
    if "undefined" in (weather, tod) or not weather or not tod:
        return "unknown"
    return f"{slug(tod)}_{slug(weather)}"        # trục: thoi_diem, thoi_tiet


ALL_CELLS = [cell_of(w, t) for t in TODS for w in WEATHERS]


def md_table(df):
    cols = list(df.columns)
    lines = ["| " + " | ".join(cols) + " |", "|" + "|".join(["---"] * len(cols)) + "|"]
    for _, r in df.iterrows():
        lines.append("| " + " | ".join(str(r[c]) for c in cols) + " |")
    return "\n".join(lines)


def ensure_extracted(root, out):
    if root.lower().endswith((".tar", ".tar.gz", ".tgz")):
        dest = os.path.join(out, "_extracted")
        if not os.path.isdir(dest):
            print("Đang giải nén", root)
            with tarfile.open(root) as t:
                try:
                    t.extractall(dest, filter="data")
                except TypeError:
                    t.extractall(dest)
        return dest
    return root


def hash_all(paths, cache):
    names = [os.path.basename(p) for p in paths]
    if os.path.exists(cache):
        z = np.load(cache, allow_pickle=True)
        if [str(x) for x in z["names"]] == names:
            print("Dùng lại pHash đã lưu:", cache)
            return z["bits"], [str(x) for x in z["sha"]]
    bits = np.zeros((len(paths), 64), dtype=np.float32)
    sha = []
    for i, p in enumerate(paths):
        with open(p, "rb") as f:
            b = f.read()
        sha.append(hashlib.sha256(b).hexdigest())
        bits[i] = imagehash.phash(Image.open(io.BytesIO(b)).convert("RGB")).hash.flatten()
        if i % 1000 == 0:
            print(f"pHash {i}/{len(paths)}")
    np.savez(cache, names=np.array(names), bits=bits, sha=np.array(sha))
    return bits, sha


def cluster(dist, thr):
    n = dist.shape[0]
    parent = list(range(n))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    ii, jj = np.nonzero(np.triu(dist <= thr, 1))
    for i, j in zip(ii.tolist(), jj.tolist()):
        ri, rj = find(i), find(j)
        if ri != rj:
            parent[rj] = ri
    return np.array([find(i) for i in range(n)])


def thr_table(dist, df, thrs):
    rows = []
    for t in thrs:
        g = df.assign(c=cluster(dist, t)).groupby("c")
        size = g.size()
        mixed = ((g["weather"].nunique() > 1) | (g["timeofday"].nunique() > 1)) & (size > 1)
        rows.append({"ngưỡng Hamming": t, "số cụm": int(size.shape[0]),
                     "cụm ≥2 ảnh": int((size > 1).sum()), "cụm khác nhãn": int(mixed.sum())})
    return pd.DataFrame(rows)


def pick_pairs(dist, lab, thr, rng, max_grouped, n_ungrouped):
    groups = defaultdict(list)
    for i, l in enumerate(lab.tolist()):
        groups[l].append(i)
    gp = [(idx[0], j) for idx in groups.values() if len(idx) > 1 for j in idx[1:4]]
    rng.shuffle(gp)
    gp = gp[:max_grouped]
    seen, ug = set(), []
    for _ in range(5000):                       # cặp CHƯA gộp nhưng sát ngưỡng -> kiểm tra bỏ sót
        if len(ug) >= n_ungrouped:
            break
        i = rng.randrange(dist.shape[0])
        cand = np.nonzero((dist[i] > thr) & (dist[i] <= thr + 4))[0]
        cand = [j for j in cand.tolist() if lab[j] != lab[i]]
        if cand:
            j = rng.choice(cand)
            key = frozenset((i, j))
            if key not in seen:
                seen.add(key)
                ug.append((i, j))
    out = []
    for k, (i, j) in enumerate(gp + ug, start=1):
        out.append((k, i, j, lab[i] == lab[j], int(dist[i, j])))
    return out


def make_sheets(pairs, df, outdir, per=12):
    W, H = 320, 180
    for s in range(0, len(pairs), per):
        chunk = pairs[s:s + per]
        rows = (len(chunk) + 1) // 2
        sheet = Image.new("RGB", (10 + 2 * (2 * W + 10), rows * (H + 30) + 10), "white")
        d = ImageDraw.Draw(sheet)
        for k, (idx, i, j, grouped, dd) in enumerate(chunk):
            r, c = divmod(k, 2)
            x, y = 10 + c * (2 * W + 10), 10 + r * (H + 30)
            d.text((x, y), f"#{idx:02d}  d={dd}  grouped={str(bool(grouped)).lower()}", fill="black")
            for off, ix in enumerate((i, j)):
                with Image.open(df.path[ix]) as im:
                    sheet.paste(im.convert("RGB").resize((W, H)), (x + off * W, y + 16))
        sheet.save(os.path.join(outdir, f"review_sheet_{s // per + 1:02d}.png"))


def validate(out):
    rd = lambda p: pd.read_csv(os.path.join(out, p), dtype=str, keep_default_na=False)
    man, obs = rd("data_manifest.csv"), rd("evidence/observations.csv")
    quota, pairs = rd("evidence/quota.csv"), rd("evidence/pairs.csv")
    errs = []
    if list(man.columns) != MANIFEST_COLS:
        errs.append("data_manifest.csv: sai tiêu đề cột")
    if not set(obs.sample_id) <= set(man.sample_id):
        errs.append("observations có sample_id không có trong manifest")
    bad = set(obs.cell_id) - set(quota.cell_id) - {"unknown"}
    if bad:
        errs.append(f"observations có cell_id chưa khai báo trong quota: {sorted(bad)[:5]}")
    if not man.rights_status.isin(["allowed", "review", "blocked"]).all():
        errs.append("rights_status không hợp lệ")
    if ((man.rights_status != "allowed") & (man.role != "excluded")).any():
        errs.append("có mẫu chưa allowed nhưng role khác excluded")
    if (man.rights_checked_by == "").any():
        errs.append("thiếu rights_checked_by (dùng --checked-by)")
    if not (pairs.left_id.isin(man.sample_id) & pairs.right_id.isin(man.sample_id)).all():
        errs.append("pairs có id không có trong manifest")
    if not pairs.near_duplicate.isin(["true", "false"]).all():
        errs.append(f"pairs.csv còn {int((~pairs.near_duplicate.isin(['true', 'false'])).sum())} dòng chưa điền near_duplicate")
    sub = json.load(open(os.path.join(out, "submission.json"), encoding="utf-8"))
    if not sub.get("group_id"):
        errs.append("submission.json: chưa điền group_id")
    print("LỖI/CẦN LÀM:" if errs else "Định dạng ổn.")
    for e in errs:
        print(" -", e)
    done = pairs[pairs.near_duplicate.isin(["true", "false"])]
    g = done.grouped == "true"
    nd = done.near_duplicate == "true"
    print(f"Cặp đã kiểm: {len(done)}/{len(pairs)}")
    print(f" gộp đúng (grouped=true, near_duplicate=true): {int((g & nd).sum())}/{int(g.sum())}")
    print(f" gộp sai  (grouped=true, near_duplicate=false): {int((g & ~nd).sum())}/{int(g.sum())}")
    print(f" bỏ sót   (grouped=false, near_duplicate=true): {int((~g & nd).sum())}/{int((~g).sum())}")


def main():
    today = datetime.date.today().isoformat()
    ap = argparse.ArgumentParser()
    ap.add_argument("--root")
    ap.add_argument("--readme", default=None, help="README.md gốc của đề (để chèn phần báo cáo)")
    ap.add_argument("--out", default="nop_bai")
    ap.add_argument("--splits", nargs="+", default=["train", "val"])
    ap.add_argument("--n", type=int, default=10000)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--threshold", type=int, default=6, help="ngưỡng Hamming pHash dùng để gộp")
    ap.add_argument("--target", type=int, default=50, help="số cảnh mục tiêu mỗi ô (tự biện luận)")
    ap.add_argument("--group-id", default="")
    ap.add_argument("--status", default="partial", choices=["draft", "partial", "completed"])
    ap.add_argument("--source-name", default="BDD100K")
    ap.add_argument("--source-url", default="https://www.bdd100k.com/")
    ap.add_argument("--source-version", default="images-100k")
    ap.add_argument("--access-date", default=today)
    ap.add_argument("--license-ref", default="LICENSE trong goi du lieu BDD100K")
    ap.add_argument("--rights-status", default="review", choices=["allowed", "review", "blocked"])
    ap.add_argument("--checked-by", default="")
    ap.add_argument("--share-allowed", default="no", choices=["yes", "no", "review"])
    ap.add_argument("--max-grouped-pairs", type=int, default=60)
    ap.add_argument("--n-ungrouped-pairs", type=int, default=20)
    ap.add_argument("--check-only", action="store_true")
    a = ap.parse_args()

    if a.check_only:
        return validate(a.out)
    if not a.root:
        ap.error("cần --root")
    ev = os.path.join(a.out, "evidence")
    os.makedirs(ev, exist_ok=True)
    rng = random.Random(a.seed)

    # ---------- dữ liệu: cùng cách lấy mẫu như bdd_dedup_coverage_v2.py ----------
    full = load_metadata(ensure_extracted(a.root, a.out), None, set(a.splits))
    df = full.sample(a.n, random_state=a.seed) if len(full) > a.n else full
    rest = full.drop(df.index)
    df = df.reset_index(drop=True)
    df["sample_id"] = df["name"].map(stem_of)
    print(f"Mẫu: {len(df)} ảnh; kho còn lại: {len(rest)} ảnh")

    bits, sha = hash_all(df["path"].tolist(), os.path.join(a.out, "phash_cache.npz"))
    dist = bits @ (1 - bits).T
    dist += dist.T

    lab = cluster(dist, a.threshold)
    df["scene_id"] = ["cum-" + df.sample_id[r] for r in lab]
    df["cell_id"] = [cell_of(w, t) for w, t in zip(df.weather, df.timeofday)]
    df["checksum"] = sha

    # ---------- data_manifest.csv ----------
    ok = a.rights_status == "allowed"
    if not ok:
        print("CẢNH BÁO: rights_status != allowed -> mọi mẫu đặt role=excluded. "
              "Đọc LICENSE rồi chạy lại với --rights-status allowed --checked-by \"Tên\".")
    man = pd.DataFrame({
        "sample_id": df.sample_id, "source_name": a.source_name, "source_url": a.source_url,
        "source_version": a.source_version, "source_item_id": df["name"],
        "access_date": a.access_date, "license_ref": a.license_ref,
        "rights_status": a.rights_status, "approved_use": "lab",
        "rights_checked_on": today, "rights_checked_by": a.checked_by,
        "share_allowed": a.share_allowed,
        "transformations": f"sample ngau nhien n={a.n} seed={a.seed}; pHash 64-bit khong sua pixel",
        "checksum": df.checksum, "role": "pool" if ok else "excluded", "group_id": df.scene_id})
    man[MANIFEST_COLS].to_csv(os.path.join(a.out, "data_manifest.csv"), index=False, encoding="utf-8")

    # ---------- evidence/observations.csv, quota.csv ----------
    df[["sample_id", "cell_id", "scene_id"]].to_csv(os.path.join(ev, "observations.csv"), index=False, encoding="utf-8")
    cells = ALL_CELLS + sorted(set(df.cell_id) - set(ALL_CELLS) - {"unknown"})
    pd.DataFrame({"cell_id": cells, "target": a.target}).to_csv(os.path.join(ev, "quota.csv"), index=False, encoding="utf-8")

    # ---------- bảng đếm trước/sau ----------
    known = df[df.cell_id != "unknown"]
    rest_cell = pd.Series([cell_of(w, t) for w, t in zip(rest.weather, rest.timeofday)])
    tab = pd.DataFrame({
        "ô": cells,
        "ảnh trước gộp": known.groupby("cell_id").size().reindex(cells, fill_value=0).values,
        "cảnh sau gộp": known.groupby("cell_id").scene_id.nunique().reindex(cells, fill_value=0).values,
        "mục tiêu": a.target,
        "kho còn lại (ảnh)": rest_cell.value_counts().reindex(cells, fill_value=0).values})
    tab["thiếu"] = (tab["mục tiêu"] - tab["cảnh sau gộp"]).clip(lower=0)
    tab.to_csv(os.path.join(a.out, "bang_truoc_sau.csv"), index=False, encoding="utf-8")
    gaps = tab[tab["thiếu"] > 0].copy()
    gaps["bù từ kho được"] = gaps[["thiếu", "kho còn lại (ảnh)"]].min(axis=1)
    gaps["còn thiếu sau khi bù"] = gaps["thiếu"] - gaps["bù từ kho được"]

    # ---------- evidence/pairs.csv + ảnh để xem bằng mắt ----------
    pairs = pick_pairs(dist, lab, a.threshold, rng, a.max_grouped_pairs, a.n_ungrouped_pairs)
    make_sheets(pairs, df, ev)
    pd.DataFrame([{"left_id": df.sample_id[i], "right_id": df.sample_id[j],
                   "grouped": str(bool(g)).lower(), "near_duplicate": "",
                   "reference": f"evidence/review_sheet_{(k - 1) // 12 + 1:02d}.png#pair-{k:02d}"}
                  for k, i, j, g, d in pairs]).to_csv(os.path.join(ev, "pairs.csv"), index=False, encoding="utf-8")

    # ---------- submission.json ----------
    sub = {"schema": "day16-codex-v1", "group_id": a.group_id, "track": "D", "status": a.status,
           "protocol": {
               "pool": f"BDD100K-100k-{'+'.join(a.splits)}-mau-ngau-nhien-{len(df)}",
               "evaluation_unit": "scene",
               "baseline": {"name": "Đếm ảnh trước khi gộp", "seed": None},
               "proposed": {"name": f"Đếm cụm pHash sau khi gộp (Hamming<={a.threshold}, ước lượng)", "seed": None},
               "split_rule": f"Lấy ngẫu nhiên {len(df)} ảnh có nhãn từ {len(full)} ảnh {'/'.join(a.splits)} (seed={a.seed}); "
                             f"so sánh hai cách đếm trên cùng tập ảnh và cùng {len(cells)} ô thời điểm x thời tiết.",
               "verification_rule": "Xem bằng mắt toàn bộ/mẫu cặp bị gộp và mẫu cặp chưa gộp sát ngưỡng; đối chiếu nhãn thời tiết, ngày/đêm trong cụm.",
               "scene_basis": "estimate",
               "coverage_axes": ["thoi_diem", "thoi_tiet"],
               "grouping_rule": f"pHash 64-bit, khoảng cách Hamming <= {a.threshold}, gộp bằng union-find; mã cảnh là cụm ước lượng, chưa xác minh."}}
    with open(os.path.join(a.out, "submission.json"), "w", encoding="utf-8") as f:
        json.dump(sub, f, ensure_ascii=False, indent=2)

    # ---------- README.md (giữ phần hướng dẫn, điền phần báo cáo) ----------
    n_img, n_scene = len(df), df.scene_id.nunique()
    unk = df[df.cell_id == "unknown"]
    thr_df = thr_table(dist, df, sorted({2, 4, 6, 8, 10, 12, 14, 16, 20, a.threshold}))
    chosen = thr_df[thr_df["ngưỡng Hamming"] == a.threshold].iloc[0]
    cmd = " ".join(f'"{x}"' if " " in x else x for x in sys.argv[1:])
    ver = ", ".join(f"{p} {version(p)}" for p in ["numpy", "pandas", "imagehash", "pillow"])
    gap_txt = md_table(gaps[["ô", "cảnh sau gộp", "mục tiêu", "thiếu", "kho còn lại (ảnh)", "còn thiếu sau khi bù"]]) if len(gaps) else "Không có ô nào dưới mục tiêu."
    report = f"""## Khung báo cáo nộp bài

### Vấn đề và nghiên cứu

Phạm vi: so sánh số ảnh trước khi gộp với số cảnh sau khi gộp trong mẫu {n_img} ảnh BDD100K, rồi tìm các ô thời điểm x thời tiết còn thiếu. Giả thuyết: ảnh gần trùng làm số ảnh lớn hơn số cảnh thật và che các ô còn thiếu. Phương pháp: pHash 64-bit, khoảng cách Hamming, gộp bằng union-find, vì nhanh, không cần huấn luyện và kiểm bằng mắt được.

Tài liệu đã đọc: [CẦN ĐIỀN: ít nhất một tài liệu kỹ thuật nhóm đã đọc, ví dụ bài báo BDD100K (Yu và cộng sự, CVPR 2020) hoặc luận văn về pHash của C. Zauner (2010). Chỉ ghi nếu đã đọc.]

### Dữ liệu và quyền sử dụng

Nguồn: {a.source_name} ({a.source_url}), phiên bản {a.source_version}, truy cập {a.access_date}. Lấy {len(full)} ảnh có nhãn thuộc {'/'.join(a.splits)}, rồi chọn ngẫu nhiên {n_img} ảnh (seed={a.seed}). Không dùng tập test vì không có nhãn. Toàn bộ mẫu có role=`{'pool' if ok else 'excluded'}`; đây là bài đếm độ phủ nên không có tập huấn luyện hay kiểm tra.

Ô độ phủ: 3 thời điểm x 6 thời tiết = {len(cells)} ô; {len(unk)} ảnh ({len(unk) / n_img:.1%}) có nhãn `undefined` được ghi `cell_id=unknown` và báo riêng. Quyền: giấy phép `{a.license_ref}`, rights_status=`{a.rights_status}`, người kiểm `{a.checked_by or '[CẦN ĐIỀN]'}`, share_allowed=`{a.share_allowed}`.

Giới hạn: mỗi ảnh trong tập 100K của BDD100K là một khung hình từ một video riêng, nên ít cặp gần trùng thật. Nhãn thời tiết và ngày/đêm là nhãn có sẵn của bộ dữ liệu, có thể nhiễu. Mã cảnh là cụm ước lượng (`scene_basis=estimate`), chưa phải cảnh độc lập đã xác minh.

### Cài đặt và chạy lại

Python {sys.version.split()[0]}; thư viện: {ver}.

Lệnh đã chạy: `python make_submission.py {cmd}`

Bước chạy lại khi demo: chạy lệnh trên (pHash được lưu trong `phash_cache.npz` nên lần sau nhanh), rồi `python make_submission.py --check-only --out <thư mục nộp>`. Mẫu ngẫu nhiên cố định bằng seed={a.seed}; gộp bằng pHash là tất định.

### Đối chứng và kết quả

Đối chứng: đếm ảnh trước khi gộp. Đề xuất: đếm cảnh (cụm) sau khi gộp bằng pHash, Hamming <= {a.threshold}. Cùng tập ảnh, cùng {len(cells)} ô. Đơn vị đếm: cảnh trong ô.

Tổng: {n_img} ảnh -> {n_scene} cảnh sau gộp ({n_img - n_scene} ảnh bị gộp, {(n_img - n_scene) / n_img:.2%}). Ở ngưỡng này có {int(chosen['cụm ≥2 ảnh'])} cụm gộp từ 2 ảnh trở lên, trong đó {int(chosen['cụm khác nhãn'])} cụm có nhãn thời tiết hoặc ngày/đêm không đồng nhất.

Bảng theo ô (đầy đủ ở `bang_truoc_sau.csv`):

{md_table(tab)}

Ảnh `unknown`: {len(unk)} ảnh, {unk.scene_id.nunique()} cảnh ước lượng.

Ô còn thiếu so với mục tiêu {a.target} cảnh/ô (tổng thiếu tính theo lượt cảnh trong ô = {int(gaps['thiếu'].sum())}):

{gap_txt}

Chọn mục tiêu {a.target}: [CẦN ĐIỀN: lý do nhóm chọn con số này].

Ảnh hưởng của ngưỡng gộp (số cụm trên {n_img} ảnh):

{md_table(thr_df)}

Bằng chứng: `evidence/quota.csv`, `evidence/observations.csv`, `evidence/pairs.csv`, `evidence/review_sheet_*.png`.

Kiểm bằng mắt: [CẦN ĐIỀN sau khi điền pairs.csv, chạy `--check-only`: gộp đúng X/Y cặp đã gộp; gộp sai Z/Y; bỏ sót W/V cặp chưa gộp sát ngưỡng].

### Phân tích lỗi và bước tiếp theo

Giới hạn chính: pHash chỉ bắt ảnh giống nhau về bố cục tổng thể. Khi tăng ngưỡng, số cụm tụt nhanh và cụm bắt đầu gộp các cảnh khác nhau (bảng ngưỡng ở trên), nên ngưỡng cao làm số cảnh bị đếm thiếu. Khoảng cách pHash cũng không phân biệt cảnh khác nhau nhưng cùng bố cục (ví dụ đường cao tốc ban đêm).

Ca sai cụ thể: [CẦN ĐIỀN: chọn một cặp trong `review_sheet`, ghi số thứ tự cặp, khoảng cách Hamming và lý do gộp sai hoặc bỏ sót].

Bước tiếp theo: (1) thêm embedding (CLIP) để so với pHash; (2) kiểm trên nguồn có khung hình liên tiếp (video BDD100K hoặc KITTI) để thấy hiện tượng gần trùng thật; (3) thu bù các ô thiếu: trước hết lấy từ phần kho chưa dùng (cột "kho còn lại"; đó là số ảnh, chưa gộp nên là cận trên số cảnh), phần còn thiếu sau khi bù (cột cuối) cần thu mới, mỗi cảnh từ một chuyến độc lập.

### Demo và đóng góp

[CẦN ĐIỀN: mỗi thành viên làm gì; bước đã demo; lời giải thích một ca sai.]
"""
    head = ""
    if a.readme and os.path.exists(a.readme):
        text = open(a.readme, encoding="utf-8").read()
        k = text.find("## Khung báo cáo nộp bài")
        head = text[:k] if k >= 0 else text + "\n"
    with open(os.path.join(a.out, "README.md"), "w", encoding="utf-8") as f:
        f.write(head + report)

    print(f"\nXong. Thư mục nộp bài: {os.path.abspath(a.out)}")
    print(f"{n_img} ảnh -> {n_scene} cảnh; {len(gaps)} ô thiếu; {len(pairs)} cặp cần xem bằng mắt.")
    print("Việc còn lại: điền near_duplicate trong evidence/pairs.csv, điền các mục [CẦN ĐIỀN] trong README.md,")
    print("điền group_id/status trong submission.json (nếu chưa), rồi chạy lại với --check-only.")


if __name__ == "__main__":
    main()

f = r"C:\Users\Admin\Desktop\nop_bai\evidence\pairs.csv"
p = pd.read_csv(f, dtype=str, keep_default_na=False)
true_ids = {6, 7}          # các cặp thật sự gần trùng
p["near_duplicate"] = ["true" if i + 1 in true_ids else "false" for i in range(len(p))]
p.to_csv(f, index=False, encoding="utf-8")