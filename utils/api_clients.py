"""
API Clients - Wrapper classes for various external APIs.
Provides unified interface for OpenAI, Anthropic, ElevenLabs, Runway, etc.
"""

import os
from typing import Any

import httpx


class OpenAIClient:
    """Client for OpenAI API."""

    def __init__(self, api_key: str | None = None, model: str = "gpt-4o"):
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.model = model
        self.base_url = "https://api.openai.com/v1"

    async def chat_completion(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 4096,
        response_format: dict[str, str] | None = None,
    ) -> str:
        """
        Create chat completion.

        Args:
            messages: List of message dicts
            temperature: Sampling temperature
            max_tokens: Max tokens to generate
            response_format: Optional response format (e.g., {"type": "json_object"})

        Returns:
            Response text
        """
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

        if response_format:
            payload["response_format"] = response_format

        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                f"{self.base_url}/chat/completions", headers=headers, json=payload
            )
            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"]

    async def analyze_image(self, image_url: str, prompt: str, detail: str = "high") -> str:
        """
        Analyze image using GPT-4o Vision.

        Args:
            image_url: URL of image
            prompt: Analysis prompt
            detail: Detail level (low, high, auto)

        Returns:
            Analysis response
        """
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}

        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": {"url": image_url, "detail": detail}},
                    ],
                }
            ],
            "max_tokens": 2048,
        }

        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                f"{self.base_url}/chat/completions", headers=headers, json=payload
            )
            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"]


class AnthropicClient:
    """Client for Anthropic Claude API."""

    def __init__(self, api_key: str | None = None, model: str = "claude-opus-4-5-20251101"):
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        self.model = model
        self.base_url = "https://api.anthropic.com/v1"

    async def messages(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 4096,
        system: str | None = None,
    ) -> str:
        """
        Create message completion.

        Args:
            messages: List of message dicts
            temperature: Sampling temperature
            max_tokens: Max tokens to generate
            system: Optional system prompt

        Returns:
            Response text
        """
        headers = {
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json",
        }

        # Convert messages format
        # Anthropic format: {"role": "user"/"assistant", "content": "text"}
        payload = {
            "model": self.model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }

        if system:
            payload["system"] = system

        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(f"{self.base_url}/messages", headers=headers, json=payload)
            response.raise_for_status()
            data = response.json()
            return data["content"][0]["text"]


class ElevenLabsClient:
    """Client for ElevenLabs TTS API."""

    def __init__(self, api_key: str | None = None):
        self.api_key = api_key or os.getenv("ELEVENLABS_API_KEY")
        self.base_url = "https://api.elevenlabs.io/v1"

    async def generate_speech(
        self,
        text: str,
        voice_id: str,
        model_id: str = "eleven_multilingual_v2",
        stability: float = 0.5,
        similarity_boost: float = 0.75,
    ) -> bytes:
        """
        Generate speech from text.

        Args:
            text: Text to speak
            voice_id: Voice ID
            model_id: Model ID
            stability: Voice stability
            similarity_boost: Similarity boost

        Returns:
            Audio data as bytes
        """
        headers = {"xi-api-key": self.api_key, "Content-Type": "application/json"}

        payload = {
            "text": text,
            "model_id": model_id,
            "voice_settings": {"stability": stability, "similarity_boost": similarity_boost},
        }

        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                f"{self.base_url}/text-to-speech/{voice_id}", headers=headers, json=payload
            )
            response.raise_for_status()
            return response.content

    async def get_voices(self) -> list[dict]:
        """Get available voices."""
        if not self.api_key:
            raise ValueError("ElevenLabs API key is required to fetch voices.")
        headers = {"xi-api-key": self.api_key or ""}

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(f"{self.base_url}/voices", headers=headers)
            response.raise_for_status()
            data = response.json()
            return data.get("voices", [])


class RunwayClient:
    """Client for Runway Gen-3 video generation API."""

    def __init__(self, api_key: str | None = None):
        self.api_key = api_key or os.getenv("RUNWAY_API_KEY")
        self.base_url = "https://api.runwayml.com/v1"

    async def text_to_video(self, prompt: str, duration: int = 5, ratio: str = "16:9") -> str:
        """
        Generate video from text prompt.

        Args:
            prompt: Text description
            duration: Duration in seconds
            ratio: Aspect ratio

        Returns:
            Video URL
        """
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}

        payload = {"promptText": prompt, "duration": duration, "ratio": ratio}

        async with httpx.AsyncClient(timeout=600.0) as client:
            response = await client.post(f"{self.base_url}/videos", headers=headers, json=payload)
            response.raise_for_status()
            data = response.json()
            return data.get("url", "")

    async def image_to_video(self, image_url: str, prompt: str, duration: int = 5) -> str:
        """
        Animate image to video.

        Args:
            image_url: Source image URL
            prompt: Animation prompt
            duration: Duration in seconds

        Returns:
            Video URL
        """
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}

        payload = {"imageUrl": image_url, "promptText": prompt, "duration": duration}

        async with httpx.AsyncClient(timeout=600.0) as client:
            response = await client.post(
                f"{self.base_url}/videos/image_to_video", headers=headers, json=payload
            )
            response.raise_for_status()
            data = response.json()
            return data.get("url", "")


