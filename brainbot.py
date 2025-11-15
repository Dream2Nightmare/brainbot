#G:\brainbot\core\brainbot.py  -- Created by: David Kistner(aka: Nightmare, Obscurous, StarCry, Unconditional Love, Master3)




#system imports
import os
import re
import json
import fitz
import subprocess
import threading
import time
import random
import difflib
from datetime import datetime
from pathlib import Path

#imports from folder
from core.tools.tools import ToolsController
from core.memory.memorycore import MemoryCore
from core.perception.perceptionengine import PerceptionEngine
from core.cognition.cognitionunit import CognitionUnit
from core.senses.senses import SensesController
from core.utilities.utilities import is_question, normalize_question, normalize_next_term, valid_answer, canonical_path, read_file, cleanup_raw_media
#file extensions
READABLE_EXTENSIONS = [".txt", ".md", ".json", ".py", ".html", ".xml", ".pdf", ".doc", ".docx", ".srt", ".tmp"] #readable file extensions
AUDIO_EXTENSIONS = [".mp3", ".wav"] #readable audio extensions
VIDEO_EXTENSIONS = [".wmv", ".avi", ".mp4", ".mpg", ".mpeg"] #readable video extensions
MAX_LONGTERM_MB = 500  #max longterm.json file size in megabytes




