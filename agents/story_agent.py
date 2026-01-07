"""
Story Architect Agent - Generates episode scripts with continuity.
Uses LLM to create consistent, engaging stories for children's cartoons.
"""

import json
from datetime import datetime

import yaml

from pipeline.models import Dialogue, EpisodeScript, Mood, Scene, Transition


class StoryArchitectAgent:
    """
    Generates episode scripts with scene breakdown and continuity.

    This agent uses GPT-4o or Claude to:
    - Generate complete episode scripts from concepts
    - Maintain story continuity across episodes
    - Create age-appropriate content
    - Follow series bible constraints
    - Track character development
    """

    def __init__(self, bible_path: str = "config/series_bible.yaml", llm_client=None):
        """
        Initialize the Story Architect Agent.

        Args:
            bible_path: Path to series bible YAML file
            llm_client: LLM client instance (OpenAI, Anthropic, etc.)
        """
        with open(bible_path) as f:
            self.bible = yaml.safe_load(f)

        self.llm_client = llm_client
        self.episode_memory: dict[int, dict] = {}  # In production, use Vector DB

        # Load character profiles for reference
        with open("config/character_profiles.yaml") as f:
            self.characters = yaml.safe_load(f)["characters"]

    def generate_episode(
        self, concept: str, episode_number: int, custom_instructions: str | None = None
    ) -> EpisodeScript:
        """
        Generate a complete episode script from concept.

        Args:
            concept: Episode concept or outline
            episode_number: Episode number in series
            custom_instructions: Additional custom instructions

        Returns:
            EpisodeScript object with complete script
        """
        prompt = self._build_story_prompt(concept, episode_number, custom_instructions)

        # Call LLM
        response = self._call_llm(prompt)

        # Parse response into EpisodeScript
        script = self._parse_script(response, episode_number)

        # Store in memory for continuity
        self._store_episode_memory(episode_number, script)

        return script

    def _build_story_prompt(
        self, concept: str, episode_number: int, custom_instructions: str | None = None
    ) -> str:
        """Build the prompt for story generation."""

        # Get previous episode context
        prev_context = self._get_previous_context(episode_number)

        # Get character information
        character_info = self._get_character_summary()

        prompt = f"""You are a Story Architect for a children's cartoon series called "{self.bible['series']['title']}".

# Series Bible

{yaml.dump(self.bible['series'], default_flow_style=False)}

# Characters

{character_info}

# Previous Episodes Context

{prev_context}

# Current Episode

Episode Number: {episode_number}
Concept: {concept}

# Instructions

Generate a complete episode script with:
1. A catchy title (short, memorable for kids)
2. Learning objective (what will children learn?)
3. Scene breakdown (15-50 scenes for a 2-10 minute video)
4. For each scene, provide:
   - scene_number: Sequential number
   - duration: Duration in seconds (5-30 seconds per scene)
   - description: What happens visually (action, movement)
   - characters: List of character IDs present (e.g., ["char_001", "char_002"])
   - dialogue: List of dialogue lines with format:
     * character: Character ID
     * text: What they say
     * emotion: Emotion for voice acting (happy, sad, thinking, etc.)
   - visual_prompt: Detailed prompt for image/video generation
   - mood: One of: happy, sad, tense, excited, thinking, calm, worried, surprised
   - transition: One of: fade, dissolve, wipe, cut, none
   - location: Where the scene takes place

# Story Structure

Follow this three-act structure:
- Act 1 (20%): Setup and problem introduction
- Act 2 (60%): Adventure and facing obstacles
- Act 3 (20%): Resolution and lesson learned

# Content Guidelines

- Age-appropriate for {self.bible['series']['target_age']} year olds
- Educational value: {self.bible['series']['educational_goals']}
- ALWAYS avoid: {self.bible['series']['taboos']}
- Tone: {self.bible['series']['tone']}

{f"# Additional Instructions\n\n{custom_instructions}" if custom_instructions else ""}

# Output Format

Return ONLY valid JSON in this exact format:
{{
    "title": "Episode Title",
    "learning_objective": "What children will learn",
    "summary": "2-3 sentence summary",
    "scenes": [
        {{
            "number": 1,
            "duration": 10.0,
            "description": "Visual description",
            "characters": ["char_001"],
            "dialogue": [
                {{
                    "character": "char_001",
                    "text": "Hello!",
                    "emotion": "happy"
                }}
            ],
            "visual_prompt": "Detailed image generation prompt",
            "mood": "happy",
            "transition": "fade",
            "location": "park"
        }}
    ]
}}
"""
        return prompt

    def _get_character_summary(self) -> str:
        """Get character information for prompt context."""
        summary = []
        for char in self.characters:
            summary.append(
                f"""
- {char['name']} (ID: {char['id']})
  Role: {char['role']}
  Personality: {char['personality']}
  Voice: {char['voice']['tone']}
"""
            )
        return "\n".join(summary)

    def _get_previous_context(self, episode_number: int, window: int = 5) -> str:
        """
        Get context from previous episodes for continuity.

        Args:
            episode_number: Current episode number
            window: How many previous episodes to consider

        Returns:
            Formatted context string
        """
        if episode_number <= 1:
            return "First episode - introduce main characters and setting."

        context = []
        for ep in range(max(1, episode_number - window), episode_number):
            if ep in self.episode_memory:
                mem = self.episode_memory[ep]
                context.append(
                    f"Episode {ep}: {mem['title']}\n"
                    f"Summary: {mem['summary']}\n"
                    f"Characters: {', '.join(mem['characters'])}\n"
                    f"Events: {', '.join(mem['events'][:3])}"  # First 3 events
                )

        return "\n\n".join(context) if context else "No previous context."

    def _call_llm(self, prompt: str) -> str:
        """
        Call the LLM API.

        Args:
            prompt: The prompt to send

        Returns:
            LLM response text
        """
        if self.llm_client is None:
            raise RuntimeError(
                "LLM client not configured. Please provide an OpenAI or Anthropic client."
            )

        # This will be implemented based on the client type
        # For now, return mock response
        return self._mock_llm_response(prompt)

    def _mock_llm_response(self, prompt: str) -> str:
        """
        Mock LLM response for testing (to be replaced with actual API call).
        """
        mock_script = {
            "title": "The Sharing Adventure",
            "learning_objective": "Learn the importance of sharing with friends",
            "summary": "Luna and Otto want to play with the same toy. They learn that taking turns and sharing makes playing together more fun for everyone.",
            "scenes": [
                {
                    "number": 1,
                    "duration": 10.0,
                    "description": "Luna and Otto in the park, both reaching for a colorful ball",
                    "characters": ["char_001", "char_002"],
                    "dialogue": [
                        {
                            "character": "char_001",
                            "text": "I want to play with the ball!",
                            "emotion": "excited",
                        },
                        {
                            "character": "char_002",
                            "text": "Me too! Let me play first!",
                            "emotion": "excited",
                        },
                    ],
                    "visual_prompt": "2D flat cartoon style, 7-year-old girl Luna with purple pigtails and 7-year-old boy Otto with messy orange hair in a park, both reaching for a colorful ball, bright colors, simple clean lines",
                    "mood": "excited",
                    "transition": "fade",
                    "location": "park",
                },
                {
                    "number": 2,
                    "duration": 15.0,
                    "description": "Luna and Otto looking unhappy, each holding one side of the ball",
                    "characters": ["char_001", "char_002"],
                    "dialogue": [
                        {
                            "character": "char_001",
                            "text": "This isn't fun. We're not playing at all.",
                            "emotion": "sad",
                        },
                        {
                            "character": "char_002",
                            "text": "You're right. What can we do?",
                            "emotion": "thinking",
                        },
                    ],
                    "visual_prompt": "2D flat cartoon style, Luna and Otto looking unhappy in a park, both holding one side of a colorful ball between them, cloudy expression, bright colors",
                    "mood": "sad",
                    "transition": "dissolve",
                    "location": "park",
                },
                {
                    "number": 3,
                    "duration": 12.0,
                    "description": "Zola appears and talks to them",
                    "characters": ["char_001", "char_002", "char_003"],
                    "dialogue": [
                        {
                            "character": "char_003",
                            "text": "I see two friends who want to play. Maybe there's a way to play together?",
                            "emotion": "happy",
                        },
                        {
                            "character": "char_001",
                            "text": "Together? Like... taking turns?",
                            "emotion": "thinking",
                        },
                        {
                            "character": "char_003",
                            "text": "Exactly! Or even better, playing together!",
                            "emotion": "happy",
                        },
                    ],
                    "visual_prompt": "2D flat cartoon style, wise elderly woman Zola with silver hair appearing in the park, talking to Luna and Otto who look thoughtful, magical gentle atmosphere, bright colors",
                    "mood": "thinking",
                    "transition": "fade",
                    "location": "park",
                },
                {
                    "number": 4,
                    "duration": 20.0,
                    "description": "Luna and Otto playing catch together, both laughing",
                    "characters": ["char_001", "char_002"],
                    "dialogue": [
                        {
                            "character": "char_001",
                            "text": "This is so much more fun!",
                            "emotion": "happy",
                        },
                        {
                            "character": "char_002",
                            "text": "Yeah! Playing together is the best!",
                            "emotion": "happy",
                        },
                        {
                            "character": "char_001",
                            "text": "I'm glad we shared the ball!",
                            "emotion": "happy",
                        },
                    ],
                    "visual_prompt": "2D flat cartoon style, Luna and Otto playing catch with a colorful ball in a sunny park, both laughing and joyful, dynamic action pose, bright cheerful colors",
                    "mood": "happy",
                    "transition": "fade",
                    "location": "park",
                },
                {
                    "number": 5,
                    "duration": 10.0,
                    "description": "Luna and Otto walking home together, looking happy",
                    "characters": ["char_001", "char_002"],
                    "dialogue": [
                        {
                            "character": "char_001",
                            "text": "Today I learned that sharing makes everything more fun!",
                            "emotion": "happy",
                        },
                        {
                            "character": "char_002",
                            "text": "Me too! Best friends always find a way to play together!",
                            "emotion": "happy",
                        },
                    ],
                    "visual_prompt": "2D flat cartoon style, Luna and Otto walking away from camera on a park path, arms around each other's shoulders, sunset sky, heartwarming scene, bright colors",
                    "mood": "happy",
                    "transition": "none",
                    "location": "park",
                },
            ],
        }

        return json.dumps(mock_script, indent=2)

    def _parse_script(self, response: str, episode_number: int) -> EpisodeScript:
        """
        Parse LLM response into EpisodeScript object.

        Args:
            response: JSON response from LLM
            episode_number: Episode number

        Returns:
            EpisodeScript object
        """
        try:
            data = json.loads(response)

            # Parse scenes
            scenes = []
            total_duration = 0.0

            for scene_data in data.get("scenes", []):
                # Parse dialogue
                dialogue_list = []
                for dlg in scene_data.get("dialogue", []):
                    dialogue_list.append(
                        Dialogue(
                            character=dlg["character"],
                            text=dlg["text"],
                            emotion=dlg.get("emotion"),
                            pause_after=dlg.get("pause_after", 0.5),
                        )
                    )

                # Create scene
                scene = Scene(
                    number=scene_data["number"],
                    duration=float(scene_data["duration"]),
                    description=scene_data["description"],
                    characters=scene_data["characters"],
                    dialogue=dialogue_list,
                    visual_prompt=scene_data["visual_prompt"],
                    mood=Mood(scene_data["mood"]),
                    transition=Transition(scene_data.get("transition", "fade")),
                    location=scene_data.get("location"),
                )

                scenes.append(scene)
                total_duration += scene.duration

            # Create episode script
            script = EpisodeScript(
                episode_number=episode_number,
                title=data["title"],
                total_duration=total_duration,
                learning_objective=data["learning_objective"],
                scenes=scenes,
                summary=data["summary"],
            )

            return script

        except (json.JSONDecodeError, KeyError) as e:
            raise ValueError(f"Failed to parse script response: {e}")

    def _store_episode_memory(self, episode_number: int, script: EpisodeScript):
        """
        Store episode information in memory for continuity.

        Args:
            episode_number: Episode number
            script: Episode script to store
        """
        self.episode_memory[episode_number] = {
            "title": script.title,
            "summary": script.summary,
            "characters": script.character_list,
            "learning_objective": script.learning_objective,
            "events": self._extract_events(script),
            "created_at": datetime.now().isoformat(),
        }

    def _extract_events(self, script: EpisodeScript) -> list[str]:
        """
        Extract key events from script for future reference.

        Args:
            script: Episode script

        Returns:
            List of key events
        """
        events = []

        for scene in script.scenes:
            # Extract from scene description
            if scene.description:
                events.append(f"Scene {scene.number}: {scene.description[:50]}...")

            # Extract from dialogue
            for dialogue in scene.dialogue:
                if len(dialogue.text) > 20:
                    events.append(f"{dialogue.character}: {dialogue.text[:50]}...")

        return events[:10]  # Keep top 10 events

    def get_character_info(self, character_id: str) -> dict | None:
        """
        Get information about a specific character.

        Args:
            character_id: Character ID

        Returns:
            Character information dict or None
        """
        for char in self.characters:
            if char["id"] == character_id:
                return char
        return None

    def suggest_next_concept(self, current_episode: int) -> str:
        """
        Suggest a concept for the next episode based on continuity.

        Args:
            current_episode: Current episode number

        Returns:
            Suggested concept
        """
        # In production, this would use the series bible arc
        suggestions = [
            "Luna and Otto learn about honesty when Otto accidentally breaks something",
            "The friends discover the importance of being patient while waiting for something special",
            "Luna and Otto help a new friend feel welcome in their magical forest",
            "An adventure where the characters learn to appreciate differences in others",
            "Luna and Otto work together to solve a challenging puzzle",
        ]

        # Rotate through suggestions based on episode number
        return suggestions[current_episode % len(suggestions)]
