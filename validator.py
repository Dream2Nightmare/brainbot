# core/validation/validator.py   -- Created by: David Kistner(aka: Nightmare, Obscurous, StarCry, Unconditional Love, Master3, Lonut)




import random, json
from datetime import datetime




class AnswerValidator:

    def __init__(self, memory, tools, log):

        self.memory = memory
        self.tools = tools
        self.log = log

    def run_weekly(self, sample_k=200):

        path = self.memory.answered_path

        if not path.exists(): return

        with open(path, "r", encoding="utf-8") as f:
            entries = json.load(f)
        sample = random.sample(entries, min(sample_k, len(entries)))
        updates = 0

        for e in sample:
            q = e.get("question","")
            ext = self.tools.external_search(q)

            if ext and len(ext) > 20 and ext.strip() != e.get("answer","").strip():
                e["answer"] = ext
                e["timestamp"] = datetime.utcnow().isoformat()
                updates += 1

        with open(path, "w", encoding="utf-8") as f:
            json.dump(entries, f, indent=2)
        self.log(f"🔁 Weekly validation complete. Updated {updates} answers.")
