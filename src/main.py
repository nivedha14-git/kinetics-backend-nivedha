"""
FastAPI entrypoint for the automation platform.

Routes:
- GET /health - Health check
- POST /webhooks/telegram/{token} - Telegram webhook handler

Workflow API:
- GET /workflows - List all workflows
- POST /workflows - Create workflow
- GET /workflows/{id} - Get workflow
- PUT /workflows/{id} - Update workflow
- DELETE /workflows/{id} - Delete workflow

Execution API:
- GET /executions - List executions
- GET /executions/{id} - Get execution details
"""
import json
import uuid
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Any

from src.core.models import Workflow
from src.core.engine import WorkflowEngine
from src.services.logging import ExecutionLogger
from src.db import database as db


# ============== Pydantic Models for API ==============

class WorkflowCreate(BaseModel):
    """Request body for creating a workflow."""
    name: str
    nodes: list[dict[str, Any]]
    edges: list[dict[str, Any]]
    credential_id: str | None = None


class WorkflowUpdate(BaseModel):
    """Request body for updating a workflow."""
    name: str | None = None
    nodes: list[dict[str, Any]] | None = None
    edges: list[dict[str, Any]] | None = None
    credential_id: str | None = None


# ============== App Lifecycle ==============

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize database on startup."""
    await db.init_db()
    yield


app = FastAPI(
    title="Kinetics - Python Automation Platform",
    version="0.2.0",
    description="Node-based workflow automation engine",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins for development
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize engine with logger
engine = WorkflowEngine(logger=ExecutionLogger())


# ============== Helper Functions ==============

def load_workflow_from_file(workflow_id: str) -> Workflow | None:
    """Load a workflow from JSON file (legacy)."""
    workflow_path = Path(__file__).parent.parent / "workflows" / f"{workflow_id}.json"
    if not workflow_path.exists():
        return None
    with open(workflow_path, "r") as f:
        data = json.load(f)
    return Workflow(**data)


async def load_workflow(workflow_id: str) -> Workflow | None:
    """Load a workflow by ID from database or file."""
    # Try database first
    wf = await db.get_workflow(workflow_id)
    if wf:
        return Workflow(**wf["definition"])
    # Fall back to file
    return load_workflow_from_file(workflow_id)


async def get_workflow_for_event(payload: dict) -> Workflow | None:
    """
    Get the workflow that matches the incoming Telegram event type.
    
    Detects event type from payload and finds workflow with matching trigger.
    """
    # Detect event type from payload
    event_type = None
    if "callback_query" in payload:
        event_type = "trigger.telegram.callback"
    elif "channel_post" in payload:
        event_type = "trigger.telegram.channel_post"
    elif "edited_message" in payload:
        event_type = "trigger.telegram.edited_message"
    elif "edited_channel_post" in payload:
        event_type = "trigger.telegram.edited_channel_post"
    elif "inline_query" in payload:
        event_type = "trigger.telegram.inline_query"
    elif "poll" in payload or "poll_answer" in payload:
        event_type = "trigger.telegram.poll"
    elif "pre_checkout_query" in payload:
        event_type = "trigger.telegram.pre_checkout"
    elif "shipping_query" in payload:
        event_type = "trigger.telegram.shipping"
    elif "message" in payload:
        event_type = "trigger.telegram.message"
    
    if not event_type:
        return None
    
    # Find workflow with matching trigger type
    workflows = await db.list_workflows()
    for wf in workflows:
        full_wf = await db.get_workflow(wf["id"])
        if full_wf:
            for node in full_wf["definition"].get("nodes", []):
                if node.get("type") == event_type:
                    return Workflow(**full_wf["definition"])
    
    # Fallback: try any Telegram trigger workflow
    for wf in workflows:
        full_wf = await db.get_workflow(wf["id"])
        if full_wf:
            for node in full_wf["definition"].get("nodes", []):
                if node.get("type", "").startswith("trigger.telegram."):
                    return Workflow(**full_wf["definition"])
    
    return None


# ============== Credentials Routes ==============

@app.get("/credentials")
async def api_list_credentials():
    """List all credentials (tokens masked)."""
    credentials = await db.list_credentials()
    return {"credentials": credentials}


@app.post("/credentials")
async def api_create_credential(request: Request):
    """Create a new credential and auto-register webhook for Telegram bots."""
    import httpx
    
    data = await request.json()
    credential_id = str(uuid.uuid4())
    token = data.get("token", "")
    service = data.get("service", "telegram")
    
    result = await db.create_credential(
        credential_id=credential_id,
        name=data.get("name", "Unnamed"),
        service=service,
        token=token
    )
    
    # Auto-register webhook for Telegram bots
    if service == "telegram" and token:
        webhook_url = f"https://kinetics.onrender.com/webhooks/telegram/{token}"
        api_url = f"https://api.telegram.org/bot{token}/setWebhook"
        
        allowed_updates = [
            "message", "edited_message", "channel_post", "edited_channel_post",
            "inline_query", "callback_query", "shipping_query", "pre_checkout_query",
            "poll", "poll_answer"
        ]
        
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.post(api_url, json={
                    "url": webhook_url,
                    "allowed_updates": allowed_updates
                })
                webhook_result = response.json()
                result["webhook_registered"] = webhook_result.get("ok", False)
                result["webhook_url"] = webhook_url
        except Exception as e:
            result["webhook_error"] = str(e)
    
    return result


@app.delete("/credentials/{credential_id}")
async def api_delete_credential(credential_id: str):
    """Delete a credential."""
    deleted = await db.delete_credential(credential_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Credential not found")
    return {"deleted": True}



# ============== Health Check ==============

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "ok", "service": "kinetics", "version": "0.3.0"}


# ============== Webhook Routes ==============

@app.post("/webhooks/telegram/{token}")
async def telegram_webhook(token: str, request: Request):
    """Handle incoming Telegram webhook."""
    try:
        payload = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON payload")

    workflow = await get_workflow_for_event(payload)
    if not workflow:
        raise HTTPException(status_code=404, detail="No workflow configured for this event type")

    context = {
        "bot_token": token,
        "source": "telegram_webhook",
    }

    execution = await engine.execute(
        workflow=workflow,
        trigger_payload=payload,
        context=context
    )

    # Save execution to database
    await db.create_execution(
        execution_id=execution.execution_id,
        workflow_id=workflow.id,
        status=execution.status.value
    )
    await db.update_execution(
        execution_id=execution.execution_id,
        status=execution.status.value,
        error=execution.error,
        final_output=execution.final_output
    )
    for nr in execution.node_results:
        await db.save_node_result(
            execution_id=execution.execution_id,
            node_id=nr.node_id,
            node_type=nr.node_type,
            status=nr.status,
            output_data=nr.output,
            error=nr.error,
            duration_ms=nr.duration_ms
        )

    return {
        "execution_id": execution.execution_id,
        "status": execution.status.value,
        "error": execution.error,
    }


# ============== Workflow CRUD ==============

@app.get("/workflows")
async def list_workflows():
    """List all workflows."""
    workflows = await db.list_workflows()
    return {"workflows": workflows}


@app.post("/workflows", status_code=201)
async def create_workflow(body: WorkflowCreate):
    """Create a new workflow."""
    workflow_id = str(uuid.uuid4())
    definition = {
        "id": workflow_id,
        "name": body.name,
        "nodes": body.nodes,
        "edges": body.edges
    }
    await db.create_workflow(
        workflow_id=workflow_id,
        name=body.name,
        definition=definition
    )
    return {"id": workflow_id, "name": body.name}


@app.get("/workflows/{workflow_id}")
async def get_workflow(workflow_id: str):
    """Get a workflow by ID."""
    wf = await db.get_workflow(workflow_id)
    if not wf:
        # Try file
        file_wf = load_workflow_from_file(workflow_id)
        if file_wf:
            return {"id": file_wf.id, "name": file_wf.name, "definition": file_wf.model_dump()}
        raise HTTPException(status_code=404, detail="Workflow not found")
    return wf


@app.put("/workflows/{workflow_id}")
async def update_workflow(workflow_id: str, body: WorkflowUpdate):
    """Update a workflow."""
    existing = await db.get_workflow(workflow_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Workflow not found")

    new_definition = existing["definition"].copy()
    if body.nodes is not None:
        new_definition["nodes"] = body.nodes
    if body.edges is not None:
        new_definition["edges"] = body.edges

    updated = await db.update_workflow(
        workflow_id=workflow_id,
        name=body.name,
        definition=new_definition
    )
    return updated


@app.delete("/workflows/{workflow_id}")
async def delete_workflow(workflow_id: str):
    """Delete a workflow."""
    deleted = await db.delete_workflow(workflow_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Workflow not found")
    return {"deleted": True}


# ============== Execution API ==============

@app.get("/executions")
async def list_executions(workflow_id: str | None = None, limit: int = 50):
    """List executions, optionally filtered by workflow."""
    executions = await db.list_executions(workflow_id=workflow_id, limit=limit)
    return {"executions": executions}


@app.get("/executions/{execution_id}")
async def get_execution(execution_id: str):
    """Get execution details with node results."""
    execution = await db.get_execution(execution_id)
    if not execution:
        raise HTTPException(status_code=404, detail="Execution not found")
    return execution


# ============== Main ==============

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
