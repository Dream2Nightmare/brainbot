# G:\brainbot\core\senses\senses.py     -- Created by: David Kistner(aka: Nightmare, Obscurous, StarCry, Unconditional Love, Master3, Lonut)




#system imports
from pathlib import Path
from datetime import datetime

#local folder imports
from .video.video_sense import VideoController
from .audio.audio_sense import AudioController
from core.utilities.utilities import is_question, normalize_question, normalize_next_term, valid_answer, canonical_path, read_file, cleanup_raw_media





class SensesController: #Audio, Video, Interperter, Screen Sense
 
    def __init__(self, base_path, memory=None, log_function=None, chat_function=None):

        self.log = log_function or (lambda msg: print(msg))
        self.base_path = Path(base_path)
        self.audio = AudioController(log_function=self.log)
        self.video = VideoController(base_path=self.base_path, log_function=self.log)
        self.memory = memory
        self.chat = chat_function

    def sense_all(self): #sense all

        self.sense_screen()
        self.sense_camera_image()
        self.sense_camera_video()
        self.sense_audio()

    def _store(self, modality, data): #store image/video: path: etc.

        if not data or not isinstance(data, dict):
            self.log(f"⚠️ Invalid data for modality: {modality}")
            return None
        packet = {
            "timestamp": datetime.utcnow().isoformat(),
            "modality": modality,
            "data": data
        }

        if self.memory:

            try:
                self.memory.store_reflection(
                    role=modality,
                    content=data.get("text", str(data)),
                    glyph=self._glyph_for(modality),
                    thoughts=f"Sensed {modality} input",
                    source_type=modality
                )

            except Exception as e:
                self.log(f"⚠️ Failed to store reflection: {e}")
        return packet

    def _glyph_for(self, modality): #assign glyph

        return {
            "audio": "🎙️",
            "camera_image": "📸",
            "camera_video": "🎥",
            "screen": "🖥️",
            "text": "📝"
        }.get(modality, "🔍")

    def sense_screen(self, ocr=True): #sense screen

        self.log("🖥️ Sensing screen...")
        result = self.video.record_screen(ocr=ocr)
        return self._store("screen", result)

    def sense_camera_image(self, save_path=None): #camera senses, take image

        self.log("📸 Sensing webcam image...")
        result = self.video.capture_webcam_image(save_path=save_path)
        return self._store("camera_image", result)

    def sense_camera_video(self, duration=10, save_path=None): #camera senses, take video

        save_path = save_path or self.base_path / "memory" / "video"
        self.log(f"🎥 Sensing webcam video ({duration}s)...")
        result = self.video.capture_webcam_video(duration=duration, save_path=str(save_path))
        return self._store("camera_video", result)

    def sense_audio(self, timeout=5, phrase_time_limit=10): #audio sense and transcribe

        self.log("🎙️ Sensing audio...")

        try:
            result = self.audio.listen_and_transcribe(timeout=timeout, phrase_time_limit=phrase_time_limit)
            return self._store("audio", result)

        except Exception as e:
            self.log(f"⚠️ Audio sensing failed: {e}")
            return None

    def interpret(self, source="text", content=None): #interpret audio/screen text

        if source == "audio":
            result = self.audio.sense_audio()
            return result.get("data", {}).get("text", "") if result else ""

        elif source == "video":
            result = self.video.sense_screen()
            return result.get("data", {}).get("text", "") if result else ""

        elif source == "text" and content:
            packet = {
                "timestamp": datetime.utcnow().isoformat(),
                "modality": "text",
                "data": {"text": content}
            }

            if self.memory:
                self.memory.store_reflection(
                    role="text",
                    content=content,
                    glyph="📝",
                    thoughts="Text interpretation",
                    source_type="text"
                )
            return content

        else:
            self.log("⚠️ Unknown input source or missing content.")
            return ""

    def stream_senses(self, interval=30):

        def stream():

            self.log("🌌 Sensory stream initiated...")

            while True:

                try:
                    self.video.sense_screen()
                    self.video.sense_camera_image()
                    self.video.sense_camera_video()
                    self.audio.sense_audio()
                    cleanup_raw_media(self.base_path / "memory" / "video", log=self.log)
                    time.sleep(interval)

                except Exception as e:
                    self.log(f"❌ Sensory stream error: {e}")
                    time.sleep(interval)
        threading.Thread(target=stream, daemon=True).start()
