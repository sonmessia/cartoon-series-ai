"""
Video Assembler - Assembles final video from generated components.
Uses FFmpeg for video editing, audio mixing, and subtitle generation.
"""

import subprocess
from pathlib import Path

from pipeline.models import EpisodeMetadata, EpisodeScript


class VideoAssembler:
    """
    Assembles final video from generated components.

    This assembler:
    - Combines video clips with audio
    - Adds transitions and effects
    - Generates and overlays subtitles
    - Adds intro/outro sequences
    - Exports final video
    """

    def __init__(self, config: dict[str, any]):
        """
        Initialize the Video Assembler.

        Args:
            config: Configuration dictionary
        """
        self.config = config
        self.storage_config = config.get("storage_paths", {})
        self.output_config = config.get("output", {})

        self.temp_path = Path(self.storage_config.get("temp_path", "./temp"))
        self.temp_path.mkdir(parents=True, exist_ok=True)

        self.output_path = Path(self.storage_config.get("output_path", "./output"))
        self.output_path.mkdir(parents=True, exist_ok=True)

        # Output settings
        self.width = self.output_config.get("width", 1920)
        self.height = self.output_config.get("height", 1080)
        self.fps = self.output_config.get("fps", 30)
        self.video_codec = self.output_config.get("video_codec", "libx264")
        self.video_preset = self.output_config.get("video_preset", "slow")
        self.video_crf = self.output_config.get("video_crf", 23)
        self.audio_codec = self.output_config.get("audio_codec", "aac")
        self.audio_bitrate = self.output_config.get("audio_bitrate", "192k")

    def assemble_episode(
        self,
        script: EpisodeScript,
        video_clips: list[str],
        audio_tracks: dict[str, list],
        output_path: str | None = None,
    ) -> str:
        """
        Assemble final episode video.

        Args:
            script: Episode script
            video_clips: List of video clip URLs/paths
            audio_tracks: Dictionary with 'voice_overs', 'background_music', 'sound_effects'
            output_path: Optional output path

        Returns:
            Path to assembled video
        """
        if output_path is None:
            output_path = str(self.output_path / f"episode_{script.episode_number:03d}.mp4")

        # Create concat file for video clips
        concat_file = self._create_concat_file(video_clips)

        # Get voice-over track
        voice_track = audio_tracks.get("voice_overs", [None])[0]

        # Get background music track
        music_track = audio_tracks.get("background_music", [None])[0]

        # Build FFmpeg command
        ffmpeg_cmd = self._build_ffmpeg_command(
            concat_file=concat_file,
            voice_track=voice_track,
            music_track=music_track,
            output=output_path,
        )

        # Execute assembly
        result = subprocess.run(ffmpeg_cmd, shell=True, capture_output=True, text=True)

        if result.returncode != 0:
            raise RuntimeError(f"FFmpeg failed: {result.stderr}")

        return output_path

    def _create_concat_file(self, video_clips: list[str]) -> str:
        """
        Create FFmpeg concat file.

        Args:
            video_clips: List of video clip URLs/paths

        Returns:
            Path to concat file
        """
        concat_path = self.temp_path / "concat.txt"

        with open(concat_path, "w") as f:
            for clip in video_clips:
                # Handle both local paths and URLs
                if clip.startswith("http"):
                    # For URLs, FFmpeg can use them directly
                    f.write(f"file '{clip}'\n")
                else:
                    f.write(f"file '{clip}'\n")

        return str(concat_path)

    def _build_ffmpeg_command(
        self, concat_file: str, voice_track: str | None, music_track: str | None, output: str
    ) -> str:
        """
        Build FFmpeg command for video assembly.

        Args:
            concat_file: Path to concat file
            voice_track: Voice-over audio URL/Path
            music_track: Background music URL/Path
            output: Output file path

        Returns:
            FFmpeg command string
        """
        cmd_parts = ["ffmpeg -y", f"-f concat -safe 0 -i {concat_file}"]

        # Add voice track
        if voice_track:
            cmd_parts.append(f'-i "{voice_track}"')

        # Add music track
        if music_track:
            cmd_parts.append(f'-i "{music_track}"')

        # Add intro/outro if they exist
        intro_path = "assets/intro.mp4"
        if Path(intro_path).exists():
            cmd_parts.append(f"-i {intro_path}")

        outro_path = "assets/outro.mp4"
        if Path(outro_path).exists():
            cmd_parts.append(f"-i {outro_path}")

        # Build filter complex
        filter_complex = self._build_filter_complex(
            has_intro=Path(intro_path).exists(),
            has_outro=Path(outro_path).exists(),
            has_music=music_track is not None,
        )

        if filter_complex:
            cmd_parts.append(f'-filter_complex "{filter_complex}"')

        # Map outputs
        cmd_parts.extend(
            [
                '-map "[mainvideo]"',
                '-map "[mainaudio]"' if voice_track else "",
                "-c:v {self.video_codec}",
                f"-preset {self.video_preset}",
                f"-crf {self.video_crf}",
                "-c:a {self.audio_codec}" if voice_track else "",
                f"-b:a {self.audio_bitrate}" if voice_track else "",
                "-shortest",
                f'"{output}"',
            ]
        )

        return " ".join([part for part in cmd_parts if part])

    def _build_filter_complex(self, has_intro: bool, has_outro: bool, has_music: bool) -> str:
        """
        Build FFmpeg filter complex.

        Args:
            has_intro: Whether intro video exists
            has_outro: Whether outro video exists
            has_music: Whether background music exists

        Returns:
            Filter complex string
        """
        filters = []

        # Main video processing
        filters.append(f"[0:v]fps={self.fps},scale={self.width}:{self.height}[v0]")

        # Mix audio
        if has_music:
            filters.append("[1:a][2:a]amix=inputs=2:weights=1.0 0.3[audio]")
        else:
            filters.append("[1:a]acopy[audio]")

        # Add intro/outro
        if has_intro and has_outro:
            filters.append(
                "[3:v][v0]concat=n=2:v=1:a=0[intro_video];"
                "[intro_video][4:v]concat=n=2:v=1:a=0[mainvideo]"
            )
        elif has_intro:
            filters.append("[3:v][v0]concat=n=2:v=1:a=0[mainvideo]")
        elif has_outro:
            filters.append("[v0][3:v]concat=n=2:v=1:a=0[mainvideo]")
        else:
            filters.append("[v0]copy[mainvideo]")

        return ";".join(filters)

    def add_subtitles(
        self, video_path: str, subtitles: list[dict], output_path: str | None = None
    ) -> str:
        """
        Add subtitles to video.

        Args:
            video_path: Input video path
            subtitles: List of subtitle dicts with start, end, text
            output_path: Optional output path

        Returns:
            Path to video with subtitles
        """
        if output_path is None:
            output_path = video_path.replace(".mp4", "_subtitled.mp4")

        # Create SRT file
        srt_path = self._create_srt_file(subtitles)

        # Build FFmpeg command
        cmd = f"""ffmpeg -y -i "{video_path}" \
            -vf "subtitles={srt_path}:force_style='FontSize=24,PrimaryColour=&Hffffff&,BorderStyle=1,Outline=2,Shadow=1'" \
            -c:v libx264 -preset slow -crf 23 -c:a copy \
            "{output_path}" """

        subprocess.run(cmd, shell=True, check=True)

        return output_path

    def _create_srt_file(self, subtitles: list[dict]) -> str:
        """
        Create SRT subtitle file.

        Args:
            subtitles: List of subtitle dicts

        Returns:
            Path to SRT file
        """
        srt_path = self.temp_path / "subtitles.srt"

        with open(srt_path, "w", encoding="utf-8") as f:
            for i, sub in enumerate(subtitles, 1):
                start_time = self._seconds_to_srt_time(sub["start"])
                end_time = self._seconds_to_srt_time(sub["end"])

                f.write(f"{i}\n")
                f.write(f"{start_time} --> {end_time}\n")
                f.write(f"{sub['text']}\n\n")

        return str(srt_path)

    def _seconds_to_srt_time(self, seconds: float) -> str:
        """
        Convert seconds to SRT time format.

        Args:
            seconds: Time in seconds

        Returns:
            SRT time string (HH:MM:SS,mmm)
        """
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        millis = int((seconds % 1) * 1000)

        return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"

    def generate_subtitles_from_script(self, script: EpisodeScript) -> list[dict]:
        """
        Generate subtitle list from script.

        Args:
            script: Episode script

        Returns:
            List of subtitle dicts
        """
        subtitles = []
        current_time = 0.0

        for scene in script.scenes:
            for dialogue in scene.dialogue:
                # Estimate duration based on text length
                # Average speaking rate: ~150 words per minute
                words = dialogue.text.split()
                duration = (len(words) / 150) * 60 + 0.5  # Add 0.5s pause

                subtitles.append(
                    {
                        "start": current_time,
                        "end": current_time + duration,
                        "text": dialogue.text,
                        "character": dialogue.character,
                    }
                )

                current_time += duration

        return subtitles

    def create_thumbnail(
        self, video_path: str, timestamp: float = 5.0, output_path: str | None = None
    ) -> str:
        """
        Extract thumbnail from video.

        Args:
            video_path: Input video path
            timestamp: Timestamp to extract thumbnail at
            output_path: Optional output path

        Returns:
            Path to thumbnail image
        """
        if output_path is None:
            output_path = video_path.replace(".mp4", "_thumbnail.jpg")

        cmd = f"""ffmpeg -y -i "{video_path}" \
            -ss {timestamp} \
            -vframes 1 \
            -vf "scale=1280:720" \
            "{output_path}" """

        subprocess.run(cmd, shell=True, check=True)

        return output_path

    def add_metadata(self, video_path: str, metadata: EpisodeMetadata):
        """
        Add metadata to video file.

        Args:
            video_path: Video file path
            metadata: Episode metadata
        """
        # Note: FFmpeg metadata support is limited
        # For YouTube, metadata is typically provided via API
        cmd = f"""ffmpeg -y -i "{video_path}" \
            -metadata title="{metadata.title}" \
            -metadata comment="{metadata.description}" \
            -c copy \
            "{video_path}.tmp.mp4" """

        subprocess.run(cmd, shell=True, check=True)

        # Replace original
        Path(video_path).unlink()
        Path(f"{video_path}.tmp.mp4").rename(video_path)


