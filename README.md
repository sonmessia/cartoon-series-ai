<!-- ## Cartoon Series AI 🎬 -->

Automated 2D Cartoon Series Production Pipeline for Children's Content.

Generate complete cartoon episodes (2-10 minutes) from simple concepts using AI. Includes script generation, character consistency, animation, voice-over, music, and publishing-ready output.

## Features

- **📝 Automated Script Generation**: GPT-4o powered story architect with episode continuity
- **🎨 Character Consistency**: Maintain visual consistency across all scenes
- **🎥 Video Generation**: Multi-provider support (Runway, Kling, Luma, Pika)
- **🔊 Audio Production**: ElevenLabs voices, Suno music, sound effects
- **🔧 Video Assembly**: FFmpeg-based assembly with subtitles and metadata
- **✅ Quality Control**: AI-powered QC for all generated assets
- **📦 Production Ready**: YouTube-ready output with metadata

## Architecture

```
cartoon-series-ai/
├── config/                    # Configuration files
│   ├── workflow_config.yaml   # Main pipeline config
│   ├── series_bible.yaml      # Series guidelines
│   ├── character_profiles.yaml # Character definitions
│   └── audio_config.yaml      # Audio settings
├── agents/                    # AI agents
│   ├── story_agent.py         # Script generation
│   ├── scene_agent.py         # Scene prompts
│   └── qc_agent.py            # Quality control
├── pipeline/                  # Processing pipeline
│   ├── models.py              # Data models
│   ├── character_engine.py    # Character consistency
│   ├── video_generator.py     # Video generation
│   ├── audio_engine.py        # Audio production
│   └── assembler.py           # Video assembly
├── utils/                     # Utilities
│   ├── api_clients.py         # API wrappers
│   └── prompts.py             # Prompt templates
├── workflows/                 # Orchestration
│   └── full_pipeline.py       # Main pipeline
├── assets/                    # Generated assets
├── output/                    # Final videos
└── main.py                    # CLI entry point
```

## Quick Start

### 1. Installation

