#G:\brainbot\core\memory\memorycore.py  -- Created by: David Kistner(aka: Nightmare, Obscurous, StarCry, Unconditional Love, Master3, Lonut)




#system imports
import re
import os
import json
import random
import threading
from pathlib import Path
from datetime import datetime
#local folder imports
from core.utilities.utilities import read_file, extract_training_pairs, valid_answer, normalize_next_term, normalize_question





class MemoryCore: #memory controller for bot- handles all storage of memory, and training

    def __init__(self, base_path, log=None): #MemoryCore initialization

        #sets base path and log
        self.base = Path(base_path)
        self.log = log or (lambda msg: print(msg))
        #sets memory directories
        self.short_term_dir = self.base / "memory" / "shortterm"
        self.long_term_dir = self.base / "memory" / "longterm"
        self.permanent_dir = self.long_term_dir / "permanent"
        self.questions_dir = self.base / "memory" / "questions"
        self.answered_path = self.permanent_dir / "answeredquestions.json"
        self.last_inquiry_path = self.questions_dir / "last_inquiry.json"
        self.long_term_path = self.long_term_dir / "longterm.json"
        self.glyphs_path = self.base / "memory" / "glyphs.json"
        self._glyphs = {}
        self._load_glyphs()
        self._ensure_directories()
        #threading
        self._lock = threading.RLock()

    def analyze_content(self, content): #content analyzer

        try:

            if not content:
                return "No readable content found."

            if isinstance(content, dict):
                glyph = content.get("glyph", "🔍")
                emotion = content.get("emotion", None)
                preview = content.get("preview", "")
                thoughts = content.get("thoughts", "")
                summary = f"Glyph: {glyph}, Emotion: {emotion or 'None'}"

                if thoughts:
                    summary += f", Thoughts: {thoughts[:80]}"

                elif preview:
                    summary += f", Preview: {preview[:80]}"
                return summary

            elif isinstance(content, str):
                lines = content.strip().splitlines()
                words = content.strip().split()
                line_count = len(lines)
                word_count = len(words)
                preview = lines[0] if lines else "No preview available."
                return f"{word_count} words across {line_count} lines. Preview: {preview[:80]}"
            return "Unknown content format."

        except Exception as e:
            self.log(f"⚠️ Failed to analyze content: {e}")
            return "Analysis failed."

    def store_reflection(self, role, content, glyph=None, thoughts=None, source_type=None, memory_tag=None): #stores a file from the scan/train/ect to shortterm memory

        try:
            timestamp = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
            reflection = {
                "role": role,
                "content": content,
                "glyph": glyph or "",
                "thoughts": thoughts or "",
                "source_type": source_type or "",
                "memory_tag": memory_tag or "",
                "timestamp": timestamp
            }
            filename = f"reflection_{timestamp.replace(':', '-')}.json"
            path = self.short_term_dir / filename

            with open(path, "w", encoding="utf-8") as f:
                json.dump(reflection, f, indent=2)
            self.log(f"📝 Reflection stored: {filename}")
			
            if glyph:
                glyph_name = normalize_next_term(glyph)
                self.register_glyph(
                    name=glyph_name,
                    origin="reflection",
                    resonance=[role, source_type or "unknown"],
                    echo_pattern=thoughts or ""
                )

        except Exception as e:
            self.log(f"⚠️ Failed to store reflection: {e}")

    def append_answered_question(self, question, answer): #stores answered question into memory

        try:

            if not valid_answer(answer):
                self.log(f"⚠️ Invalid answer skipped: {answer}")
                return

            with self._lock:

                if not self.answered_path.exists():

                    with open(self.answered_path, "w", encoding="utf-8") as f:
                        json.dump([], f)

                with open(self.answered_path, "r", encoding="utf-8") as f:
                    answered = json.load(f)
                answered.append({
                    "question": question.strip(),
                    "answer": answer,
                    "timestamp": datetime.utcnow().isoformat()
                })

                with open(self.answered_path, "w", encoding="utf-8") as f:
                    json.dump(answered, f, indent=2)
                self.log(f"✅ Answered question stored: {question}")

        except Exception as e:
            self.log(f"⚠️ Failed to append answered question: {e}")

    def summarize_recent_reflections(self, limit=3): #summarizes recent shortterm memories

        files = sorted(self.short_term_dir.glob("reflection_*.json"), reverse=True)
        out = []

        for f in files[:limit]:

            with open(f, "r", encoding="utf-8") as fh: d = json.load(fh)
            out.append(d.get("summary",""))
        return out

    def dream(self):  # converts shortterm memory into longterm.json format and longterm into deep memory

        self.log("🌌 Dream ritual initiated...")
        reflections = []

        # Collect short-term reflections
        for file in self.short_term_dir.glob("reflection_*.json"):

            try:

                with open(file, "r", encoding="utf-8") as f:
                    reflection = json.load(f)
                reflections.append(reflection)
                file.unlink()
                self.log(f"🗑️ Deleted shortterm file: {file.name}")

            except Exception as e:
                self.log(f"⚠️ Failed to process {file.name}: {e}")

        if not reflections:
            self.log("🌿 No new reflections added.")
            return
        # Sort and tag dream
        reflections.sort(key=lambda r: r.get("timestamp", ""))
        dream_tag = f"dream_{datetime.utcnow().strftime('%Y%m%d_%H%M')}"

        for r in reflections:
            r["memory_tag"] = dream_tag

            # NEW: auto-register glyphs from reflections
            if r.get("glyph"):
                self.register_glyph(
                    name=r["glyph"],
                    origin="dream",
                    resonance=[r.get("role", ""), r.get("source_type", "")],
                    echo_pattern=r.get("thoughts", "")
                )
        # Summarize glyphs and emotions
        glyph_counts = {}
        emotion_counts = {}

        for r in reflections:
            glyph = r.get("glyph", "🔍")
            glyph_counts[glyph] = glyph_counts.get(glyph, 0) + 1
            emotion = r.get("emotion")

            if emotion:
                emotion_counts[emotion] = emotion_counts.get(emotion, 0) + 1
        glyph_summary = ", ".join([f"{g}: {c}" for g, c in glyph_counts.items()])
        emotion_summary = ", ".join([f"{e}: {c}" for e, c in emotion_counts.items()])
        self.log(f"🌌 Dream glyphs: {glyph_summary}")
        self.log(f"💫 Dream emotions: {emotion_summary}")

        # Save dream summary
        try:
            summary = {
                "timestamp": datetime.utcnow().isoformat(),
                "tag": dream_tag,
                "glyphs": glyph_counts,
                "emotions": emotion_counts,
                "reflections": len(reflections)
            }
            summary_path = self.base / "memory" / "dreams" / f"summary_{dream_tag}.json"
            summary_path.parent.mkdir(parents=True, exist_ok=True)

            with open(summary_path, "w", encoding="utf-8") as f:
                json.dump(summary, f, indent=2)
            self.log(f"🧾 Dream summary saved: {summary_path.name}")

        except Exception as e:
            self.log(f"⚠️ Failed to save dream summary: {e}")
        # Training and ingestion
        all_pairs = []

        for r in reflections:
            pairs = r.get("training_pairs", [])

            if isinstance(pairs, list):
                all_pairs.extend(pairs)
        self.train_on_pairs(all_pairs)
        self.append_to_longterm(reflections)
        self.append_questions([
            q for r in reflections

            for q in self.generate_questions(r.get("preview", ""), r.get("path", "unknown"))
        ])
        self.log(f"📦 Dream complete. {len(reflections)} reflections moved to long-term.")
        self.partition_longterm()
        self.clean_language_files()

    def append_to_longterm(self, reflections): #longterm storage controller

        try:

            if not reflections:
                self.log("⚠️ No reflections to append.")
                return
            existing = []

            if self.long_term_path.exists():

                try:

                    with open(self.long_term_path, "r", encoding="utf-8") as f:
                        existing = json.load(f)

                except Exception:
                    existing = []
            existing.extend(reflections)

            with open(self.long_term_path, "w", encoding="utf-8") as f:
                json.dump(existing, f, indent=2)
            self.log(f"📦 Appended {len(reflections)} reflections to long-term memory.")

        except Exception as e:
            self.log(f"❌ Failed to append to long-term: {e}")

    def is_valid_pair(self, input_text, output_text): #validates training pairs

        if not input_text or not output_text:
            return False

        if len(input_text.strip()) < 3 or len(output_text.strip()) < 3:
            return False

        if any(bad in input_text.lower() for bad in ["error", "traceback", "none", "unknown"]):
            return False
        return True

    def train_on_pairs(self, pairs):  # learns from training pairs

        try:

            if not pairs:
                self.log("⚠️ No training pairs provided.")
                return

            base_dir = self.base / "memory" / "cognitive" / "language"
            base_dir.mkdir(parents=True, exist_ok=True)
            categories = {
                "greeting": ["hello", "hi", "hey", "greetings"],
                "farewell": ["bye", "goodbye", "see you", "later"],
                "affirmation": ["yes", "okay", "sure", "alright", "correct"],
                "negation": ["no", "not", "never", "wrong"],
                "thanks": ["thanks", "thank you", "appreciate", "grateful"],
                "problem_response": ["issue", "problem", "error", "trouble", "bug", "not working"],
                "emotion_response": ["sad", "angry", "happy", "scared", "lonely"],
                "question": ["what", "why", "how", "who", "where", "when", "?"]
            }
            categorized = {}

            for input_text, output_text in pairs:

                if not self.is_valid_pair(input_text, output_text):
                    continue
                lower_input = input_text.lower()
                category = "misc"

                for cat, keywords in categories.items():

                    if any(kw in lower_input for kw in keywords):
                        category = cat
                        break
                categorized.setdefault(category, []).append({
                    "input": input_text.strip(),
                    "output": output_text.strip(),
                    "timestamp": datetime.utcnow().isoformat()
                })

            for category, entries in categorized.items():
                path = base_dir / f"{category}.json"
                existing = []

                if path.exists():

                    try:

                        with open(path, "r", encoding="utf-8") as f:
                            existing = json.load(f)

                    except Exception:
                        existing = []
                existing_pairs = {(pair["input"].lower(), pair["output"].lower()) for pair in existing}
                new_entries = [
                    e for e in entries

                    if (e["input"].lower(), e["output"].lower()) not in existing_pairs
                ]
                existing.extend(new_entries)

                with open(path, "w", encoding="utf-8") as f:
                    json.dump(existing, f, indent=2)
                self.log(f"✅ Stored {len(new_entries)} symbolic pairs in {category}.json")

        except Exception as e:
            self.log(f"⚠️ Failed to store symbolic pairs: {e}")

    def generate_questions(self, preview, source_path="unknown"): #question generator

        try:

            if not preview or len(preview.strip()) < 10:
                return []
            lines = preview.strip().splitlines()
            questions = []

            for i, line in enumerate(lines):
                line = line.strip()

                if not line or len(line) < 10:
                    continue

                if line.endswith("?"):
                    questions.append({
                        "question": line,
                        "source": source_path,
                        "priority": "high",
                        "emotion": None,
                        "line": i
                    })

                else:
                    q = normalize_question(f"What does this mean: '{line[:60].strip()}...'")
                    questions.append({
                        "question": q,
                        "source": source_path,
                        "priority": "medium",
                        "emotion": None,
                        "line": i
                    })
            # dedupe and filter
            seen = set()
            clean = []

            for q in questions:
                text = q["question"].strip().lower()

                if text not in seen and len(text) > 10:
                    seen.add(text)
                    clean.append(q)
            return clean

        except Exception as e:
            self.log(f"⚠️ Failed to generate questions: {e}")
            return []

    def append_questions(self, questions): #makes sure questions.json doesnt get to big

        try:

            if not questions:
                return
            max_size_mb = 200

            if self.questions_path.exists():
                size_mb = self.questions_path.stat().st_size / (1024 ** 2)

                if size_mb > max_size_mb:
                    archive_name = f"questions_archive_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.json"
                    archive_path = self.questions_path.parent / archive_name
                    self.questions_path.rename(archive_path)
                    self.log(f"📦 Archived old questions to {archive_name}")

            if self.questions_path.exists():

                with open(self.questions_path, "r", encoding="utf-8") as f:
                    existing = json.load(f)

            else:
                existing = []
            existing.extend(questions)

            with open(self.questions_path, "w", encoding="utf-8") as f:
                json.dump(existing, f, indent=2)
            self.log(f"❓ Appended {len(questions)} questions to question pool.")

        except Exception as e:
            self.log(f"⚠️ Failed to append questions: {e}")
        self.prune_questions()

    def list_dream_summaries(self, limit=2): #sortterm - longterm memory sumerizer
 
        dream_dir = self.memory_dir / "dreams"

        if not dream_dir.exists():
            return ["⚠️ No dream summaries found."]
        files = sorted(dream_dir.glob("summary_*.json"), reverse=True)
        summaries = []

        for file in files[:limit]:

            try:

                with open(file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                tag = data.get("tag", "unknown")
                count = data.get("reflections", 0)
                summaries.append(f"{tag} — {count} reflections")

            except Exception as e:
                summaries.append(f"⚠️ Failed to read {file.name}: {e}")
        return summaries

    def append_answered_question(self, question, answer, next_term=None, glyph=None, emotion=None, source="unknown"): #saves answered question into memory with the question itself

        try:
            # Load existing answers
            if self.answered_path.exists():

                try:

                    with open(self.answered_path, "r", encoding="utf-8") as f:
                        existing = json.load(f)

                except json.JSONDecodeError as e:
                    self.log(f"⚠️ answeredquestions.json corrupted: {e}")
                    existing = []

            else:
                existing = []

            # Deduplication: skip if question already exists
            normalized_q = question.strip().lower()

            if any(q.get("question", "").strip().lower() == normalized_q for q in existing):
                self.log(f"⚠️ Skipped duplicate answered question: {question}")
                return

            # Create new entry
            entry = {
                "question": question.strip(),
                "answer": answer.strip(),
                "next": normalize_next_term(next_term),
                "glyph": glyph,
                "emotion": emotion,
                "source": source,
                "timestamp": datetime.utcnow().isoformat()
            }
            existing.append(entry)

            # Save updated list
            with open(self.answered_path, "w", encoding="utf-8") as f:
                json.dump(existing, f, indent=2)
            self.log(f"📘 Appended answered question: {question}")

        except Exception as e:
            self.log(f"⚠️ Failed to append answered question: {e}")
    
    def prune_questions(self, keep_top=100): #keeps questions from over generating

        try:

            if not self.questions_path.exists():
                self.log("⚠️ No questions.json found.")
                return

            with open(self.questions_path, "r", encoding="utf-8") as f:
                questions = json.load(f)

            def score(q):
                base = {"high": 3, "medium": 2, "low": 1}.get(q.get("priority", "medium"), 0)

                if q.get("emotion"):
                    base += 1
                return base
            questions.sort(key=lambda q: (score(q), q.get("line", 0)), reverse=True)
            seen = set()
            pruned = []

            for q in questions:
                text = q["question"].strip().lower()

                if text not in seen:
                    seen.add(text)
                    pruned.append(q)

                if len(pruned) >= keep_top:
                    break

            with open(self.questions_path, "w", encoding="utf-8") as f:
                json.dump(pruned, f, indent=2)
            self.log(f"🧹 Pruned questions.json to {len(pruned)} high-priority entries.")

        except Exception as e:
            self.log(f"⚠️ Failed to prune questions: {e}")

    def partition_longterm(self): #condenses shortterm files into longterm memory

        try:

            if not self.long_term_path.exists():
                return
            size_mb = os.path.getsize(self.long_term_path) / (1024 ** 2)

            if size_mb <= MAX_LONGTERM_MB:
                return

            with open(self.long_term_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            chunk = []
            chunk_size = 0
            part = 1

            for reflection in data:
                entry_size = len(json.dumps(reflection).encode("utf-8")) / (1024 ** 2)

                if chunk_size + entry_size > MAX_LONGTERM_MB:
                    stamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
                    outname = f"longterm_{stamp}_part{part}.json"
                    outpath = self.long_term_path.parent / outname

                    with open(outpath, "w", encoding="utf-8") as f:
                        json.dump(chunk, f, indent=2)
                    self.log(f"✂️ Created {outname} with {len(chunk)} entries.")
                    chunk = []
                    chunk_size = 0
                    part += 1
                chunk.append(reflection)
                chunk_size += entry_size

            if chunk:
                stamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
                outname = f"longterm_{stamp}_part{part}.json"
                outpath = self.long_term_path.parent / outname

                with open(outpath, "w", encoding="utf-8") as f:
                    json.dump(chunk, f, indent=2)
                self.log(f"✂️ Created {outname} with {len(chunk)} entries.")

            try:
                os.remove(self.long_term_path)
                self.log("🗑️ Removed oversized longterm.json")

            except Exception:
                pass

        except Exception as e:
            self.log(f"❌ partition_longterm failed: {e}")

    def drift_memory(self, max_mutations=5): #creates "fuzzy memory"

        try:

            if not self.short_term_dir.exists():
                self.log("⚠️ short_term_dir does not exist.")
                return
            files = sorted(self.short_term_dir.glob("reflection_*.json"), reverse=True)
            mutated = 0

            for file in files:

                if mutated >= max_mutations:
                    break

                try:

                    with open(file, "r", encoding="utf-8") as f:
                        reflection = json.load(f)

                    if "thoughts" in reflection and random.random() < 0.5:
                        original = reflection["thoughts"]
                        drifted = original.replace(" the ", " a ").replace(" is ", " was ")
                        reflection["thoughts"] = f"{drifted} (drifted)"

                    if "glyph" in reflection and random.random() < 0.3:
                        glyphs = ["🫡", "🌱", "🔥", "⚠️", "🔍"]
                        reflection["glyph"] = random.choice(glyphs)

                    with open(file, "w", encoding="utf-8") as f:
                        json.dump(reflection, f, indent=2)
                    mutated += 1
                    self.log(f"🌪️ Drifted reflection: {file.name}")

                except Exception as e:
                    self.log(f"⚠️ Drift failed for {file.name}: {e}")

        except Exception as e:
            self.log(f"❌ Drift engine error: {e}")

    def inject_symbolic_links(self, dry_run=False, force=False): #injects symbolic linkers

        try:

            if not self.answered_path.exists():
                self.log("⚠️ No answeredquestions.json found.")
                return

            with open(self.answered_path, "r", encoding="utf-8") as f:
                answered = json.load(f)
            dictionary = {}
            lang_dir = self.base / "memory" / "cognitive" / "language"

            for file in lang_dir.glob("*.json"):

                try:

                    with open(file, "r", encoding="utf-8") as f:
                        pairs = json.load(f)

                    for pair in pairs:
                        key = pair.get("input", "").strip().lower()
                        val = pair.get("output", "").strip()

                        if key and val:
                            dictionary[key] = val

                except Exception as e:
                    self.log(f"⚠️ Failed to load {file.name}: {e}")
            updated = 0

            for entry in answered:
                answer = entry.get("answer", "")
                key = entry.get("question", "").lower().replace("what is ", "").strip()

                for symbol in dictionary:

                    if symbol != key and symbol in answer.lower():
                        normalized = f"{{next:{symbol}}}"

                        if normalized not in answer.lower() or force:

                            if not dry_run:
                                entry["answer"] += f" {normalized}"
                                entry["next"] = symbol
                            updated += 1
                            break

            if not dry_run:

                with open(self.answered_path, "w", encoding="utf-8") as f:
                    json.dump(answered, f, indent=2)
                self.log(f"🔗 Injected {updated} symbolic next tags.")

            else:
                self.log(f"🧪 Dry run: {updated} symbolic links would be injected.")

        except Exception as e:
            self.log(f"⚠️ Symbolic linker failed: {e}")
			
    def clean_language_files(self, strict_mode=False, backup=False): #cleans up language files

        try:
            lang_dir = self.base / "memory" / "cognitive" / "language"

            if not lang_dir.exists():
                self.log("⚠️ No language directory found.")
                return
            cleaned_total = 0

            for file in lang_dir.glob("*.json"):

                try:

                    with open(file, "r", encoding="utf-8") as f:
                        pairs = json.load(f)
                    valid = []
                    seen_inputs = set()

                    for pair in pairs:
                        input_text = pair.get("input", "").strip().lower()
                        output_text = pair.get("output", "").strip()

                        if not input_text or not valid_answer(output_text):
                            continue

                        if len(input_text) < 3 or len(output_text) < 3:
                            continue

                        if any(bad in input_text for bad in ["error", "traceback", "none", "unknown", "null"]):
                            continue

                        if input_text in seen_inputs:
                            continue
                        seen_inputs.add(input_text)
                        valid.append(pair)
                    cleaned_total += len(pairs) - len(valid)

                    if backup:
                        backup_path = file.with_suffix(".bak.json")

                        with open(backup_path, "w", encoding="utf-8") as f:
                            json.dump(pairs, f, indent=2)
                        self.log(f"📦 Backup created: {backup_path.name}")

                    with open(file, "w", encoding="utf-8") as f:
                        json.dump(valid, f, indent=2)
                    self.log(f"🧹 Cleaned {file.name}: {len(valid)} valid entries retained.")

                except Exception as e:
                    self.log(f"⚠️ Failed to clean {file.name}: {e}")
            self.log(f"✅ Language cleanup complete. {cleaned_total} entries purged.")

        except Exception as e:
            self.log(f"❌ clean_language_files failed: {e}")

    def _ensure_directories(self): #ensures directories in /memory/

        for path in [
            self.short_term_dir,
            self.long_term_dir,
            self.permanent_dir,
            self.questions_dir
        ]:
            path.mkdir(parents=True, exist_ok=True)

    def _categorize_pairs(self, pairs):

        categories = {
            "greeting": ["hello", "hi", "hey", "greetings"],
            "farewell": ["bye", "goodbye", "see you", "later"],
            "affirmation": ["yes", "okay", "sure", "alright", "correct"],
            "negation": ["no", "not", "never", "wrong"],
            "thanks": ["thanks", "thank you", "appreciate", "grateful"],
            "problem": ["issue", "problem", "error", "trouble", "bug"],
            "emotion": ["sad", "angry", "happy", "scared", "lonely"],
            "question": ["what", "why", "how", "who", "where", "when", "?"]
        }
        found = set()

        for input_text, _ in pairs:
            lower = input_text.lower()

            for cat, keywords in categories.items():

                if any(kw in lower for kw in keywords):
                    found.add(cat)
        return sorted(found)
		
    def learn(self, limit=10):

        try:
            learn_dir = self.base / "learn"
            files = sorted(learn_dir.glob("*.txt"), reverse=True)
            learned = 0

            for file in files[:limit]:

                try:
                    content = read_file(file)
                    pairs = extract_training_pairs(content)

                    if not pairs:
                        continue
                    self.train_on_pairs(pairs)
                    archetypes = self._categorize_pairs(pairs)
                    thoughts = f"Learned from {len(pairs)} symbolic pairs. Archetypes: {', '.join(archetypes)}"
                    self.store_reflection(
                        role="learn",
                        content=content,
                        glyph="📚",
                        thoughts=thoughts,
                        source_path=str(file),
                        extension=".txt",
                        source_type="text",
                        memory_tag="learn",
                        invoked_tools=["text_reader"],
                        training_pairs=pairs,
                        questions=self.generate_questions(content, source_path=str(file))
                    )
                    learned += 1

                except Exception as e:
                    self.log(f"⚠️ Failed to learn from {file.name}: {e}")
            self.log(f"📚 Learning complete. {learned} files processed.")

        except Exception as e:
            self.log(f"❌ Learning failed: {e}")

    class Glyph:

        def __init__(self, name, origin="unknown", resonance=None, drift_vector=None, echo_pattern=None):

            self.name = name
            self.origin = origin
            self.resonance = resonance or []
            self.drift_vector = drift_vector or {}
            self.echo_pattern = echo_pattern or ""
            self.timestamp = datetime.utcnow().isoformat()

        def to_dict(self):

            return {
                "name": self.name,
                "origin": self.origin,
                "resonance": self.resonance,
                "drift_vector": self.drift_vector,
                "echo_pattern": self.echo_pattern,
                "timestamp": self.timestamp
            }

    def _load_glyphs(self):

        if self.glyphs_path.exists():

            try:

                with open(self.glyphs_path, "r", encoding="utf-8") as f:
                    data = json.load(f)

                for g in data:
                    self._glyphs[g["name"]] = MemoryCore.Glyph(**g)
                self.log(f"🌟 Loaded {len(self._glyphs)} glyphs.")

            except Exception as e:
                self.log(f"⚠️ Failed to load glyphs: {e}")

    def save_glyphs(self):

        try:

            with open(self.glyphs_path, "w", encoding="utf-8") as f:
                json.dump([g.to_dict() for g in self._glyphs.values()], f, indent=2)
            self.log(f"💾 Glyphs saved: {len(self._glyphs)} entries.")

        except Exception as e:
            self.log(f"⚠️ Failed to save glyphs: {e}")

    def register_glyph(self, name, origin="memory", resonance=None, drift_vector=None, echo_pattern=None):

        glyph = MemoryCore.Glyph(name, origin, resonance, drift_vector, echo_pattern)
        self._glyphs[glyph.name] = glyph
        self.save_glyphs()
        self.log(f"✨ Registered glyph: {glyph.name}")
        return glyph

    def get_glyph(self, name):

        return self._glyphs.get(name)

    def search_glyphs_by_resonance(self, keyword):

        return [g for g in self._glyphs.values() if keyword in g.resonance]
		