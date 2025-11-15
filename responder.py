#G:\brainbot\core\responder\responder.py  -- Created by: David Kistner(aka: Nightmare, Obscurous, StarCry, Unconditional Love, Master3, Lonut)




#system imports
import json
import random
import re
from pathlib import Path
#local folder imports
from core.utilities.utilities import is_question, normalize_question, normalize_next_term, valid_answer, canonical_path, read_file, cleanup_raw_media




class ResponderEngine: #responses to desktop

    def __init__(self, memory, base_path, log=None): #initialization of ResponderEngine

        self.memory = memory
        self.base = Path(base_path)
        self.lang_dir = self.base / "memory" / "cognitive" / "language"
        self.log = log or (lambda msg: print(msg))
        self.specific_responses = {
            "what is lumenos": "🌟 Lumenos is the symbolic soul of BrainBot."
        }

    def classify_input(self, text): #classifies what type of input

        text = text.lower().strip()
        categories = []

        if any(g in text for g in ["hi", "hello", "hey", "greetings"]):
            categories.append("greeting")

        if any(f in text for f in ["bye", "goodbye", "see you", "later"]):
            categories.append("farewell")

        if any(t in text for t in ["thanks", "thank you", "appreciate"]):
            categories.append("thanks")

        if any(a in text for a in ["yes", "okay", "sure", "alright", "correct"]):
            categories.append("affirmation")

        if any(n in text for n in ["no", "not", "never", "wrong"]):
            categories.append("negation")

        if any(e in text for e in ["sad", "angry", "happy", "scared", "lonely"]):
            categories.append("emotion_response")

        if any(p in text for p in ["issue", "problem", "error", "trouble", "bug"]):
            categories.append("problem_response")

        if is_question(text):
            categories.append("question")

        if not categories:
            categories.append("statement")
        return categories

    def respond_to_input(self, text): #responds to your imput

        normalized = normalize_question(text)

        # Check specific hardcoded responses
        specific = self.check_specific_response(normalized)

        if specific:
            return specific

        # Check math conversion
        math_response = self.convert_candela_to_lumens(text)

        if math_response:
            return math_response

        # Check symbolic match
        symbolic_match = self.match_symbolic(text)

        if symbolic_match:
            return symbolic_match

        # Fallback to category-based symbolic response
        categories = self.classify_input(text)
        response_parts = [self.respond_symbolically(cat) for cat in categories]
        return " ".join(response_parts)

    def check_specific_response(self, normalized_text): #checks for specific responses already in memory

        return self.specific_responses.get(normalized_text)

    def convert_candela_to_lumens(self, text): #simple math conversion module -- candela to lumens

        try:
            match = re.search(r"(\d+(\.\d+)?) candela", text.lower())

            if match:
                cd = float(match.group(1))
                lumens = cd * 12.57
                return f"💡 {cd} candela ≈ {lumens:.2f} lumens (assuming full sphere)"

        except Exception as e:
            self.log(f"⚠️ Math conversion failed: {e}")
        return None

    def match_symbolic(self, text): #looks for symbolic matches

        if not self.lang_dir.exists():
            return None

        for file in self.lang_dir.glob("*.json"):

            try:

                with open(file, "r", encoding="utf-8") as f:
                    entries = json.load(f)

            except Exception:
                continue

            for entry in entries:

                if entry.get("input", "").lower() in text.lower():
                    return entry.get("output")
        return None

    def respond_symbolically(self, category): #responds to symbolic matches

        self.log(f"🧠 Responding to category: {category}")
        path = self.lang_dir / f"{category}.json"

        if not path.exists():
            return f"[{category}]"

        try:

            with open(path, "r", encoding="utf-8") as f:
                pairs = json.load(f)
            return random.choice([p["output"] for p in pairs if "output" in p])

        except Exception as e:
            self.log(f"⚠️ Failed to load {category}: {e}")
            return f"[{category}]"
