"""
Execution logging service.

Phase-1: Structured logging to stdout.
Phase-2: Will add persistence to DB/file.
"""
import json
from typing import Any
from datetime import datetime

from src.core.models import Execution


class ExecutionLogger:
    """
    Logs execution events to stdout in a structured format.
    
    Log format:
    [EXECUTION] start id=xxx workflow=yyy
    [NODE] node_id (node_type) START
    [NODE] node_id (node_type) OK
    [EXECUTION] success id=xxx
    """

    def log_execution_start(self, execution: Execution) -> None:
        """Log the start of a workflow execution."""
        timestamp = datetime.utcnow().isoformat()
        print(
            f"[{timestamp}] [EXECUTION] start "
            f"id={execution.execution_id} "
            f"workflow={execution.workflow_id}"
        )

    def log_execution_end(self, execution: Execution) -> None:
        """Log the end of a workflow execution."""
        timestamp = datetime.utcnow().isoformat()
        status = execution.status.value
        msg = (
            f"[{timestamp}] [EXECUTION] {status} "
            f"id={execution.execution_id}"
        )
        if execution.error:
            msg += f" error={execution.error}"
        print(msg)

    def log_node_start(
        self,
        node_id: str,
        node_type: str,
        input_data: dict[str, Any]
    ) -> None:
        """Log the start of a node execution."""
        timestamp = datetime.utcnow().isoformat()
        # Truncate input for readability
        input_preview = json.dumps(input_data)[:100]
        print(
            f"[{timestamp}] [NODE] {node_id} ({node_type}) START "
            f"input={input_preview}"
        )

    def log_node_end(
        self,
        node_id: str,
        node_type: str,
        output: dict[str, Any]
    ) -> None:
        """Log successful node execution."""
        timestamp = datetime.utcnow().isoformat()
        output_preview = json.dumps(output)[:100]
        print(
            f"[{timestamp}] [NODE] {node_id} ({node_type}) OK "
            f"output={output_preview}"
        )

    def log_node_error(
        self,
        node_id: str,
        node_type: str,
        error: str
    ) -> None:
        """Log node execution error."""
        timestamp = datetime.utcnow().isoformat()
        print(
            f"[{timestamp}] [NODE] {node_id} ({node_type}) ERROR "
            f"error={error}"
        )
