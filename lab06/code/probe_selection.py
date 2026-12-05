import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import json
from coursekit.intelligence import answer
for q in ["模拟服务的用户每周CPU推理配额是多少分钟？",
          "上传资料时需要删除哪些个人信息，缓存怎么处理？"]:
    r = answer(q, role="public", generator="extractive")
    print(json.dumps({"q": q, "refused": r["refused"],
                      "citations": len(r["citations"]),
                      "answer_len": len(r["answer"]),
                      "answer": r["answer"][:160]}, ensure_ascii=False))
