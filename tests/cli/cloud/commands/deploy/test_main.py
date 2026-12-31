from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from mcp_agent.cli.cloud.commands.deploy.main import _deploy_with_retry


@pytest.mark.asyncio
async def test_deploy_without_git_metadata_does_not_repeat_identical_request(
    tmp_path,
):
    client = MagicMock()
    client.deploy_app = AsyncMock(side_effect=TimeoutError("request timed out"))

    with (
        patch("mcp_agent.cli.cloud.commands.deploy.main.wrangler_deploy"),
        patch(
            "mcp_agent.cli.cloud.commands.deploy.main.get_git_metadata",
            return_value=None,
        ),
        pytest.raises(TimeoutError, match="request timed out"),
    ):
        await _deploy_with_retry(
            app_id="app_123",
            api_key="test-key",
            project_dir=tmp_path,
            mcp_app_client=client,
            retry_count=1,
            ignore=None,
        )

    assert client.deploy_app.await_count == 1
    client.deploy_app.assert_awaited_once_with(
        app_id="app_123", deployment_metadata=None
    )


@pytest.mark.asyncio
async def test_deploy_with_metadata_retries_once_without_metadata(tmp_path):
    client = MagicMock()
    deployed_app = object()
    client.deploy_app = AsyncMock(
        side_effect=[TimeoutError("metadata is not supported"), deployed_app]
    )
    git_metadata = SimpleNamespace(
        commit_sha="a" * 40,
        short_sha="a" * 7,
        branch="feature/deploy",
        dirty=False,
        tag=None,
        commit_message="deployment commit",
    )

    with (
        patch("mcp_agent.cli.cloud.commands.deploy.main.wrangler_deploy"),
        patch(
            "mcp_agent.cli.cloud.commands.deploy.main.get_git_metadata",
            return_value=git_metadata,
        ),
    ):
        result = await _deploy_with_retry(
            app_id="app_123",
            api_key="test-key",
            project_dir=tmp_path,
            mcp_app_client=client,
            retry_count=1,
            ignore=None,
        )

    assert result is deployed_app
    assert client.deploy_app.await_count == 2
    first_metadata = client.deploy_app.await_args_list[0].kwargs["deployment_metadata"]
    assert first_metadata["commit"] == "a" * 40
    assert client.deploy_app.await_args_list[1].kwargs == {
        "app_id": "app_123",
        "deployment_metadata": None,
    }
