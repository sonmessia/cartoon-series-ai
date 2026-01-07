"""
Full Pipeline - Complete automated cartoon series production pipeline.
Orchestrates all components to produce episodes from concept to final video.
"""

import asyncio
import json
from datetime import datetime
from pathlib import Path

from agents.qc_agent import VisionQCAgent
from agents.scene_agent import ScenePromptGenerator
from agents.story_agent import StoryArchitectAgent
from pipeline.assembler import RegenerationLoop, VideoAssembler
from pipeline.audio_engine import AudioEngine
from pipeline.character_engine import BackgroundLibrary, CharacterConsistencyEngine
from pipeline.models import EpisodeMetadata, EpisodeScript, GeneratedAsset
from pipeline.video_generator import VideoGenerator
from utils.api_clients import create_client
from utils.prompts import PromptBuilder


class CartoonSeriesPipeline:
    """
    Complete automated cartoon series production pipeline.

    This pipeline:
    1. Generates scripts from concepts
    2. Creates character assets with consistency
    3. Generates video clips
    4. Produces audio (voices, music, SFX)
    5. Assembles final video
    6. Runs quality control throughout
    7. Generates metadata for publishing
    """

    def __init__(self, config_path: str = "config/workflow_config.yaml"):
        """
        Initialize the Cartoon Series Pipeline.

        Args:
            config_path: Path to configuration file
        """
        # Load configuration
        from pipeline.models import PipelineConfig

        self.config = PipelineConfig.from_yaml(config_path)

        # Initialize LLM client
        self.llm_client = create_client(
            "openai" if "openai" in self.config.api_keys else "anthropic",
            api_key=self.config.api_keys.get("openai") or self.config.api_keys.get("anthropic"),
        )

        # Initialize components
        self.story_agent = StoryArchitectAgent(
            bible_path="config/series_bible.yaml", llm_client=self.llm_client
        )

        self.scene_generator = ScenePromptGenerator(
            character_profiles_path="config/character_profiles.yaml"
        )

        self.character_engine = CharacterConsistencyEngine()
        self.background_library = BackgroundLibrary()

        self.video_generator = VideoGenerator(
            {
                "api_keys": self.config.api_keys,
                "processing_settings": self.config.processing_settings,
                "storage_paths": self.config.storage_paths,
                "output": self.config.storage_paths,  # Will add output config
            }
        )

        self.audio_engine = AudioEngine(
            {"api_keys": self.config.api_keys, "storage_paths": self.config.storage_paths}
        )

        self.assembler = VideoAssembler(
            {
                "storage_paths": self.config.storage_paths,
                "output": {
                    "width": 1920,
                    "height": 1080,
                    "fps": 30,
                    "video_codec": "libx264",
                    "video_preset": "slow",
                    "video_crf": 23,
                    "audio_codec": "aac",
                    "audio_bitrate": "192k",
                },
            }
        )

        self.qc_agent = VisionQCAgent(self.config.quality_settings)
        self.regen_loop = RegenerationLoop(self.qc_agent)

        self.prompt_builder = PromptBuilder()

        # Asset storage
        self.generated_assets: dict[str, list[GeneratedAsset]] = {
            "characters": [],
            "backgrounds": [],
            "videos": [],
            "audio": [],
        }

    async def produce_episode(
        self, concept: str, episode_number: int, output_dir: str = "./output", skip_qc: bool = False
    ) -> dict:
        """
        Complete episode production workflow.

        Args:
            concept: Episode concept
            episode_number: Episode number
            output_dir: Output directory path
            skip_qc: Skip quality control (for testing)

        Returns:
            Dictionary with production results
        """
        print(f"🎬 Producing Episode {episode_number}: {concept}")
        print("=" * 60)

        # Step 1: Generate Script
        print("\n📝 Step 1: Generating script...")
        script = self.story_agent.generate_episode(concept, episode_number)
        print(f"   ✓ Title: {script.title}")
        print(f"   ✓ Scenes: {script.scene_count}")
        print(f"   ✓ Duration: {script.actual_duration_minutes:.1f} minutes")

        # Validate script with QC (if not skipped)
        if not skip_qc:
            script_qc = self.qc_agent.check_script_quality(script, episode_number)
            if not script_qc.passed:
                print(f"   ⚠ Script QC issues: {script_qc.issues}")
            else:
                print(f"   ✓ Script QC passed (score: {script_qc.overall_quality:.2f})")

        # Step 2: Generate Video Clips
        print("\n🎥 Step 2: Generating video clips...")
        video_clips = await self._generate_videos_with_qc(script, skip_qc)
        print(f"   ✓ Generated {len(video_clips)} video clips")

        # Step 3: Generate Audio
        print("\n🔊 Step 3: Generating audio...")
        audio = self.audio_engine.generate_episode_audio(script.scenes)
        print(f"   ✓ Voice-overs: {len(audio['voice_overs'])}")
        print(f"   ✓ Music tracks: {len(audio['background_music'])}")
        print(f"   ✓ Sound effects: {len(audio['sound_effects'])}")

        # Step 4: Assemble Final Video
        print("\n🔧 Step 4: Assembling final video...")
        output_path = str(Path(output_dir) / f"episode_{episode_number:03d}.mp4")

        self.assembler.assemble_episode(
            script=script,
            video_clips=[clip.url for clip in video_clips],
            audio=audio,
            output_path=output_path,
        )
        print(f"   ✓ Assembled: {output_path}")

        # Step 5: Generate Metadata
        print("\n📋 Step 5: Generating metadata...")
        metadata = self._generate_metadata(script, video_clips)
        metadata_path = str(Path(output_dir) / f"episode_{episode_number:03d}_metadata.json")

        with open(metadata_path, "w") as f:
            f.write(metadata.to_json())
        print(f"   ✓ Metadata: {metadata_path}")

        # Step 6: Generate Subtitles
        print("\n💬 Step 6: Generating subtitles...")
        subtitles = self.assembler.generate_subtitles_from_script(script)
        subtitle_path = self.assembler.add_subtitles(
            output_path, subtitles, output_path=output_path.replace(".mp4", "_subtitled.mp4")
        )
        print(f"   ✓ Subtitles: {subtitle_path}")

        # Step 7: Generate Thumbnail
        print("\n🖼️  Step 7: Generating thumbnail...")
        thumbnail_path = self.assembler.create_thumbnail(subtitle_path, timestamp=5.0)
        print(f"   ✓ Thumbnail: {thumbnail_path}")

        print("\n" + "=" * 60)
        print(f"✅ Episode {episode_number} complete!")
        print(f"   Video: {output_path}")
        print(f"   Subtitled: {subtitle_path}")
        print(f"   Thumbnail: {thumbnail_path}")
        print(f"   Metadata: {metadata_path}")

        return {
            "episode_number": episode_number,
            "script": script,
            "video_path": output_path,
            "subtitle_path": subtitle_path,
            "thumbnail_path": thumbnail_path,
            "metadata_path": metadata_path,
            "metadata": metadata,
        }

    async def _generate_videos_with_qc(
        self, script: EpisodeScript, skip_qc: bool = False
    ) -> list[GeneratedAsset]:
        """
        Generate all video clips with quality control.

        Args:
            script: Episode script
            skip_qc: Skip QC

        Returns:
            List of generated video assets
        """
        clips = []

        # Generate scene prompts
        scene_prompts = {}
        for scene in script.scenes:
            prompt_data = self.scene_generator.generate_scene_prompt(scene)
            scene_prompts[scene.number] = prompt_data["prompt"]

        # Generate videos
        print(f"   Generating {len(script.scenes)} scenes...")
        video_assets = await self.video_generator.generate_episode_video(
            script.scenes, scene_prompts
        )

        for asset in video_assets:
            scene_num = asset.metadata.get("scene_number")
            print(f"   Scene {scene_num}: ", end="", flush=True)

            if not skip_qc:
                # Run QC
                scene = script.scenes[scene_num - 1] if scene_num else None
                qc_result = self.qc_agent.check_video_quality(asset.url, scene)
                asset.quality_score = qc_result.overall_quality
                asset.passed_qc = qc_result.passed

                if qc_result.passed:
                    print(f"✓ (QC: {qc_result.overall_quality:.2f})")
                else:
                    print(
                        f"⚠ (QC: {qc_result.overall_quality:.2f}) - {len(qc_result.issues)} issues"
                    )
            else:
                print("✓ (QC skipped)")

            clips.append(asset)

        return clips

    def _generate_metadata(
        self, script: EpisodeScript, video_clips: list[GeneratedAsset]
    ) -> EpisodeMetadata:
        """
        Generate episode metadata.

        Args:
            script: Episode script
            video_clips: Generated video clips

        Returns:
            EpisodeMetadata object
        """
        metadata = EpisodeMetadata(
            episode_number=script.episode_number,
            title=script.title,
            duration=script.total_duration,
            description=script.summary,
            learning_objectives=[script.learning_objective],
            characters=script.character_list,
            tags=self._generate_tags(script),
            thumbnail_prompt=self._generate_thumbnail_prompt(script),
            upload_date=datetime.now(),
        )

        return metadata

    def _generate_tags(self, script: EpisodeScript) -> list[str]:
        """Generate tags for episode."""
        base_tags = [
            "KidsCartoon",
            "Educational",
            "Learning",
            "ChildrensContent",
            f"Episode {script.episode_number}",
        ]

        # Add character-specific tags
        for char in script.character_list:
            base_tags.append(char)

        # Add learning objective tags
        if "sharing" in script.learning_objective.lower():
            base_tags.append("Sharing")
        if "friendship" in script.learning_objective.lower():
            base_tags.append("Friendship")

        return base_tags

    def _generate_thumbnail_prompt(self, script: EpisodeScript) -> str:
        """Generate thumbnail prompt."""
        # Get main characters from first scene
        main_chars = script.scenes[0].characters if script.scenes else []

        return self.prompt_builder.metadata.generate_thumbnail_prompt(
            title=script.title,
            main_characters=main_chars,
            mood="happy",  # Thumbnails should be upbeat
        )

    async def produce_season(
        self, concepts: list[str], start_episode: int = 1, output_dir: str = "./output"
    ) -> list[dict]:
        """
        Produce multiple episodes (a season).

        Args:
            concepts: List of episode concepts
            start_episode: Starting episode number
            output_dir: Output directory

        Returns:
            List of episode results
        """
        results = []

        for i, concept in enumerate(concepts):
            episode_number = start_episode + i

            try:
                result = await self.produce_episode(
                    concept=concept, episode_number=episode_number, output_dir=output_dir
                )
                results.append(result)

            except Exception as e:
                print(f"\n❌ Error producing episode {episode_number}: {e}")
                results.append(
                    {"episode_number": episode_number, "error": str(e), "success": False}
                )

        # Generate season summary
        self._generate_season_summary(results, output_dir)

        return results

    def _generate_season_summary(self, results: list[dict], output_dir: str):
        """Generate summary of season production."""
        summary_path = Path(output_dir) / "season_summary.json"

        successful = [r for r in results if "error" not in r]
        failed = [r for r in results if "error" in r]

        summary = {
            "total_episodes": len(results),
            "successful": len(successful),
            "failed": len(failed),
            "failed_episodes": [r["episode_number"] for r in failed],
            "episodes": [
                {
                    "episode_number": r.get("episode_number"),
                    "title": r.get("script", {}).title if "script" in r else None,
                    "video_path": r.get("video_path"),
                    "success": "error" not in r,
                }
                for r in results
            ],
            "generated_at": datetime.now().isoformat(),
        }

        with open(summary_path, "w") as f:
            json.dump(summary, f, indent=2)

        print(f"\n📊 Season Summary: {summary_path}")
        print(f"   Total: {summary['total_episodes']}")
        print(f"   ✓ Successful: {summary['successful']}")
        print(f"   ✗ Failed: {summary['failed']}")

    def get_next_concept(self) -> str:
        """
        Suggest concept for next episode based on continuity.

        Returns:
            Concept string
        """
        return self.story_agent.suggest_next_concept(
            current_episode=len(self.story_agent.episode_memory) + 1
        )


