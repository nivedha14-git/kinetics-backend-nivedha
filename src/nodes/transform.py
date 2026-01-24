"""
Transform node.

Maps and transforms data between nodes.
"""
from typing import Any

from src.nodes.base import BaseNode, NodeExecutionError


class TransformNode(BaseNode):
    """
    Node to transform/map data.
    
    Type: transform.map
    
    Config:
    {
        "mapping": {
            "output_field": "{{input.source_field}}",
            "static_field": "static value",
            "combined": "Hello {{input.name}}!"
        }
    }
    
    Special expressions:
    - {{input.field}} - Get field from input
    - {{input}} - Get entire input object (as string)
    """

    async def execute(
        self,
        input_data: dict[str, Any],
        config: dict[str, Any],
        context: dict[str, Any]
    ) -> dict[str, Any]:
        """Transform input data according to mapping."""
        mapping = config.get("mapping", {})
        
        if not mapping:
            # No mapping = pass through
            return input_data

        # Start with original input (preserves chat_id, user, etc.)
        result = {**input_data}
        
        # Add/override with mapped fields
        for output_key, template in mapping.items():
            if isinstance(template, str):
                result[output_key] = self._render_template(template, input_data)
            else:
                # Non-string values pass through as-is
                result[output_key] = template

        return result

    def _render_template(self, template: str, data: dict[str, Any]) -> Any:
        """
        Render template with input data.
        
        If template is exactly {{input.field}}, return the raw value.
        Otherwise, do string interpolation.
        """
        import re

        # Check for exact match (return raw value, not stringified)
        exact_match = re.fullmatch(r"\{\{input\.(\w+)\}\}", template)
        if exact_match:
            key = exact_match.group(1)
            return data.get(key)

        # Check for entire input
        if template == "{{input}}":
            return data

        # String interpolation
        def replacer(match: re.Match) -> str:
            path = match.group(1)
            if path == "input":
                return str(data)
            if path.startswith("input."):
                key = path[6:]
                return str(data.get(key, ""))
            return match.group(0)

        return re.sub(r"\{\{(\w+(?:\.\w+)?)\}\}", replacer, template)
