#G:\brainbot\core\feedback\events.py  -- Created by: David Kistner(aka: Nightmare, Obscurous, StarCry, Unconditional Love, Master3, Lonut)
from dataclasses import dataclass

@dataclass
class Outcome:
    kind: str     # "response", "clarify", "retrieval", "tts"
    ok: bool      # success heuristic
    meta: dict    # features, confidence, timings
    ts: str
