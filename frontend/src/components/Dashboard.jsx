/**
 * Dashboard - List workflows and navigate
 */
import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { listWorkflows, deleteWorkflow } from '../api/client';

export default function Dashboard() {
    const [workflows, setWorkflows] = useState([]);
    const [loading, setLoading] = useState(true);
    const navigate = useNavigate();

    useEffect(() => {
        loadWorkflows();
    }, []);

    const loadWorkflows = async () => {
        setLoading(true);
        try {
            const data = await listWorkflows();
            setWorkflows(Object.values(data));
        } catch (err) {
            console.error('Failed to load workflows:', err);
        }
        setLoading(false);
    };

    const handleDelete = async (id, e) => {
        e.stopPropagation();
        if (confirm('Delete this workflow?')) {
            await deleteWorkflow(id);
            loadWorkflows();
        }
    };

    return (
        <div className="dashboard">
            <div className="dashboard-header">
                <h1>⚡ Kinetics</h1>
                <p className="subtitle">Workflow Automation Platform</p>
            </div>

            <div className="dashboard-actions">
                <button className="btn" onClick={() => navigate('/editor/new')}>
                    + New Workflow
                </button>
                <button className="btn btn-secondary" onClick={() => navigate('/settings')}>
                    ⚙️ Settings
                </button>
            </div>

            <div className="workflow-grid">
                {loading ? (
                    <p style={{ color: 'var(--text-dim)' }}>Loading...</p>
                ) : workflows.length === 0 ? (
                    <div className="empty-state">
                        <p>No workflows yet</p>
                        <button className="btn" onClick={() => navigate('/editor/new')}>
                            Create your first workflow
                        </button>
                    </div>
                ) : (
                    workflows.map(wf => (
                        <div
                            key={wf.id}
                            className="workflow-card"
                            onClick={() => navigate(`/editor/${wf.id}`)}
                        >
                            <div className="workflow-card-header">
                                <h3>{wf.name || 'Untitled'}</h3>
                                <button
                                    className="delete-btn"
                                    onClick={(e) => handleDelete(wf.id, e)}
                                >
                                    🗑️
                                </button>
                            </div>
                            <div className="workflow-card-meta">
                                <span>ID: {wf.id.slice(0, 8)}...</span>
                            </div>
                        </div>
                    ))
                )}
            </div>
        </div>
    );
}
