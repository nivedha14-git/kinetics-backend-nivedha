"""
E2E test for Telegram workflow.

Tests:
1. Webhook receives payload
2. Trigger node parses it
3. Send node would call Telegram API (mocked)
4. Execution completes successfully
"""
import pytest
from unittest.mock import AsyncMock, patch, MagicMock

# Add src to path for imports
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.core.models import Workflow, Node, Edge, ExecutionStatus
from src.core.engine import WorkflowEngine
from src.services.logging import ExecutionLogger


@pytest.fixture
def echo_workflow() -> Workflow:
    """Create the echo bot workflow for testing."""
    return Workflow(
        id="test_echo",
        name="Test Echo Bot",
        nodes=[
            Node(id="trigger", type="trigger.telegram.message", config={}),
            Node(
                id="send",
                type="telegram.send_message",
                config={"text": "Echo: {{input.text}}"}
            ),
        ],
        edges=[
            Edge(from_node="trigger", to_node="send")
        ]
    )


@pytest.fixture
def telegram_webhook_payload() -> dict:
    """Sample Telegram webhook payload."""
    return {
        "update_id": 123456789,
        "message": {
            "message_id": 1,
            "from": {
                "id": 111222333,
                "is_bot": False,
                "first_name": "Test",
                "username": "testuser"
            },
            "chat": {
                "id": 111222333,
                "first_name": "Test",
                "username": "testuser",
                "type": "private"
            },
            "date": 1706100000,
            "text": "Hello Bot!"
        }
    }


@pytest.mark.asyncio
async def test_telegram_trigger_node(echo_workflow, telegram_webhook_payload):
    """Test that trigger node correctly parses webhook payload."""
    from src.nodes.telegram import TelegramTriggerNode
    
    node = TelegramTriggerNode()
    result = await node.execute(
        input_data=telegram_webhook_payload,
        config={},
        context={"node_id": "trigger"}
    )
    
    assert result["chat_id"] == 111222333
    assert result["text"] == "Hello Bot!"
    assert result["user"]["username"] == "testuser"


@pytest.mark.asyncio
async def test_telegram_send_node_calls_api(telegram_webhook_payload):
    """Test that send node calls Telegram API with correct payload."""
    from src.nodes.telegram import TelegramSendNode
    
    # Create a mock response
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"ok": True, "result": {"message_id": 999}}
    mock_response.raise_for_status = MagicMock()
    
    # Create a mock client
    mock_client = AsyncMock()
    mock_client.post.return_value = mock_response
    mock_client.__aenter__.return_value = mock_client
    mock_client.__aexit__.return_value = None
    
    with patch("src.nodes.telegram.httpx.AsyncClient", return_value=mock_client):
        node = TelegramSendNode()
        result = await node.execute(
            input_data={"chat_id": 111222333, "text": "Hello Bot!"},
            config={"text": "Echo: {{input.text}}"},
            context={"node_id": "send", "bot_token": "TEST_TOKEN"}
        )
        
        # Verify API was called
        mock_client.post.assert_called_once()
        call_args = mock_client.post.call_args
        
        assert "sendMessage" in call_args[0][0]
        assert call_args[1]["json"]["chat_id"] == 111222333
        assert call_args[1]["json"]["text"] == "Echo: Hello Bot!"
        
        assert result["success"] is True
        assert result["message_id"] == 999


@pytest.mark.asyncio
async def test_full_workflow_execution(echo_workflow, telegram_webhook_payload):
    """Test complete workflow execution from trigger to send."""
    # Create a mock response
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"ok": True, "result": {"message_id": 999}}
    mock_response.raise_for_status = MagicMock()
    
    # Create a mock client
    mock_client = AsyncMock()
    mock_client.post.return_value = mock_response
    mock_client.__aenter__.return_value = mock_client
    mock_client.__aexit__.return_value = None
    
    with patch("src.nodes.telegram.httpx.AsyncClient", return_value=mock_client):
        engine = WorkflowEngine(logger=ExecutionLogger())
        execution = await engine.execute(
            workflow=echo_workflow,
            trigger_payload=telegram_webhook_payload,
            context={"bot_token": "TEST_TOKEN"}
        )
        
        # Verify execution succeeded
        assert execution.status == ExecutionStatus.SUCCESS
        assert len(execution.node_results) == 2
        
        # Verify trigger node succeeded
        trigger_result = execution.node_results[0]
        assert trigger_result.node_id == "trigger"
        assert trigger_result.status == "success"
        assert trigger_result.output["chat_id"] == 111222333
        
        # Verify send node succeeded
        send_result = execution.node_results[1]
        assert send_result.node_id == "send"
        assert send_result.status == "success"
        assert send_result.output["success"] is True


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
