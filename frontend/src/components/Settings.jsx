/**
 * Settings page - Manage credentials (bot tokens)
 */
import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { listCredentials, createCredential, deleteCredential } from '../api/client';

export default function Settings() {
    const [credentials, setCredentials] = useState([]);
    const [loading, setLoading] = useState(true);
    const [showForm, setShowForm] = useState(false);
    const [newCred, setNewCred] = useState({ name: '', service: 'telegram', token: '' });
    const navigate = useNavigate();

    useEffect(() => {
        loadCredentials();
    }, []);

    const loadCredentials = async () => {
        setLoading(true);
        try {
            const data = await listCredentials();
            setCredentials(data);
        } catch (err) {
            console.error('Failed to load credentials:', err);
            setCredentials([]);
        }
        setLoading(false);
    };

    const handleCreate = async () => {
        if (!newCred.name || !newCred.token) return;
        try {
            await createCredential(newCred);
            setNewCred({ name: '', service: 'telegram', token: '' });
            setShowForm(false);
            loadCredentials();
        } catch (err) {
            alert('Failed to create credential: ' + err.message);
        }
    };

    const handleDelete = async (id) => {
        if (confirm('Delete this credential?')) {
            await deleteCredential(id);
            loadCredentials();
        }
    };

    const maskToken = (token) => {
        if (!token) return '';
        return token.slice(0, 8) + '...' + token.slice(-4);
    };

    return (
        <div className="settings-page">
            <div className="settings-header">
                <button className="btn btn-secondary" onClick={() => navigate('/')}>
                    ← Back
                </button>
                <h1>⚙️ Settings</h1>
            </div>

            <div className="settings-section">
                <div className="section-header">
                    <h2>Bot Credentials</h2>
                    <button className="btn" onClick={() => setShowForm(!showForm)}>
                        + Add Credential
                    </button>
                </div>

                {showForm && (
                    <div className="credential-form">
                        <input
                            type="text"
                            placeholder="Name (e.g., My Bot)"
                            value={newCred.name}
                            onChange={(e) => setNewCred({ ...newCred, name: e.target.value })}
                        />
                        <select
                            value={newCred.service}
                            onChange={(e) => setNewCred({ ...newCred, service: e.target.value })}
                        >
                            <option value="telegram">Telegram</option>
                        </select>
                        <input
                            type="password"
                            placeholder="Bot Token"
                            value={newCred.token}
                            onChange={(e) => setNewCred({ ...newCred, token: e.target.value })}
                        />
                        <button className="btn" onClick={handleCreate}>Save</button>
                        <button className="btn btn-secondary" onClick={() => setShowForm(false)}>Cancel</button>
                    </div>
                )}

                <div className="credentials-list">
                    {loading ? (
                        <p style={{ color: 'var(--text-dim)' }}>Loading...</p>
                    ) : credentials.length === 0 ? (
                        <p style={{ color: 'var(--text-dim)' }}>No credentials configured</p>
                    ) : (
                        credentials.map(cred => (
                            <div key={cred.id} className="credential-card">
                                <div className="credential-info">
                                    <strong>{cred.name}</strong>
                                    <span className="credential-service">{cred.service}</span>
                                    <code>{maskToken(cred.token)}</code>
                                </div>
                                <button className="delete-btn" onClick={() => handleDelete(cred.id)}>
                                    🗑️
                                </button>
                            </div>
                        ))
                    )}
                </div>
            </div>

            <div className="settings-section">
                <h2>Webhook Info</h2>
                <p style={{ color: 'var(--text-dim)', fontSize: '13px' }}>
                    To connect a Telegram bot, register the webhook URL:
                </p>
                <code className="webhook-url">
                    https://kinetics.onrender.com/webhooks/telegram/YOUR_BOT_TOKEN
                </code>
            </div>
        </div>
    );
}
