"""OpenAI chat and background workflows should use the endpoint chosen in config.yaml."""

from unittest.mock import patch

import pytest

from nifi_chat_ui.llm.providers import openai_client


@pytest.mark.parametrize("nested", [True, False])
@pytest.mark.parametrize("url", [None, "", "http://localhost:8080/team/v1"])
def test_chat_endpoint(nested, url):
    model = "team/model"
    if nested:
        config = {"openai": {"api_key": "local", "models": [model]}}
        if url is not None:
            config["openai"]["base_url"] = url
    else:
        config = {"OPENAI_API_KEY": "local", "OPENAI_MODELS": [model]}
        if url is not None:
            config["OPENAI_BASE_URL"] = url

    with patch.object(openai_client, "OpenAI") as sdk, patch.object(openai_client, "TokenCounter"):
        provider = openai_client.OpenAIClient(config)
        assert sdk.call_args.kwargs.get("base_url") == (url or None)
        assert sdk.call_args.kwargs["api_key"] == "local"
        assert provider.available_models == [model]
        provider.send_message([{"role": "user", "content": "Hello"}], "System", model)
        assert sdk.return_value.chat.completions.create.call_args.kwargs["model"] == model


def test_background_workflow_forwards_endpoint(monkeypatch):
    from config import settings
    from nifi_mcp_server.workflows.nodes import async_nifi_node

    url = "http://localhost:8080/team/v1"
    monkeypatch.setattr(settings, "OPENAI_BASE_URL", url)
    with patch.object(async_nifi_node, "ChatManager") as manager:
        node = async_nifi_node.AsyncNiFiWorkflowNode("example", "test")
        node.get_chat_manager()
        assert manager.call_args.args[0]["openai"]["base_url"] == url
