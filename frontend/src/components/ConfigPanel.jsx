                          /**
 * Node configuration panel
 */
import { useState, useEffect } from 'react';

const NODE_CONFIGS = {
    'trigger.telegram.message': {
        label: 'Telegram Trigger',
        fields: [],  // No config needed for trigger
    },
    'telegram.send_message': {
        label: 'Telegram Send',
        fields: [
            { key: 'text', label: 'Message Text', type: 'textarea', placeholder: 'Hello {{input.text}}!' }
        ]
    },
    'http.request': {
        label: 'HTTP Request',
        fields: [
            { key: 'url', label: 'URL', type: 'text', placeholder: 'https://api.example.com' },
            { key: 'method', label: 'Method', type: 'select', options: ['GET', 'POST', 'PUT', 'DELETE'] }
        ]
    },
    'transform.map': {
        label: 'Transform',
        fields: [
            { key: 'mapping', label: 'Mapping (JSON)', type: 'textarea', placeholder: '{"output": "{{input.field}}"}' }
        ]
    },
    'condition.if': {
        label: 'Condition',
        fields: [
            { key: 'field', label: 'Field', type: 'text', placeholder: 'status' },
            { key: 'operator', label: 'Operator', type: 'select', options: ['equals', 'not_equals', 'contains', 'gt', 'lt'] },
            { key: 'value', label: 'Value', type: 'text', placeholder: 'success' }
        ]
    }
};

export default function ConfigPanel({ selectedNode, onConfigChange }) {
    const [config, setConfig] = useState({});

    useEffect(() => {
        if (selectedNode) {
            setConfig(selectedNode.data.config || {});
        }
    }, [selectedNode]);

    if (!selectedNode) {
        return (
            <div className="config-panel">
                <h2>Node Configuration</h2>
                <p style={{ color: 'var(--text-dim)', fontSize: '13px' }}>
                    Select a node to configure it
                </p>
            </div>
        );
    }

    const nodeConfig = NODE_CONFIGS[selectedNode.data.nodeType] || { label: 'Unknown', fields: [] };

    const handleChange = (key, value) => {
        const newConfig = { ...config, [key]: value };
        setConfig(newConfig);
        onConfigChange(selectedNode.id, newConfig);
    };

    return (
        <div className="config-panel">
            <h2>{nodeConfig.label}</h2>

            {nodeConfig.fields.length === 0 && (
                <p style={{ color: 'var(--text-dim)', fontSize: '13px' }}>
                    No configuration needed
                </p>
            )}

            {nodeConfig.fields.map(field => (
                <div key={field.key} className="config-field">
                    <label>{field.label}</label>
                    {field.type === 'textarea' ? (
                        <textarea
                            rows={3}
                            value={config[field.key] || ''}
                            placeholder={field.placeholder}
                            onChange={(e) => handleChange(field.key, e.target.value)}
                        />
                    ) : field.type === 'select' ? (
                        <select
                            value={config[field.key] || field.options[0]}
                            onChange={(e) => handleChange(field.key, e.target.value)}
                            style={{
                                width: '100%',
                                padding: '8px 10px',
                                background: 'var(--bg-dark)',
                                border: '1px solid var(--border)',
                                borderRadius: '6px',
                                color: 'var(--text)',
                                fontSize: '13px'
                            }}
                        >
                            {field.options.map(opt => (
                                <option key={opt} value={opt}>{opt}</option>
                            ))}
                        </select>
                    ) : (
                        <input
                            type="text"
                            value={config[field.key] || ''}
                            placeholder={field.placeholder}
                            onChange={(e) => handleChange(field.key, e.target.value)}
                        />
                    )}
                </div>
            ))}

            <div style={{ marginTop: '16px', fontSize: '11px', color: 'var(--text-dim)' }}>
                <strong>Node ID:</strong> {selectedNode.id}
            </div>
        </div>
    );
}
