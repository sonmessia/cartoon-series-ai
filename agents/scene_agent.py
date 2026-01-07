"""
Scene Prompt Generator - Generates detailed visual prompts for each scene.
Enhances scene descriptions with character and background information.
"""

import yaml

from pipeline.models import Mood, Scene


class ScenePromptGenerator:
    """
    Generates detailed visual prompts for each scene.

    This class:
    - Builds character prompts from character profiles
    - Integrates background information
    - Creates complete scene generation prompts
    - Adds negative prompts and style parameters
    """

    def __init__(self, character_profiles_path: str = "config/character_profiles.yaml"):
        """
        Initialize the Scene Prompt Generator.

        Args:
            character_profiles_path: Path to character profiles YAML
        """
        with open(character_profiles_path) as f:
            self.character_data = yaml.safe_load(f)

        self.characters = {char["id"]: char for char in self.character_data["characters"]}

        # Style guide for consistency
        self.style_guide = {
            "base_style": "2D flat cartoon style",
            "quality_modifiers": "bright colors, simple clean lines",
            "target_audience": "children's book illustration style",
            "safety": "educational content safe for children",
            "art_style": "no shading, flat colors, consistent character designs",
        }

    def generate_scene_prompt(
        self, scene: Scene, include_negative_prompt: bool = True, custom_style: dict | None = None
    ) -> dict[str, str]:
        """
        Generate visual generation prompts for a scene.

        Args:
            scene: Scene object
            include_negative_prompt: Whether to include negative prompt
            custom_style: Optional custom style parameters

        Returns:
            Dictionary with prompt, negative_prompt, and style_params
        """
        # Determine character expressions
        character_prompts = []
        for char_id in scene.characters:
            expr = self._determine_expression(scene, char_id)
            char_prompt = self.get_character_prompt(char_id, expr)
            character_prompts.append(char_prompt)

        # Build full scene prompt
        full_prompt = self._build_scene_prompt(
            characters=character_prompts,
            mood=scene.mood,
            action=scene.description,
            location=scene.location,
        )

        result = {"prompt": full_prompt, "style_params": custom_style or self._get_style_params()}

        if include_negative_prompt:
            result["negative_prompt"] = self._get_negative_prompt()

        return result

    def get_character_prompt(self, character_id: str, expression: str = "neutral") -> str:
        """
        Get the formatted prompt for a specific character and expression.

        Args:
            character_id: Character ID
            expression: Expression/mood

        Returns:
            Formatted character prompt
        """
        if character_id not in self.characters:
            return ""

        char = self.characters[character_id]
        base = char["reference_prompts"]["full_body"]

        # Get expression-specific prompt
        expr_prompt = char["reference_prompts"]["expressions"].get(
            expression, char["reference_prompts"]["expressions"].get("happy", "")
        )

        # Combine base and expression
        if expr_prompt:
            return f"{base}, {expr_prompt}"
        return base

    def _determine_expression(self, scene: Scene, character_id: str) -> str:
        """
        Determine appropriate expression for character in scene.

        Args:
            scene: Scene object
            character_id: Character ID

        Returns:
            Expression name
        """
        # Start with scene mood
        mood_to_expression = {
            Mood.HAPPY: "happy",
            Mood.SAD: "sad",
            Mood.WORRIED: "worried",
            Mood.THINKING: "thinking",
            Mood.EXCITED: "excited",
            Mood.SURPRISED: "surprised",
            Mood.TENSE: "worried",
            Mood.CALM: "happy",
        }

        base_expr = mood_to_expression.get(scene.mood, "happy")

        # Check dialogue for emotion cues
        for dialogue in scene.dialogue:
            if dialogue.character == character_id and dialogue.emotion:
                return dialogue.emotion

        return base_expr

    def _build_scene_prompt(
        self, characters: list[str], mood: Mood, action: str, location: str | None
    ) -> str:
        """
        Build the complete scene prompt.

        Args:
            characters: List of character prompts
            mood: Scene mood
            action: Action description
            location: Scene location

        Returns:
            Complete scene prompt
        """
        parts = []

        # Style guide
        parts.append(self.style_guide["base_style"])
        parts.append(self.style_guide["quality_modifiers"])
        parts.append(self.style_guide["target_audience"])

        # Location
        if location:
            parts.append(f"Setting: {self._get_location_description(location)}")

        # Characters
        if characters:
            parts.append(f"Characters: {', '.join(characters)}")

        # Action
        if action:
            parts.append(f"Action: {action}")

        # Mood
        mood_descriptions = {
            Mood.HAPPY: "joyful, cheerful atmosphere",
            Mood.SAD: "gentle, sympathetic mood",
            Mood.EXCITED: "energetic, dynamic feeling",
            Mood.THINKING: "contemplative, curious mood",
            Mood.WORRIED: "concerned but not scary",
            Mood.SURPRISED: "surprised, wonder-filled",
            Mood.TENSE: "mild suspense, curious",
            Mood.CALM: "peaceful, serene",
        }
        parts.append(f"Mood: {mood_descriptions.get(mood, 'friendly')}")

        # Safety
        parts.append(self.style_guide["safety"])
        parts.append(self.style_guide["art_style"])

        return ", ".join(parts).strip()

    def _get_location_description(self, location: str) -> str:
        """
        Get enhanced location description.

        Args:
            location: Location name

        Returns:
            Enhanced description
        """
        location_prompts = {
            "park": "sunny park with green grass, trees, playground, blue sky",
            "classroom": "colorful classroom with desks, chalkboard, educational posters, bright windows",
            "bedroom": "cozy child's bedroom with toys, books, warm lighting, colorful decorations",
            "library": "warm library with bookshelves, reading corner, colorful books",
            "forest": "magical forest with glowing plants, friendly creatures, filtered sunlight",
            "home": "cozy home interior, warm and inviting atmosphere",
            "school": "bright and friendly school hallway or classroom",
        }

        return location_prompts.get(location.lower(), location)

    def _get_negative_prompt(self) -> str:
        """
        Get negative prompt for image generation.

        Returns:
            Negative prompt string
        """
        return (
            "low quality, blurry, distorted, scary, violent, inappropriate, "
            "complex, shaded, 3D, realistic, photograph, "
            "extra fingers, missing limbs, distorted faces, "
            "text, watermark, signature, "
            "dark, gloomy, horror, frightening"
        )

    def _get_style_params(self) -> dict[str, any]:
        """
        Get style parameters for generation.

        Returns:
            Dictionary of style parameters
        """
        return {"aspect_ratio": "16:9", "quality": "high", "style_strength": 0.8, "cfg_scale": 7.5}

    def generate_character_turnaround(
        self, character_id: str, views: list[str] | None = None
    ) -> dict[str, str]:
        """
        Generate prompts for character turnaround sheet.

        Args:
            character_id: Character ID
            views: List of views to generate (default: front, side, 3/4)

        Returns:
            Dictionary of view -> prompt
        """
        if views is None:
            views = ["front", "side_left", "side_right", "three_quarter", "back"]

        if character_id not in self.characters:
            raise ValueError(f"Character {character_id} not found")

        char = self.characters[character_id]
        base_prompt = char["reference_prompts"]["full_body"]

        prompts = {}
        for view in views:
            view_suffix = self._get_view_suffix(view)
            prompts[view] = f"{base_prompt}, {view_suffix}"

        return prompts

    def _get_view_suffix(self, view: str) -> str:
        """
        Get view-specific suffix for character turnaround.

        Args:
            view: View name

        Returns:
            View suffix
        """
        suffixes = {
            "front": "front view, facing forward, standing straight",
            "side_left": "left side profile view, showing side of face and body",
            "side_right": "right side profile view, showing side of face and body",
            "three_quarter": "three-quarter view, slight angle from front",
            "back": "back view, showing back of character",
        }
        return suffixes.get(view, "front view")

    def generate_expression_sheet(
        self, character_id: str, custom_expressions: list[str] | None = None
    ) -> dict[str, str]:
        """
        Generate prompts for expression sheet.

        Args:
            character_id: Character ID
            custom_expressions: Optional custom expressions

        Returns:
            Dictionary of expression -> prompt
        """
        if character_id not in self.characters:
            raise ValueError(f"Character {character_id} not found")

        char = self.characters[character_id]

        if custom_expressions:
            expressions = custom_expressions
        else:
            expressions = list(char["reference_prompts"]["expressions"].keys())

        prompts = {}
        for expr in expressions:
            prompts[expr] = self.get_character_prompt(character_id, expr)

        return prompts

    def validate_scene_prompt(self, prompt: str) -> dict[str, any]:
        """
        Validate a generated scene prompt.

        Args:
            prompt: Prompt to validate

        Returns:
            Validation result with issues and suggestions
        """
        issues = []
        suggestions = []

        # Check minimum length
        if len(prompt) < 50:
            issues.append("Prompt is too short")
            suggestions.append("Add more descriptive details")

        # Check for required elements
        required_elements = ["cartoon", "children"]
        for element in required_elements:
            if element.lower() not in prompt.lower():
                issues.append(f"Missing required element: {element}")

        # Check for negative content
        negative_words = ["scary", "violent", "horror", "frightening"]
        for word in negative_words:
            if word.lower() in prompt.lower():
                issues.append(f"Contains negative content: {word}")

        return {"valid": len(issues) == 0, "issues": issues, "suggestions": suggestions}
