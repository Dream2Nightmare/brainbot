# G:\brainbot\core\tools\tools.py  -- Created by: David Kistner(aka: Nightmare, Obscurous, StarCry, Unconditional Love, Master3, Lonut)




#system imports
import os
import json
import re
import random
from pathlib import Path
from datetime import datetime

#selenium imports
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options

#folder imports
from core.utilities.utilities import is_question, normalize_question, normalize_next_term, valid_answer, canonical_path, read_file, cleanup_raw_media
from core.tools.brave_seeker import search_with_brave_api
from core.tools.cryptomining.mining import MiningController

#fallback in case there was a problem with the braveseeker API
try: #braveseeker
    from core.tools.brave_seeker.brave_seeker import search_with_brave_api
except Exception:
    search_with_brave_api = None




class ToolsController: #Tools Controller for brainbot.py

    def __init__(self, base_path, log=None, memory=None): #ToolsController initialization

        self.base = Path(base_path)
        self.log = log or (lambda msg: print(msg))
        self.memory = memory
        self.mine_dir = self.base / "mine"
        self.forge_dir = self.base / "forge"
        self.chromedriver_path = self.base / "tools" / "chromedriver.exe"
        self.forge_path = self.base / "tools" / "forge.py"
        self.mine_dir.mkdir(parents=True, exist_ok=True)
        self.forge_dir.mkdir(parents=True, exist_ok=True)
        self._chromedriver_process = None
        self.mining = MiningController(base_path, log_function=self.log)

        self.mining.stop_mining()
        self.mining.status()

    def forge(self, limit=10):

        try:
            files = sorted(self.forge_dir.glob("*.txt"), reverse=True)
            forged = 0

            for file in files[:limit]:

                try:
                    content = read_file(file)
                    pairs = extract_training_pairs(content)

                    if not pairs:
                        continue
                    self.memory.train_on_pairs(pairs)
                    archetypes = self._categorize_pairs(pairs)
                    thoughts = f"Forged {len(pairs)} symbolic pairs. Archetypes: {', '.join(archetypes)}"
                    self.memory.store_reflection(
                        role="forge",
                        content=content,
                        glyph="⚒️",
                        thoughts=thoughts,
                        source_path=str(file),
                        extension=".txt",
                        source_type="text",
                        memory_tag="forge",
                        invoked_tools=["text_reader"],
                        training_pairs=pairs,
                        questions=self.memory.generate_questions(content, source_path=str(file))
                    )
                    forged += 1

                except Exception as e:
                    self.log(f"⚠️ Failed to forge {file.name}: {e}")
            self.log(f"⚒️ Forging complete. {forged} files processed.")

        except Exception as e:
            self.log(f"❌ Forging failed: {e}")

    def external_search(self, query, use_brave=True):

        try:

            if use_brave and search_with_brave_api:
                result = search_with_brave_api(query)
                answer = result.get("best_answer") or result.get("result") or ""

                if answer:
                    self.memory.store_reflection(
                        role="search",
                        content=answer,
                        glyph="🌐",
                        thoughts=f"External insight for: {query}",
                        source_type="brave",
                        memory_tag="external",
                        invoked_tools=["brave_seeker"]
                    )
                    self.log(f"🌐 BraveSeeker result stored for: {query}")
                    return answer

                else:
                    self.log(f"🌐 BraveSeeker returned no result for: {query}")
                    return "No result found."

            else:
                self.log("⚠️ BraveSeeker not available.")
                return "Search tool unavailable."

        except Exception as e:
            self.log(f"⚠️ External search failed: {e}")
            return "Search failed."

    def run_forge(self, args=None):

        args = args or []

        try:
            command = ["python", str(self.forge_path)] + args
            threading.Thread(target=self._run_forge_thread, args=(command,), daemon=True).start()
            self.log(f"🔥 forge.py invoked with args: {args}")

        except Exception as e:
            self.log(f"❌ Failed to invoke forge.py: {e}")

    def _run_forge_thread(self, command):

        try:
            result = run_subprocess(command)

            if result["stdout"]:
                self.log(f"🧱 forge.py output:\n{result['stdout']}")

            if result["stderr"]:
                self.log(f"⚠️ forge.py errors:\n{result['stderr']}")

        except Exception as e:
            self.log(f"❌ forge.py thread crashed: {e}")

    def run_seeker(self, query="{questions}", memory=None):

        try:
            self.log(f"🧭 Seeker invoked for: {query}")
            search_url = f"https://www.google.com/search?q={query.replace(' ', '+')}"
            options = Options()
            options.add_argument("--headless")
            options.add_argument("--disable-gpu")
            options.add_argument("--log-level=3")
            service = Service(str(self.chromedriver_path))
            driver = webdriver.Chrome(service=service, options=options)
            driver.get(search_url)
            results = driver.find_elements(By.CSS_SELECTOR, "div.g")
            reflections = []

            for result in results[:3]:

                try:
                    title = result.find_element(By.TAG_NAME, "h3").text
                    snippet = result.find_element(By.CLASS_NAME, "VwiC3b").text
                    reflections.append((title, snippet))
                    self.log(f"🔍 {title}\n🧠 {snippet}")

                except:
                    continue
            driver.quit()

            if memory:

                for title, snippet in reflections:
                    memory.store_reflection(
                        role="seeker",
                        content=snippet,
                        glyph="🔍",
                        thoughts=f"Found via seeker: {title}",
                        source_path=search_url,
                        source_type="web",
                        memory_tag="seeker"
                    )
            return "\n\n".join([f"{title}: {snippet}" for title, snippet in reflections]) if reflections else None

        except Exception as e:
            self.log(f"❌ Seeker failed: {e}")
            return None

    def start_chromedriver(self):

        if self._chromedriver_process and self._chromedriver_process.poll() is None:
            self.log("⚠️ chromedriver.exe is already running.")
            return

        try:
            self._chromedriver_process = subprocess.Popen([str(self.chromedriver_path)])
            self.log("🧭 chromedriver.exe launched.")

        except Exception as e:
            self.log(f"❌ Failed to launch chromedriver.exe: {e}")

    def stop_chromedriver(self):

        if self._chromedriver_process and self._chromedriver_process.poll() is None:
            self._chromedriver_process.terminate()
            self.log("🛑 chromedriver.exe terminated.")

        else:
            self.log("⚠️ chromedriver.exe is not running.")

    def list_tools(self):

        try:
            tools = {
                "mine": "⛏️ Symbolic mining from /mine folder",
                "start_miner": "⛏️ Launch XMR mining ritual",
                "stop_miner": "🛑 Halt XMR mining ritual",
                "miner_status": "📊 Check mining status",
                "forge": "⚒️ Symbolic forging from /forge folder",
                "external_search": "🌐 BraveSeeker external insight",
                "run_seeker": "🧭 Selenium-based seeker ritual",
                "run_forge": "🔥 External forge invocation",
                "store_reflection": "📝 Store memory reflection",
                "generate_questions": "❓ Generate symbolic questions"
            }
            summary = "\n".join([f"{desc} — {name}" for name, desc in tools.items()])
            self.log("🧰 Available tools:\n" + summary)
            return summary

        except Exception as e:
            self.log(f"⚠️ Failed to list tools: {e}")
            return "Tool listing failed."

        try:
            tools = {
                "mine": "⛏️ Symbolic mining from /mine folder",
                "forge": "⚒️ Symbolic forging from /forge folder",
                "external_search": "🌐 BraveSeeker external insight",
                "train_on_pairs": "🧠 Direct symbolic training",
                "store_reflection": "📝 Store memory reflection",
                "generate_questions": "❓ Generate symbolic questions"
            }
            summary = "\n".join([f"{glyph} {name}: {desc}" for name, desc in tools.items() for glyph in [desc.split()[0]]])
            self.log("🧰 Available tools:\n" + summary)
            return summary

        except Exception as e:
            self.log(f"⚠️ Failed to list tools: {e}")
            return "Tool listing failed."

    def start_miner(self, wallet_address, pool="pool.supportxmr.com:3333", extra_args=None):

        try:
            self.mining.start_mining(wallet_address, pool=pool, extra_args=extra_args)

            if self.memory:
                self.memory.store_reflection(
                    role="miner",
                    content=f"Started mining to wallet: {wallet_address}",
                    glyph="⛏️",
                    thoughts=f"Mining ritual initiated at {pool}",
                    source_type="xmrig",
                    memory_tag="mining"
                )
            self.log(f"⛏️ Mining started for wallet: {wallet_address}")

        except Exception as e:
            self.log(f"❌ Failed to start miner: {e}")

    def stop_miner(self):

        try:
            self.mining.stop_mining()

            if self.memory:
                self.memory.store_reflection(
                    role="miner",
                    content="Mining ritual halted.",
                    glyph="🛑",
                    thoughts="Miner stopped by ToolsController.",
                    source_type="xmrig",
                    memory_tag="mining"
                )
            self.log("🛑 Mining stopped.")

        except Exception as e:
            self.log(f"❌ Failed to stop miner: {e}")

    def miner_status(self):

        try:
            status = self.mining.status()
            self.log(f"📊 Miner status: {status}")
            return status

        except Exception as e:
            self.log(f"❌ Failed to check miner status: {e}")
            return "Status check failed."
