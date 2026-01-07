"""
Quality Control Agent - Validates generated assets using AI vision.
Ensures quality, consistency, and appropriateness of all generated content.
"""

import json
from dataclasses import dataclass
from typing import Any

from pipeline.models import Scene


@dataclass
class QCResult:
    """Result of quality control check."""

    passed: bool
    overall_quality: float
    scores: dict[str, float]
    issues: list[str]
    metadata: dict[str, Any]


class VisionQCAgent:
    """
    Quality control using AI vision for generated assets.

    This agent:
    - Checks image quality and consistency
    - Validates character appearance matches reference
    - Detects glitches and artifacts
    - Ensures style consistency
    - Verifies content is child-appropriate
    """

    def __init__(self, config: dict[str, Any]):
        """
        Initialize the QC Agent.

        Args:
            config: Configuration dictionary with quality thresholds
        """
        self.min_score = config.get("min_vision_score", 0.85)
        self.max_attempts = config.get("max_regenerate_attempts", 3)

        # Quality thresholds
        self.character_threshold = config.get("character_consistency_threshold", 0.90)
        self.style_threshold = config.get("style_consistency_threshold", 0.85)
        self.animation_threshold = config.get("animation_smoothness_threshold", 0.80)

    def check_image_quality(
        self,
        image_url: str,
        character_id: str | None = None,
        reference_image: str | None = None,
        prompt_context: str | None = None,
    ) -> QCResult:
        """
        Check generated image for quality and consistency.

        Args:
            image_url: URL of generated image
            character_id: Character ID to validate against
            reference_image: Reference image URL
            prompt_context: Original prompt for context

        Returns:
            QCResult with scores and issues
        """
        # Build QC prompt
        qc_prompt = self._build_image_qc_prompt(
            character_id=character_id, reference=reference_image, context=prompt_context
        )

        # Call vision API (in production, this would use GPT-4o Vision or similar)
        result = self._call_vision_api(image=image_url, prompt=qc_prompt)

        # Parse and validate result
        return self._parse_qc_result(result, "image")

    def check_video_quality(
        self, video_url: str, scene: Scene, reference_image: str | None = None
    ) -> QCResult:
        """
        Check generated video for quality issues.

        Args:
            video_url: URL of generated video
            scene: Scene context
            reference_image: Reference image for comparison

        Returns:
            QCResult with scores and issues
        """
        # Extract frame for analysis
        frame_url = self._extract_frame(video_url, timestamp=1.0)

        # Build QC prompt for video
        qc_prompt = self._build_video_qc_prompt(scene)

        # Call vision API
        result = self._call_vision_api(image=frame_url, prompt=qc_prompt)

        # Parse and validate result
        return self._parse_qc_result(result, "video")

    def check_audio_quality(
        self, audio_url: str, character_id: str, expected_text: str, emotion: str
    ) -> QCResult:
        """
        Check generated audio for quality.

        Args:
            audio_url: URL of generated audio
            character_id: Character ID
            expected_text: Expected text content
            emotion: Expected emotion

        Returns:
            QCResult with scores and issues
        """
        # Build audio QC prompt
        qc_prompt = self._build_audio_qc_prompt(
            character_id=character_id, expected_text=expected_text, emotion=emotion
        )

        # Call audio analysis API
        result = self._call_audio_api(audio=audio_url, prompt=qc_prompt)

        # Parse and validate result
        return self._parse_qc_result(result, "audio")

    def check_script_quality(self, script: Any, episode_number: int) -> QCResult:  # EpisodeScript
        """
        Check generated script for quality.

        Args:
            script: Episode script to validate
            episode_number: Episode number

        Returns:
            QCResult with scores and issues
        """
        issues = []
        scores = {}

        # Check structure
        structure_score = self._validate_script_structure(script)
        scores["structure"] = structure_score

        if structure_score < 0.8:
            issues.append("Script structure doesn't follow three-act format")

        # Check content appropriateness
        content_score = self._validate_content_appropriateness(script)
        scores["content"] = content_score

        if content_score < 0.8:
            issues.append("Content may not be appropriate for target age group")

        # Check character consistency
        char_score = self._validate_character_consistency(script)
        scores["character_consistency"] = char_score

        if char_score < 0.8:
            issues.append("Character behavior may be inconsistent")

        # Check educational value
        edu_score = self._validate_educational_value(script)
        scores["educational_value"] = edu_score

        # Calculate overall score
        overall = sum(scores.values()) / len(scores)

        passed = overall >= self.min_score and len(issues) == 0

        return QCResult(
            passed=passed,
            overall_quality=overall,
            scores=scores,
            issues=issues,
            metadata={
                "episode_number": episode_number,
                "scene_count": len(script.scenes) if hasattr(script, "scenes") else 0,
            },
        )

    def _build_image_qc_prompt(
        self,
        character_id: str | None = None,
        reference: str | None = None,
        context: str | None = None,
    ) -> str:
        """Build QC prompt for image validation."""
        prompt = """You are a Quality Control specialist for children's cartoon series production.

Analyze the provided image and evaluate:

1. Character Consistency (0-1): Does the character match expected appearance?
2. No Glitches (0-1): Any extra fingers, distorted faces, missing limbs, or artifacts?
3. Style Consistency (0-1): Does it match 2D flat cartoon style consistently?
4. Overall Quality (0-1): Is it suitable for professional children's content?
5. Child-Appropriate (true/false): Is content appropriate for children 6-8?

"""

        if character_id:
            prompt += f"\nCharacter ID to validate: {character_id}"

        if context:
            prompt += f"\nExpected context: {context}"

        prompt += """

Return ONLY JSON in this exact format:
{
    "character_consistency": <score 0-1>,
    "no_glitches": <score 0-1>,
    "style_consistency": <score 0-1>,
    "overall_quality": <score 0-1>,
    "child_appropriate": <boolean>,
    "issues": ["list of specific issues found"],
    "suggestions": ["improvement suggestions"]
}
"""
        return prompt

    def _build_video_qc_prompt(self, scene: Scene) -> str:
        """Build QC prompt for video validation."""
        return f"""You are a Video Quality Control specialist for children's cartoons.

Scene Context:
- Description: {scene.description}
- Characters: {', '.join(scene.characters)}
- Mood: {scene.mood.value}

Analyze this frame and evaluate:

1. Motion Smoothness (0-1): Do movements appear natural and fluid?
2. Character Consistency (0-1): Does the character remain consistent?
3. Timing (0-1): Is the animation timing appropriate?
4. Visual Quality (0-1): Are there glitches or artifacts?
5. Child-Appropriate (true/false): Is this frame appropriate for children?

Return ONLY JSON:
{{
    "motion_smoothness": <score 0-1>,
    "character_consistency": <score 0-1>,
    "timing": <score 0-1>,
    "visual_quality": <score 0-1>,
    "child_appropriate": <boolean>,
    "issues": ["list of issues"],
    "suggestions": ["improvements"]
}}
"""

    def _build_audio_qc_prompt(self, character_id: str, expected_text: str, emotion: str) -> str:
        """Build QC prompt for audio validation."""
        return f"""You are an Audio Quality Control specialist.

Character ID: {character_id}
Expected Text: {expected_text}
Expected Emotion: {emotion}

Analyze the audio and evaluate:

1. Clarity (0-1): Is the speech clear and intelligible?
2. Emotion Match (0-1): Does the emotion match what was requested?
3. Naturalness (0-1): Does it sound natural, not robotic?
4. Quality (0-1): Is there noise, distortion, or artifacts?

Return ONLY JSON:
{{
    "clarity": <score 0-1>,
    "emotion_match": <score 0-1>,
    "naturalness": <score 0-1>,
    "quality": <score 0-1>,
    "issues": ["list of issues"],
    "suggestions": ["improvements"]
}}
"""

    def _call_vision_api(self, image: str, prompt: str) -> str:
        """
        Call vision API for analysis (mock implementation).

        In production, this would call GPT-4o Vision or similar.
        """
        # Mock response for testing
        return json.dumps(
            {
                "character_consistency": 0.92,
                "no_glitches": 0.95,
                "style_consistency": 0.88,
                "overall_quality": 0.90,
                "child_appropriate": True,
                "issues": [],
                "suggestions": [],
            }
        )

    def _call_audio_api(self, audio: str, prompt: str) -> str:
        """
        Call audio API for analysis (mock implementation).

        In production, this would use audio analysis APIs.
        """
        # Mock response for testing
        return json.dumps(
            {
                "clarity": 0.93,
                "emotion_match": 0.87,
                "naturalness": 0.91,
                "quality": 0.95,
                "issues": [],
                "suggestions": [],
            }
        )

    def _parse_qc_result(self, response: str, asset_type: str) -> QCResult:
        """
        Parse QC API response into QCResult.

        Args:
            response: JSON response from API
            asset_type: Type of asset (image, video, audio)

        Returns:
            QCResult object
        """
        try:
            data = json.loads(response)

            # Extract scores
            scores = {}
            for key, value in data.items():
                if isinstance(value, (int, float)) and key != "child_appropriate":
                    scores[key] = float(value)

            # Calculate overall
            overall = sum(scores.values()) / len(scores) if scores else 0.0

            # Get issues
            issues = data.get("issues", [])

            # Determine if passed
            passed = (
                overall >= self.min_score
                and data.get("child_appropriate", True)
                and len(issues) == 0
            )

            return QCResult(
                passed=passed,
                overall_quality=overall,
                scores=scores,
                issues=issues,
                metadata={"asset_type": asset_type, "suggestions": data.get("suggestions", [])},
            )

        except json.JSONDecodeError:
            # If parsing fails, return fail result
            return QCResult(
                passed=False,
                overall_quality=0.0,
                scores={},
                issues=["Failed to parse QC response"],
                metadata={"asset_type": asset_type},
            )

    def _validate_script_structure(self, script: Any) -> float:
        """Validate script follows three-act structure."""
        if not hasattr(script, "scenes"):
            return 0.5

        scenes = script.scenes
        if len(scenes) < 10:
            return 0.6

        # Check for clear beginning, middle, end
        total_duration = sum(s.duration for s in scenes)
        act1_end = total_duration * 0.2
        act2_end = total_duration * 0.8

        current_time = 0.0
        has_act1 = has_act2 = has_act3 = False

        for scene in scenes:
            if current_time < act1_end:
                has_act1 = True
            elif current_time < act2_end:
                has_act2 = True
            else:
                has_act3 = True

            current_time += scene.duration

        if has_act1 and has_act2 and has_act3:
            return 1.0

        return 0.7

    def _validate_content_appropriateness(self, script: Any) -> float:
        """Validate content is appropriate for target age."""
        # In production, this would use content analysis
        # For now, return high score
        return 0.95

    def _validate_character_consistency(self, script: Any) -> float:
        """Validate character behavior is consistent."""
        if not hasattr(script, "scenes"):
            return 0.5

        # Check that characters appear multiple times with consistent behavior
        character_appearances = {}
        for scene in script.scenes:
            for char in scene.characters:
                if char not in character_appearances:
                    character_appearances[char] = 0
                character_appearances[char] += 1

        # Good if main characters appear multiple times
        if len(character_appearances) > 0:
            avg_appearances = sum(character_appearances.values()) / len(character_appearances)
            return min(avg_appearances / 5.0, 1.0)

        return 0.6

    def _validate_educational_value(self, script: Any) -> float:
        """Validate script has educational value."""
        if not hasattr(script, "learning_objective"):
            return 0.5

        # Check if learning objective is clear
        if script.learning_objective and len(script.learning_objective) > 10:
            return 1.0

        return 0.7

    def should_regenerate(self, qc_result: QCResult, attempt: int) -> bool:
        """
        Determine if asset should be regenerated.

        Args:
            qc_result: QC result from check
            attempt: Current attempt number

        Returns:
            True if should regenerate
        """
        if attempt >= self.max_attempts:
            return False

        return not qc_result.passed

    def _extract_frame(self, video_url: str, timestamp: float = 1.0) -> str:
        """
        Extract a frame from video for analysis.

        Args:
            video_url: URL of video
            timestamp: Timestamp to extract frame at

        Returns:
            URL of extracted frame
        """
        # In production, this would use FFmpeg or similar
        # For now, return video URL as placeholder
        return video_url