This project uses [uv](https://github.com/astral-sh/uv) for package management.

```bash
# Clone or navigate to project
cd cartoon-series-ai

# Install uv (if not already installed)
pip install uv
# Or: curl -LsSf https://astral.sh/uv/install.sh | sh

# Install project dependencies
uv sync

# Install FFmpeg (required for video assembly)
# Ubuntu/Debian:
sudo apt-get install ffmpeg

# macOS:
brew install ffmpeg

# Windows: Download from https://ffmpeg.org/download.html
```

**See [UV_GUIDE.md](UV_GUIDE.md) for detailed uv usage instructions.**

### 2. Configuration

```bash
# Set up API keys as environment variables
export OPENAI_API_KEY="your-openai-key"
export ELEVENLABS_API_KEY="your-elevenlabs-key"
export RUNWAY_API_KEY="your-runway-key"
# ... other keys

# Or create .env file:
cat > .env << EOF
OPENAI_API_KEY=your-openai-key
ELEVENLABS_API_KEY=your-elevenlabs-key
RUNWAY_API_KEY=your-runway-key
FLUX_API_KEY=your-flux-key
SUNO_API_KEY=your-suno-key
EOF
```

### 3. Validate Setup

```bash
uv run python main.py validate
```

### 4. Produce Your First Episode

```bash
uv run python main.py produce \
  --concept "Luna and Otto learn about sharing toys with friends" \
  --episode 1
```

## Usage

### Produce Single Episode

```bash
uv run python main.py produce \
  --concept "Episode concept here" \
  --episode 1 \
  --output ./output
```

### Batch Production

Create `episodes.json`:

```json
[
  { "concept": "Luna and Otto learn about sharing" },
  { "concept": "The friends discover a magical forest" },
  { "concept": "Learning to be patient while waiting" }
]
```

Run batch:

```bash
uv run python main.py batch --file episodes.json --start-episode 1
```

### Suggest Next Concept

```bash
uv run python main.py suggest --save concept.txt
```

### Skip Quality Control (for testing)

```bash
uv run python main.py produce \
  --concept "Test episode" \
  --episode 1 \
  --skip-qc
```

## Configuration

### Series Bible (`config/series_bible.yaml`)

Define your series:

- Title, tone, target age
- Educational goals
- Content taboos
- Season arcs

### Character Profiles (`config/characters_profiles.yaml`)

Define characters:

- Appearance and personality
- Voice settings
- Expression prompts
- Character arcs

### Workflow Config (`config/workflow_config.yaml`)

Pipeline settings:

- API keys
- Quality thresholds
- Processing options
- Output formats

## Pipeline Flow

```
1. Story Generation
   └─ GPT-4o generates script with 15-50 scenes

2. Character & Background Assets
   ├─ Generate character expressions
   └─ Generate reusable backgrounds

3. Video Generation (parallel)
   ├─ Keyframe images
   └─ Animation (Runway/Kling/Luma)

4. Quality Control
   └─ Vision-based validation

5. Audio Production
   ├─ Voice-overs (ElevenLabs)
   ├─ Background music (Suno)
   └─ Sound effects

6. Assembly
   ├─ FFmpeg video assembly
   ├─ Subtitle generation
   └─ Metadata creation

7. Output
   ├─ episode_001.mp4
   ├─ episode_001_subtitled.mp4
   ├─ episode_001_thumbnail.jpg
   └─ episode_001_metadata.json
```

## API Integrations

| Service         | Purpose           | Pricing          |
| --------------- | ----------------- | ---------------- |
| OpenAI GPT-4o   | Script generation | ~$5-15/episode   |
| ElevenLabs      | Voice generation  | ~$5-10/episode   |
| Runway Gen-3    | Video animation   | ~$20-40/episode  |
| Flux/Midjourney | Image generation  | ~$5-15/episode   |
| Suno AI         | Music generation  | ~$10-20 one-time |

**Estimated cost per episode**: $40-85 (after initial asset creation)

## Customization

### Add New Characters

Edit `config/character_profiles.yaml`:

```yaml
characters:
  - id: "char_003"
    name: "New Character"
    role: "Supporting"
    personality: "Traits"
    appearance: { ... }
    voice:
      elevenlabs_id: "voice_id"
    reference_prompts:
      full_body: "Character description"
      expressions: { ... }
```

### Modify Art Style

Edit character prompts in `character_profiles.yaml` and scene prompts in `agents/scene_agent.py`.

### Adjust Video Length

Modify `scenes_per_episode` in `series_bible.yaml` and adjust scene durations in the story agent.

## Development

### Running Tests

```bash
uv run pytest tests/ -v --cov
```

### Code Quality

```bash
# Format code
uv run black .

# Lint
uv run ruff check .

# Type check
uv run mypy .
```

## Troubleshooting

### FFmpeg not found

```
Error: FFmpeg failed
```

**Solution**: Install FFmpeg (see Installation section)

### API Key errors

```
Error: API key not configured
```

**Solution**: Set environment variables or update `.env` file

### Module import errors

```
ModuleNotFoundError: No module named 'xxx'
```

**Solution**: Run `uv sync` to install dependencies

### UV errors

```
Error: uv command not found
```

**Solution**: Install uv with `pip install uv` or see [UV_GUIDE.md](UV_GUIDE.md)

### Video assembly fails

```
Error: FFmpeg failed
```

**Solution**: Check video clip URLs are accessible and format is supported

## Project Status

- ✅ Complete project structure
- ✅ Configuration files
- ✅ Data models
- ✅ Agent modules (story, scene, QC)
- ✅ Pipeline modules (character, video, audio, assembler)
- ✅ API clients
- ✅ Prompt templates
- ✅ Main orchestration
- ✅ CLI interface

### Next Steps for Production

1. **API Integration**: Replace mock API calls with real implementations
2. **Asset Storage**: Implement S3/cloud storage integration
3. **Vector Database**: Add Pinecone/Weaviate for episode memory
4. **n8n Integration**: Build n8n workflow for no-code automation
5. **YouTube Upload**: Implement YouTube API integration
6. **Monitoring**: Add detailed logging and metrics

## License

MIT License - See LICENSE file for details

## Contributing

Contributions welcome! Please open an issue or submit a pull request.

## Acknowledgments

- Built for the AI Video Content Creator community
- Inspired by the research on AI-generated cartoon series
- Powered by OpenAI, ElevenLabs, Runway, and other AI platforms
