"""
Prompt Templates - Reusable prompt templates for LLM interactions.
Centralizes prompt engineering for consistency.
"""


class StoryPrompts:
    """Prompt templates for story generation."""

    @staticmethod
    def generate_script(
        series_bible: str, characters: str, previous_context: str, concept: str, episode_number: int
    ) -> str:
        """Generate script writing prompt."""
        return f"""You are a Story Architect for a children's cartoon series.

# Series Bible

{series_bible}

# Characters

{characters}

# Previous Episodes Context

{previous_context}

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
   - characters: List of character IDs present
   - dialogue: List of dialogue lines with character, text, emotion
   - visual_prompt: Detailed prompt for image/video generation
   - mood: One of: happy, sad, tense, excited, thinking, calm, worried, surprised
   - transition: One of: fade, dissolve, wipe, cut, none
   - location: Where the scene takes place

Follow three-act structure:
- Act 1 (20%): Setup and problem introduction
- Act 2 (60%): Adventure and facing obstacles
- Act 3 (20%): Resolution and lesson learned

Age-appropriate for 6-8 year olds. Educational value. No violence or scary content.

Return ONLY valid JSON.
"""

    @staticmethod
    def suggest_next_concept(series_arcs: str, previous_episodes: str, character_arcs: str) -> str:
        """Generate concept suggestion prompt."""
        return f"""You are a Story Planner for a children's cartoon series.

# Season Arcs

{series_arcs}

# Previous Episodes

{previous_episodes}

# Character Development

{character_arcs}

Suggest an engaging concept for the next episode that:
1. Advances the season arc
2. Develops character growth
3. Teaches a valuable lesson
4. Is age-appropriate for 6-8 year olds

Return the concept in 2-3 sentences.
"""


class VisualPrompts:
    """Prompt templates for visual generation."""

    @staticmethod
    def generate_scene_prompt(characters: list, mood: str, action: str, location: str) -> str:
        """Generate visual prompt for scene."""
        char_desc = ", ".join(characters) if characters else "No characters"

        return f"""2D flat cartoon style, children's illustration, bright colors.

Characters: {char_desc}
Setting: {location}
Action: {action}
Mood: {mood}

Style: Simple clean lines, flat colors, no shading,
consistent character designs, educational content safe for children.
""".strip()

    @staticmethod
    def style_suffix() -> str:
        """Get standard style suffix for prompts."""
        return (
            ", consistent art style, same character, 2D flat cartoon, "
            "bright colors, simple clean lines, children's book illustration style"
        )


class QCPrompts:
    """Prompt templates for quality control."""

    @staticmethod
    def image_qc() -> str:
        """Generate image QC prompt."""
        return """You are a Quality Control specialist for children's cartoon series production.

Analyze the provided image and evaluate:

1. Character Consistency (0-1): Does the character match expected appearance?
2. No Glitches (0-1): Any extra fingers, distorted faces, missing limbs, or artifacts?
3. Style Consistency (0-1): Does it match 2D flat cartoon style consistently?
4. Overall Quality (0-1): Is it suitable for professional children's content?
5. Child-Appropriate (true/false): Is content appropriate for children 6-8?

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

    @staticmethod
    def video_qc(scene_description: str, characters: list, mood: str) -> str:
        """Generate video QC prompt."""
        return f"""You are a Video Quality Control specialist for children's cartoons.

Scene Context:
- Description: {scene_description}
- Characters: {', '.join(characters) if characters else 'None'}
- Mood: {mood}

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

    @staticmethod
    def script_qc() -> str:
        """Generate script QC prompt."""
        return """You are a Script Quality Control specialist for children's content.

Evaluate the episode script on:

1. Structure (0-1): Does it follow proper three-act structure?
2. Content Appropriateness (0-1): Is content suitable for 6-8 year olds?
3. Character Consistency (0-1): Do characters behave consistently?
4. Educational Value (0-1): Is there a clear learning objective?

Return ONLY JSON:
{
    "structure": <score 0-1>,
    "content_appropriate": <score 0-1>,
    "character_consistency": <score 0-1>,
    "educational_value": <score 0-1>,
    "issues": ["list of issues"],
    "suggestions": ["improvements"]
}
"""


