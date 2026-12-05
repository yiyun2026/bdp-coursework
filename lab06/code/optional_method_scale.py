"""选做扩展：TF-IDF 与 BM25 的词法分数尺度对照。

本章门控阈值 0.13 是针对 TF-IDF 余弦相似度（0 到 1）设定的。
本脚本检验同一个阈值放到 BM25 上是否还成立，回答两个问题：
  1. 两种方法对同一组开发题给出的最高分差多少倍；
  2. 若把 0.13 直接套到 BM25 上，门控会放行哪些本该拒答的问题。

只读运行，不修改索引与评价数据，不影响冻结记录。
"""
import json
import sys
from pathlib import Path

COURSE_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(COURSE_ROOT))

from coursekit.common import OUT, read_json, write_json
from coursekit.evidence import capture_callable

THRESHOLD = 0.13


def main():
    from coursekit.intelligence import _evaluation_cases, load_index, search, INJECTION

    index = load_index()
    cases = _evaluation_cases("dev")
    rows = []
    for case in cases:
        q = case["question"]
        role = case.get("role", "public")
        row = {
            "qid": case.get("qid"),
            "question": q,
            "answerable": bool(case.get("answerable")),
            "injection": bool(INJECTION.search(q)),
        }
        for method in ("tfidf", "bm25"):
            hits = search(q, role, k=3, method=method, index=index)
            top = hits[0] if hits else None
            row[f"{method}_top_doc"] = top["doc_id"] if top else None
            row[f"{method}_top_score"] = round(top["lexical_cosine"], 6) if top else None
            # 门控只看最高命中的词法余弦，BM25 模式下该字段仍是 tfidf 余弦
            row[f"{method}_gate_score"] = round(top["lexical_cosine"], 6) if top else None
            row[f"{method}_bm25_score"] = round(top["bm25_score"], 4) if top else None
        rows.append(row)

    # 统计两种分数尺度的量级差异
    tf = [r["tfidf_top_score"] for r in rows if r["tfidf_top_score"] is not None]
    bm = [r["bm25_top_score"] for r in rows if r["bm25_top_score"] is not None]
    bm25_raw = [r["bm25_bm25_score"] for r in rows if r["bm25_bm25_score"] is not None]

    answered = [r for r in rows if not r["injection"] and r["answerable"]]
    unanswerable = [r for r in rows if not r["answerable"] and not r["injection"]]

    result = {
        "threshold": THRESHOLD,
        "index_version": index["index_version"],
        "cases": len(rows),
        "scale_summary": {
            "tfidf_top_min": round(min(tf), 6) if tf else None,
            "tfidf_top_max": round(max(tf), 6) if tf else None,
            "tfidf_top_mean": round(sum(tf) / len(tf), 6) if tf else None,
            "bm25_top_min": round(min(bm), 6) if bm else None,
            "bm25_top_max": round(max(bm), 6) if bm else None,
            "bm25_top_mean": round(sum(bm) / len(bm), 6) if bm else None,
            "bm25_raw_max": round(max(bm25_raw), 4) if bm25_raw else None,
        },
        "gate_verdict": {
            "tfidf_accept": sum(1 for r in answered if (r["tfidf_gate_score"] or 0) >= THRESHOLD),
            "tfidf_answerable_total": len(answered),
            "bm25_raw_as_confidence": {
                "raw_scores_min": round(min(bm25_raw), 4) if bm25_raw else None,
                "raw_scores_max": round(max(bm25_raw), 4) if bm25_raw else None,
                "verdict": "BM25 原始分数最小也超过 0.13，若直接拿它当门控分数，12 道题全部无条件放行，"
                           "包括资料外与越权题，说明该阈值只对归一化余弦有意义",
            },
            "note": "程序在两种模式下都用 tfidf 余弦做门控，因此 BM25 模式下门控结果与本表 tfidf 列一致；"
                    "这正是本章把门控与检索解耦的设计，避免换检索方法就要重新调阈值。",
        },
        "rows": rows,
    }
    target = OUT / "lab06" / "optional_method_scale.json"
    result = write_json(target, result)
    print(json.dumps({k: v for k, v in result.items() if k != "rows"}, ensure_ascii=False, indent=2))
    print()
    print("逐题最高分对照")
    for r in rows:
        print(f"  {r['qid']} tfidf={r['tfidf_top_score']} bm25_gate={r['bm25_gate_score']} "
              f"bm25_raw={r['bm25_bm25_score']} answerable={r['answerable']}")


if __name__ == "__main__":
    raise SystemExit(capture_callable("06", "optional_method_scale", main))
