"""
Data models for Cartoon Series AI pipeline.
Defines all core data structures used throughout the production workflow.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any


class Mood(Enum):
    """Mood types for scenes and audio."""

    HAPPY = "happy"
    SAD = "sad"
    TENSE = "tense"
    EXCITED = "excited"
    THINKING = "thinking"
    CALM = "calm"
    WORRIED = "worried"
    SURPRISED = "surprised"


class Transition(Enum):
    """Transition types between scenes."""

    FADE = "fade"
    DISSOLVE = "dissolve"
    WIPE = "wipe"
    CUT = "cut"
    NONE = "none"


@dataclass
class Dialogue:
    """Represents a single line of dialogue."""

    character: str
    text: str
    emotion: str | None = None
    pause_after: float = 0.5  # seconds


@dataclass
class Scene:
    """
    Represents a single scene in an episode.

    Attributes:
        number: Scene number in the episode
        duration: Duration of the scene in seconds
        description: Visual/action description of what happens
        characters: List of character IDs present in this scene
        dialogue: List of Dialogue objects
        visual_prompt: Prompt for image/video generation
        mood: Mood of the scene
        transition: Transition to next scene
        location: Setting/location of the scene
        camera_movement: Optional camera movement instructions
        notes: Additional notes for production
    """

    number: int
    duration: float
    description: str
    characters: list[str]
    dialogue: list[Dialogue]
    visual_prompt: str
    mood: Mood
    transition: Transition
    location: str | None = None
    camera_movement: str | None = None
    notes: str | None = None

    def __post_init__(self):
        """Ensure mood is enum if passed as string."""
        if isinstance(self.mood, str):
            self.mood = Mood(self.mood)
        if isinstance(self.transition, str):
            self.transition = Transition(self.transition)


@dataclass
class EpisodeScript:
    """
    Represents a complete episode script.

    Attributes:
        episode_number: Episode number in the series
        title: Episode title
        total_duration: Total duration in seconds
        learning_objective: Main educational goal
        scenes: List of Scene objects
        summary: Brief summary of the episode
        target_duration: Target duration range in minutes
        created_at: Timestamp when script was generated
    """

    episode_number: int
    title: str
    total_duration: float
    learning_objective: str
    scenes: list[Scene]
    summary: str
    target_duration: tuple[int, int] = (2, 10)  # min, max in minutes
    created_at: datetime = field(default_factory=datetime.now)

    @property
    def actual_duration_minutes(self) -> float:
        """Return actual duration in minutes."""
        return self.total_duration / 60

    @property
    def scene_count(self) -> int:
        """Return number of scenes."""
        return len(self.scenes)

    @property
    def character_list(self) -> list[str]:
        """Return unique list of all characters in episode."""
        chars = set()
        for scene in self.scenes:
            chars.update(scene.characters)
        return sorted(list(chars))


@dataclass
class CharacterProfile:
    """
    Represents a character profile.

    Attributes:
        id: Unique character identifier
        name: Character name
        role: Role in the story (Main, Supporting, etc.)
        personality: Personality traits
        voice_id: ElevenLabs voice ID
        reference_prompt: Base visual prompt
        expressions: Dictionary of expression prompts
    """

    id: str
    name: str
    role: str
    personality: str
    voice_id: str
    reference_prompt: str
    expressions: dict[str, str]
    appearance: dict[str, Any]
    character_arcs: list[str] = field(default_factory=list)


@dataclass
class GeneratedAsset:
    """
    Represents a generated asset (image, video, or audio).

    Attributes:
        asset_type: Type of asset (image, video, audio)
        url: URL or file path to the asset
        prompt: Prompt used to generate the asset
        generation_params: Parameters used for generation
        quality_score: Quality score from QC (0-1)
        passed_qc: Whether asset passed quality control
        generation_attempts: Number of attempts to generate
        metadata: Additional metadata
    """

    asset_type: str
    url: str
    prompt: str
    generation_params: dict[str, Any]
    quality_score: float
    passed_qc: bool
    generation_attempts: int
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class EpisodeMetadata:
    """
    Metadata for an episode, used for YouTube/publishing.

    Attributes:
        episode_number: Episode number
        title: Episode title
        duration: Duration in seconds
        description: Full episode description
        learning_objectives: List of educational objectives
        characters: List of characters in episode
        tags: List of tags for SEO
        thumbnail_prompt: Prompt for thumbnail generation
        upload_date: Upload date
        youtube_metadata: YouTube-specific metadata
    """

    episode_number: int
    title: str
    duration: float
    description: str
    learning_objectives: list[str]
    characters: list[str]
    tags: list[str]
    thumbnail_prompt: str
    upload_date: datetime | None = None
    youtube_metadata: dict[str, Any] = field(default_factory=dict)

    def to_youtube_metadata(self) -> dict[str, Any]:
        """Generate YouTube-ready metadata."""
        if self.upload_date is None:
            self.upload_date = datetime.now()

        return {
            "title": f"Episode {self.episode_number}: {self.title} | The Learning Adventures",
            "description": self._generate_description(),
            "tags": self.tags + ["KidsCartoon", "Educational", "Learning", "Children"],
            "category_id": 1,  # Film & Animation
            "default_language": "en",
            "thumbnails": [{"url": self.thumbnail_prompt, "width": 1280, "height": 720}],
        }

    def _generate_description(self) -> str:
        """Generate YouTube video description."""
        objectives = ", ".join(self.learning_objectives)
        characters = ", ".join(self.characters)

        return f"""🎬 Episode {self.episode_number}: {self.title}

