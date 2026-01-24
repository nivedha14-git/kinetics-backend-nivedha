"""
Core data models for the workflow engine.

Defines:
- Node: A single unit of work in a workflow
- Edge: Connection between nodes
- Workflow: The complete graph definition
- Execution: Runtime state of a workflow run
- NodeResult: Output from a single node execution
"""
from pydantic import BaseModel, Field
from typing import Any
from enum import Enum
import uuid


class ExecutionStatus(str, Enum):
    """Status of a workflow execution."""
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"


class Node(BaseModel):
    """A single node in a workflow graph."""
    id: str
    type: str
    config: dict[str, Any] = Field(default_factory=dict)


class Edge(BaseModel):
    """Connection between two nodes."""
    from_node: str = Field(alias="from")
    to_node: str = Field(alias="to")

    class Config:
        populate_by_name = True


class Workflow(BaseModel):
    """Complete workflow definition."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str = "Untitled Workflow"
    nodes: list[Node]
    edges: list[Edge]


class NodeResult(BaseModel):
    """Result from executing a single node."""
    node_id: str
    node_type: str
    status: str  # "success" or "error"
    output: dict[str, Any] = Field(default_factory=dict)
    error: str | None = None
    duration_ms: float = 0.0


class Execution(BaseModel):
    """Runtime state of a workflow execution."""
    execution_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    workflow_id: str
    status: ExecutionStatus = ExecutionStatus.PENDING
    node_results: list[NodeResult] = Field(default_factory=list)
    final_output: dict[str, Any] = Field(default_factory=dict)
    error: str | None = None
