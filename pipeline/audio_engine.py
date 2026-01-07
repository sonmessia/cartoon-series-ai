"""
Audio Engine - Manages voice-over, music, and sound effects generation.
Handles ElevenLabs for voices, Suno for music, and SFX libraries.
"""

from pathlib import Path

import yaml

from pipeline.models import Dialogue, GeneratedAsset, Mood, Scene


class AudioEngine:
    """
    Manages voice-over, music, and sound effects generation.

    This engine:
    - Generates voice-overs using ElevenLabs
    - Generates background music using Suno AI
    - Manages sound effects library
    - Mixes audio tracks
    - Handles emotion detection for voices
    """

    def __init__(self, config: dict[str, any]):
        """
        Initialize the Audio Engine.

        Args:
            config: Configuration dictionary
        """
        self.config = config
        self.api_keys = config.get("api_keys", {})

        # Load audio configuration
        audio_config_path = "config/audio_config.yaml"
        with open(audio_config_path) as f:
            self.audio_config = yaml.safe_load(f)

        # Initialize clients
        self.elevenlabs = ElevenLabsClient(
            self.api_keys.get("elevenlabs"), self.audio_config["voice_settings"]["elevenlabs"]
        )

        self.suno = SunoClient(self.api_keys.get("suno"))

        # Build voice mapping from character profiles
        self.voice_map = self._build_voice_map()

        # Storage paths
        self.assets_path = Path(config.get("storage_paths", {}).get("assets_path", "./assets"))
        self.audio_path = self.assets_path / "audio"
        self.audio_path.mkdir(parents=True, exist_ok=True)

    def generate_episode_audio(self, scenes: list[Scene]) -> dict[str, list[GeneratedAsset]]:
        """
        Generate all audio for an episode.

        Args:
            scenes: List of Scene objects

        Returns:
            Dictionary with 'voice_overs', 'music', and 'sfx' lists
        """
        # Generate voice-overs
        voice_overs = self._generate_voice_overs(scenes)

        # Generate background music
        background_music = self._generate_background_music(scenes)

        # Generate sound effects
        sound_effects = self._generate_sound_effects(scenes)

        return {
            "voice_overs": voice_overs,
            "background_music": background_music,
            "sound_effects": sound_effects,
        }

    def _build_voice_map(self) -> dict[str, str]:
        """
        Build mapping of character IDs to voice IDs.

        Returns:
            Dictionary mapping character_id -> voice_id
        """
        voice_map = {}

        with open("config/character_profiles.yaml") as f:
            chars = yaml.safe_load(f)["characters"]

        for char in chars:
            voice_map[char["id"]] = char["voice"]["elevenlabs_id"]

        return voice_map

    def _generate_voice_overs(self, scenes: list[Scene]) -> list[GeneratedAsset]:
        """
        Generate voice-over files for all dialogue.

        Args:
            scenes: List of Scene objects

        Returns:
            List of GeneratedAsset objects
        """
        voice_overs = []

        for scene in scenes:
            for dialogue in scene.dialogue:
                char_id = dialogue.character
                text = dialogue.text
                emotion = dialogue.emotion

                # Get voice ID for character
                voice_id = self.voice_map.get(char_id, "default")

                # Detect emotion from context if not provided
                if not emotion:
                    emotion = self._detect_emotion(dialogue, scene)

                # Generate audio
                audio_url = self.elevenlabs.generate(text=text, voice_id=voice_id, emotion=emotion)

                # Create asset
                asset = GeneratedAsset(
                    asset_type="audio",
                    url=audio_url,
                    prompt=text,
                    generation_params={
                        "voice_id": voice_id,
                        "emotion": emotion,
                        "character_id": char_id,
                    },
                    quality_score=0.0,
                    passed_qc=False,
                    generation_attempts=1,
                    metadata={
                        "scene_number": scene.number,
                        "type": "voice_over",
                        "character": char_id,
                    },
                )

                voice_overs.append(asset)

        return voice_overs

    def _detect_emotion(self, dialogue: Dialogue, scene: Scene) -> str:
        """
        Detect appropriate emotion for voice generation.

        Args:
            dialogue: Dialogue object
            scene: Scene object

        Returns:
            Emotion string
        """
        # Start with scene mood
        mood = scene.mood.value if isinstance(scene.mood, Mood) else scene.mood

        # Check dialogue text for emotional keywords
        text = dialogue.text.lower()

        emotion_keywords = {
            "excited": ["!", "wow", "yay", "awesome", "amazing", "hooray"],
            "sad": ["...", "oh no", "sad", "miss", "cry", "upset"],
            "thinking": ["hmm", "maybe", "think", "wonder", "ponder"],
            "worried": ["what if", "concerned", "worried", "afraid", "scared"],
            "surprised": ["what", "really", "surprise", "shocked", "unbelievable"],
        }

        for emotion, keywords in emotion_keywords.items():
            if any(keyword in text for keyword in keywords):
                return emotion

        # Default to scene mood
        mood_to_emotion = {
            "happy": "happy",
            "sad": "sad",
            "excited": "excited",
            "thinking": "thinking",
            "worried": "worried",
            "surprised": "surprised",
            "tense": "worried",
            "calm": "happy",
        }

        return mood_to_emotion.get(mood, "neutral")

    def _generate_background_music(self, scenes: list[Scene]) -> list[GeneratedAsset]:
        """
        Generate or retrieve background music for each mood.

        Args:
            scenes: List of Scene objects

        Returns:
            List of GeneratedAsset objects
        """
        # Get unique moods
        moods = set()
        for scene in scenes:
            mood_val = scene.mood.value if isinstance(scene.mood, Mood) else scene.mood
            moods.add(mood_val)

        music_tracks = []

        for mood in moods:
            # Check if music already exists in library
            existing = self._get_music_from_library(mood)
            if existing:
                music_tracks.append(existing)
                continue

            # Generate new track
            track = self.suno.generate(
                prompt=self._get_music_prompt(mood),
                duration=30,  # Loopable segments
                style="children's cartoon",
            )

            # Create asset
            asset = GeneratedAsset(
                asset_type="audio",
                url=track,
                prompt=self._get_music_prompt(mood),
                generation_params={"duration": 30, "style": "children's cartoon", "mood": mood},
                quality_score=0.0,
                passed_qc=False,
                generation_attempts=1,
                metadata={"type": "background_music", "mood": mood},
            )

            music_tracks.append(asset)

            # Save to library
            self._save_to_library(mood, track)

        return music_tracks

    def _get_music_prompt(self, mood: str) -> str:
        """
        Get music generation prompt for mood.

        Args:
            mood: Mood string

        Returns:
            Music generation prompt
        """
        prompts = self.audio_config["music_library"]

        mood_prompts = {
            "happy": prompts["happy"]["prompt"],
            "sad": prompts["sad"]["prompt"],
            "tense": prompts["tense"]["prompt"],
            "excited": prompts["excited"]["prompt"],
            "thinking": prompts["thinking"]["prompt"],
            "calm": prompts["calm"]["prompt"],
            "worried": prompts["tense"]["prompt"],  # Use tense for worried
            "surprised": prompts["excited"]["prompt"],  # Use excited for surprised
        }

        return mood_prompts.get(mood, prompts["happy"]["prompt"])

    def _get_music_from_library(self, mood: str) -> GeneratedAsset | None:
        """
        Check if music already exists in library.

        Args:
            mood: Mood string

        Returns:
            Existing asset or None
        """
        music_lib_path = self.audio_path / "music" / f"{mood}.mp3"

        if music_lib_path.exists():
            return GeneratedAsset(
                asset_type="audio",
                url=str(music_lib_path),
                prompt=f"Background music for {mood} mood",
                generation_params={},
                quality_score=1.0,
                passed_qc=True,
                generation_attempts=1,
                metadata={"type": "background_music", "mood": mood, "cached": True},
            )

        return None

    def _save_to_library(self, mood: str, track_url: str):
        """
        Save track to music library.

        Args:
            mood: Mood string
            track_url: Track URL
        """
        # In production, would download and save the file
        music_lib_path = self.audio_path / "music"
        music_lib_path.mkdir(parents=True, exist_ok=True)

        # Save metadata
        metadata_path = music_lib_path / f"{mood}.json"
        import json

        with open(metadata_path, "w") as f:
            json.dump({"url": track_url, "mood": mood}, f, indent=2)

    def _generate_sound_effects(self, scenes: list[Scene]) -> list[GeneratedAsset]:
        """
        Generate sound effects for scenes.

        Args:
            scenes: List of Scene objects

        Returns:
            List of GeneratedAsset objects
        """
        sound_effects = []

        # Analyze scenes for needed SFX
        for scene in scenes:
            sfx_list = self._determine_needed_sfx(scene)

            for sfx_name in sfx_list:
                # Check if SFX exists in library
                existing = self._get_sfx_from_library(sfx_name)
                if existing:
                    sound_effects.append(existing)
                    continue

                # Generate or retrieve SFX
                sfx_url = self._generate_sfx(sfx_name)

                asset = GeneratedAsset(
                    asset_type="audio",
                    url=sfx_url,
                    prompt=sfx_name,
                    generation_params={"type": "sfx"},
                    quality_score=0.0,
                    passed_qc=False,
                    generation_attempts=1,
                    metadata={"type": "sound_effect", "name": sfx_name},
                )

                sound_effects.append(asset)

        return sound_effects

    def _determine_needed_sfx(self, scene: Scene) -> list[str]:
        """
        Determine what sound effects are needed for scene.

        Args:
            scene: Scene object

        Returns:
            List of SFX names
        """
        sfx = []
        desc = scene.description.lower()

        # Footsteps
        if any(word in desc for word in ["walk", "run", "step", "approach"]):
            sfx.append("footsteps")

        # Magic sounds
        if any(word in desc for word in ["magic", "sparkle", "glow", "spell"]):
            sfx.append("magic_sparkle")

        # Nature sounds
        if scene.location and "park" in scene.location.lower():
            sfx.append("birds_chirping")
            sfx.append("wind_leaves")

        # Reaction sounds
        for dialogue in scene.dialogue:
            if "!" in dialogue.text:
                sfx.append("surprise_gas")
            if "?" in dialogue.text and dialogue.emotion == "thinking":
                sfx.append("hmm_thinking")

        return list(set(sfx))  # Remove duplicates

    def _get_sfx_from_library(self, sfx_name: str) -> GeneratedAsset | None:
        """
        Check if SFX exists in library.

        Args:
            sfx_name: SFX name

        Returns:
            Existing asset or None
        """
        sfx_path = self.audio_path / "sfx" / f"{sfx_name}.mp3"

        if sfx_path.exists():
            return GeneratedAsset(
                asset_type="audio",
                url=str(sfx_path),
                prompt=sfx_name,
                generation_params={},
                quality_score=1.0,
                passed_qc=True,
                generation_attempts=1,
                metadata={"type": "sound_effect", "name": sfx_name, "cached": True},
            )

        return None

    def _generate_sfx(self, sfx_name: str) -> str:
        """
        Generate or retrieve sound effect.

        Args:
            sfx_name: SFX name

        Returns:
            SFX URL
        """
        # In production, would use SFX library or generate with AudioLDM
        return f"library://sfx/{sfx_name}.mp3"

    def generate_theme_song(self) -> GeneratedAsset:
        """
        Generate theme song for the series.

        Returns:
            GeneratedAsset for theme song
        """
        theme_config = self.audio_config["theme_song"]

        theme_url = self.suno.generate(
            prompt=theme_config["prompt"],
            duration=theme_config["duration"],
            style=theme_config["style"],
        )

        return GeneratedAsset(
            asset_type="audio",
            url=theme_url,
            prompt=theme_config["prompt"],
            generation_params={
                "duration": theme_config["duration"],
                "style": theme_config["style"],
                "lyrics": theme_config["lyrics"],
            },
            quality_score=0.0,
            passed_qc=False,
            generation_attempts=1,
            metadata={"type": "theme_song"},
        )


class ElevenLabsClient:
    """Client for ElevenLabs text-to-speech API."""

    def __init__(self, api_key: str | None, settings: dict):
        self.api_key = api_key
        self.settings = settings
        self.base_url = "https://api.elevenlabs.io/v1"

    def generate(self, text: str, voice_id: str, emotion: str) -> str:
        """
        Generate speech using ElevenLabs API.

        Args:
            text: Text to speak
            voice_id: Voice ID to use
            emotion: Emotion for speech

        Returns:
            Audio URL
        """
        # In production, would make actual API call
        # For now, return mock URL
        return f"{self.base_url}/speech/mock_{voice_id}_{emotion}.mp3"


class SunoClient:
    """Client for Suno AI music generation API."""

    def __init__(self, api_key: str | None):
        self.api_key = api_key
        self.base_url = "https://api.suno.ai/v1"

    def generate(self, prompt: str, duration: int, style: str) -> str:
        """
        Generate music using Suno API.

        Args:
            prompt: Music description
            duration: Duration in seconds
            style: Music style

        Returns:
            Music URL
        """
        # In production, would make actual API call
        # For now, return mock URL
        style_slug = style.replace(" ", "_").lower()
        return f"{self.base_url}/music/mock_{style_slug}_{duration}s.mp3"