class RegenerationLoop:
    """
    Handles automatic regeneration of failed assets.

    This loop:
    - Generates assets with QC validation
    - Regenerates on failure up to max attempts
    - Tracks best result across attempts
    - Provides fallback on max attempts reached
    """

    def __init__(self, qc_agent, max_attempts: int = 3):
        """
        Initialize the Regeneration Loop.

        Args:
            qc_agent: QC agent instance
            max_attempts: Maximum regeneration attempts
        """
        self.qc = qc_agent
        self.max_attempts = max_attempts

    async def generate_with_qc(
        self,
        generator_func,
        character_id: str | None = None,
        reference: str | None = None,
        asset_type: str = "image",
    ):
        """
        Generate asset with quality control loop.

        Args:
            generator_func: Async function that generates asset
            character_id: Character ID for validation
            reference: Reference image for QC
            asset_type: Type of asset (image, video, audio)

        Returns:
            Generation result with best asset
        """
        attempts = 0
        best_result = None
        best_score = 0.0

        while attempts < self.max_attempts:
            attempts += 1

            try:
                # Generate asset
                result = await generator_func(attempt=attempts)

                # Run QC
                if asset_type == "image":
                    qc_result = self.qc.check_image_quality(
                        image_url=result.get("url", ""),
                        character_id=character_id,
                        reference_image=reference,
                    )
                elif asset_type == "video":
                    qc_result = self.qc.check_video_quality(
                        video_url=result.get("url", ""), scene=result.get("scene")
                    )
                else:
                    qc_result = self.qc.check_audio_quality(
                        audio_url=result.get("url", ""),
                        character_id=result.get("character_id"),
                        expected_text=result.get("text"),
                        emotion=result.get("emotion"),
                    )

                # Track best result
                score = qc_result.overall_quality
                if score > best_score:
                    best_result = {**result, "qc": qc_result, "attempts": attempts}
                    best_score = score

                # Pass if quality threshold met
                if qc_result.passed:
                    return {**result, "qc": qc_result, "attempts": attempts, "success": True}

            except Exception as e:
                # Log error and continue
                print(f"Generation attempt {attempts} failed: {e}")

        # Return best result if max attempts reached
        return {
            **best_result,
            "attempts": attempts,
            "success": False,
            "warning": f"Max attempts reached, returning best result (score: {best_score:.2f})",
        }