📚 In this episode, we learn about: {objectives}

👥 Featuring: {characters}

🌟 The Learning Adventures - Fun educational cartoons for kids!

🔔 Subscribe for new episodes every week!

#KidsCartoon #Educational #Learning #ChildrensContent
""".strip()

    def to_json(self) -> str:
        """Export metadata as JSON string."""
        import json

        data = {
            "episode_number": self.episode_number,
            "title": self.title,
            "duration": self.duration,
            "description": self.description,
            "learning_objectives": self.learning_objectives,
            "characters": self.characters,
            "tags": self.tags,
            "thumbnail_prompt": self.thumbnail_prompt,
            "upload_date": self.upload_date.isoformat() if self.upload_date else None,
            "youtube_metadata": self.youtube_metadata,
        }
        return json.dumps(data, indent=2)


@dataclass
class GenerationResult:
    """
    Result of a generation operation.

    Attributes:
        success: Whether generation was successful
        asset: Generated asset (if successful)
        error: Error message (if unsuccessful)
        attempts: Number of generation attempts
        duration: Time taken to generate
    """

    success: bool
    asset: GeneratedAsset | None
    error: str | None
    attempts: int
    duration: float

    @classmethod
    def success_result(cls, asset: GeneratedAsset, duration: float) -> "GenerationResult":
        """Create a successful result."""
        return cls(
            success=True,
            asset=asset,
            error=None,
            attempts=asset.generation_attempts,
            duration=duration,
        )

    @classmethod
    def failure_result(cls, error: str, attempts: int, duration: float) -> "GenerationResult":
        """Create a failed result."""
        return cls(success=False, asset=None, error=error, attempts=attempts, duration=duration)


@dataclass
class PipelineConfig:
    """
    Configuration for the entire pipeline.

    Attributes:
        project_name: Name of the project
        target_duration: Target episode duration range in minutes
        target_age_group: Target audience age
        style: Visual style
        api_keys: API keys for various services
        storage_paths: File system paths
        quality_settings: Quality control settings
        processing_settings: Parallel processing settings
    """

    project_name: str
    target_duration: tuple[int, int]
    target_age_group: str
    style: str
    api_keys: dict[str, str]
    storage_paths: dict[str, str]
    quality_settings: dict[str, Any]
    processing_settings: dict[str, Any]

    @classmethod
    def from_yaml(cls, config_path: str) -> "PipelineConfig":
        """Load configuration from YAML file."""

        import yaml

        with open(config_path) as f:
            data = yaml.safe_load(f)

        # Extract environment variables
        def resolve_env(value):
            if isinstance(value, str) and value.startswith("${") and value.endswith("}"):
                import os

                var_name = value[2:-1]
                return os.getenv(var_name, "")
            return value

        # Resolve all environment variables in api keys
        api_keys = {}
        if "apis" in data:
            for service, config in data["apis"].items():
                if "api_key" in config:
                    api_keys[service] = resolve_env(config["api_key"])

        return cls(
            project_name=data["project"]["name"],
            target_duration=tuple(data["project"]["target_duration_minutes"]),
            target_age_group=data["project"]["target_age_group"],
            style=data["project"]["style"],
            api_keys=api_keys,
            storage_paths=data.get("storage", {}),
            quality_settings=data.get("quality", {}),
            processing_settings=data.get("processing", {}),
        )
