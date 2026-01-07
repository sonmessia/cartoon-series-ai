"""
Character Consistency Engine - Ensures character visual consistency across scenes.
Manages character asset library and generation.
"""

import json
from datetime import datetime
from pathlib import Path

import yaml

from pipeline.models import CharacterProfile


class CharacterConsistencyEngine:
    """
    Ensures character visual consistency across all scenes.

    This engine:
    - Maintains a library of character assets
    - Generates consistent character sprites
    - Manages character expressions and poses
    - Tracks character references for QC
    """

    def __init__(
        self,
        config_path: str = "config/character_profiles.yaml",
        asset_library_path: str = "assets/characters",
    ):
        """
        Initialize the Character Consistency Engine.

        Args:
            config_path: Path to character profiles YAML
            asset_library_path: Path to asset library directory
        """
        with open(config_path) as f:
            config = yaml.safe_load(f)
            self.config = config["characters"]

        self.asset_library = Path(asset_library_path)
        self.asset_library.mkdir(parents=True, exist_ok=True)

        # Create index of existing assets
        self.asset_index = self._load_asset_index()

        # Build character lookup
        self.characters = {char["id"]: char for char in self.config}

    def generate_character_sprites(
        self, character_id: str, expressions: list[str], regenerate: bool = False
    ) -> dict[str, str]:
        """
        Generate character sprites for specified expressions.

        Args:
            character_id: Character ID
            expressions: List of expressions to generate
            regenerate: Whether to regenerate existing assets

        Returns:
            Dictionary mapping expression -> asset path/URL
        """
        if character_id not in self.characters:
            raise ValueError(f"Character {character_id} not found")

        char = self.characters[character_id]
        base_prompt = char["reference_prompts"]["full_body"]
        style_suffix = ", consistent art style, same character, 2D flat cartoon"

        sprites = {}
        for expr in expressions:
            expr_prompt = char["reference_prompts"]["expressions"].get(expr, expr)
            full_prompt = f"{base_prompt}, {expr_prompt}{style_suffix}"

            # Check if already exists
            asset_path = self._get_asset_path(character_id, expr)
            if not regenerate and asset_path.exists():
                sprites[expr] = str(asset_path)
                continue

            # Generate new asset
            image_url = self._generate_image(full_prompt, character_id, expr)

            # Save to asset library
            saved_path = self._save_sprite(image_url, character_id, expr)
            sprites[expr] = saved_path

        return sprites

    def get_character_prompt(self, character_id: str, expression: str = "neutral") -> str:
        """
        Get the formatted prompt for a specific character and expression.

        Args:
            character_id: Character ID
            expression: Expression name

        Returns:
            Formatted prompt string
        """
        if character_id not in self.characters:
            return ""

        char = self.characters[character_id]
        base = char["reference_prompts"]["full_body"]
        expr = char["reference_prompts"]["expressions"].get(expression, "")

        if expr:
            return f"{base}, {expr}"
        return base

    def get_character_profile(self, character_id: str) -> CharacterProfile | None:
        """
        Get character profile.

        Args:
            character_id: Character ID

        Returns:
            CharacterProfile object or None
        """
        if character_id not in self.characters:
            return None

        char = self.characters[character_id]

        return CharacterProfile(
            id=char["id"],
            name=char["name"],
            role=char["role"],
            personality=char["personality"],
            voice_id=char["voice"]["elevenlabs_id"],
            reference_prompt=char["reference_prompts"]["full_body"],
            expressions=char["reference_prompts"]["expressions"],
            appearance=char["appearance"],
            character_arcs=char.get("character_arcs", []),
        )

    def generate_reference_sheet(self, character_id: str, views: list[str] | None = None) -> str:
        """
        Generate character reference sheet with multiple views.

        Args:
            character_id: Character ID
            views: List of views to generate

        Returns:
            Path to reference sheet image
        """
        if views is None:
            views = ["front", "side_left", "three_quarter"]

        reference_images = []
        for view in views:
            prompt = self._get_view_prompt(character_id, view)
            image_url = self._generate_image(prompt, character_id, f"reference_{view}")
            reference_images.append(image_url)

        # Combine into reference sheet (in production, would use image compositing)
        reference_path = self.asset_library / f"{character_id}_reference_sheet.png"

        # For now, save the first view as reference
        # In production, composite all views into one sheet
        return str(reference_images[0]) if reference_images else ""

    def _get_view_prompt(self, character_id: str, view: str) -> str:
        """Get prompt for specific character view."""
        char = self.characters[character_id]
        base = char["reference_prompts"]["full_body"]

        view_suffixes = {
            "front": "front view, facing forward, standing straight",
            "side_left": "left side profile view",
            "side_right": "right side profile view",
            "three_quarter": "three-quarter view, slight angle",
            "back": "back view",
        }

        suffix = view_suffixes.get(view, "front view")
        return f"{base}, {suffix}, character reference sheet"

    def _get_asset_path(self, character_id: str, expression: str) -> Path:
        """Get file path for character asset."""
        return self.asset_library / f"{character_id}_{expression}.png"

    def _generate_image(self, prompt: str, character_id: str, expression: str) -> str:
        """
        Generate image using API (mock implementation).

        Args:
            prompt: Generation prompt
            character_id: Character ID
            expression: Expression name

        Returns:
            Image URL
        """
        # In production, this would call Flux/Midjourney/Stable Diffusion API
        # For now, return mock URL
        return f"generated://images/{character_id}_{expression}.png"

    def _save_sprite(self, image_url: str, character_id: str, expression: str) -> str:
        """
        Save sprite to asset library.

        Args:
            image_url: URL of generated image
            character_id: Character ID
            expression: Expression name

        Returns:
            Saved asset path
        """
        # In production, would download and save the image
        asset_path = self._get_asset_path(character_id, expression)

        # Update asset index
        self.asset_index[f"{character_id}_{expression}"] = {
            "path": str(asset_path),
            "url": image_url,
            "character_id": character_id,
            "expression": expression,
            "created_at": datetime.now().isoformat(),
        }

        self._save_asset_index()

        return str(asset_path)

    def _load_asset_index(self) -> dict:
        """Load asset index from file."""
        index_path = self.asset_library / "index.json"

        if index_path.exists():
            with open(index_path) as f:
                return json.load(f)

        return {}

    def _save_asset_index(self):
        """Save asset index to file."""
        index_path = self.asset_library / "index.json"

        with open(index_path, "w") as f:
            json.dump(self.asset_index, f, indent=2)

    def list_assets(self, character_id: str | None = None) -> list[dict]:
        """
        List all assets in library.

        Args:
            character_id: Optional character ID to filter by

        Returns:
            List of asset metadata
        """
        assets = []

        for key, value in self.asset_index.items():
            if character_id is None or value.get("character_id") == character_id:
                assets.append(value)

        return assets

    def get_asset_url(self, character_id: str, expression: str) -> str | None:
        """
        Get URL/path for specific character expression asset.

        Args:
            character_id: Character ID
            expression: Expression name

        Returns:
            Asset URL/path or None if not found
        """
        key = f"{character_id}_{expression}"
        return self.asset_index.get(key, {}).get("path")


