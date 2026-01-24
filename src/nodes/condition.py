"""
Condition node.

Branches workflow based on conditions.
"""
from typing import Any

from src.nodes.base import BaseNode, NodeExecutionError


class ConditionNode(BaseNode):
    """
    Node for conditional branching.
    
    Type: condition.if
    
    Config:
    {
        "condition": {
            "field": "input.status",
            "operator": "equals",  # equals, not_equals, contains, gt, lt, gte, lte
            "value": "success"
        }
    }
    
    Output:
    {
        "result": true/false,
        "branch": "true" or "false",
        ...original input...
    }
    
    Note: The engine will need to handle branching based on output.branch
    """

    OPERATORS = {
        "equals": lambda a, b: a == b,
        "not_equals": lambda a, b: a != b,
        "contains": lambda a, b: b in str(a),
        "gt": lambda a, b: float(a) > float(b),
        "lt": lambda a, b: float(a) < float(b),
        "gte": lambda a, b: float(a) >= float(b),
        "lte": lambda a, b: float(a) <= float(b),
        "exists": lambda a, b: a is not None,
        "not_exists": lambda a, b: a is None,
    }

    async def execute(
        self,
        input_data: dict[str, Any],
        config: dict[str, Any],
        context: dict[str, Any]
    ) -> dict[str, Any]:
        """Evaluate condition and return result."""
        # Support both nested "condition" key and flat config
        condition = config.get("condition", {})
        
        # If no nested condition, check if config itself has the fields
        if not condition and (config.get("field") or config.get("operator")):
            condition = {
                "field": config.get("field", ""),
                "operator": config.get("operator", "equals"),
                "value": config.get("value", "")
            }
        
        # If still no condition config, pass through with result=true
        if not condition or not condition.get("field"):
            return {
                **input_data,
                "condition_result": True,
                "branch": "true"
            }

        field_path = condition.get("field", "")
        operator = condition.get("operator", "equals")
        compare_value = condition.get("value")

        # Get field value from input
        field_value = self._get_field_value(field_path, input_data)

        # Get operator function
        op_func = self.OPERATORS.get(operator)
        if not op_func:
            raise NodeExecutionError(
                node_id=context.get("node_id", "unknown"),
                node_type="condition.if",
                message=f"Unknown operator: {operator}"
            )

        # Evaluate condition
        try:
            result = op_func(field_value, compare_value)
        except (ValueError, TypeError) as e:
            raise NodeExecutionError(
                node_id=context.get("node_id", "unknown"),
                node_type="condition.if",
                message=f"Condition evaluation failed: {str(e)}"
            )

        # Return result with original input
        return {
            **input_data,
            "condition_result": result,
            "branch": "true" if result else "false"
        }

    def _get_field_value(self, field_path: str, data: dict[str, Any]) -> Any:
        """
        Get nested field value from data.
        
        Supports: "input.field" or "field"
        """
        if field_path.startswith("input."):
            field_path = field_path[6:]

        # Handle nested paths (e.g., "user.name")
        parts = field_path.split(".")
        value = data
        for part in parts:
            if isinstance(value, dict):
                value = value.get(part)
            else:
                return None
        return value
