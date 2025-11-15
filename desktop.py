# G:\brainbot\desktop.py  -- Created by: David Kistner(aka: Nightmare, Obscurous, StarCry, Unconditional Love, Master3, Lonut)




#system imports
import sys
import time
import threading
from datetime import datetime
from pathlib import Path
from PyQt5.QtCore import QTimer
from PyQt5.QtWidgets import QApplication, QWidget, QTextEdit, QLineEdit, QLabel, QMenuBar, QMenu, QAction
from PyQt5.QtGui import QPixmap
#local folder imports
from core.brainbot import BrainBot
from core.responder.responder import ResponderEngine
from core.utilities.utilities import is_question, normalize_question, normalize_next_term, valid_answer, canonical_path, read_file, cleanup_raw_media
from core.senses.senses import SensesController
from core.tools.tools import ToolsController
from core.tools.pythonforge.forge import generate_function





BASE_PATH = Path("G:/brainbot/core") #sets base path




class DesktopInterface(QWidget): #desktop interface with commands

    def __init__(self):

        super().__init__()
        print("🧠 Initializing DesktopInterface with Tools + BrainBot...")
        self.setWindowTitle("BrainBot Interface")
        self.setGeometry(100, 100, 800, 600)

        # Menu layout
        self.menu_bar = QMenuBar(self)
        self.menu_bar.setGeometry(0, 0, 800, 25)
        self.menu_bar.setStyleSheet("background-color: black; color: white; font-size: 13px;")

		# Rituals Menu
        rituals_menu = QMenu("🧠 Rituals", self)
        rituals_menu.addAction(QAction("📚 Learn", self, triggered=lambda: self.run_command("/learn")))
        rituals_menu.addAction(QAction("⚒️ Forge", self, triggered=lambda: self.run_command("/forge")))
        rituals_menu.addAction(QAction("🌌 Dream", self, triggered=lambda: self.run_command("/dream")))

        # Mining Menu
        mining_menu = QMenu("⛏️ Mining", self)
        mining_menu.addAction(QAction("Start Miner", self, triggered=self.prompt_wallet))
        mining_menu.addAction(QAction("Stop Miner", self, triggered=lambda: self.run_command("/stopminer")))
        mining_menu.addAction(QAction("Miner Status", self, triggered=lambda: self.run_command("/minestatus")))

        # System Menu
        system_menu = QMenu("🖥️ System", self)
        system_menu.addAction(QAction("Scan System", self, triggered=lambda: self.run_command("/scansystem")))
        system_menu.addAction(QAction("Shutdown", self, triggered=lambda: self.run_command("/shutdown")))

        # Add Menus
        self.menu_bar.addMenu(rituals_menu)
        self.menu_bar.addMenu(mining_menu)
        self.menu_bar.addMenu(system_menu)

        # Background
        self.bg_label = QLabel(self)
        bg_path = canonical_path("G:/brainbot/gui/background.png")
        pixmap = QPixmap(bg_path)

        if not pixmap.isNull():
            self.bg_label.setPixmap(pixmap)
            self.bg_label.setScaledContents(True)
            self.bg_label.lower()
        else:
            print("⚠️ Failed to load background image.")

        # Chat window
        self.chat_window = QTextEdit(self)
        self.chat_window.setReadOnly(True)
        self.chat_window.setGeometry(78, 90, 650, 350)
        self.chat_window.setStyleSheet("""
            background-color: rgba(0, 0, 0, 160); 
            color: white; 
            font-size: 14px;
            border-radius: 10px;
            padding: 8px;
        """)

        # Log window
        self.log_window = QTextEdit(self)
        self.log_window.setReadOnly(True)
        self.log_window.setGeometry(458, 100, 275, 200)
        self.log_window.setStyleSheet("""
            background-color: rgba(0, 0, 0, 140); 
            color: orange; 
            font-size: 12px;
            border-radius: 10px;
            padding: 6px;
        """)

        # Input field
        self.input_field = QLineEdit(self)
        self.input_field.setGeometry(78, 450, 650, 60)
        self.input_field.setStyleSheet("""
            background-color: rgba(0, 0, 0, 200);
            color: cyan;
            font-size: 14px;
            border-radius: 8px;
            padding: 6px;
        """)
        self.input_field.returnPressed.connect(self.handle_input)

        # Initialize modules
        self.tools = ToolsController(base_path=str(BASE_PATH), log_function=self.log)
        self.brain = BrainBot(base_path=str(BASE_PATH), log=self.log, chat=self.chat, tools=self.tools)
        self.senses = SensesController(base_path=str(BASE_PATH), memory=self.brain, log_function=self.log, chat_function=self.chat)
        self.brain.senses = self.senses
        self.bot_loaded = False
        self.tools_loaded = False
        self.voice_enabled = False
        self.voice_profile_loaded = False
        print("✅ DesktopInterface initialized with Tools + BrainBot.")

    def log(self, message):

        timestamp = datetime.utcnow().strftime("%H:%M:%S")
        formatted = f"[{timestamp}] {message}"
        QTimer.singleShot(0, lambda: self.log_window.append(formatted))

    def chat(self, message):

        QTimer.singleShot(0, lambda: self.chat_window.append(f"<b>BrainBot:</b> {message}"))

    def handle_input(self):

        text = self.input_field.text().strip()
        self.input_field.clear()

        if not text:
            return
        text_lower = text.lower()
        self.chat_window.append(f"<span style='color: lightgreen'><b>You:</b> {text}</span>")
        self.log(f"User input received: {text}")

        if getattr(self, "voice_enabled", False):
            self.senses.audio.synthesize_speech(response)

        if text.startswith("/"):
            self.handle_command(text_lower)

        else:
            response = self.brain.cognition.respond(text)
            self.chat(response)

            if self.voice_enabled and self.voice_profile_loaded:
                self.senses.audio.synthesize_speech(response)

    def handle_command(self, text_lower):

        if text_lower == "/load bot":

            if self.bot_loaded:
                self.chat("⚠️ BrainBot is already loaded.")

            else:
                self.chat("🫡 Summoning BrainBot and starting with default scans.")

                def load_bot():
                    self.brain.startup(scan_on_load=True, enable_craving=False, use_senses=False)
                threading.Thread(target=load_bot, daemon=True).start()
                self.bot_loaded = True

        elif text_lower == "/status":
            self.chat("🔍 Running memory integrity check before status...")
            self.brain.verify_memory_files()
            status_lines = self.brain.get_status()
            timestamp = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
            status_html = "<br>".join(status_lines)
            self.chat_window.append(f"<b>📊 BrainBot Status:</b><br>{status_html}")
            self.log("📊 Status report displayed.")

        elif text_lower == "/dream":
            self.brain.memory.dream()
            self.chat("🌌 Dream ritual complete. Reflections moved to long-term.")

        elif text_lower.startswith("/forge"):
            parts = text_lower.split(" ", 1)[-1].split(":", 1)

            if len(parts) == 2:
                name, purpose = parts
                success = generate_function(name.strip(), purpose.strip())
                self.chat("🛠️ Forge complete." if success else "⚠️ Forge failed.")

            else:
                self.chat("⚠️ Use format: /forge name:purpose")

        elif text_lower == "/tools":
            title = self.tools.run_seeker()
            self.chat_window.append(f"<b>🧰 Tools:</b> {title or '(No title returned)'}")

        elif text_lower.startswith("/mine"):
            wallet = text_lower.split(" ", 1)[-1].strip()
            self.tools.mining.start_mining(wallet_address=wallet)
            self.chat(f"⛏️ Mining started for wallet: {wallet}")

        elif text_lower == "/scansystem":
            self.chat("🔍 Beginning full system scan...")
            threading.Thread(target=self.run_full_scan, daemon=True).start()

        elif text_lower == "/sensescreen":

            if hasattr(self, "senses"):
                result = self.senses.sense_screen()
                text = result.get("data", {}).get("text", "")
                self.chat(f"🖥️ Screen OCR: {text}")

            else:
                self.chat("⚠️ Senses module is not enabled.")

        elif text_lower.startswith("/get voice"):
            path = text_lower.split(" ", 2)[-1].strip().strip('"')
            success = self.senses.audio.load_voice_profile(path)
            self.voice_profile_loaded = success
            self.chat("🎙️ Voice profile loaded." if success else "⚠️ Failed to load voice profile.")

        elif text_lower == "/allow voice":
            self.voice_enabled = True
            self.chat("🔊 Voice output enabled.")

        elif text_lower == "/text only":
            self.voice_enabled = False
            self.chat("📝 Text-only mode enabled.")

        elif text_lower == "/train":
            QTimer.singleShot(0, lambda: self.chat("🔥 Beginning training ritual from /core/training/ ..."))

            def train_and_dream():
                self.brain.train_on_pairs_in_folder()
                self.brain.dream()
                self.chat("🌌 Training complete. Dream ritual moved reflections to long-term.")
            threading.Thread(target=train_and_dream, daemon=True).start()

        elif text_lower == "/trainstatus":
            count = len(list(self.brain.short_term_dir.glob("reflection_*.json")))
            self.chat(f"🔥 Training reflections stored: {count}")

        elif text_lower == "/unleash":
            self.brain.unleash(paths=["C:/"], throttle=0.2)
            self.chat("🧨 I have been unleashed... scanning C:")

        elif text_lower == "/shutdown":
            self.chat("🛑 Shutting down BrainBot...")
            self.brain.shutdown()
            QApplication.quit()

        else:
            self.chat(f"⚠️ Unknown command: {text_lower}")

    def run_full_scan(self):

        for path in self.brain.perception.scan_files(["C:/", "G:/"]):

            if self.brain.perception.is_seen(path):
                continue
            self.brain.perception.reflect_file(path)
            time.sleep(0.2)
        self.brain.perception._save_seen_paths()
        self.chat("✅ System scan complete. Reflections stored.")

    def resizeEvent(self, event):

        self.bg_label.resize(self.size())
        super().resizeEvent(event)

    def run_command(self, command):
        
        self.chat(f"<span style='color: cyan'><b>Command:</b> {command}</span>")
        response = self.brain.respond(command)
        self.chat(response)

    def prompt_wallet(self):

        self.chat("🪙 Please enter your wallet address in the input field and press Enter.")
        self.input_field.setText("/startminer ")
        self.input_field.setFocus()


if __name__ == "__main__":

    print("🚀 Desktop interface with slight BrainBot functions...")
    app = QApplication(sys.argv)
    interface = DesktopInterface()
    interface.show()
    print("🎬 Interface should now be visible.")
    sys.exit(app.exec_())
