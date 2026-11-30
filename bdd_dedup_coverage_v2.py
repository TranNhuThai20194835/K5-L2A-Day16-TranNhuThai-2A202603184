"""
Đề D: Tìm lỗ hổng độ phủ bị che bởi ảnh gần trùng (BDD100K sample, pHash)

Tự động nhận dạng cấu trúc:
  - Supervisely: root/{train,val,test}/img/*.jpg + root/{split}/ann/*.json (có "tags")
  - Nhãn từng ảnh kiểu BDD: file json có "attributes": {weather, timeofday, scene}
  - Hoặc một file nhãn chung (truyền --labels), dạng danh sách [{name, attributes}]

Cài:  pip install imagehash pillow numpy pandas matplotlib
Chạy: python bdd_dedup_coverage_v2.py --root /content/drive/MyDrive/bdd100k_sample
"""
import argparse, json, os, random, re
from collections import Counter
import numpy as np
import pandas as pd
import imagehash
from PIL import Image
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

IMG_EXT = {".jpg", ".jpeg", ".png"}
META_KEYS = {"weather": "weather", "timeofday": "timeofday", "scene": "scene"}


def norm(s):
    return re.sub(r"[\s_\-]", "", str(s).lower())


def stem_of(name):
    """'abc.jpg.json' / 'abc.jpg' / 'abc.json' / 'abc' -> 'abc'"""
    name = os.path.basename(name)
    for ext in (".json", *IMG_EXT):
        if name.lower().endswith(ext):
            name = name[: -len(ext)]
    return name


def split_of(path, root):
    parts = os.path.relpath(path, root).replace("\\", "/").split("/")
    for p in parts[:-1]:
        if p.lower() in ("train", "val", "test"):
            return p.lower()
    return "all"


def parse_attrs(d):
    """Trả về dict weather/timeofday/scene từ một đối tượng nhãn bất kỳ."""
    out = {}
    # Supervisely: "tags": [{"name": "weather", "value": "clear"}, ...]
    for t in d.get("tags", []) or []:
        k = norm(t.get("name", ""))
        if k in META_KEYS and t.get("value") is not None:
            out[META_KEYS[k]] = str(t["value"])
    # BDD: "attributes": {"weather": "clear", ...}
    attrs = d.get("attributes")
    if isinstance(attrs, dict):
        for k, v in attrs.items():
            if norm(k) in META_KEYS and v is not None:
                out[META_KEYS[norm(k)]] = str(v)
    # đôi khi nằm trong "frames"[0]
    if not out and isinstance(d.get("frames"), list) and d["frames"]:
        return parse_attrs(d["frames"][0])
    return out


