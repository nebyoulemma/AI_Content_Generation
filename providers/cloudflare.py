"""Cloudflare Workers AI image generation provider."""

from __future__ import annotations

import base64
import time
from pathlib import Path
from typing import Any

import httpx

from lib.config import get_secret
from lib.providers import ImageGenResult
from lib.retry import PermanentProviderError, RetryableProviderError, with_retry

CF_API_BASE = "https://api.cloudflare.com/client/v4"


def _headers() -> dict[str, str]:
    token = get_secret("CF_API_TOKEN")
    return {"Authorization": f"Bearer {token}"}


def list_image_models() -> list[dict[str, Any]]:
    """Query Cloudflare Workers AI for available Text-to-Image models."""
    account_id = get_secret("CF_ACCOUNT_ID")
    url = f"{CF_API_BASE}/accounts/{account_id}/ai/models/search"
    with httpx.Client(timeout=20.0) as client:
        resp = client.get(url, headers=_headers(), params={"task": "Text-to-Image"})
    if resp.status_code in (401, 403):
        raise PermanentProviderError(f"Cloudflare auth failed ({resp.status_code}).")
    if resp.status_code >= 400:
        raise RetryableProviderError(f"Cloudflare model search failed ({resp.status_code}): {resp.text[:300]}")
    data = resp.json()
    return data.get("result", [])


def generate_image(
    prompt: str,
    output_path: Path,
    *,
    model: str = "@cf/black-forest-labs/flux-1-schnell",
    seed: int | None = None,
    width: int = 768,
    height: int = 1344,
    num_steps: int = 4,
    reference_image_path: Path | None = None,
) -> ImageGenResult:
    """Generate an image via Cloudflare Workers AI."""
    account_id = get_secret("CF_ACCOUNT_ID")
    url = f"{CF_API_BASE}/accounts/{account_id}/ai/run/{model}"

    def _call() -> ImageGenResult:
        t0 = time.perf_counter()
        payload: dict[str, Any] = {
            "prompt": prompt,
            "num_steps": num_steps,
            "width": width,
            "height": height,
        }
        if seed is not None:
            payload["seed"] = int(seed)

        try:
            with httpx.Client(timeout=90.0) as client:
                if "flux-2" in model:
                    if reference_image_path and reference_image_path.exists():
                        with reference_image_path.open("rb") as img_f:
                            files = {
                                "prompt": (None, prompt),
                                "input_image_0": (reference_image_path.name, img_f, "image/png"),
                            }
                            resp = client.post(url, headers=_headers(), files=files)
                        if resp.status_code == 400:
                            resp = client.post(
                                url,
                                headers=_headers(),
                                files={"prompt": (None, prompt)},
                            )
                    else:
                        resp = client.post(
                            url,
                            headers=_headers(),
                            files={"prompt": (None, prompt)},
                        )
                elif "flux-1-schnell" in model:
                    resp = client.post(
                        url,
                        headers={**_headers(), "Content-Type": "application/json"},
                        json={"prompt": prompt, "steps": min(int(num_steps), 8)},
                    )
                else:
                    resp = client.post(
                        url,
                        headers={**_headers(), "Content-Type": "application/json"},
                        json=payload,
                    )
        except httpx.RequestError as exc:
            raise RetryableProviderError(f"Cloudflare network error: {exc}") from exc

        latency = time.perf_counter() - t0

        if resp.status_code in (401, 403):
            raise PermanentProviderError(f"Cloudflare auth error ({resp.status_code}): {resp.text[:200]}")
        if resp.status_code == 404:
            raise PermanentProviderError(f"Cloudflare model not found ({model}): {resp.text[:200]}")
        if resp.status_code == 429 or resp.status_code >= 500:
            raise RetryableProviderError(f"Cloudflare transient error ({resp.status_code}): {resp.text[:200]}")
        if resp.status_code >= 400:
            raise PermanentProviderError(f"Cloudflare request rejected ({resp.status_code}): {resp.text[:300]}")

        content_type = resp.headers.get("content-type", "").lower()
        img_bytes: bytes | None = None
        if "application/json" in content_type:
            body = resp.json()
            b64_img = body.get("result", {}).get("image")
            if b64_img:
                img_bytes = base64.b64decode(b64_img)
        elif "image/" in content_type or len(resp.content) > 1000:
            img_bytes = resp.content

        if not img_bytes:
            raise RetryableProviderError("Cloudflare returned empty image payload.")

        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(img_bytes)

        return ImageGenResult(
            image_path=output_path,
            model=model,
            provider="cloudflare",
            seed=seed,
            latency_seconds=latency,
            metadata={"width": width, "height": height, "num_steps": num_steps},
        )

    return with_retry(_call)