class BackgroundLibrary:
    """
    Manages reusable background assets.

    This library:
    - Maintains a collection of background scenes
    - Generates new backgrounds when needed
    - Detects appropriate background from scene context
    - Ensures style consistency across backgrounds
    """

    BACKGROUNDS = {
        "classroom": {
            "prompt": "2D flat cartoon classroom, colorful, desks, chalkboard, educational posters, bright windows, children's book illustration style",
            "variations": ["daytime", "sunset"],
        },
        "park": {
            "prompt": "2D flat cartoon park, green grass, trees, playground, sunny day, blue sky, simple clean illustration",
            "variations": ["morning", "afternoon"],
        },
        "bedroom": {
            "prompt": "2D flat cartoon child's bedroom, cozy, toys, bed, colorful decorations, warm lighting",
            "variations": ["day", "night"],
        },
        "library": {
            "prompt": "2D flat cartoon library, bookshelves, reading corner, colorful books, warm atmosphere",
            "variations": [],
        },
        "forest": {
            "prompt": "2D flat cartoon magical forest, glowing plants, friendly creatures, filtered sunlight, whimsical",
            "variations": ["day", "evening"],
        },
    }

    def __init__(self, asset_path: str = "assets/backgrounds"):
        """
        Initialize the Background Library.

        Args:
            asset_path: Path to background assets directory
        """
        self.asset_path = Path(asset_path)
        self.asset_path.mkdir(parents=True, exist_ok=True)

        self._ensure_library()

    def _ensure_library(self):
        """Ensure background library exists and has index."""
        index_path = self.asset_path / "index.json"

        if not index_path.exists():
            with open(index_path, "w") as f:
                json.dump({}, f, indent=2)

    def get_or_create(self, scene_location: str, variation: str | None = None) -> str:
        """
        Get existing background or generate new one.

        Args:
            scene_location: Scene location/description
            variation: Optional variation (e.g., "day", "night")

        Returns:
            Background asset path/URL
        """
        setting = self._detect_setting(scene_location)

        if setting in self.BACKGROUNDS:
            # Check for variation
            if variation and variation in self.BACKGROUNDS[setting]["variations"]:
                background_name = f"{setting}_{variation}"
            else:
                background_name = setting

            background_path = self.asset_path / f"{background_name}.png"

            if background_path.exists():
                return str(background_path)

            # Generate if doesn't exist
            return self._generate_background(setting, variation)

        # Generate custom background
        return self._generate_custom_background(scene_location)

    def _detect_setting(self, description: str) -> str:
        """
        Detect background type from scene description.

        Args:
            description: Scene description

        Returns:
            Detected setting name
        """
        desc = description.lower()

        keywords = {
            "classroom": ["classroom", "school", "teacher", "desk", "lesson"],
            "park": ["park", "playground", "outside", "garden", " swings"],
            "bedroom": ["bedroom", "room", "home", "bed", "sleep"],
            "library": ["library", "books", "reading", "bookshelf"],
            "forest": ["forest", "woods", "trees", "nature", "magical"],
        }

        for setting, words in keywords.items():
            if any(word in desc for word in words):
                return setting

        return "park"  # Default

    def _generate_background(self, setting: str, variation: str | None = None) -> str:
        """
        Generate background image.

        Args:
            setting: Setting name
            variation: Optional variation

        Returns:
            Generated background URL
        """
        base_prompt = self.BACKGROUNDS[setting]["prompt"]

        if variation:
            base_prompt += f", {variation} lighting"

        # In production, would call image generation API
        return f"generated://backgrounds/{setting}.png"

    def _generate_custom_background(self, description: str) -> str:
        """
        Generate custom background from description.

        Args:
            description: Scene description

        Returns:
            Generated background URL
        """
        prompt = f"2D flat cartoon style, {description}, children's book illustration, bright colors, simple clean lines"

        # In production, would call image generation API
        return "generated://backgrounds/custom.png"

    def list_backgrounds(self) -> list[str]:
        """List all available background types."""
        return list(self.BACKGROUNDS.keys())
