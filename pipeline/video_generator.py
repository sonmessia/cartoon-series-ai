"""
Video Generator - Orchestrates video generation from image prompts.
Supports multiple video generation providers (Runway, Kling, Luma, Pika).
"""

import asyncio
from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional

from pipeline.models import GeneratedAsset, GenerationResult, Mood, Scene


class VideoProvider(Enum):
    """Available video generation providers."""

    RUNWAY = "runway"
    KLING = "kling"
    LUMA = "luma"
    PIKA = "pika"


class VideoGenerator:
    """
    Orchestrates video generation from image prompts.

    This generator:
    - Supports multiple video generation APIs
    - Handles parallel processing of scenes
    - Selects optimal provider per scene
    - Manages generation parameters
    """

    def __init__(self, config: Dict[str, any]):
        """
        Initialize the Video Generator.

        Args:
            config: Configuration dictionary with API keys and settings
        """
        self.config = config
        self.api_keys = config.get("api_keys", {})

        # Initialize provider clients
        self.providers = {
            VideoProvider.RUNWAY: RunwayClient(self.api_keys.get("runway")),
            VideoProvider.KLING: KlingClient(self.api_keys.get("kling")),
            VideoProvider.LUMA: LumaClient(self.api_keys.get("luma")),
            VideoProvider.PIKA: PikaClient(self.api_keys.get("pika")),
        }

        # Processing settings
        self.max_parallel = config.get("processing_settings", {}).get("max_parallel_scenes", 5)
        self.batch_size = config.get("processing_settings", {}).get("batch_size", 5)

        # Output settings
        self.output_path = Path(config.get("storage_paths", {}).get("output_path", "./output"))
        self.output_path.mkdir(parents=True, exist_ok=True)

    async def generate_episode_video(
        self, scenes: List[Scene], scene_prompts: Dict[int, str]
    ) -> List[GeneratedAsset]:
        """
        Generate all video clips for an episode.

        Args:
            scenes: List of Scene objects
            scene_prompts: Dictionary mapping scene number -> prompt

        Returns:
            List of GeneratedAsset objects
        """
        # Group scenes for parallel processing
        scene_batches = self._create_batches(scenes, self.batch_size)

        all_clips = []

        for batch in scene_batches:
            # Generate clips in parallel
            clips = await asyncio.gather(
                *[
                    self._generate_scene_clip(scene, scene_prompts.get(scene.number))
                    for scene in batch
                ]
            )
            all_clips.extend(clips)

        return all_clips

    async def _generate_scene_clip(
        self, scene: Scene, visual_prompt: Optional[str] = None
    ) -> GeneratedAsset:
        """
        Generate a single scene video clip.

        Args:
            scene: Scene object
            visual_prompt: Optional visual prompt

        Returns:
            GeneratedAsset object
        """
        prompt = visual_prompt or scene.visual_prompt

        # Select best provider for this scene
        provider = self._select_provider(scene)

        # Determine generation parameters
        gen_params = self._determine_generation_params(scene)

        # Generate keyframe first (in production)
        keyframe_url = await self._generate_keyframe(prompt, scene)

        # Animate
        animation_params = {
            "duration": scene.duration,
            "motion": self._determine_motion(scene),
            "camera": self._determine_camera_movement(scene),
            "prompt": prompt,
        }

        video_url = await self.providers[provider].animate(
            image=keyframe_url, params=animation_params
        )

        # Create asset object
        asset = GeneratedAsset(
            asset_type="video",
            url=video_url,
            prompt=prompt,
            generation_params=animation_params,
            quality_score=0.0,  # Will be set by QC
            passed_qc=False,
            generation_attempts=1,
            metadata={
                "scene_number": scene.number,
                "provider": provider.value,
                "duration": scene.duration,
            },
        )

        return asset

    def _select_provider(self, scene: Scene) -> VideoProvider:
        """
        Select best video provider based on scene needs.

        Args:
            scene: Scene object

        Returns:
            VideoProvider enum
        """
        # Runway for cinematic, complex scenes
        if "complex" in scene.description.lower() or scene.duration > 10:
            return VideoProvider.RUNWAY

        # Kling for character-heavy scenes
        if len(scene.characters) > 1:
            return VideoProvider.KLING

        # Luma for dreamy/whimsical scenes
        if scene.mood in [Mood.CALM, Mood.THINKING] or "magical" in scene.description.lower():
            return VideoProvider.LUMA

        # Pika for simple loopable backgrounds
        if len(scene.characters) == 0:
            return VideoProvider.PIKA

        return VideoProvider.RUNWAY  # Default

    def _determine_generation_params(self, scene: Scene) -> Dict[str, any]:
        """
        Determine generation parameters for scene.

        Args:
            scene: Scene object

        Returns:
            Dictionary of generation parameters
        """
        return {"duration": scene.duration, "fps": 30, "resolution": "1920x1080", "quality": "high"}

    def _determine_motion(self, scene: Scene) -> str:
        """
        Determine motion level for scene.

        Args:
            scene: Scene object

        Returns:
            Motion level description
        """
        motion_map = {
            Mood.EXCITED: "high_energy",
            Mood.HAPPY: "moderate",
            Mood.THINKING: "subtle",
            Mood.CALM: "minimal",
            Mood.SAD: "slow",
            Mood.WORRIED: "tense",
            Mood.SURPRISED: "sudden",
            Mood.TENSE: "cautious",
        }

        return motion_map.get(scene.mood, "moderate")

    def _determine_camera_movement(self, scene: Scene) -> str:
        """
        Determine camera movement for scene.

        Args:
            scene: Scene object

        Returns:
            Camera movement description
        """
        # Check for explicit camera instructions
        if scene.camera_movement:
            return scene.camera_movement

        # Determine from scene description
        desc = scene.description.lower()

        if "walk" in desc or "run" in desc:
            return "tracking_follow"
        elif "look around" in desc:
            return "pan_slow"
        elif "discover" in desc or "reveal" in desc:
            return "zoom_in_slow"
        else:
            return "static"

    async def _generate_keyframe(self, prompt: str, scene: Scene) -> str:
        """
        Generate keyframe image for animation.

        Args:
            prompt: Visual prompt
            scene: Scene object

        Returns:
            Keyframe image URL
        """
        # In production, would call image generation API
        # For now, return mock URL
        return f"generated://keyframes/scene_{scene.number}.png"

    def _create_batches(self, scenes: List[Scene], batch_size: int) -> List[List[Scene]]:
        """
        Split scenes into batches for parallel processing.

        Args:
            scenes: List of Scene objects
            batch_size: Size of each batch

        Returns:
            List of scene batches
        """
        batches = []
        for i in range(0, len(scenes), batch_size):
            batches.append(scenes[i : i + batch_size])
        return batches