class FluxClient:
    """Client for Flux image generation API."""

    def __init__(self, api_key: str | None = None):
        self.api_key = api_key or os.getenv("FLUX_API_KEY")
        self.base_url = "https://api.flux.ai/v1"

    async def generate_image(
        self, prompt: str, width: int = 1920, height: int = 1080, num_inference_steps: int = 28
    ) -> str:
        """
        Generate image from text prompt.

        Args:
            prompt: Text description
            width: Image width
            height: Image height
            num_inference_steps: Number of inference steps

        Returns:
            Image URL
        """
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}

        payload = {
            "prompt": prompt,
            "width": width,
            "height": height,
            "num_inference_steps": num_inference_steps,
        }

        async with httpx.AsyncClient(timeout=180.0) as client:
            response = await client.post(
                f"{self.base_url}/images/generate", headers=headers, json=payload
            )
            response.raise_for_status()
            data = response.json()
            return data.get("url", "")


class SunoClient:
    """Client for Suno music generation API."""

    def __init__(self, api_key: str | None = None):
        self.api_key = api_key or os.getenv("SUNO_API_KEY")
        self.base_url = "https://api.suno.ai/v1"

    async def generate_music(
        self, prompt: str, duration: int = 30, style: str = "children's cartoon"
    ) -> str:
        """
        Generate music from prompt.

        Args:
            prompt: Music description
            duration: Duration in seconds
            style: Music style

        Returns:
            Music URL
        """
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}

        payload = {"prompt": prompt, "duration": duration, "style": style}

        async with httpx.AsyncClient(timeout=300.0) as client:
            response = await client.post(
                f"{self.base_url}/music/generate", headers=headers, json=payload
            )
            response.raise_for_status()
            data = response.json()
            return data.get("url", "")