class MetadataPrompts:
    """Prompt templates for metadata generation."""

    @staticmethod
    def generate_title(episode_number: int, script_summary: str) -> str:
        """Generate title prompt."""
        return f"""Create a catchy, memorable title for a children's cartoon episode.

Episode {episode_number}
Summary: {script_summary}

Requirements:
- Short and catchy for kids 6-8 years old
- Memorable and fun
- Under 10 words
- Indicates what the episode is about

Return ONLY the title, no additional text.
"""

    @staticmethod
    def generate_description(
        episode_number: int, title: str, learning_objective: str, characters: list, summary: str
    ) -> str:
        """Generate YouTube description prompt."""
        char_list = ", ".join(characters) if characters else "Luna and Otto"

        return f"""Create an engaging YouTube video description for a children's cartoon episode.

Episode: {episode_number}
Title: {title}
Learning: {learning_objective}
Characters: {char_list}
Summary: {summary}

Format:
🎬 Episode [number]: [title]

📚 In this episode, we learn about: [objectives]

👥 Featuring: [characters]

🌟 The Learning Adventures - Fun educational cartoons for kids!

🔔 Subscribe for new episodes every week!

#KidsCartoon #Educational #Learning

Return ONLY the formatted description.
"""

    @staticmethod
    def generate_tags(title: str, learning_objective: str, characters: list) -> str:
        """Generate tags prompt."""
        return f"""Generate relevant YouTube tags for a children's cartoon episode.

Title: {title}
Learning: {learning_objective}
Characters: {', '.join(characters) if characters else ''}

Return 10-15 relevant tags as a comma-separated list.
Focus on: kids content, educational content, learning, cartoons.
"""

    @staticmethod
    def generate_thumbnail_prompt(title: str, main_characters: list, mood: str) -> str:
        """Generate thumbnail prompt."""
        chars = ", ".join(main_characters[:2]) if main_characters else "Luna and Otto"

        return f"""Create a YouTube thumbnail prompt for a children's cartoon.

Title: {title}
Characters: {chars}
Mood: {mood}

The thumbnail should be:
- Eye-catching for kids
- Bright, colorful
- Clear and readable
- Exciting and fun
- 1280x720 aspect ratio

Describe the thumbnail scene in detail for image generation.
Return ONLY the visual description, no additional text.
"""


class MusicPrompts:
    """Prompt templates for music generation."""

    @staticmethod
    def background_music(mood: str, duration: int = 30) -> str:
        """Generate background music prompt."""
        mood_prompts = {
            "happy": "Upbeat, cheerful children's cartoon music, bright, playful, major key, simple melody, happy feeling, piano, drums, bass, xylophone, 120-140 BPM",
            "sad": "Gentle, soft, sympathetic music for children's cartoon, slow tempo, minor key but not too dark, comforting, piano, soft strings, flute, 60-80 BPM",
            "tense": "Mild suspense music for children's cartoon, not scary, curious feeling, moderate tempo, playful mystery, pizzicato strings, light percussion, 100-120 BPM",
            "excited": "Celebratory, energetic children's cartoon music, triumphant, fast tempo, major key, building energy, brass, drums, full orchestra, 140-160 BPM",
            "thinking": "Pensive, curious music, light and playful, wonder, moderate tempo, inquisitive feeling, music box, light piano, chimes, 90-110 BPM",
            "calm": "Peaceful, relaxing children's cartoon music, gentle, soothing, slow tempo, safe feeling, soft pads, gentle piano, flute, 60-80 BPM",
            "worried": "Gentle concern music, not scary, mild tension, hopeful, piano with soft strings",
            "surprised": "Surprise and wonder music, playful, upbeat, light and energetic",
        }

        base = mood_prompts.get(mood.lower(), mood_prompts["happy"])

        return f"""{base}

Duration: {duration} seconds
Style: Children's cartoon
Target audience: 6-8 year olds
Instrumentation: Bright and friendly
Quality: Professional broadcast quality
"""

    @staticmethod
    def theme_song(title: str, lyrics: str | None = None) -> str:
        """Generate theme song prompt."""
        base_lyrics = (
            lyrics
            or """Come along on an adventure,
With Luna and Otto too!
Every day we're learning,
Something brand and new!

The Learning Adventures,
Where friends become your team,
Exploring worlds together,
Living out a dream!"""
        )

        return f"""Create a catchy children's cartoon theme song called "{title}".

Lyrics:
{base_lyrics}

Requirements:
- Upbeat and memorable melody
- Simple lyrics kids can sing along to
- Bright instrumentation (drums, bass, keyboards, possibly guitar)
- Family-friendly and energizing
- 30 seconds duration
- Major key, happy feeling
- Something that gets stuck in your head (earworm)

Style: Children's cartoon theme song
Tempo: Fast and energetic
Target: Children 6-8 years old
"""


