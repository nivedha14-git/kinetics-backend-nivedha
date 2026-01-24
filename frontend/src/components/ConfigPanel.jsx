/**
 * Node configuration panel with input variable tokens
 */
import { useState, useEffect } from 'react';

// Available output fields from each node type
const NODE_OUTPUTS = {
    'trigger.telegram.message': [
        { key: 'chat_id', label: 'Chat ID', type: 'number' },
        { key: 'text', label: 'Message Text', type: 'string' },
        { key: 'user.id', label: 'User ID', type: 'number' },
        { key: 'user.username', label: 'Username', type: 'string' },
        { key: 'user.first_name', label: 'First Name', type: 'string' },
        { key: 'message_id', label: 'Message ID', type: 'number' },
    ],
    'http.request': [
        { key: 'status_code', label: 'Status Code', type: 'number' },
        { key: 'data', label: 'Response Data', type: 'object' },
        { key: 'success', label: 'Success', type: 'boolean' },
    ],
    'transform.map': [
        { key: '*', label: 'Custom fields', type: 'any' },
    ],
    'condition.if': [
        { key: 'condition_result', label: 'Result', type: 'boolean' },
        { key: 'branch', label: 'Branch', type: 'string' },
    ],
};

const NODE_CONFIGS = {
    'trigger.telegram.message': {
        label: 'Telegram Trigger',
        fields: [],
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

export default function ConfigPanel({ selectedNode, onConfigChange, nodes, edges }) {
    const [config, setConfig] = useState({});
    const [activeField, setActiveField] = useState(null);

    useEffect(() => {
        if (selectedNode) {
            setConfig(selectedNode.data.config || {});
        }
    }, [selectedNode]);

    // Get available input variables from previous nodes
    const getAvailableInputs = () => {
        if (!selectedNode || !nodes || !edges) return [];

        // Find nodes that connect TO this node
        const incomingEdges = edges.filter(e => e.target === selectedNode.id);
        const inputs = [];

        incomingEdges.forEach(edge => {
            const sourceNode = nodes.find(n => n.id === edge.source);
            if (sourceNode) {
                const outputs = NODE_OUTPUTS[sourceNode.data.nodeType] || [];
                outputs.forEach(out => {
                    inputs.push({
                        ...out,
                        expression: `{{input.${out.key}}}`,
                        sourceNode: sourceNode.data.label || sourceNode.id
                    });
                });
            }
        });

        return inputs;
    };

    const handleChange = (key, value) => {
        const newConfig = { ...config, [key]: value };
        setConfig(newConfig);
        onConfigChange(selectedNode.id, newConfig);
    };

    const insertVariable = (expression, fieldKey) => {
        const currentValue = config[fieldKey] || '';
        const newValue = currentValue + expression;
        handleChange(fieldKey, newValue);
    };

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
    const availableInputs = getAvailableInputs();

    return (
        <div className="config-panel">
            <h2>{nodeConfig.label}</h2>

            {/* Available Input Variables */}
            {availableInputs.length > 0 && (
                <div style={{ marginBottom: '16px' }}>
                    <label style={{
                        display: 'block',
                        fontSize: '11px',
                        textTransform: 'uppercase',
                        color: 'var(--text-dim)',
                        marginBottom: '8px',
                        letterSpacing: '0.5px'
                    }}>
                        Available Inputs
                    </label>
                    <div style={{
                        display: 'flex',
                        flexWrap: 'wrap',
                        gap: '6px'
                    }}>
                        {availableInputs.map((input, idx) => (
                            <button
                                key={idx}
                                onClick={() => activeField && insertVariable(input.expression, activeField)}
                                style={{
                                    padding: '4px 8px',
                                    background: 'var(--bg-dark)',
                                    border: '1px solid var(--border)',
                                    borderRadius: '4px',
                                    color: 'var(--accent)',
                                    fontSize: '11px',
                                    cursor: 'pointer',
                                    transition: 'all 0.15s'
                                }}
                                onMouseOver={(e) => e.target.style.borderColor = 'var(--accent)'}
                                onMouseOut={(e) => e.target.style.borderColor = 'var(--border)'}
                                title={`Click to insert ${input.expression}`}
                            >
                                {input.label}
                            </button>
                        ))}
                    </div>
                    {activeField && (
                        <p style={{ fontSize: '11px', color: 'var(--text-dim)', marginTop: '4px' }}>
                            Click a variable to insert into "{activeField}"
                        </p>
                    )}
                </div>
            )}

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
                            onFocus={() => setActiveField(field.key)}
                        />
                    ) : field.type === 'select' ? (
                        <select
                            value={config[field.key] || field.options[0]}
                            onChange={(e) => handleChange(field.key, e.target.value)}
                            onFocus={() => setActiveField(field.key)}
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
                            onFocus={() => setActiveField(field.key)}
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
