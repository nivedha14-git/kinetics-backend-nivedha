"""
Database layer using SQLite with aiosqlite.

Tables:
- workflows: Workflow definitions (JSON)
- executions: Execution records
- node_results: Individual node execution results
"""
import aiosqlite
import json
from pathlib import Path
from typing import Any
from datetime import datetime

# Default database path
DB_PATH = Path(__file__).parent.parent.parent / "data" / "kinetics.db"


async def get_db_connection() -> aiosqlite.Connection:
    """Create a new database connection."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    db = await aiosqlite.connect(str(DB_PATH))
    db.row_factory = aiosqlite.Row
    return db


async def init_db() -> None:
    """Initialize database tables."""
    db = await get_db_connection()
    try:
        await db.executescript("""
            CREATE TABLE IF NOT EXISTS workflows (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                definition TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS executions (
                id TEXT PRIMARY KEY,
                workflow_id TEXT NOT NULL,
                status TEXT NOT NULL,
                error TEXT,
                final_output TEXT,
                started_at TEXT NOT NULL,
                completed_at TEXT,
                FOREIGN KEY (workflow_id) REFERENCES workflows(id)
            );

            CREATE TABLE IF NOT EXISTS node_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                execution_id TEXT NOT NULL,
                node_id TEXT NOT NULL,
                node_type TEXT NOT NULL,
                status TEXT NOT NULL,
                input_data TEXT,
                output_data TEXT,
                error TEXT,
                duration_ms REAL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (execution_id) REFERENCES executions(id)
            );

            CREATE TABLE IF NOT EXISTS credentials (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                service TEXT NOT NULL,
                token TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_executions_workflow 
                ON executions(workflow_id);
            CREATE INDEX IF NOT EXISTS idx_node_results_execution 
                ON node_results(execution_id);

            CREATE TABLE IF NOT EXISTS google_credentials (
                id TEXT PRIMARY KEY,
                user_email TEXT NOT NULL,
                access_token TEXT NOT NULL,
                refresh_token TEXT NOT NULL,
                token_expiry TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
        """)
        await db.commit()
    finally:
        await db.close()


# ============== Workflow CRUD ==============

async def create_workflow(
    workflow_id: str,
    name: str,
    definition: dict
) -> dict:
    """Create a new workflow."""
    now = datetime.utcnow().isoformat()
    db = await get_db_connection()
    try:
        await db.execute(
            """INSERT INTO workflows (id, name, definition, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?)""",
            (workflow_id, name, json.dumps(definition), now, now)
        )
        await db.commit()
    finally:
        await db.close()
    return {"id": workflow_id, "name": name, "definition": definition}


async def get_workflow(workflow_id: str) -> dict | None:
    """Get a workflow by ID."""
    db = await get_db_connection()
    try:
        cursor = await db.execute(
            "SELECT * FROM workflows WHERE id = ?", (workflow_id,)
        )
        row = await cursor.fetchone()
        if row:
            return {
                "id": row["id"],
                "name": row["name"],
                "definition": json.loads(row["definition"]),
                "created_at": row["created_at"],
                "updated_at": row["updated_at"]
            }
    finally:
        await db.close()
    return None


async def list_workflows() -> list[dict]:
    """List all workflows."""
    db = await get_db_connection()
    try:
        cursor = await db.execute(
            "SELECT id, name, created_at, updated_at FROM workflows ORDER BY updated_at DESC"
        )
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]
    finally:
        await db.close()


async def update_workflow(
    workflow_id: str,
    name: str | None = None,
    definition: dict | None = None
) -> dict | None:
    """Update a workflow."""
    existing = await get_workflow(workflow_id)
    if not existing:
        return None

    now = datetime.utcnow().isoformat()
    new_name = name or existing["name"]
    new_def = definition or existing["definition"]

    db = await get_db_connection()
    try:
        await db.execute(
            """UPDATE workflows SET name = ?, definition = ?, updated_at = ?
               WHERE id = ?""",
            (new_name, json.dumps(new_def), now, workflow_id)
        )
        await db.commit()
    finally:
        await db.close()
    return await get_workflow(workflow_id)


async def delete_workflow(workflow_id: str) -> bool:
    """Delete a workflow."""
    db = await get_db_connection()
    try:
        cursor = await db.execute(
            "DELETE FROM workflows WHERE id = ?", (workflow_id,)
        )
        await db.commit()
        return cursor.rowcount > 0
    finally:
        await db.close()


# ============== Execution CRUD ==============

async def create_execution(
    execution_id: str,
    workflow_id: str,
    status: str = "running"
) -> dict:
    """Create a new execution record."""
    now = datetime.utcnow().isoformat()
    db = await get_db_connection()
    try:
        await db.execute(
            """INSERT INTO executions (id, workflow_id, status, started_at)
               VALUES (?, ?, ?, ?)""",
            (execution_id, workflow_id, status, now)
        )
        await db.commit()
    finally:
        await db.close()
    return {"id": execution_id, "workflow_id": workflow_id, "status": status}


async def update_execution(
    execution_id: str,
    status: str,
    error: str | None = None,
    final_output: dict | None = None
) -> None:
    """Update execution status."""
    now = datetime.utcnow().isoformat()
    db = await get_db_connection()
    try:
        await db.execute(
            """UPDATE executions 
               SET status = ?, error = ?, final_output = ?, completed_at = ?
               WHERE id = ?""",
            (status, error, json.dumps(final_output) if final_output else None, now, execution_id)
        )
        await db.commit()
    finally:
        await db.close()


async def get_execution(execution_id: str) -> dict | None:
    """Get execution with node results."""
    db = await get_db_connection()
    try:
        # Get execution
        cursor = await db.execute(
            "SELECT * FROM executions WHERE id = ?", (execution_id,)
        )
        row = await cursor.fetchone()
        if not row:
            return None

        execution = {
            "id": row["id"],
            "workflow_id": row["workflow_id"],
            "status": row["status"],
            "error": row["error"],
            "final_output": json.loads(row["final_output"]) if row["final_output"] else None,
            "started_at": row["started_at"],
            "completed_at": row["completed_at"]
        }

        # Get node results
        cursor = await db.execute(
            "SELECT * FROM node_results WHERE execution_id = ? ORDER BY id",
            (execution_id,)
        )
        rows = await cursor.fetchall()
        execution["node_results"] = [
            {
                "node_id": r["node_id"],
                "node_type": r["node_type"],
                "status": r["status"],
                "input": json.loads(r["input_data"]) if r["input_data"] else None,
                "output": json.loads(r["output_data"]) if r["output_data"] else None,
                "error": r["error"],
                "duration_ms": r["duration_ms"]
            }
            for r in rows
        ]
        return execution
    finally:
        await db.close()


async def list_executions(
    workflow_id: str | None = None,
    limit: int = 50
) -> list[dict]:
    """List executions."""
    db = await get_db_connection()
    try:
        if workflow_id:
            cursor = await db.execute(
                """SELECT id, workflow_id, status, started_at, completed_at 
                   FROM executions WHERE workflow_id = ?
                   ORDER BY started_at DESC LIMIT ?""",
                (workflow_id, limit)
            )
        else:
            cursor = await db.execute(
                """SELECT id, workflow_id, status, started_at, completed_at 
                   FROM executions ORDER BY started_at DESC LIMIT ?""",
                (limit,)
            )
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]
    finally:
        await db.close()


async def save_node_result(
    execution_id: str,
    node_id: str,
    node_type: str,
    status: str,
    input_data: dict | None = None,
    output_data: dict | None = None,
    error: str | None = None,
    duration_ms: float = 0
) -> None:
    """Save a node execution result."""
    now = datetime.utcnow().isoformat()
    db = await get_db_connection()
    try:
        await db.execute(
            """INSERT INTO node_results 
               (execution_id, node_id, node_type, status, input_data, output_data, error, duration_ms, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                execution_id, node_id, node_type, status,
                json.dumps(input_data) if input_data else None,
                json.dumps(output_data) if output_data else None,
                error, duration_ms, now
            )
        )
        await db.commit()
    finally:
        await db.close()


# ============== Credentials CRUD ==============

async def create_credential(
    credential_id: str,
    name: str,
    service: str,
    token: str
) -> dict:
    """Create a new credential."""
    now = datetime.utcnow().isoformat()
    db = await get_db_connection()
    try:
        await db.execute(
            """INSERT INTO credentials (id, name, service, token, created_at)
               VALUES (?, ?, ?, ?, ?)""",
            (credential_id, name, service, token, now)
        )
        await db.commit()
    finally:
        await db.close()
    return {"id": credential_id, "name": name, "service": service}


async def list_credentials() -> list[dict]:
    """List all credentials (tokens masked)."""
    db = await get_db_connection()
    try:
        cursor = await db.execute(
            "SELECT id, name, service, token, created_at FROM credentials ORDER BY created_at DESC"
        )
        rows = await cursor.fetchall()
        return [
            {
                "id": row["id"],
                "name": row["name"],
                "service": row["service"],
                "token": row["token"][:8] + "..." if row["token"] else "",
                "created_at": row["created_at"]
            }
            for row in rows
        ]
    finally:
        await db.close()


async def get_credential(credential_id: str) -> dict | None:
    """Get a credential by ID (full token)."""
    db = await get_db_connection()
    try:
        cursor = await db.execute(
            "SELECT * FROM credentials WHERE id = ?", (credential_id,)
        )
        row = await cursor.fetchone()
        if row:
            return dict(row)
    finally:
        await db.close()
    return None


async def get_credential_by_token(token: str) -> dict | None:
    """Get a credential by its token."""
    db = await get_db_connection()
    try:
        cursor = await db.execute(
            "SELECT * FROM credentials WHERE token = ?", (token,)
        )
        row = await cursor.fetchone()
        if row:
            return dict(row)
    finally:
        await db.close()
    return None


async def delete_credential(credential_id: str) -> bool:
    """Delete a credential."""
    db = await get_db_connection()
    try:
        cursor = await db.execute(
            "DELETE FROM credentials WHERE id = ?", (credential_id,)
        )
        await db.commit()
        return cursor.rowcount > 0
    finally:
        await db.close()


# ============== Google Credentials CRUD ==============

async def save_google_credential(
    credential_id: str,
    user_email: str,
    access_token: str,
    refresh_token: str,
    token_expiry: str
) -> dict:
    """Save or update Google OAuth credentials."""
    now = datetime.utcnow().isoformat()
    db = await get_db_connection()
    try:
        # Check if credential exists for this email
        cursor = await db.execute(
            "SELECT id FROM google_credentials WHERE user_email = ?", (user_email,)
        )
        existing = await cursor.fetchone()
        
        if existing:
            # Update existing
            await db.execute(
                """UPDATE google_credentials 
                   SET access_token = ?, refresh_token = ?, token_expiry = ?, updated_at = ?
                   WHERE user_email = ?""",
                (access_token, refresh_token, token_expiry, now, user_email)
            )
            credential_id = existing["id"]
        else:
            # Insert new
            await db.execute(
                """INSERT INTO google_credentials 
                   (id, user_email, access_token, refresh_token, token_expiry, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (credential_id, user_email, access_token, refresh_token, token_expiry, now, now)
            )
        await db.commit()
    finally:
        await db.close()
    
    return {"id": credential_id, "user_email": user_email}


async def get_google_credential(credential_id: str | None = None) -> dict | None:
    """Get Google OAuth credentials. If no ID provided, returns the first available."""
    db = await get_db_connection()
    try:
        if credential_id:
            cursor = await db.execute(
                "SELECT * FROM google_credentials WHERE id = ?", (credential_id,)
            )
        else:
            cursor = await db.execute(
                "SELECT * FROM google_credentials ORDER BY updated_at DESC LIMIT 1"
            )
        row = await cursor.fetchone()
        if row:
            return {
                "id": row["id"],
                "user_email": row["user_email"],
                "access_token": row["access_token"],
                "refresh_token": row["refresh_token"],
                "token_expiry": row["token_expiry"],
                "created_at": row["created_at"],
                "updated_at": row["updated_at"]
            }
    finally:
        await db.close()
    return None


async def list_google_credentials() -> list[dict]:
    """List all Google OAuth credentials (tokens masked)."""
    db = await get_db_connection()
    try:
        cursor = await db.execute(
            "SELECT id, user_email, created_at, updated_at FROM google_credentials ORDER BY updated_at DESC"
        )
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]
    finally:
        await db.close()


async def delete_google_credential(credential_id: str) -> bool:
    """Delete Google OAuth credentials."""
    db = await get_db_connection()
    try:
        cursor = await db.execute(
            "DELETE FROM google_credentials WHERE id = ?", (credential_id,)
        )
        await db.commit()
        return cursor.rowcount > 0
    finally:
        await db.close()
