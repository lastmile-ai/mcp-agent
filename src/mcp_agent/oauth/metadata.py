"""Helpers for OAuth metadata discovery."""

from __future__ import annotations

from typing import List

import httpx
from httpx import URL
from mcp.shared.auth import OAuthMetadata, ProtectedResourceMetadata

from mcp_agent.logging.logger import get_logger

logger = get_logger(__name__)


async def fetch_resource_metadata(
    client: httpx.AsyncClient,
    resource_metadata_url: str,
) -> ProtectedResourceMetadata:
    response = await client.get(resource_metadata_url)
    response.raise_for_status()
    data = response.json()
    return ProtectedResourceMetadata.model_validate(data)


async def fetch_authorization_server_metadata(
    client: httpx.AsyncClient,
    metadata_url: str,
) -> OAuthMetadata:
    response = await client.get(metadata_url)
    response.raise_for_status()
    return OAuthMetadata.model_validate(response.json())


async def fetch_authorization_server_metadata_from_issuer(
    client: httpx.AsyncClient,
    issuer_url: str,
) -> OAuthMetadata:
    """Fetch OAuth authorization server metadata from the well-known endpoint.

    Given an issuer URL, constructs the well-known OAuth authorization server
    metadata URL and fetches the metadata.

    Args:
        client: HTTP client to use for the request
        issuer_url: The issuer URL (e.g., "https://auth.example.com")

    Returns:
        OAuthMetadata containing authorization server metadata including introspection_endpoint
    """
    parsed_url = URL(issuer_url)
    issuer_path = parsed_url.path.rstrip("/")
    metadata_url = str(
        parsed_url.copy_with(
            path=f"/.well-known/oauth-authorization-server{issuer_path}",
            query=None,
            fragment=None,
        )
    )
    return await fetch_authorization_server_metadata(client, metadata_url)


def select_authorization_server(
    metadata: ProtectedResourceMetadata,
    preferred: str | None = None,
) -> str:
    candidates: List[str] = [str(url) for url in (metadata.authorization_servers or [])]
    if not candidates:
        raise ValueError(
            "Protected resource metadata did not include authorization servers"
        )

    if preferred:
        preferred_normalized = preferred.rstrip("/")
        candidates_normalized = [c.rstrip("/") for c in candidates]

        for i, candidate_normalized in enumerate(candidates_normalized):
            if candidate_normalized == preferred_normalized:
                return candidates[i]

        logger.warning(
            "Preferred authorization server not listed; falling back to first entry",
            data={"preferred": preferred, "candidates": candidates},
        )

    return candidates[0]


def normalize_resource(resource: str | None, fallback: str | None) -> str:
    candidate = resource or fallback
    if not candidate:
        raise ValueError("Unable to determine resource identifier for OAuth flow")

    parsed = URL(candidate)
    if parsed.scheme not in ("http", "https"):
        raise ValueError(f"Unsupported resource scheme: {parsed.scheme}")

    host = parsed.host.lower() if parsed.host else parsed.host
    path = parsed.path.rstrip("/")
    if path == "/":
        path = ""
    canonical = parsed.copy_with(
        scheme=parsed.scheme,
        host=host,
        path=path,
        query=None,
        fragment=None,
    )
    return str(canonical)
