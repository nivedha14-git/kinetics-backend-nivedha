/**
 * Settings page - Manage credentials (bot tokens) and Google OAuth
 */
import { useState, useEffect } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import {
    listCredentials,
    createCredential,
    deleteCredential,
    getGoogleAuthStatus,
    getGoogleAuthUrl,
    disconnectGoogle
} from '../api/client';

export default function Settings() {
    const [credentials, setCredentials] = useState([]);
    const [loading, setLoading] = useState(true);
    const [showForm, setShowForm] = useState(false);
    const [newCred, setNewCred] = useState({ name: '', service: 'telegram', token: '' });
    const [googleStatus, setGoogleStatus] = useState({ connected: false, email: null });
    const [googleLoading, setGoogleLoading] = useState(true);
    const navigate = useNavigate();
    const [searchParams] = useSearchParams();

    useEffect(() => {
        loadCredentials();
        loadGoogleStatus();

        // Check for OAuth callback messages
        const authSuccess = searchParams.get('google_auth');
        const authError = searchParams.get('google_auth_error');

        if (authSuccess === 'success') {
            loadGoogleStatus();
            // Clear URL params
            navigate('/settings', { replace: true });
        }
        if (authError) {
            alert('Google sign-in failed: ' + authError);
            navigate('/settings', { replace: true });
        }
    }, [searchParams]);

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

    const loadGoogleStatus = async () => {
        setGoogleLoading(true);
        try {
            const status = await getGoogleAuthStatus();
            setGoogleStatus(status);
        } catch (err) {
            console.error('Failed to check Google status:', err);
            setGoogleStatus({ connected: false });
        }
        setGoogleLoading(false);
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

    const handleGoogleSignIn = () => {
        window.location.href = getGoogleAuthUrl();
    };

    const handleGoogleDisconnect = async () => {
        if (!googleStatus.credential_id) return;
        if (confirm('Disconnect your Google account?')) {
            await disconnectGoogle(googleStatus.credential_id);
            setGoogleStatus({ connected: false });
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

            {/* Google Account Section */}
            <div className="settings-section">
                <div className="section-header">
                    <h2>📊 Google Account</h2>
                </div>

                {googleLoading ? (
                    <p style={{ color: 'var(--text-dim)' }}>Checking connection...</p>
                ) : googleStatus.connected ? (
                    <div className="credential-card" style={{
                        background: 'linear-gradient(135deg, rgba(66, 133, 244, 0.1), rgba(52, 168, 83, 0.1))',
                        border: '1px solid rgba(66, 133, 244, 0.3)'
                    }}>
                        <div className="credential-info">
                            <strong style={{ color: '#4285F4' }}>✓ Connected</strong>
                            <span className="credential-service">Google</span>
                            <code>{googleStatus.email}</code>
                        </div>
                        <button
                            className="btn btn-secondary"
                            onClick={handleGoogleDisconnect}
                            style={{ fontSize: '12px' }}
                        >
                            Disconnect
                        </button>
                    </div>
                ) : (
                    <div>
                        <p style={{ color: 'var(--text-dim)', fontSize: '13px', marginBottom: '12px' }}>
                            Connect your Google account to use Google Sheets nodes in your workflows.
                        </p>
                        <button
                            className="btn"
                            onClick={handleGoogleSignIn}
                            style={{
                                display: 'flex',
                                alignItems: 'center',
                                gap: '8px',
                                background: 'linear-gradient(135deg, #4285F4, #34A853)',
                                border: 'none',
                                padding: '10px 20px',
                                fontSize: '14px'
                            }}
                        >
                            <span style={{ fontSize: '18px' }}>🔗</span>
                            Sign in with Google
                        </button>
                    </div>
                )}
            </div>

            {/* Bot Credentials Section */}
            <div className="settings-section">
                <div className="section-header">
                    <h2>🤖 Bot Credentials</h2>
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

