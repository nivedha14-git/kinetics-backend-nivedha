                                                                                                                                                                                                                                                                       """
Tests for Phase 2 node types: HTTP, Transform, Condition
"""
import pytest
from unittest.mock import AsyncMock, patch, MagicMock

import sys                                                                          
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.nodes.http import HTTPRequestNode
from src.nodes.transform import TransformNode
from src.nodes.condition import ConditionNode


@pytest.mark.asyncio
async def test_transform_node_mapping():                                                                                                                                                           
    """Test TransformNode with field mapping."""                                        
    node = TransformNode()
    result = await node.execute(
        input_data={"name": "John", "age": 30},
        config={
            "mapping": {
                "full_name": "{{input.name}}",
                "user_age": "{{input.age}}",
                "greeting": "Hello {{input.name}}!"
            }
        },
        context={"node_id": "transform"}
    )
    
    assert result["full_name"] == "John"
    assert result["user_age"] == 30  # Raw value preserved
    assert result["greeting"] == "Hello John!"


@pytest.mark.asyncio
async def test_transform_node_passthrough():
    """Test TransformNode with no mapping (passthrough)."""
    node = TransformNode()
    result = await node.execute(
        input_data={"key": "value"},
        config={},
        context={"node_id": "transform"}
    )
    assert result == {"key": "value"}


@pytest.mark.asyncio
async def test_condition_node_equals():
    """Test ConditionNode with equals operator."""
    node = ConditionNode()
    
    # True case
    result = await node.execute(
        input_data={"status": "success"},
        config={
            "condition": {
                "field": "status",
                "operator": "equals",
                "value": "success"
            }
        },
        context={"node_id": "cond"}
    )
    assert result["condition_result"] is True
    assert result["branch"] == "true"
    
    # False case
    result = await node.execute(
        input_data={"status": "failed"},
        config={
            "condition": {
                "field": "status",
                "operator": "equals",
                "value": "success"
            }
        },
        context={"node_id": "cond"}
    )
    assert result["condition_result"] is False
    assert result["branch"] == "false"


@pytest.mark.asyncio
async def test_condition_node_contains():
    """Test ConditionNode with contains operator."""
    node = ConditionNode()
    result = await node.execute(
        input_data={"text": "hello world"},
        config={
            "condition": {
                "field": "text",
                "operator": "contains",
                "value": "world"
            }
        },
        context={"node_id": "cond"}
    )
    assert result["condition_result"] is True


@pytest.mark.asyncio
async def test_condition_node_numeric():
    """Test ConditionNode with numeric comparison."""
    node = ConditionNode()
    result = await node.execute(
        input_data={"score": 85},
        config={
            "condition": {
                "field": "score",
                "operator": "gte",
                "value": 80
            }
        },
        context={"node_id": "cond"}
    )
    assert result["condition_result"] is True


@pytest.mark.asyncio
async def test_http_node():
    """Test HTTPRequestNode with mocked response."""
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.headers = {"content-type": "application/json"}
    mock_response.json.return_value = {"data": "test"}
    
    mock_client = AsyncMock()
    mock_client.get.return_value = mock_response
    mock_client.__aenter__.return_value = mock_client
    mock_client.__aexit__.return_value = None
    
    with patch("src.nodes.http.httpx.AsyncClient", return_value=mock_client):
        node = HTTPRequestNode()
        result = await node.execute(
            input_data={},
            config={"url": "https://api.example.com/test", "method": "GET"},
            context={"node_id": "http"}
        )
        
        assert result["status_code"] == 200
        assert result["success"] is True
        assert result["data"] == {"data": "test"}


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