class SFXPrompts:
    """Prompt templates for sound effects."""

    @staticmethod
    def get_sfx_prompt(sfx_name: str) -> str:
        """Get SFX generation prompt."""
        sfx_prompts = {
            "footsteps": "Light footsteps on grass, cartoon style, not heavy, gentle and playful",
            "magic_sparkle": "Magical sparkle sound effect, gentle chimes, sparkly, whimsical, cartoon magic",
            "birds_chirping": "Birds chirping in a park, happy nature sounds, light and cheerful",
            "wind_leaves": "Wind rustling through leaves, gentle nature sound, peaceful",
            "surprise_gas": "Surprise gasp sound, cartoon style, not scary, playful surprise",
            "hmm_thinking": "Thinking sound, hmm tone, curious, wondering, cartoon thinking effect",
            "whoosh": "Whoosh transition sound, quick and light, scene change effect",
            "ding": "Ding sound for new idea, bright bell tone, cheerful notification",
            "sparkle": "Sparkle discovery sound, magical chime, wonder and excitement",
        }

        return sfx_prompts.get(sfx_name.lower(), f"{sfx_name} sound effect, cartoon style")


# Prompt builder class
class PromptBuilder:
    """Builds complex prompts from templates."""

    def __init__(self):
        self.story = StoryPrompts()
        self.visual = VisualPrompts()
        self.qc = QCPrompts()
        self.metadata = MetadataPrompts()
        self.music = MusicPrompts()
        self.sfx = SFXPrompts()

    def build_scene_visual_prompt(
        self, scene, character_prompts: dict[str, str], background_library
    ) -> str:
        """Build complete scene visual prompt."""
        # Get character prompts
        chars = []
        for char_id in scene.characters:
            if char_id in character_prompts:
                chars.append(character_prompts[char_id])

        # Get background
        bg = background_library.get_or_create(scene)

        # Build prompt
        return self.visual.generate_scene_prompt(
            characters=chars,
            mood=scene.mood.value if hasattr(scene.mood, "value") else scene.mood,
            action=scene.description,
            location=scene.location or bg,
        )

    def build_character_prompt(
        self, character_id: str, expression: str, character_profiles: dict
    ) -> str:
        """Build character generation prompt."""
        if character_id not in character_profiles:
            return ""

        char = character_profiles[character_id]
        base = char["reference_prompts"]["full_body"]
        expr = char["reference_prompts"]["expressions"].get(expression, "")

        prompt = f"{base}, {expr}" if expr else base
        return prompt + self.visual.style_suffix()

    def build_dialogue_audio_prompt(
        self, dialogue_text: str, emotion: str, character_name: str
    ) -> str:
        """Build audio generation prompt for dialogue."""
        return f"""Generate speech for {character_name}.

Text: "{dialogue_text}"
Emotion: {emotion}
Style: Children's cartoon voice acting, expressive and clear
Age-appropriate: 6-8 years old audience
Clarity: Very clear and intelligible
Naturalness: Sound natural, not robotic
"""