def load_metadata(root, labels_path, splits):
    # 1) tìm ảnh
    imgs = []
    for dp, _, fs in os.walk(root):
        for f in fs:
            if os.path.splitext(f)[1].lower() in IMG_EXT:
                p = os.path.join(dp, f)
                sp = split_of(p, root)
                if sp == "all" or sp in splits:
                    imgs.append((p, sp))
    print(f"Tìm thấy {len(imgs)} ảnh trong các split {splits}")

    # 2) đọc nhãn
    ann = {}
    if labels_path:
        with open(labels_path) as f:
            data = json.load(f)
        for it in data:
            ann[("*", stem_of(it["name"]))] = parse_attrs(it)
    else:
        for dp, _, fs in os.walk(root):
            for f in fs:
                if f.lower().endswith(".json") and f.lower() != "meta.json":
                    p = os.path.join(dp, f)
                    try:
                        with open(p) as fh:
                            d = json.load(fh)
                    except Exception:
                        continue
                    if isinstance(d, dict):
                        a = parse_attrs(d)
                        if a:
                            ann[(split_of(p, root), stem_of(f))] = a

    rows, missing = [], 0
    for p, sp in imgs:
        st = stem_of(p)
        a = ann.get((sp, st)) or ann.get(("*", st)) or ann.get(("all", st))
        if a is None:
            a = {}
            missing += 1
        rows.append(dict(path=p, name=os.path.basename(p), split=sp,
                         video_id=st.split("-")[0],
                         weather=a.get("weather", "undefined"),
                         timeofday=a.get("timeofday", "undefined"),
                         scene=a.get("scene", "undefined")))
    df = pd.DataFrame(rows)
    print(f"Ảnh không tìm thấy nhãn thời tiết/ngày-đêm: {missing}")
    if len(df) == 0:
        raise SystemExit("Không tìm thấy ảnh nào. Kiểm tra --root.")
    if missing == len(df):
        raise SystemExit(
            "Không đọc được metadata nào. Hãy gửi cho tác giả nội dung 1 file ann/*.json "
            "để chỉnh hàm parse_attrs().")
    return df


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True, help="thư mục bdd100k_sample")
    ap.add_argument("--labels", default=None, help="file nhãn chung (nếu có)")
    ap.add_argument("--splits", nargs="+", default=["train", "val"])
    ap.add_argument("--n", type=int, default=5000, help="số ảnh tối đa")
    ap.add_argument("--thresholds", type=int, nargs="+", default=[4, 8, 12])
    ap.add_argument("--min_cells", type=int, default=5,
                    help="số cụm tối thiểu mỗi ô (hãy tự biện luận giá trị này)")
    ap.add_argument("--drop_undefined", action="store_true",
                    help="bỏ ảnh có weather/timeofday = undefined khỏi ma trận")
    ap.add_argument("--out", default="out")
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    random.seed(args.seed)
    np.random.seed(args.seed)

    # Nếu --root là file .tar thì tự giải nén vào out/_extracted (chỉ làm 1 lần)
    if args.root.lower().endswith((".tar", ".tar.gz", ".tgz")):
        import tarfile
        dest = os.path.join(args.out, "_extracted")
        if not os.path.isdir(dest):
            print("Đang giải nén", args.root, "-> có thể mất vài phút...")
            with tarfile.open(args.root) as t:
                try:
                    t.extractall(dest, filter="data")
                except TypeError:          # Python cũ chưa có tham số filter
                    t.extractall(dest)
        else:
            print("Dùng lại thư mục đã giải nén:", dest)
        args.root = dest

    df = load_metadata(args.root, args.labels, set(args.splits))
    if len(df) > args.n:
        df = df.sample(args.n, random_state=args.seed)
    df = df.reset_index(drop=True)
    print(f"Số ảnh dùng: {len(df)}")
    print("Phân bố weather:", dict(Counter(df.weather)))
    print("Phân bố timeofday:", dict(Counter(df.timeofday)))

    # ---------- pHash ----------
    bits = np.zeros((len(df), 64), dtype=np.float32)
    for i, p in enumerate(df["path"]):
        with Image.open(p) as im:
            bits[i] = imagehash.phash(im.convert("RGB")).hash.flatten()
        if i % 500 == 0:
            print(f"pHash {i}/{len(df)}")
    dist = bits @ (1 - bits).T          # số bit khác nhau, chiều i->j
    dist += dist.T                       # Hamming đối xứng

    def cluster(thr):
        parent = list(range(len(df)))

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x
        for i, j in np.argwhere(np.triu(dist <= thr, k=1)):
            ri, rj = find(i), find(j)
            if ri != rj:
                parent[rj] = ri
        return np.array([find(i) for i in range(len(df))])

    def matrix(sub):
        if args.drop_undefined:
            sub = sub[(sub.weather != "undefined") & (sub.timeofday != "undefined")]
        return pd.crosstab(sub["weather"], sub["timeofday"])

    def heatmap(m, title, path):
        if m.size == 0:
            return
        fig, ax = plt.subplots(figsize=(1.6 * m.shape[1] + 3, 0.6 * m.shape[0] + 2.5))
        im = ax.imshow(m.values, cmap="Blues")
        ax.set_xticks(range(m.shape[1])); ax.set_xticklabels(m.columns, rotation=30, ha="right")
        ax.set_yticks(range(m.shape[0])); ax.set_yticklabels(m.index)
        for (r, c), v in np.ndenumerate(m.values):
            ax.text(c, r, int(v), ha="center", va="center", fontsize=9)
        ax.set_title(title); fig.colorbar(im)
        fig.tight_layout(); fig.savefig(path, dpi=150); plt.close(fig)

    before = matrix(df)
    before.to_csv(f"{args.out}/matrix_before.csv")
    heatmap(before, "Trước khi gộp (số ảnh)", f"{args.out}/matrix_before.png")

    summary = []
    for thr in args.thresholds:
        df["cluster"] = cluster(thr)
        g = df.groupby("cluster")
        size = g.size()
        reps = df.drop_duplicates("cluster")            # 1 đại diện / cụm

        after = matrix(reps).reindex(index=before.index, columns=before.columns, fill_value=0)
        after.to_csv(f"{args.out}/matrix_after_thr{thr}.csv")
        heatmap(after, f"Sau khi gộp, pHash<={thr} (số cụm)", f"{args.out}/matrix_after_thr{thr}.png")

        multi = size > 1
        mixed = (g["weather"].nunique() > 1) | (g["timeofday"].nunique() > 1)
        cross_video = g["video_id"].nunique() > 1

        gaps = [(w, t, int(before.loc[w, t]), int(after.loc[w, t]))
                for w in after.index for t in after.columns
                if after.loc[w, t] < args.min_cells]
        pd.DataFrame(gaps, columns=["weather", "timeofday", "so_anh", "so_cum"]).to_csv(
            f"{args.out}/gaps_thr{thr}.csv", index=False)

        summary.append(dict(
            threshold=thr, so_anh=len(df), so_cum=int(size.shape[0]),
            ti_le_giam=round(1 - size.shape[0] / len(df), 3),
            cum_tu_2_anh_tro_len=int(multi.sum()),
            cum_nghi_gop_sai=int((mixed & multi).sum()),
            cum_gop_nhieu_video=int((cross_video & multi).sum()),
            so_o_thieu=len(gaps)))

        # mẫu cặp đã gộp để kiểm tra bằng mắt
        pairs = []
        for _, gg in g:
            if len(gg) > 1:
                idx = gg.index.tolist()
                pairs.append((idx[0], random.choice(idx[1:])))
        random.shuffle(pairs)
        pairs = pairs[:30]
        pd.DataFrame([dict(a=df.name[a], b=df.name[b], hamming=int(dist[a, b]))
                      for a, b in pairs]).to_csv(f"{args.out}/pairs_thr{thr}.csv", index=False)
        if pairs:
            cols = 3
            rws = int(np.ceil(len(pairs) / cols))
            fig, axes = plt.subplots(rws, cols * 2, figsize=(cols * 5, rws * 1.7), squeeze=False)
            for ax in axes.ravel():
                ax.axis("off")
            for k, (a, b) in enumerate(pairs):
                r, c = divmod(k, cols)
                for off, ix in enumerate((a, b)):
                    with Image.open(df.path[ix]) as im:
                        axes[r, c * 2 + off].imshow(im.convert("RGB"))
                axes[r, c * 2].set_title(f"d={int(dist[a, b])}", fontsize=7)
            fig.tight_layout()
            fig.savefig(f"{args.out}/pairs_thr{thr}.png", dpi=110)
            plt.close(fig)

    s = pd.DataFrame(summary)
    s.to_csv(f"{args.out}/summary.csv", index=False)
    print("\n=== TỔNG KẾT ===")
    print(s.to_string(index=False))
    print("\nTrước khi gộp:\n", before)
    print("\nKết quả lưu ở:", os.path.abspath(args.out))
    print("Nhắc: số cụm chỉ là ước lượng, chưa phải số cảnh độc lập đã xác minh.")


if __name__ == "__main__":
    main()
