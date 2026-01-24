"""
Workflow execution engine.

Responsibilities:
- Load and validate workflow graphs
- Traverse nodes in execution order
- Call NodeRunner for each node
- Collect execution results
"""
import time
from typing import Any

from src.core.models import (
    Workflow,
    Execution,
    ExecutionStatus,
    NodeResult,
    Node,
)
from src.nodes.base import BaseNode, NodeExecutionError
from src.nodes.telegram import TelegramTriggerNode, TelegramSendNode
from src.nodes.http import HTTPRequestNode
from src.nodes.transform import TransformNode
from src.nodes.condition import ConditionNode
from src.services.logging import ExecutionLogger


# Node type -> Node class mapping
NODE_REGISTRY: dict[str, type[BaseNode]] = {
    # Telegram trigger nodes (all use same TelegramTriggerNode)
    "trigger.telegram.message": TelegramTriggerNode,
    "trigger.telegram.callback": TelegramTriggerNode,
    "trigger.telegram.channel_post": TelegramTriggerNode,
    "trigger.telegram.edited_message": TelegramTriggerNode,
    "trigger.telegram.edited_channel_post": TelegramTriggerNode,
    "trigger.telegram.inline_query": TelegramTriggerNode,
    "trigger.telegram.poll": TelegramTriggerNode,
    "trigger.telegram.pre_checkout": TelegramTriggerNode,
    "trigger.telegram.shipping": TelegramTriggerNode,
    # Telegram action nodes
    "telegram.send_message": TelegramSendNode,
    # HTTP nodes
    "http.request": HTTPRequestNode,
    # Transform nodes
    "transform.map": TransformNode,
    # Condition nodes
    "condition.if": ConditionNode,
}


class WorkflowEngine:
    """
    Orchestrates workflow execution.
    
    Walks the graph deterministically and executes nodes sequentially.
    """

    def __init__(self, logger: ExecutionLogger | None = None):
        self.logger = logger or ExecutionLogger()

    async def execute(
        self,
        workflow: Workflow,
        trigger_payload: dict[str, Any],
        context: dict[str, Any]
    ) -> Execution:
        """
        Execute a workflow from start to finish.

        Args:
            workflow: The workflow definition
            trigger_payload: Initial data from the trigger (e.g., Telegram webhook)
            context: Execution context (credentials, execution_id, etc.)

        Returns:
            Execution object with all node results
        """
        execution = Execution(workflow_id=workflow.id)
        execution.status = ExecutionStatus.RUNNING
        context["execution_id"] = execution.execution_id

        self.logger.log_execution_start(execution)

        try:
            # Build execution order (topological sort)
            execution_order = self._build_execution_order(workflow)

            # Current data flowing through the graph
            current_data = trigger_payload

            for node in execution_order:
                node_result = await self._execute_node(
                    node=node,
                    input_data=current_data,
                    context=context
                )
                execution.node_results.append(node_result)

                if node_result.status == "error":
                    execution.status = ExecutionStatus.FAILED
                    execution.error = node_result.error
                    self.logger.log_execution_end(execution)
                    return execution

                # Pass output to next node
                current_data = node_result.output

            execution.status = ExecutionStatus.SUCCESS
            execution.final_output = current_data

        except Exception as e:
            execution.status = ExecutionStatus.FAILED
            execution.error = str(e)

        self.logger.log_execution_end(execution)
        return execution

    def _build_execution_order(self, workflow: Workflow) -> list[Node]:
        """
        Build topological execution order from workflow graph.
        
        For Phase-1, we assume a simple linear graph (trigger -> action).
        """
        # Build adjacency list
        adjacency: dict[str, list[str]] = {node.id: [] for node in workflow.nodes}
        in_degree: dict[str, int] = {node.id: 0 for node in workflow.nodes}
        node_map: dict[str, Node] = {node.id: node for node in workflow.nodes}

        for edge in workflow.edges:
            adjacency[edge.from_node].append(edge.to_node)
            in_degree[edge.to_node] += 1

        # Find trigger (node with in_degree 0)
        queue = [nid for nid, deg in in_degree.items() if deg == 0]
        order: list[Node] = []

        while queue:
            current_id = queue.pop(0)
            order.append(node_map[current_id])

            for neighbor_id in adjacency[current_id]:
                in_degree[neighbor_id] -= 1
                if in_degree[neighbor_id] == 0:
                    queue.append(neighbor_id)

        return order

    async def _execute_node(
        self,
        node: Node,
        input_data: dict[str, Any],
        context: dict[str, Any]
    ) -> NodeResult:
        """Execute a single node and return its result."""
        start_time = time.perf_counter()

        # Resolve node implementation
        node_class = NODE_REGISTRY.get(node.type)
        if not node_class:
            return NodeResult(
                node_id=node.id,
                node_type=node.type,
                status="error",
                error=f"Unknown node type: {node.type}"
            )

        node_instance = node_class()

        try:
            self.logger.log_node_start(node.id, node.type, input_data)

            output = await node_instance.execute(
                input_data=input_data,
                config=node.config,
                context=context
            )

            duration_ms = (time.perf_counter() - start_time) * 1000

            result = NodeResult(
                node_id=node.id,
                node_type=node.type,
                status="success",
                output=output,
                duration_ms=duration_ms
            )
            self.logger.log_node_end(node.id, node.type, output)
            return result

        except NodeExecutionError as e:
            duration_ms = (time.perf_counter() - start_time) * 1000
            result = NodeResult(
                node_id=node.id,
                node_type=node.type,
                status="error",
                error=e.message,
                duration_ms=duration_ms
            )
            self.logger.log_node_error(node.id, node.type, e.message)
            return result

        except Exception as e:
            duration_ms = (time.perf_counter() - start_time) * 1000
            result = NodeResult(
                node_id=node.id,
                node_type=node.type,
                status="error",
                error=str(e),
                duration_ms=duration_ms
            )
            self.logger.log_node_error(node.id, node.type, str(e))
            return result