# Convenience function for quick episode production
async def produce_episode_from_concept(
    concept: str, episode_number: int = 1, config_path: str = "config/workflow_config.yaml"
) -> dict:
    """
    Quick function to produce a single episode.

    Args:
        concept: Episode concept
        episode_number: Episode number
        config_path: Path to config

    Returns:
        Production result dictionary
    """
    pipeline = CartoonSeriesPipeline(config_path)
    return await pipeline.produce_episode(concept, episode_number)


# Main entry point for CLI usage
async def main():
    """Main entry point for command-line usage."""
    import argparse

    parser = argparse.ArgumentParser(description="Produce cartoon episode")
    parser.add_argument("--concept", required=True, help="Episode concept")
    parser.add_argument("--episode", type=int, default=1, help="Episode number")
    parser.add_argument("--config", default="config/workflow_config.yaml", help="Config path")
    parser.add_argument("--output", default="./output", help="Output directory")
    parser.add_argument("--skip-qc", action="store_true", help="Skip quality control")

    args = parser.parse_args()

    pipeline = CartoonSeriesPipeline(args.config)

    result = await pipeline.produce_episode(
        concept=args.concept,
        episode_number=args.episode,
        output_dir=args.output,
        skip_qc=args.skip_qc,
    )

    print("\n✨ Production complete!")
    return result


if __name__ == "__main__":
    asyncio.run(main())
