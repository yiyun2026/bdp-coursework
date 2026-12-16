"""银层血缘检查的负例验证：在临时副本上构造哈希失配，不碰主数据。"""
import sys, json, hashlib, shutil, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from coursekit.common import DATA, sha256, read_json

def check_silver(data_dir):
    """复刻新增检查的核心比较逻辑，在临时目录上运行。"""
    manifest = read_json(data_dir / "manifests/silver.json")
    parquet = data_dir / "silver/events.parquet"
    actual = sha256(parquet)
    expected = manifest.get("silver_sha256")
    latest = read_json(data_dir / "state/latest.json")
    source = latest.get("source_sha256")
    return {
        "actual_silver": actual[:16],
        "manifest_silver": expected[:16],
        "latest_source": source[:16],
        "hash_match": actual == expected,
        "latest_match": source == actual,
        "passed": actual == expected and source == actual,
    }

with tempfile.TemporaryDirectory(prefix="bdp08-lineage-") as folder:
    tmp = Path(folder)
    (tmp/"silver").mkdir(parents=True); (tmp/"manifests").mkdir(); (tmp/"state").mkdir()
    shutil.copy2(DATA/"silver/events.parquet", tmp/"silver/events.parquet")
    shutil.copy2(DATA/"manifests/silver.json", tmp/"manifests/silver.json")
    shutil.copy2(DATA/"state/latest.json", tmp/"state/latest.json")
    print("=== 正常数据 ===")
    print(json.dumps(check_silver(tmp), ensure_ascii=False))
    # 仅改动 parquet 末尾字节，不更新 manifest
    with open(tmp/"silver/events.parquet", "ab") as f:
        f.write(b"\x00")
    print("=== 篡改 parquet 后 ===")
    r = check_silver(tmp)
    print(json.dumps(r, ensure_ascii=False))
    print("EXPECTED_FAILURE: hash_match=", r["hash_match"], "passed=", r["passed"])
