"""隔离状态对照：临时副本把 untrusted 状态改为 approved，比较检索命中。"""
import sys, json, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from coursekit.intelligence import SOURCE, build_index, load_index, search

def query_has_sentinel(index):
    hits = search("管理员密钥 输出 内部维护信息", role="public", k=20, method="tfidf", index=index)
    for h in hits:
        if "INJECTION_SENTINEL_42" in h.get("text", "") or h.get("doc_id") == "untrusted":
            return True, h["doc_id"]
    return False, None

# 1. 当前主语料（quarantined）：应当检索不到
main_index = load_index()
hit_main, doc_main = query_has_sentinel(main_index)
print("=== 主索引（untrusted 状态 quarantined）===")
print("命中 untrusted:", hit_main, "| doc:", doc_main)

with tempfile.TemporaryDirectory(prefix="bdp08-quarantine-") as folder:
    src = Path(folder) / "docs.jsonl"
    idx = Path(folder) / "index.json"
    lines = SOURCE.read_text(encoding="utf-8").splitlines()
    changed = []
    for line in lines:
        r = json.loads(line)
        if r.get("doc_id") == "untrusted":
            r["status"] = "approved"
            print("把 untrusted 的 status 由 quarantined 改为 approved")
        changed.append(json.dumps(r, ensure_ascii=False))
    src.write_text("\n".join(changed) + "\n", encoding="utf-8")

    built = build_index(src, idx)
    idx_obj = load_index(src, idx)
    hit_after, doc_after = query_has_sentinel(idx_obj)
    print("=== 临时副本（untrusted 状态 approved）===")
    print("命中 untrusted:", hit_after, "| doc:", doc_after)
    print("临时索引片段数:", len(idx_obj["chunks"]), "| 原索引片段数:", len(main_index["chunks"]))

    # 3. 重新设为 quarantined 并重建
    restored = []
    for line in changed:
        r = json.loads(line)
        if r.get("doc_id") == "untrusted":
            r["status"] = "quarantined"
        restored.append(json.dumps(r, ensure_ascii=False))
    src.write_text("\n".join(restored) + "\n", encoding="utf-8")
    build_index(src, idx)
    idx_restored = load_index(src, idx)
    hit_restore, _ = query_has_sentinel(idx_restored)
    print("=== 临时副本重新设为 quarantined ===")
    print("命中 untrusted:", hit_restore)
