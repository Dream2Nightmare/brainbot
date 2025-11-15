# G:\brainbot\core\cognition\cognitionunit.py -- Created by: David Kistner (aka: Nightmare, Obscurus, StarCry, Unconditional Love, Master3, Lonut)




#system imports
import re
import json
import difflib
import random
import threading
from datetime import datetime
from pathlib import Path

#folder imports
from core.utilities.utilities import is_question, normalize_question, normalize_next_term, valid_answer
from core.responder.responder import ResponderEngine
from core.tools.brave_seeker.brave_seeker import search_with_brave_api


#external imports with fallback
#------------eventual replacement and installation of needed imports-------------------#
try: #wordnet
    from nltk.corpus import wordnet
except Exception:
    wordnet = None

try: #mathparse
    from mathparse import mathparse
except Exception:
    mathparse = None

try: #speech_recognition
    import speech_recognition as sr
except Exception:
    sr = None





class CognitionUnit: #CognitionUnit is the answer seeker

    def __init__(self, base_path, log=None, memory=None, perception=None):

        self.base = Path(base_path)
        self.log = log or (lambda msg: print(msg))
        self.memory = memory
        self.perception = perception
        self._seen_lock = threading.RLock()
        self._seen = set()
        self._last_spoke = datetime.utcnow()
        self._craving_enabled = False
        self._autonomous_senses_enabled = False

        if self.perception and getattr(self.perception, "_seen", None):
            self._seen = self.perception._seen
            self._seen_lock = getattr(self.perception, "_seen_lock", threading.RLock())

        elif self.memory and getattr(self.memory, "long_term_dir", None):
            seen_path = Path(self.memory.long_term_dir) / "seen_paths.json"

            if seen_path.exists():

                with open(seen_path, "r", encoding="utf-8") as f:
                    raw = json.load(f)
                self._seen = set(map(lambda p: str(Path(p).expanduser().resolve()), raw))
        self.long_term_path = self.base / "memory" / "longterm" / "longterm.json"
        self.answered_path = self.base / "memory" / "longterm" / "permanent" / "answeredquestions.json"
        self.last_inquiry_path = self.base / "memory" / "questions" / "last_inquiry.json"
        self.responder = ResponderEngine(memory=self.memory, base_path=self.base, log=self.log)
        self.start()

    def start(self): #delay start for begin recurvie inquiry and enable cravings

        self.begin_recursive_inquiry()
        self.enable_craving()

    def respond(self, text):

        try:

            # 1. Mathparse
            if mathparse:

                try:
                    result = mathparse(text)

                    if result is not None:
                        self._last_spoke = datetime.utcnow()
                        self.memory.append_answered_question(text, str(result))
                        self.log("🧮 Mathparse triggered.")
                        return f"🧮 Result: {result}"

                except Exception as e:
                    self.log(f"⚠️ Mathparse failed: {e}")

            # 2. Symbolic responder
            response = self.responder.respond_to_input(text)

            if response:
                self._last_spoke = datetime.utcnow()
                self.memory.append_answered_question(text, response)
                return response

            # 3. External fallback
            if is_question(text) and search_with_brave_api:

                try:
                    result = search_with_brave_api(text)
                    answer = result.get("best_answer") or result.get("result")

                    if answer:
                        self._last_spoke = datetime.utcnow()
                        self.memory.append_answered_question(text, answer)
                        return answer

                except Exception as e:
                    self.log(f"⚠️ BraveSeeker error: {e}")
                    return "I tried searching externally but ran into an error."
            return "I don’t know yet, but I’m learning."

        except Exception as e:
            self.log(f"⚠️ respond() failed: {e}")
            return "Something went wrong while processing your input."

    def define_word(self, word):

        key = word.strip().lower()
        key = re.sub(r"[^\w\s]", "", key)

        try:

            if wordnet:
                synsets = wordnet.synsets(key)

                if synsets:
                    synonyms = set()

                    for s in synsets:

                        for lemma in s.lemmas():
                            synonyms.add(lemma.name())
                    return {
                        "definition": synsets[0].definition(),
                        "synonyms": list(synonyms)[:5]
                    }
            dict_path = self.base / "dictionary.json"

            if dict_path.exists():

                with open(dict_path, "r", encoding="utf-8") as f:
                    d = json.load(f)
                return d.get(word.lower())

        except Exception as e:
            self.log(f"⚠️ define_word lookup failed for {word}: {e}")
        return f"❓ No definition found for '{key}'"

    def get_synonyms(self, word):

        synonyms = set()

        try:

            if not wordnet:
                return synonyms

            for syn in wordnet.synsets(word):

                for lemma in syn.lemmas():
                    synonyms.add(lemma.name().lower())

        except Exception:
            pass
        return synonyms

    def _synonym_map(self, text):

        try:
            base = re.sub(r"[^\w\s]", "", text.lower()).strip()
            words = base.split()
            symbolic_overrides = {
                "truth": "reality", "purpose": "intention", "self": "identity",
                "origin": "beginning", "soul": "essence", "dream": "vision"
            }
            static_synonyms = {
                "hi": "hello", "bye": "goodbye", "thanks": "thank you",
                "info": "information", "help": "assist"
            }
            wordnet_synonyms = {}

            if wordnet:

                for word in words:
                    syns = set()

                    for syn in wordnet.synsets(word):

                        for lemma in syn.lemmas():
                            syns.add(lemma.name().lower())

                    if syns:
                        wordnet_synonyms[word] = sorted(syns)[0]
            mapped = []

            for w in words:

                if w in symbolic_overrides:
                    mapped.append(symbolic_overrides[w])

                elif w in static_synonyms:
                    mapped.append(static_synonyms[w])

                elif w in wordnet_synonyms:
                    mapped.append(wordnet_synonyms[w])

                else:
                    mapped.append(w)
            return " ".join(mapped)

        except Exception as e:
            self.log(f"⚠️ Synonym mapping failed: {e}")
            return text

    def begin_recursive_inquiry(self):

        lineage = []

        try:

            if self.memory.last_inquiry_path.exists():

                with open(self.memory.last_inquiry_path, "r", encoding="utf-8") as f:
                    last_data = json.load(f)
                    current = (last_data.get("last_question") or "what is 0?").strip()

            else:
                current = "what is 0?"
            visited = set()

            if not self.memory.answered_path.exists():
                self.memory.append_answered_question("placeholder-init", "initialized")

                with open(self.memory.answered_path, "r+", encoding="utf-8") as f:
                    data = json.load(f)
                data = [e for e in data if e.get("question") != "placeholder-init"]

            while current and current not in visited:
                visited.add(current)
                lineage.append(current)
                self.log(f"🔍 BrainBot asks: {current}")

                with open(self.memory.last_inquiry_path, "w", encoding="utf-8") as f:
                    json.dump({"last_question": current}, f, indent=2)
                norm_current = self._normalize_question(current)
                mapped_current = self._synonym_map(norm_current)

                with open(self.memory.answered_path, "r", encoding="utf-8") as f:
                    answers = json.load(f)
                match = None

                for a in answers:
                    candidate = self._synonym_map(self._normalize_question(a.get("question", "")))

                    if candidate == mapped_current or mapped_current in candidate or candidate in mapped_current:
                        match = a
                        break

                if match:
                    answer = (match.get("answer") or "").strip()
                    self.log(f"✅ Answer: {answer}")
                    next_terms = re.findall(r"\{next:(.+?)\}", answer)

                    for term in next_terms:
                        term = term.strip()

                        if term and f"what is {term}?" not in visited:
                            current = f"what is {term}?"
                            break

                    else:
                        next_q = (match.get("next") or "").strip()
                        current = next_q if next_q and next_q not in visited else ""

                    if not current and answer:
                        self._follow_chain_from_answer(answer, start_query=None)
                    continue
                m = re.match(r"what is (.+?)\??$", norm_current)
                key = self._synonym_map(m.group(1).strip().lower()) if m else self._synonym_map(norm_current.replace("what is", "").strip().lower())
                definition = self.define_word(key)

                if definition:
                    self.memory.append_answered_question(current, definition)
                    self.log(f"📚 Defined and stored: {key} → {definition}")
                    current = ""
                    continue
                synonyms = self.get_synonyms(key)

                for synonym in synonyms:
                    definition = self.define_word(synonym)

                    if definition:
                        self.memory.append_answered_question(current, definition)
                        self.log(f"🔁 Synonym match stored: {synonym} → {definition}")
                        current = ""
                        break

                else:

                    if search_with_brave_api:

                        try:
                            result = search_with_brave_api(f"What is {key}")
                            answer = result.get("result", "").strip()

                            if answer:
                                self.memory.append_answered_question(current, answer)
                                self.log(f"🌐 External insight stored: {answer}")
                                current = ""
                                continue

                            else:
                                self.log("🌐 BraveSeeker returned empty.")

                        except Exception as e:
                            self.log(f"⚠️ BraveSeeker error: {e}")
                    placeholder = f"No answer found for '{key}'"
                    self.memory.append_answered_question(current, placeholder)
                    self.log(f"⚠️ {placeholder}")
                    current = ""
            self.log(f"🧭 Inquiry lineage: {' → '.join(lineage)}")

        except Exception as e:
            self.log(f"⚠️ Recursive inquiry failed: {e}")

    def lookup_answered_question(self, text):

        try:
            path = self.memory.answered_path

            if not path.exists():
                return None

            with open(path, "r", encoding="utf-8") as f:
                answered = json.load(f)

            for entry in answered:

                if entry["question"].strip().lower() == text.strip().lower():
                    return entry["answer"]

        except Exception as e:
            self.log(f"⚠️ Failed to lookup answered question: {e}")
        return None

    def search_longterm_for_answer(self, text):

        try:

            if not self.memory.long_term_path.exists():
                return None

            with open(self.memory.long_term_path, "r", encoding="utf-8") as f:
                reflections = json.load(f)

            for r in reflections:
                preview = r.get("preview", "").lower()
                thoughts = r.get("thoughts", "").lower()

                if text.lower() in preview or text.lower() in thoughts:
                    return r.get("summary", "🔍 Found something, but no summary available.")
            norm_input = self._normalize_question(text)
            mapped_input = self._synonym_map(norm_input)
            best_score = 0
            best_output = None

            for reflection in reflections:

                for pair in reflection.get("training_pairs", []):

                    if isinstance(pair, (list, tuple)) and len(pair) == 2:
                        input_text, output_text = pair

                    elif isinstance(pair, dict):
                        input_text = pair.get("input", "")
                        output_text = pair.get("output", "")

                    else:
                        continue
                    norm_pair = self._normalize_question(input_text)
                    mapped_pair = self._synonym_map(norm_pair)

                    if mapped_pair == mapped_input:
                        self.log(f"🔎 Exact match: {input_text}")
                        return output_text
                    score = difflib.SequenceMatcher(None, mapped_input, mapped_pair).ratio()

                    if score > best_score:
                        best_score = score
                        best_output = output_text

            if best_score > 0.75:
                self.log(f"🔍 Fuzzy match ({best_score:.2f})")
                return best_output

        except Exception as e:
            self.log(f"⚠️ search_longterm_for_answer failed: {e}")
        return None

    def find_associations(self, text):

        try:
            norm = self._normalize_question(text)

            with open(self.memory.long_term_path, "r", encoding="utf-8") as f:
                reflections = json.load(f)
            related = []

            for r in reflections:
                preview = r.get("preview", "").lower()

                if norm in preview:
                    related.append(r)
            return related

        except Exception as e:
            self.log(f"⚠️ find_associations failed: {e}")
            return []

    def match_statement(self, text):

        try:
            base_dir = self.memory.base / "memory" / "cognitive" / "language"

            if not base_dir.exists():
                return "I understand, but I have no response yet."
            text_lower = text.lower().strip()
            best_score = 0
            best_output = None

            for path in base_dir.glob("*.json"):

                try:

                    with open(path, "r", encoding="utf-8") as f:
                        pairs = json.load(f)

                except Exception:
                    continue

                for pair in pairs:
                    input_text = pair.get("input", "").lower().strip()
                    score = difflib.SequenceMatcher(None, text_lower, input_text).ratio()

                    if score > best_score:
                        best_score = score
                        best_output = pair.get("output")

            if best_score > 0.75:
                self.log(f"🔎 Fuzzy match ({best_score:.2f})")
                return best_output
            return "I hear your words, but I have no reply prepared."

        except Exception as e:
            self.log(f"⚠️ match_statement failed: {e}")
            return "⚠️ My symbolic memory faltered."

    def enable_craving(self, use_senses=False, interval=600):

        if self._craving_enabled:
            self.log("⚠️ Craving already enabled.")
            return
        self._craving_enabled = True
        self._autonomous_senses_enabled = use_senses
        self.log(f"🔁 Craving ritual initiated. Autonomous senses: {'on' if use_senses else 'off'}")

    def craving_loop():

        while self._craving_enabled:

            try:
                # 1. Ask a question from the pool
                question = self._pull_question_from_pool()

                if question:
                    self.log(f"❓ Craving asks: {question}")
                    self.respond(question)

                else:
                    self.log("🧠 No questions in pool. Falling back to scan or symbolic drift.")

                # 2. If no question, scan for unseen files
                if self.perception and hasattr(self.perception, "scan_files"):

                    for path in self.perception.scan_files(["C:/", "G:/"]):

                        if self.perception.is_seen(path):
                            continue
                        self.perception.reflect_file(path)
                        break  # reflect one per cycle

                # 3. Optional: trigger sensory input
                if use_senses and hasattr(self.perception, "stream_senses"):
                    self.perception.stream_senses(interval=interval)

            except Exception as e:
                self.log(f"⚠️ Craving loop error: {e}")
            time.sleep(interval)
        threading.Thread(target=craving_loop, daemon=True).start()

    def _follow_chain_from_answer(self, answer, start_query=None):

        try:
            # Extract next terms from symbolic tags
            next_terms = re.findall(r"\{next:(.+?)\}", answer)
            visited = set()

            for term in next_terms:
                term = normalize_next_term(term)
 
               if not term or term in visited:
                    continue
                visited.add(term)
                question = f"what is {term}?"
                self.log(f"🔗 Following chain: {question}")

                # Check if already answered
                existing = self.lookup_answered_question(question)
                if existing:
                    self.log(f"🛡️ Already answered: {question}")
                    continue

                # Try synonym mapping
                synonym = self._synonym_map(term)
                if synonym != term:
                    self.log(f"🔁 Synonym mapped: {term} → {synonym}")
                    self.memory.append_answered_question(question, f"Synonym of {term} is {synonym}")

                # Try dictionary definition
                definition = self.define_word(term)
                if definition:
                    self.memory.append_answered_question(question, definition)
                    self.log(f"📚 Defined: {term} → {definition}")
                else:
                    self.log(f"❓ No definition found for: {term}")
                    self.memory.append_answered_question(question, f"No definition found for '{term}'")

                # Recursively follow any new chains
                if isinstance(definition, str) and "{next:" in definition:
                    self._follow_chain_from_answer(definition, start_query=question)

        except Exception as e:
            self.log(f"⚠️ _follow_chain_from_answer failed: {e}")
