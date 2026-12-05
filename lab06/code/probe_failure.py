import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import json
from coursekit.intelligence import answer
q = "额度用光了之后会怎么处理"
for th in (0.13, 0.05):
    r = answer(q, role="public", generator="extractive", threshold=th)
    top = r["hits"][0]["lexical_cosine"] if r["hits"] else None
    print(json.dumps({"question": q, "threshold": th, "refused": r["refused"],
                      "reason": r["refusal_reason"],
                      "top_score": round(top, 5) if top else None}, ensure_ascii=False))
