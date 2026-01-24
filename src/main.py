"""
FastAPI entrypoint for the automation platform.

Routes:
- POST /webhooks/telegram/{token} - Telegram webhook handler
- GET /health - Health check
"""
import json
from pathlib import Path
from fastapi import FastAPI, Request, HTTPException

from src.core.models import Workflow
from src.core.engine import WorkflowEngine
from src.services.logging import ExecutionLogger


app = FastAPI(
    title="Kinetics - Python Automation Platform",
    version="0.1.0",
    description="Node-based workflow automation engine"
)

# Initialize engine with logger
engine = WorkflowEngine(logger=ExecutionLogger())


def load_workflow(workflow_id: str) -> Workflow | None:
    """
    Load a workflow by ID.
    
    Phase-1: Loads from workflows/ directory as JSON files.
    Phase-2: Will load from database.
    """
    workflow_path = Path(__file__).parent.parent / "workflows" / f"{workflow_id}.json"
    if not workflow_path.exists():
        return None
    
    with open(workflow_path, "r") as f:
        data = json.load(f)
    
    return Workflow(**data)


def get_workflow_for_token(bot_token: str) -> Workflow | None:
    """
    Get the workflow associated with a bot token.
    
    Phase-1: Returns the default echo_bot workflow.
    Phase-2: Will lookup in database.
    """
    # For Phase-1, always use the echo_bot workflow
    return load_workflow("echo_bot")


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "ok", "service": "kinetics"}


@app.post("/webhooks/telegram/{token}")
async def telegram_webhook(token: str, request: Request):
    """
    Handle incoming Telegram webhook.
    
    Flow:
    1. Receive webhook payload
    2. Find workflow for this bot token
    3. Execute workflow
    4. Return execution status
    """
    try:
        payload = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON payload")

    # Load workflow for this token
    workflow = get_workflow_for_token(token)
    if not workflow:
        raise HTTPException(status_code=404, detail="No workflow configured for this bot")

    # Build execution context
    context = {
        "bot_token": token,
        "source": "telegram_webhook",
    }

    # Execute workflow
    execution = await engine.execute(
        workflow=workflow,
        trigger_payload=payload,
        context=context
    )

    # Return execution summary
    return {
        "execution_id": execution.execution_id,
        "status": execution.status.value,
        "error": execution.error,
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