class GoogleClient:
    """Client for Google Cloud services."""

    def __init__(self, credentials_path: str | None = None, project_id: str | None = None):
        self.credentials_path = credentials_path or os.getenv("GOOGLE_CREDENTIALS_PATH")
        self.project_id = project_id or os.getenv("GOOGLE_PROJECT_ID")
        self.base_url = "https://texttospeech.googleapis.com/v1"
        self.storage_base_url = "https://storage.googleapis.com/storage/v1"

    async def text_to_speech(
        self,
        text: str,
        language_code: str = "en-US",
        voice_name: str | None = None,
        speaking_rate: float = 1.0,
        pitch: float = 0.0,
    ) -> bytes:
        """
        Synthesize speech from text using Google Cloud Text-to-Speech.

        Args:
            text: Text to synthesize
            language_code: Language code (e.g., 'en-US', 'en-GB')
            voice_name: Optional voice name (e.g., 'en-US-Neural2-A')
            speaking_rate: Speaking rate (0.25 to 4.0, default 1.0)
            pitch: Pitch adjustment (-20.0 to 20.0, default 0.0)

        Returns:
            Audio data as bytes
        """
        # Get API key for authentication
        api_key = os.getenv("GOOGLE_API_KEY")
        if not api_key and self.credentials_path:
            # In production, would use OAuth2 with credentials file
            raise ValueError("GOOGLE_API_KEY required for text-to-speech")

        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["x-goog-api-key"] = api_key

        # Build voice selection
        voice = {"languageCode": language_code}
        if voice_name:
            voice["name"] = voice_name

        payload = {
            "input": {"text": text},
            "voice": voice,
            "audioConfig": {
                "speakingRate": speaking_rate,
                "pitch": pitch,
                "audioEncoding": "MP3",
            },
        }

        params = {"key": api_key} if api_key else {}

        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f"{self.base_url}/text:synthesize", headers=headers, json=payload, params=params
            )
            response.raise_for_status()
            data = response.json()
            import base64

            return base64.b64decode(data.get("audioContent", ""))

    async def get_available_voices(self, language_code: str | None = None) -> list[dict]:
        """
        Get available voices from Google Cloud Text-to-Speech.

        Args:
            language_code: Optional language code filter (e.g., 'en-US')

        Returns:
            List of voice dictionaries
        """
        api_key = os.getenv("GOOGLE_API_KEY")
        if not api_key and self.credentials_path:
            raise ValueError("GOOGLE_API_KEY required to fetch voices")

        headers = {}
        params = {"key": api_key} if api_key else {}

        async with httpx.AsyncClient(timeout=30.0) as client:
            url = f"{self.base_url}/voices"
            response = await client.get(url, headers=headers, params=params)
            response.raise_for_status()
            data = response.json()

            voices = data.get("voices", [])

            # Filter by language if specified
            if language_code:
                voices = [v for v in voices if language_code in v.get("languageCodes", [])]

            return voices

    async def upload_to_storage(
        self,
        file_path: str,
        bucket_name: str,
        destination_blob_name: str,
        content_type: str = "application/octet-stream",
    ) -> str:
        """
        Upload a file to Google Cloud Storage.

        Args:
            file_path: Path to local file to upload
            bucket_name: GCS bucket name
            destination_blob_name: Destination blob name in bucket
            content_type: Content type of the file

        Returns:
            Public URL of the uploaded file
        """
        # This requires OAuth2 authentication with service account
        # For now, this is a placeholder implementation
        # In production, would use google-cloud-storage library

        api_key = os.getenv("GOOGLE_API_KEY")
        if not api_key:
            raise ValueError("GOOGLE_API_KEY required for storage upload")

        # Read file content
        with open(file_path, "rb") as f:
            file_content = f.read()

        # For simple uploads with API key, use the upload API
        # Note: This is simplified; production should use OAuth2
        headers = {"Content-Type": content_type}

        async with httpx.AsyncClient(timeout=300.0) as client:
            url = f"https://storage.googleapis.com/upload/storage/v1/b/{bucket_name}/o"
            params = {"name": destination_blob_name, "uploadType": "media"}

            response = await client.post(url, headers=headers, params=params, content=file_content)
            response.raise_for_status()

        # Return public URL
        return f"https://storage.googleapis.com/{bucket_name}/{destination_blob_name}"

    async def speech_to_text(
        self,
        audio_data: bytes,
        language_code: str = "en-US",
        sample_rate_hertz: int = 16000,
        enable_automatic_punctuation: bool = True,
    ) -> str:
        """
        Transcribe audio to text using Google Cloud Speech-to-Text.

        Args:
            audio_data: Audio data as bytes
            language_code: Language code (e.g., 'en-US')
            sample_rate_hertz: Sample rate in Hz
            enable_automatic_punctuation: Whether to add punctuation

        Returns:
            Transcribed text
        """
        api_key = os.getenv("GOOGLE_API_KEY")
        if not api_key and self.credentials_path:
            raise ValueError("GOOGLE_API_KEY required for speech-to-text")

        headers = {"Content-Type": "application/json"}
        params = {"key": api_key} if api_key else {}

        # Encode audio to base64
        import base64

        audio_content = base64.b64encode(audio_data).decode("utf-8")

        payload = {
            "config": {
                "encoding": "WEBM_OPUS",
                "sampleRateHertz": sample_rate_hertz,
                "languageCode": language_code,
                "enableAutomaticPunctuation": enable_automatic_punctuation,
            },
            "audio": {"content": audio_content},
        }

        base_url_stt = "https://speech.googleapis.com/v1"

        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f"{base_url_stt}/speech:recognize", headers=headers, json=payload, params=params
            )
            response.raise_for_status()
            data = response.json()

            # Extract transcript from response
            results = data.get("results", [])
            if results and results[0].get("alternatives"):
                return results[0]["alternatives"][0].get("transcript", "")

            return ""


# Factory function to create clients
def create_client(service: str, **kwargs) -> Any:
    """
    Create API client for specified service.

    Args:
        service: Service name (openai, anthropic, elevenlabs, etc.)
        **kwargs: Additional arguments for client

    Returns:
        Client instance
    """
    clients = {
        "openai": OpenAIClient,
        "anthropic": AnthropicClient,
        "elevenlabs": ElevenLabsClient,
        "runway": RunwayClient,
        "flux": FluxClient,
        "suno": SunoClient,
        "google": GoogleClient,
    }

    client_class = clients.get(service.lower())
    if not client_class:
        raise ValueError(f"Unknown service: {service}")

    return client_class(**kwargs)
