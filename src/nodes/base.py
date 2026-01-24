"""
Base node contract.

All nodes MUST inherit from BaseNode and implement the execute method.
"""
from abc import ABC, abstractmethod
from typing import Any


class BaseNode(ABC):
    """
    Abstract base class for all workflow nodes.
    
    Contract:
    - execute() must be async
    - execute() must return a JSON-serializable dict
    - execute() must raise NodeExecutionError on failure
    """

    @abstractmethod
    async def execute(
        self,
        input_data: dict[str, Any],
        config: dict[str, Any],
        context: dict[str, Any]
    ) -> dict[str, Any]:
        """
        Execute this node's logic.

        Args:
            input_data: Output from the previous node (or trigger payload)
            config: Node-specific configuration from workflow definition
            context: Execution metadata (execution_id, credentials, etc.)

        Returns:
            JSON-serializable dict to pass to the next node

        Raises:
            NodeExecutionError: On any failure
        """
        pass


class NodeExecutionError(Exception):
    """Raised when a node fails to execute."""

    def __init__(self, node_id: str, node_type: str, message: str):
        self.node_id = node_id
        self.node_type = node_type
        self.message = message
        super().__init__(f"[{node_type}:{node_id}] {message}")