class RunwayClient:
    """Client for Runway Gen-3 API."""

    def __init__(self, api_key: Optional[str]):
        self.api_key = api_key
        self.base_url = "https://api.runwayml.com/v1"

    async def animate(self, image: str, params: Dict) -> str:
        """Generate video using Runway API."""
        # In production, would make actual API call
        return f"{self.base_url}/videos/mock_runway_video.mp4"


class KlingClient:
    """Client for Kling AI API."""

    def __init__(self, api_key: Optional[str]):
        self.api_key = api_key
        self.base_url = "https://api.klingai.com/v1"

    async def animate(self, image: str, params: Dict) -> str:
        """Generate video using Kling API."""
        # In production, would make actual API call
        return f"{self.base_url}/videos/mock_kling_video.mp4"


class LumaClient:
    """Client for Luma Dream Machine API."""

    def __init__(self, api_key: Optional[str]):
        self.api_key = api_key
        self.base_url = "https://api.lumalabs.ai/v1"

    async def animate(self, image: str, params: Dict) -> str:
        """Generate video using Luma API."""
        # In production, would make actual API call
        return f"{self.base_url}/videos/mock_luma_video.mp4"


class PikaClient:
    """Client for Pika Labs API."""

    def __init__(self, api_key: Optional[str]):
        self.api_key = api_key
        self.base_url = "https://api.pika.art/v1"

    async def animate(self, image: str, params: Dict) -> str:
        """Generate video using Pika API."""
        # In production, would make actual API call
        return f"{self.base_url}/videos/mock_pika_video.mp4"
