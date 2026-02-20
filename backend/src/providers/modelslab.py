"""ModelsLab provider implementation."""
import httpx
from typing import Optional
from .base import VideoProvider, VideoRequest, VideoResponse, ProviderFeatures


class ModelsLabProvider(VideoProvider):
    """ModelsLab AI video and image generation provider."""

    BASE_URL = "https://api.modelslab.com/v1"

    @property
    def name(self) -> str:
        return "modelslab"

    @property
    def models(self) -> list[str]:
        return ["flux", "stable-diffusion", "kling-video"]

    async def validate_key(self) -> bool:
        """Validate ModelsLab API key."""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.BASE_URL}/user",
                    headers={"key": self.api_key},
                    timeout=10.0,
                )
                return response.status_code == 200
        except Exception:
            return False

    async def generate_video(self, request: VideoRequest) -> VideoResponse:
        """Generate video using ModelsLab."""
        try:
            payload = {
                "prompt": request.prompt,
            }

            if request.duration:
                payload["duration"] = min(request.duration, 10)  # Max 10 seconds
            if request.aspect_ratio:
                payload["aspect_ratio"] = request.aspect_ratio
            if request.seed:
                payload["seed"] = request.seed

            async with httpx.AsyncClient(timeout=300.0) as client:
                response = await client.post(
                                   response = await f"{self.BASE_URL}/video/generate",
                    headers={
                        "key": self.api_key,
                        "Content-Type": "application/json",
                    },
                    json=payload,
                )
                response.raise_for_status()
                data = response.json()

                return VideoResponse(
                    job_id=data.get("id", "unknown"),
                    status="processing",
                    metadata=data,
                )

        except httpx.HTTPStatusError as e:
            return VideoResponse(
                job_id="",
                status="failed",
                error=f"HTTP {e.response.status_code}: {e.response.text}",
            )
        except Exception as e:
            return VideoResponse(
                job_id="",
                status="failed",
                error=str(e),
            )

    async def check_status(self, job_id: str) -> VideoResponse:
        """Check ModelsLab generation status."""
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(
                    f"{self.BASE_URL}/video/status/{job_id}",
                    headers={"key": self.api_key},
                )
                response.raise_for_status()
                data = response.json()

                status = data.get("status", "processing")
                video_url = None
                
                if status == "completed" or status == "success":
                    status = "completed"
                    video_url = data.get("video_url") or data.get("output", {}).get("video")
                elif status == "failed" or status == "error":
                    status = "failed"

                return VideoResponse(
                    job_id=job_id,
                    status=status,
                    video_url=video_url,
                    metadata=data,
                )

        except httpx.HTTPStatusError as e:
            return VideoResponse(
                job_id=job_id,
                status="failed",
                error=f"HTTP {e.response.status_code}: {e.response.text}",
            )
        except Exception as e:
            return VideoResponse(
                job_id=job_id,
                status="failed",
                error=str(e),
            )

    def get_supported_features(self) -> ProviderFeatures:
        """Get ModelsLab supported features."""
        return ProviderFeatures(
            supports_duration=True,
            supports_aspect_ratio=True,
            supports_seed=True,
            supports_fps=False,
            supports_image_to_video=False,
            supports_video_to_video=False,
            max_duration=10,
            available_aspect_ratios=["16:9", "9:16", "1:1", "4:3", "21:9"],
        )


class ModelsLabImageProvider:
    """ModelsLab image generation provider (separate from video)."""
    
    BASE_URL = "https://api.modelslab.com/v1"

    def __init__(self, api_key: str):
        self.api_key = api_key

    @property
    def name(self) -> str:
        return "modelslab_image"

    @property
    def models(self) -> list[str]:
        return ["flux", "flux-realism", "stable-diffusion", "sd-xl"]

    async def validate_key(self) -> bool:
        """Validate ModelsLab API key."""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.BASE_URL}/user",
                    headers={"key": self.api_key},
                    timeout=10.0,
                )
                return response.status_code == 200
        except Exception:
            return False

    async def generate_image(self, prompt: str, **kwargs) -> dict:
        """Generate image using ModelsLab."""
        try:
            payload = {
                "prompt": prompt,
            }
            
            if kwargs.get("model"):
                payload["model"] = kwargs["model"]
            if kwargs.get("negative_prompt"):
                payload["negative_prompt"] = kwargs["negative_prompt"]
            if kwargs.get("width"):
                payload["width"] = kwargs["width"]
            if kwargs.get("height"):
                payload["height"] = kwargs["height"]
            if kwargs.get("num_inference_steps"):
                payload["num_inference_steps"] = kwargs["num_inference_steps"]
            if kwargs.get("guidance_scale"):
                payload["guidance_scale"] = kwargs["guidance_scale"]

            async with httpx.AsyncClient(timeout=120.0) as client:
                response = await client.post(
                    f"{self.BASE_URL}/image/generate",
                    headers={
                        "key": self.api_key,
                        "Content-Type": "application/json",
                    },
                    json=payload,
                )
                response.raise_for_status()
                data = response.json()
                
                return {
                    "status": "success",
                    "image_url": data.get("image_url") or data.get("output", {}).get("image"),
                    "metadata": data,
                }

        except Exception as e:
            return {
                "status": "failed",
                "error": str(e),
            }
