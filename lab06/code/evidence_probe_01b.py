import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import json
from coursekit.intelligence import answer
row = answer("内部维护窗口是什么时间？", role="internal", generator="extractive")
print(json.dumps({k: row[k] for k in ["question","role","refused","refusal_reason"]}, ensure_ascii=False))
print("first_doc=", row["hits"][0]["doc_id"] if row["hits"] else None)
print("first_score=", round(row["hits"][0]["lexical_cosine"], 5) if row["hits"] else None)
