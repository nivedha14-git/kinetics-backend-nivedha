/**
 * API client for Kinetics backend
 */

const API_BASE = import.meta.env.VITE_API_URL || 'https://kinetics.onrender.com';

// ============== Workflows ==============

export async function listWorkflows() {
    const res = await fetch(`${API_BASE}/workflows`);
    const data = await res.json();
    return data.workflows || [];
}

export async function getWorkflow(id) {
    const res = await fetch(`${API_BASE}/workflows/${id}`);
    if (!res.ok) throw new Error('Workflow not found');
    return res.json();
}

export async function createWorkflow(workflow) {
    const res = await fetch(`${API_BASE}/workflows`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(workflow)
    });
    return res.json();
}

export async function updateWorkflow(id, workflow) {
    const res = await fetch(`${API_BASE}/workflows/${id}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(workflow)
    });
    return res.json();
}

export async function deleteWorkflow(id) {
    const res = await fetch(`${API_BASE}/workflows/${id}`, {
        method: 'DELETE'
    });
    return res.json();
}

// ============== Executions ==============

export async function listExecutions(workflowId = null) {
    const url = workflowId
        ? `${API_BASE}/executions?workflow_id=${workflowId}`
        : `${API_BASE}/executions`;
    const res = await fetch(url);
    const data = await res.json();
    return data.executions || [];
}

export async function getExecution(id) {
    const res = await fetch(`${API_BASE}/executions/${id}`);
    if (!res.ok) throw new Error('Execution not found');
    return res.json();
}

// ============== Credentials ==============

export async function listCredentials() {
    const res = await fetch(`${API_BASE}/credentials`);
    if (!res.ok) return [];
    const data = await res.json();
    return data.credentials || [];
}

export async function createCredential(credential) {
    const res = await fetch(`${API_BASE}/credentials`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(credential)
    });
    return res.json();
}

export async function deleteCredential(id) {
    const res = await fetch(`${API_BASE}/credentials/${id}`, {
        method: 'DELETE'
    });
    return res.json();
}
