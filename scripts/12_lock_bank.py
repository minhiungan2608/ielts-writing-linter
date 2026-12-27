"""Ghi thống kê dev cuối cùng (từ work/hits_engine_dev.json) vào rules bank."""
import json
from collections import Counter
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "linter/data/rules_bank.json"
bank = json.loads(P.read_text(encoding="utf-8"))
draft = {r["rule_id"]: r["evidence_dev"] for r in json.load(open(ROOT / "rules_bank.draft.json", encoding="utf-8"))["rules"]}
hits = json.load(open(ROOT / "work/hits_engine_dev.json", encoding="utf-8"))
n = {s: Counter(h["rule_id"] for h in hits if h["src"] == s) for s in ("essay", "clean")}
for r in bank["rules"]:
    i = r["rule_id"]
    r["evidence_dev"] = {"hits_essay": n["essay"][i], "hits_upgraded_text": n["clean"][i],
                         "adjudicated_phase1": draft.get(i, {}).get("adjudicated"),
                         "support": "low" if n["essay"][i] < 10 else "ok"}
sev = {r["rule_id"]: r["severity"] for r in bank["rules"]}
bank["evidence_dev_total"] = {s: {"rules": sum(v == s for v in sev.values()),
                                  "hits_essay": sum(c for i, c in n["essay"].items() if sev[i] == s),
                                  "hits_upgraded_text": sum(c for i, c in n["clean"].items() if sev[i] == s)}
                              for s in ("error", "warn", "info")}
P.write_text(json.dumps(bank, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print(json.dumps(bank["evidence_dev_total"]))
