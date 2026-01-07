"""
Main Entry Point - Command-line interface for Cartoon Series AI production.
"""

import asyncio
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from workflows.full_pipeline import CartoonSeriesPipeline, produce_episode_from_concept


def print_banner():
    """Print welcome banner."""
    print(
        """
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║        🎬 Cartoon Series AI - Production Pipeline            ║
║                                                              ║
║   Automated 2D Cartoon Series Production for Children        ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
    """
    )


async def produce_single_episode(args):
    """Produce a single episode from command-line args."""
    pipeline = CartoonSeriesPipeline(args.config)

    print(f"\n🎯 Producing Episode {args.episode}")
    print(f"📝 Concept: {args.concept}")
    print(f"📂 Output: {args.output}")
    print()

    result = await pipeline.produce_episode(
        concept=args.concept,
        episode_number=args.episode,
        output_dir=args.output,
        skip_qc=args.skip_qc,
    )

    if "error" not in result:
        print("\n✨ Episode production successful!")
        print(f"   📹 Video: {result['video_path']}")
        print(f"   💬 Subtitles: {result['subtitle_path']}")
        print(f"   🖼️  Thumbnail: {result['thumbnail_path']}")
        return 0
    else:
        print(f"\n❌ Production failed: {result.get('error')}")
        return 1


async def produce_from_batch(args):
    """Produce episodes from a batch file."""
    import json

    with open(args.batch_file) as f:
        episodes = json.load(f)

    pipeline = CartoonSeriesPipeline(args.config)

    print(f"\n📦 Producing {len(episodes)} episodes from batch file")
    print()

    results = await pipeline.produce_season(
        concepts=[ep["concept"] for ep in episodes],
        start_episode=args.start_episode,
        output_dir=args.output,
    )

    successful = sum(1 for r in results if "error" not in r)
    print(f"\n✨ Batch production complete: {successful}/{len(results)} successful")

    return 0 if successful == len(results) else 1


async def suggest_concept(args):
    """Suggest a concept for the next episode."""
    pipeline = CartoonSeriesPipeline(args.config)

    concept = pipeline.get_next_concept()

    print("\n💡 Suggested Concept:")
    print(f"   {concept}")
    print()

    # Save to file if requested
    if args.save:
        with open(args.save, "w") as f:
            f.write(concept)
        print(f"✓ Saved to: {args.save}")

    return 0


async def validate_config(args):
    """Validate configuration files."""
    from pathlib import Path

    import yaml

    print("\n🔍 Validating configuration files...")

    config_files = [
        "config/workflow_config.yaml",
        "config/series_bible.yaml",
        "config/character_profiles.yaml",
        "config/audio_config.yaml",
    ]

    all_valid = True

    for config_file in config_files:
        config_path = Path(config_file)

        if not config_path.exists():
            print(f"   ✗ {config_file}: File not found")
            all_valid = False
            continue

        try:
            with open(config_path) as f:
                yaml.safe_load(f)
            print(f"   ✓ {config_file}: Valid")
        except yaml.YAMLError as e:
            print(f"   ✗ {config_file}: {e}")
            all_valid = False

    # Check directories
    required_dirs = ["assets/characters", "assets/backgrounds", "assets/audio", "output", "temp"]

    for dir_path in required_dirs:
        path = Path(dir_path)
        if not path.exists():
            print(f"   ⚠ {dir_path}: Creating directory")
            path.mkdir(parents=True, exist_ok=True)
        else:
            print(f"   ✓ {dir_path}: Exists")

    # Check API keys
    print("\n🔑 Checking API keys...")
    required_keys = {
        "OPENAI_API_KEY": "OpenAI (Script Generation)",
        "ELEVENLABS_API_KEY": "ElevenLabs (Voice Generation)",
        "RUNWAY_API_KEY": "Runway (Video Generation)",
    }

    import os

    for key, description in required_keys.items():
        if os.getenv(key):
            print(f"   ✓ {key}: Set ({description})")
        else:
            print(f"   ⚠ {key}: Not set ({description})")

    if all_valid:
        print("\n✨ Configuration is valid!")
    else:
        print("\n⚠️  Some configuration files have errors")

    return 0 if all_valid else 1


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Cartoon Series AI - Automated Production Pipeline",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Produce a single episode
  python main.py produce --concept "Luna learns about sharing" --episode 1

  # Produce from batch file
  python main.py batch --file episodes.json

  # Suggest next concept
  python main.py suggest

  # Validate configuration
  python main.py validate
        """,
    )

    subparsers = parser.add_subparsers(dest="command", help="Command to execute")

    # Produce command
    produce_parser = subparsers.add_parser("produce", help="Produce a single episode")
    produce_parser.add_argument("--concept", required=True, help="Episode concept")
    produce_parser.add_argument("--episode", type=int, default=1, help="Episode number")
    produce_parser.add_argument(
        "--config", default="config/workflow_config.yaml", help="Config path"
    )
    produce_parser.add_argument("--output", default="./output", help="Output directory")
    produce_parser.add_argument("--skip-qc", action="store_true", help="Skip quality control")

    # Batch command
    batch_parser = subparsers.add_parser("batch", help="Produce from batch file")
    batch_parser.add_argument("--file", required=True, dest="batch_file", help="Batch JSON file")
    batch_parser.add_argument("--start-episode", type=int, default=1, help="Start episode number")
    batch_parser.add_argument("--config", default="config/workflow_config.yaml", help="Config path")
    batch_parser.add_argument("--output", default="./output", help="Output directory")

    # Suggest command
    suggest_parser = subparsers.add_parser("suggest", help="Suggest next episode concept")
    suggest_parser.add_argument(
        "--config", default="config/workflow_config.yaml", help="Config path"
    )
    suggest_parser.add_argument("--save", help="Save concept to file")

    # Validate command
    validate_parser = subparsers.add_parser("validate", help="Validate configuration")

    args = parser.parse_args()

    # Print banner
    print_banner()

    # Execute command
    if args.command == "produce":
        return asyncio.run(produce_single_episode(args))
    elif args.command == "batch":
        return asyncio.run(produce_from_batch(args))
    elif args.command == "suggest":
        return asyncio.run(suggest_concept(args))
    elif args.command == "validate":
        return asyncio.run(validate_config(args))
    else:
        parser.print_help()
        return 0


if __name__ == "__main__":
    sys.exit(main())
