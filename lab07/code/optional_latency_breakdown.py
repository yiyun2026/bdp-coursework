"""选做扩展：缓存命中与未命中对延迟的影响分组分析。

所有数据来自本人已完成的 outputs/lab07/load_test.json，不新增请求、不改动服务。
把二十次请求按缓存状态与请求类型分组，重新计算分位数与均值，
回答两个问题：
  1. 缓存未命中的请求是否显著慢于命中请求；
  2. 固定统计工具与检索摘录两类工作负载的延迟分布是否不同。
"""
import json
import sys
from pathlib import Path

COURSE_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(COURSE_ROOT))

from coursekit.common import OUT, read_json, write_json
from coursekit.evidence import capture_callable

import numpy as np


def describe(values):
    arr = np.array(values, dtype=float)
    if arr.size == 0:
        return None
    return {
        "n": int(arr.size),
        "mean_ms": round(float(arr.mean()), 3),
        "min_ms": round(float(arr.min()), 3),
        "p50_ms": round(float(np.percentile(arr, 50)), 3),
        "p95_ms": round(float(np.percentile(arr, 95)), 3),
        "max_ms": round(float(arr.max()), 3),
    }


def main():
    report = read_json(OUT / "lab07" / "load_test.json")
    details = report["details"]

    for row in details:
        row["kind"] = "stats_tool" if "统计" in row["question"] else "retrieval"
        row["hit"] = bool(row["response"].get("cache_hit"))

    by_hit = {"hit": [], "miss": []}
    by_kind = {"stats_tool": [], "retrieval": []}
    cross = {}
    for row in details:
        key_hit = "hit" if row["hit"] else "miss"
        by_hit[key_hit].append(row["latency_ms"])
        by_kind[row["kind"]].append(row["latency_ms"])
        cross.setdefault(f"{row['kind']}|{key_hit}", []).append(row["latency_ms"])

    hit_summary = {k: describe(v) for k, v in by_hit.items()}
    kind_summary = {k: describe(v) for k, v in by_kind.items()}
    cross_summary = {k: describe(v) for k, v in sorted(cross.items())}

    # 同一分钟内的相对对比：只看两类都有样本的分组
    miss_rows = [r for r in details if not r["hit"]]
    hit_rows = [r for r in details if r["hit"]]

    result = {
        "source": "outputs/lab07/load_test.json",
        "source_run_id": report.get("run_id"),
        "total_requests": len(details),
        "overall": describe([r["latency_ms"] for r in details]),
        "by_cache_state": hit_summary,
        "by_request_kind": kind_summary,
        "cross_groups": cross_summary,
        "miss_detail": [
            {"request_no": r["request_no"], "kind": r["kind"], "latency_ms": round(r["latency_ms"], 3)}
            for r in miss_rows
        ],
        "hit_latency_range_ms": [
            round(min(r["latency_ms"] for r in hit_rows), 3),
            round(max(r["latency_ms"] for r in hit_rows), 3),
        ] if hit_rows else None,
        "limitations": (
            "仅两次未命中样本，样本量过小，命中与未命中组的分位数对比不能作为稳定结论；"
            "二十条样本计算 p95 本身就不稳定。本分析只描述这组请求内部的结构，"
            "不外推为服务性能指标或容量结论。"
        ),
        "note": "本脚本只读已生成的 load_test.json，不发起新请求，不修改服务与缓存状态。",
    }
    target = OUT / "lab07" / "optional_latency_breakdown.json"
    result = write_json(target, result)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    raise SystemExit(capture_callable("07", "optional_latency_breakdown", main))
