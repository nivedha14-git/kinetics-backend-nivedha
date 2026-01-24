"""
HTTP Request node.

Makes HTTP GET/POST requests to external APIs.
"""
import httpx
from typing import Any

from src.nodes.base import BaseNode, NodeExecutionError


class HTTPRequestNode(BaseNode):
    """
    Node to make HTTP requests.
    
    Type: http.request
    
    Config:
    {
        "url": "https://api.example.com/data",
        "method": "GET",  # GET, POST, PUT, DELETE
        "headers": {"Authorization": "Bearer xxx"},
        "body": {"key": "value"}  # For POST/PUT
    }
    
    Supports template substitution: {{input.field}}
    """

    TIMEOUT_SECONDS = 30

    async def execute(
        self,
        input_data: dict[str, Any],
        config: dict[str, Any],
        context: dict[str, Any]
    ) -> dict[str, Any]:
        """Make an HTTP request and return the response."""
        # Get config values
        url_template = config.get("url", "")
        method = config.get("method", "GET").upper()
        headers = config.get("headers", {})
        body_template = config.get("body", {})

        if not url_template:
            raise NodeExecutionError(
                node_id=context.get("node_id", "unknown"),
                node_type="http.request",
                message="URL is required"
            )

        # Render templates
        url = self._render_template(url_template, input_data)
        body = self._render_body(body_template, input_data)

        async with httpx.AsyncClient(timeout=self.TIMEOUT_SECONDS) as client:
            try:
                if method == "GET":
                    response = await client.get(url, headers=headers)
                elif method == "POST":
                    response = await client.post(url, headers=headers, json=body)
                elif method == "PUT":
                    response = await client.put(url, headers=headers, json=body)
                elif method == "DELETE":
                    response = await client.delete(url, headers=headers)
                else:
                    raise NodeExecutionError(
                        node_id=context.get("node_id", "unknown"),
                        node_type="http.request",
                        message=f"Unsupported method: {method}"
                    )

                # Try to parse JSON response
                try:
                    response_data = response.json()
                except Exception:
                    response_data = {"text": response.text}

                return {
                    "status_code": response.status_code,
                    "headers": dict(response.headers),
                    "data": response_data,
                    "success": 200 <= response.status_code < 300
                }

            except httpx.RequestError as e:
                raise NodeExecutionError(
                    node_id=context.get("node_id", "unknown"),
                    node_type="http.request",
                    message=f"Request failed: {str(e)}"
                )

    def _render_template(self, template: str, data: dict[str, Any]) -> str:
        """Replace {{input.key}} with values from data."""
        import re
        
        def replacer(match: re.Match) -> str:
            path = match.group(1)
            if path.startswith("input."):
                key = path[6:]
                return str(data.get(key, ""))
            return match.group(0)

        return re.sub(r"\{\{(\w+\.\w+)\}\}", replacer, template)

    def _render_body(self, body: dict, data: dict[str, Any]) -> dict:
        """Recursively render templates in body dict."""
        result = {}
        for key, value in body.items():
            if isinstance(value, str):
                result[key] = self._render_template(value, data)
            elif isinstance(value, dict):
                result[key] = self._render_body(value, data)
            else:
                result[key] = value
        return result
