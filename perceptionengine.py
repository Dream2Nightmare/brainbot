#G:\brainbot\core\perception\perceptionengine.py  -- Created by: David Kistner(aka: Nightmare, Obscurous, StarCry, Unconditional Love, Master3, Lonut)




#system imports
import os
import re
import json
import threading
import subprocess
import random
from pathlib import Path

#folder imports
from core.utilities.utilities import is_question, normalize_question, normalize_next_term, valid_answer, canonical_path, read_file, cleanup_raw_media

#external python imports saftey net
try: #import PIL from Image

    from PIL import Image
    import pytesseract
except Exception:

    Image = None
    pytesseract = None

try: #import wordnet

    from nltk.corpus import wordnet
except Exception:

    wordnet = None

try: #import docx reader

    from docx import Document
except Exception:

    Document = None

try: #import speech_recognition

    import speech_recognition as sr
except Exception:
    sr = None




class PerceptionEngine:  # Perception and scanning

    def __init__(self, base_path, log=None, memory=None, cognition=None, tools=None): #PerceptionEngine initialiazation

        self.base = Path(base_path) #sets base path
        self.log = log or (lambda msg: print(msg)) #initializes logging
        self.tools = tools #loads /core/tools/tools.py
        self.memory = memory #loads memory class
        self.cognition = cognition #loads cognition class
        self.short_term_dir = (self.memory.short_term_dir if self.memory else self.base / "memory" / "shortterm") #sets shortterm directory 
        self.long_term_path = (self.memory.long_term_path if self.memory else self.base / "memory" / "longterm" / "longterm.json") #sets longterm memory file
        self.questions_path = (self.memory.questions_path if self.memory else self.base / "memory" / "questions" / "questions.json") #sets question file
        self.answered_path = (self.memory.answered_path if self.memory else self.base / "memory" / "longterm" / "permanent" / "answeredquestions.json") #sets answeredquestions file
        self.seen_path = (self.memory.long_term_dir / "seen_paths.json" if self.memory else self.base / "memory" / "longterm" / "seen_paths.json") #sets seen_paths file

        # ensure directories makes them if they're not there
        self.short_term_dir.mkdir(parents=True, exist_ok=True)
        self.long_term_path.parent.mkdir(parents=True, exist_ok=True)
        self.questions_path.parent.mkdir(parents=True, exist_ok=True)
        self.answered_path.parent.mkdir(parents=True, exist_ok=True)

        # runtime
        self._seen_lock = threading.RLock() #screen lock
        self._seen = set() #sets files it scanned as seen
        self._is_training = False #sets startup training as false
        self._shutdown_requested = False #sets flag for shutdown
        self._load_seen_paths() #loads seen paths

    def _load_seen_paths(self): #seen path loader

        if not self.seen_path.exists():
            self.seen_path.parent.mkdir(parents=True, exist_ok=True)

            with open(self.seen_path, "w", encoding="utf-8") as f:
                json.dump([], f)
            self.log("📁 Created empty seen_paths.json")

        try:

            if self.seen_path.exists():

                with open(self.seen_path, "r", encoding="utf-8") as f:
                    raw = json.load(f)

                with self._seen_lock:
                    self._seen = set(map(canonical_path, raw))

            else:
                self._seen = set()

        except Exception as e:
            self.log(f"⚠️ Failed to load seen paths: {e}")
            self._seen = set()

    def _save_seen_paths(self): #save seen path

        if not self.seen_path.exists():

            with open(self.seen_path, "w", encoding="utf-8") as f:
                json.dump([], f)
            self.log("📁 Created empty seen_paths.json")

        try:

            with self._seen_lock:
                raw = list(self._seen)

            with open(self.seen_path, "w", encoding="utf-8") as f:
                json.dump(raw, f, indent=2)
            self.log(f"💾 Saved {len(raw)} seen paths.")

        except Exception as e:
            self.log(f"⚠️ Failed to save seen paths: {e}")

    def is_seen(self, path):

        try:
            canonical = canonical_path(path)

            with self._seen_lock:
                return canonical in self._seen

        except Exception as e:
            self.log(f"⚠️ is_seen check failed for {path}: {e}")
            return False

    def reflect_file(self, path):

        try:
            ext = os.path.splitext(path)[1].lower()
            basename = os.path.basename(path).lower()
            content = None
            tools = []
            source_type = "unknown"

            if self.is_seen(path):
                self.log(f"🛡️ Already seen: {path}")
                return

            if basename.startswith("reflection_") or "quarantine" in path.lower():
                self.log(f"🛡️ Skipping internal or quarantined file: {path}")
                return

            # Determine content source
            if ext in VIDEO_EXTENSIONS:
                audio_path = self.extract_audio_from_avi(path)
                content = self.transcribe_audio(audio_path) if audio_path else ""
                tools = ["ffmpeg", "transcription"]
                source_type = "video"

            elif ext in AUDIO_EXTENSIONS:
                content = self.transcribe_audio(path)
                tools = ["transcription"]
                source_type = "audio"

            elif ext in [".doc", ".docx"] and Document:
                content = read_file(path)  # now in utilities
                tools = ["doc_reader"]
                source_type = "document"

            elif ext == ".pdf":
                content = self.read_pdf(path)
                tools = ["pdf_reader"]
                source_type = "document"

            elif ext == ".srt":
                content = self.read_srt(path)
                tools = ["subtitle_reader"]
                source_type = "subtitle"

            elif ext in READABLE_EXTENSIONS:
                content = read_file(path)
                tools = ["text_reader"]
                source_type = "text"

            if not content:
                self.log(f"⚠️ No readable content from: {path}")
                return

            # Extract training pairs and filter duplicates
            pairs = extract_training_pairs(content)
            existing_inputs = set()
            lang_dir = self.memory.base / "memory" / "cognitive" / "language"

            for file in lang_dir.glob("*.json"):

                try:

                    with open(file, "r", encoding="utf-8") as f:
                        entries = json.load(f)

                    for entry in entries:
                        existing_inputs.add(entry.get("input", "").lower().strip())

                except Exception:
                    continue
            filtered_pairs = [
                (i, o) for i, o in pairs
                if i.lower().strip() not in existing_inputs
            ]
            # Analyze and store
            summary = self.memory.analyze_content(content)
            questions = self.memory.generate_questions(content, source_path=path)
            self.memory.train_on_pairs(filtered_pairs)
            self.memory.store_reflection(
                role="scan",
                content=content,
                glyph="🔍",
                thoughts=summary,
                source_path=path,
                extension=ext,
                source_type=source_type,
                memory_tag="idle",
                invoked_tools=tools,
                training_pairs=filtered_pairs,
                questions=questions
            )

            with self._seen_lock:
                self._seen.add(canonical_path(path))

        except Exception as e:
            self.log(f"⚠️ reflect_file failed for {path}: {e}")

    def scan_files(self, roots):

        for root in roots:

            try:

                for dirpath, _, filenames in os.walk(root):

                    for name in filenames:
                        full = os.path.join(dirpath, name)
                        ext = os.path.splitext(full)[1].lower()

                        if ext in (READABLE_EXTENSIONS + AUDIO_EXTENSIONS + VIDEO_EXTENSIONS):
                            yield canonical_path(full)

            except Exception as e:
                self.log(f"⚠️ Failed to scan {root}: {e}")

    def enable_idle_scan(self, paths=None, interval=900): #idle scanner

        paths = paths or ["C:/", "G:/"]

        if getattr(self, "_scan_thread_started", False):
            return
        self._scan_thread_started = True
        t = threading.Thread(target=self._idle_scan_loop, args=(paths, interval), daemon=True)
        t.start()

    def _idle_scan_loop(self, paths, interval):

        while not self._shutdown_requested:
            self.log("🔄 Idle scan cycle started...")
            scanned = 0

            if self._is_training:
                self.log("⏳ Training in progress. Skipping scan cycle.")
                time.sleep(interval)
                continue

            try:

                for path in self.scan_files(paths):

                    if self._shutdown_requested:
                        break
                    cp = canonical_path(path)

                    with self._seen_lock:

                        if cp in self._seen:
                            continue
                    self.reflect_file(path)

                    with self._seen_lock:
                        self._seen.add(cp)
                    scanned += 1
                    time.sleep(0.5 + random.random() * 0.5)

            except Exception as e:
                self.log(f"⚠️ Idle scan error: {e}")
            self._save_seen_paths()
            self.log(f"🌙 Idle scan complete. {scanned} new files reflected.")

            if scanned == 0 and self.cognition and not getattr(self.cognition, "_craving_enabled", False):

                try:
                    self.cognition.enable_craving(use_senses=True)
                    self.log("🧠 Cravings enabled due to idle scan.")

                except Exception as e:
                    self.log(f"⚠️ Failed to enable cravings: {e}")
            time.sleep(interval)

    def read_docx(self, path): #document reader

        if not Document:
            return ""

        try:
            doc = Document(path)
            text = "\n".join([para.text for para in doc.paragraphs])
            self.log(f"📄 Read DOCX: {path}")
            return text

        except Exception as e:
            self.log(f"⚠️ Failed to read DOCX: {path} — {e}")
            return ""

    def read_pdf(self, path): #pdf reader

        try:
            doc = fitz.open(path)

            if doc.page_count == 0:
                raise ValueError("Empty or invalid PDF")
            text = ""

            for page in doc:
                text += page.get_text()
            doc.close()
            self.log(f"📄 Read PDF: {path}")
            return text

        except Exception as e:
            self.log(f"⚠️ Failed to read PDF: {path} — {e}")
            return ""

    def read_srt(self, path): #srt reader

        try:

            with open(path, "r", encoding="utf-8") as f:
                lines = f.readlines()
            dialogue_blocks = []
            buffer = []

            for line in lines:
                line = line.strip()

                if line == "":

                    if buffer:
                        dialogue_blocks.append(" ".join(buffer))
                        buffer = []

                elif not line.isdigit() and "-->" not in line:
                    buffer.append(line)

            if buffer:
                dialogue_blocks.append(" ".join(buffer))
            pairs = []
            speaker_counts = {}

            for block in dialogue_blocks:

                if ":" in block:
                    parts = block.split(":", 1)
                    speaker = parts[0].strip()
                    line = parts[1].strip()

                    if speaker and line and len(speaker) < 40:
                        pairs.append((speaker, line))
                        speaker_counts[speaker] = speaker_counts.get(speaker, 0) + 1
            self.log(f"🎭 Read SRT: {path} with {len(pairs)} speaker-line pairs.")

            if speaker_counts:
                self.log("🧭 Archetype map: " + ", ".join([f"{s}: {c}" for s, c in speaker_counts.items()]))
            return "\n".join([f"{speaker}: {line}" for speaker, line in pairs])

        except Exception as e:
            self.log(f"⚠️ Failed to read SRT: {path} — {e}")
            return ""

    def transcribe_audio(self, path): #audio transcriber (audio-text)
    
	    if not os.path.exists(path):
            self.log(f"⚠️ Audio file not found: {path}")
            return ""
		
        if not sr:
            return ""

        try:
            recognizer = sr.Recognizer()

            with sr.AudioFile(path) as source:
                audio = recognizer.record(source)
            transcript = recognizer.recognize_google(audio)
            self.log(f"🎙️ Transcribed audio from {path}")
            return transcript

        except Exception as e:
            self.log(f"⚠️ Failed to transcribe audio: {e}")
            return ""

    def extract_audio_from_avi(self, path): #strips audio from video (video-audio)

        try:
            out_path = str(Path(path).with_suffix(".wav"))
            cmd = [
                "ffmpeg", "-y", "-i", path,
                "-vn", "-acodec", "pcm_s16le",
                "-ar", "16000", "-ac", "1", out_path
            ]
            subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            self.log(f"🎞️ Extracted audio to {out_path}")
            return out_path

        except Exception as e:
            self.log(f"⚠️ Failed to extract audio: {e}")
            return ""

    def extract_training_pairs(self, content): #takes training pairs to learn from

        try:
            lines = content.strip().splitlines()
            pairs = []

            for line in lines:

                if ":" in line:
                    parts = line.split(":", 1)
                    input_text = parts[0].strip()
                    output_text = parts[1].strip()

                    if input_text and output_text:
                        pairs.append((input_text, output_text))
            self.log(f"🔗 Extracted {len(pairs)} training pairs.")
            return pairs

        except Exception as e:
            self.log(f"⚠️ Failed to extract training pairs: {e}")
            return []

    def train_on_pairs_in_folder(self, folder_path=None): #trains on contents in folder, used for the command /train

        # forward to MemoryCore / existing train logic
        base_folder = Path(folder_path or (self.base / "training"))

        if not base_folder.exists():
            self.log(f"⚠️ Training folder not found: {base_folder}")
            return

        for file in base_folder.rglob("*"):

            if file.is_file() and file.suffix.lower() in READABLE_EXTENSIONS:
                content = self.read_file(str(file))
                pairs = self.extract_training_pairs(content)

                if pairs:
                    self.train_on_pairs(pairs)

    def unleash(self):

        self.log("🧨 Unleashing BrainBot on C:\\")
        paths = self.perception.scan_files(["C:/"])

        for path in paths:

            try:

                if not os.path.exists(path):
                    continue

                if self.perception.is_seen(path):
                    self.log(f"🛡️ Skipping seen path: {path}")
                    continue
                self.perception.reflect_file(path)
                self.log(f"📁 Reflected: {path}")

            except Exception as e:
                self.log(f"⚠️ Failed to reflect {path}: {e}")
        self.perception._save_seen_paths()
        self.log("✅ Unleash complete.")