class BrainBot: #controller of all

    def __init__(self, base_path="G:/brainbot/core", log=None, chat=None, tools=None):

        self._started = False
        self.base = Path(base_path)
        self.log = log or (lambda msg: print(msg))
        self.chat = chat or (lambda msg: None)
        self.tools = ToolsController(base_path, log=self.log, memory=self.memory)

        # Create components
        self.memory = MemoryCore(self.base, self.log)
        self.cognition = CognitionUnit(self.base, self.log, memory=self.memory, perception=None)
        self.perception = PerceptionEngine(self.base, self.log, memory=self.memory, cognition=self.cognition, tools=self.tools)

        # Wire circular references
        self.cognition.perception = self.perception
        self.cognition.memory = self.memory

        # Load cognition adapters
        self.cognition.start()
        

        # Begin unified startup
        self.startup(scan_on_load=True, enable_craving=True, use_senses=True)

        # Runtime flags
        self.next_scan_prompt_time = None
        self.short_term_dir = self.memory.short_term_dir
        self.awaiting_permission = False
        self.permission_granted = False
        self._memory_verified = False
        self._shutdown_requested = False

    def startup(self, scan_on_load=False, enable_craving=False, use_senses=False):  # unified startup ritual

        if self._started:
            self.log("⚠️ BrainBot already started. Skipping duplicate startup.")
            return
        self._started = True
        self.log("🫡 BrainBot awakening...")
        # Verify memory files and initialize permission flags
        self.verify_memory_files()
        self.awaiting_permission = False
        self.permission_granted = True
        # Inject symbolic links into answered questions
        self.memory.inject_symbolic_links()
        # Enable idle scan across drives
        self.perception.enable_idle_scan(paths=["G:/", "C:/"], interval=900)

        # Optional craving logic
        if enable_craving:
            self.cognition.enable_craving(use_senses=use_senses)

        # Optional initial scan
        if scan_on_load:
            threading.Thread(target=self._initial_scan, daemon=True).start()

        # Begin recursive inquiry
        threading.Thread(target=self.cognition.begin_recursive_inquiry, daemon=True).start()

    def _initial_scan(self): #initial scan of memory

        self.log("🌤️ Initial scan started...")
        scanned = 0
        roots = ["G:/"]

        for path in self.perception.scan_files(roots):

            if self.perception.is_seen(path):
                continue
            self.perception.reflect_file(path)
            scanned += 1
            time.sleep(0.2)
        self.perception._save_seen_paths()
        self.log(f"🌤️ Initial scan complete. {scanned} new files reflected.")

    def respond(self, text):  # responder to desktop

        raw_text = text.strip()

        if raw_text == "/shutdown":
            self.shutdown()
            return "Shutting down..."

        elif raw_text.startswith("/mine"):
            parts = raw_text.split()
            wallet = parts[1] if len(parts) > 1 else "YOUR_DEFAULT_WALLET"
            self.tools.start_miner(wallet_address=wallet)
            return f"⛏️ Mining started for wallet: {wallet}"

        elif raw_text == "/stopminer":
            self.tools.stop_miner()
            return "🛑 Mining stopped."

        elif raw_text == "/minestatus":
            return self.tools.miner_status()

        elif raw_text == "/learn":
            self.memory.learn(limit=10)
            return "📚 Learning complete."

        elif raw_text == "/forge":
            self.tools.forge(limit=10)
            return "⚒️ Forging complete."
        response = self.cognition.respond(text)

        try:
            self.memory.train_on_pairs([(text, response)])

        except Exception:
            self.log("⚠️ Failed to train on runtime pair.")
        return response

    def train_on_pairs_in_folder(self, folder_path=None): #/train command

        folder_path = folder_path or str(self.base / "training")
        all_pairs = []

        for dirpath, _, filenames in os.walk(folder_path):

            for filename in filenames:
                full_path = os.path.join(dirpath, filename)

                try:

                    with open(full_path, "r", encoding="utf-8") as f:
                        content = f.read()
                    pairs = self.perception.extract_training_pairs(content)
                    all_pairs.extend(pairs)

                except Exception as e:
                    self.log(f"⚠️ Failed to read {full_path}: {e}")
        self.memory.train_on_pairs(all_pairs)
        self.log(f"📚 Training finished for folder: {folder_path}")
        self.chat("✅ Training complete.")

    def get_status(self): #/status command

        self.log("📊 Gathering BrainBot status...")
        self.verify_memory_files()

        try:
            longterm_size = (os.path.getsize(self.memory.long_term_path) / (1024 ** 2)) if self.memory.long_term_path.exists() else 0

        except Exception:
            longterm_size = 0
        seen_count = len(self.perception._seen)
        shortterm_count = len(list(self.memory.short_term_dir.glob("reflection_*.json"))) if self.memory.short_term_dir.exists() else 0
        last_spoke = self.cognition._last_spoke.strftime("%Y-%m-%d %H:%M:%S") if hasattr(self.cognition, "_last_spoke") else "unknown"
        craving = "enabled" if self.cognition._craving_enabled else "disabled"

        try:
            last_inquiry = "unknown"

            if self.memory.last_inquiry_path.exists():

                with open(self.memory.last_inquiry_path, "r", encoding="utf-8") as f:
                    last_inquiry = json.load(f).get("last_question", "unknown")

        except Exception:
            last_inquiry = "unknown"
        status = [
            f"🫡 Reflections in short-term: {shortterm_count}",
            f"📦 Long-term memory size: {longterm_size:.2f} MB",
            f"📂 Files scanned: {seen_count}",
            f"🕰️ Last spoke: {last_spoke}",
            f"🔁 Craving: {craving}",
            f"🌙 Idle scan: always running",
            f"❓ Last inquiry: {last_inquiry}"
        ]
        recent = self.memory.summarize_recent_reflections(limit=3) if hasattr(self.memory, 'summarize_recent_reflections') else []
        status.extend(["🫡 Recent reflections:"] + recent)
        dreams = self.memory.list_dream_summaries(limit=2)
        status.extend(["🌙 Recent dreams:"] + dreams)
        return status

    def dream(self): #/dream command

        self.memory.dream()

    def verify_memory_files(self, force=False): #memory verifier

        if getattr(self, "_memory_verified", False) and not force:
            return
        self.log("🔍 Verifying memory integrity...")
        verified = 0
        quarantined = 0

        def check_json_file(path: Path):

            nonlocal verified, quarantined

            try:

                with open(path, "r", encoding="utf-8") as f:
                    json.load(f)
                self.log(f"✅ Verified: {path.name}")
                verified += 1

            except Exception as e:
                self.log(f"⚠️ Corrupted file: {path.name} — {e}")
                quarantine_dir = path.parent / "quarantine"
                quarantine_dir.mkdir(exist_ok=True)
                quarantine_path = quarantine_dir / path.name

                try:
                    path.rename(quarantine_path)

                except Exception:
                    pass

                try:

                    with open(path, "w", encoding="utf-8") as f:
                        json.dump([], f, indent=2)
                    self.log(f"🛡️ Quarantined and replaced: {path.name}")

                except Exception as ee:
                    self.log(f"⚠️ Failed to replace corrupted file {path.name}: {ee}")
                quarantined += 1
        # check known folders
        longterm_dir = self.memory.long_term_dir

        if longterm_dir.exists():

            for file in longterm_dir.glob("*.json"):
                check_json_file(file)
        language_dir = self.base / "memory" / "cognitive" / "language"

        if language_dir.exists():

            for file in language_dir.glob("*.json"):
                check_json_file(file)

        else:
            self.log("⚠️ language_dir does not exist.")
        self.log(f"🫡 Memory check complete: {verified} verified, {quarantined} quarantined.")
        self._memory_verified = True

    def shutdown(self): #/shutdown command

        self.log("🛑 Shutdown sequence initiated...")
        self._shutdown_requested = True
        self.perception._shutdown_requested = True

        # save memories
        try:
            self.memory.dream()

        except Exception:
            pass
        self.chat("🌌 Dream complete. All memory saved permanently.\nI'm sad to say goodbye, but I'll see you again!\nShutting down now...")
        self.log("🫡 BrainBot shutdown complete.")

        try:
            os._exit(0)

        except Exception:
            pass

    def unleash(self, paths=["C:/"], throttle=0.2): #/unleash command

        if self.cognition:
            self.cognition.unleash(paths=paths, throttle=throttle)
