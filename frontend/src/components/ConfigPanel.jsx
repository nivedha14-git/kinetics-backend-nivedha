/**
 * Node configuration panel with input variable tokens and improved Transform UI
 */
import { useState, useEffect } from 'react';
import { getGoogleAuthStatus, listGoogleSpreadsheets, listGoogleSheets } from '../api/client';

// Available output fields from each node type
const TELEGRAM_MESSAGE_OUTPUTS = [
    { key: 'chat_id', label: 'Chat ID', type: 'number' },
    { key: 'text', label: 'Message Text', type: 'string' },
    { key: 'user.id', label: 'User ID', type: 'number' },
    { key: 'user.username', label: 'Username', type: 'string' },
    { key: 'user.first_name', label: 'First Name', type: 'string' },
    { key: 'message_id', label: 'Message ID', type: 'number' },
];

const CALLBACK_QUERY_OUTPUTS = [
    { key: 'callback_query.id', label: 'Query ID', type: 'string' },
    { key: 'callback_query.data', label: 'Callback Data', type: 'string' },
    { key: 'chat_id', label: 'Chat ID', type: 'number' },
    { key: 'user.id', label: 'User ID', type: 'number' },
    { key: 'message_id', label: 'Message ID', type: 'number' },
];

const NODE_OUTPUTS = {
    'trigger.telegram.message': TELEGRAM_MESSAGE_OUTPUTS,
    'trigger.telegram.callback': CALLBACK_QUERY_OUTPUTS,
    'trigger.telegram.channel_post': TELEGRAM_MESSAGE_OUTPUTS,
    'trigger.telegram.edited_message': TELEGRAM_MESSAGE_OUTPUTS,
    'trigger.telegram.edited_channel_post': TELEGRAM_MESSAGE_OUTPUTS,
    'trigger.telegram.inline_query': [
        { key: 'inline_query.id', label: 'Query ID', type: 'string' },
        { key: 'inline_query.query', label: 'Query Text', type: 'string' },
        { key: 'user.id', label: 'User ID', type: 'number' },
    ],
    'trigger.telegram.poll': [
        { key: 'poll.id', label: 'Poll ID', type: 'string' },
        { key: 'poll.question', label: 'Question', type: 'string' },
        { key: 'poll.total_voter_count', label: 'Total Votes', type: 'number' },
    ],
    'trigger.telegram.pre_checkout': [
        { key: 'pre_checkout_query.id', label: 'Query ID', type: 'string' },
        { key: 'pre_checkout_query.total_amount', label: 'Total Amount', type: 'number' },
        { key: 'user.id', label: 'User ID', type: 'number' },
    ],
    'trigger.telegram.shipping': [
        { key: 'shipping_query.id', label: 'Query ID', type: 'string' },
        { key: 'shipping_query.shipping_address', label: 'Address', type: 'object' },
        { key: 'user.id', label: 'User ID', type: 'number' },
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
    'google.sheets.read': [
        { key: 'headers', label: 'Headers', type: 'array' },
        { key: 'rows', label: 'Rows', type: 'array' },
        { key: 'row_count', label: 'Row Count', type: 'number' },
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
            { key: 'url', label: 'URL', type: 'text', placeholder: 'https://api.example.com/{{input.user.id}}' },
            { key: 'method', label: 'Method', type: 'select', options: ['GET', 'POST', 'PUT', 'DELETE'] }
        ]
    },
    'transform.map': {
        label: 'Transform',
        fields: [],  // Custom UI below
        useCustomUI: 'transform'
    },
    'condition.if': {
        label: 'Condition',
        fields: [
            { key: 'field', label: 'Field', type: 'text', placeholder: 'text' },
            { key: 'operator', label: 'Operator', type: 'select', options: ['equals', 'not_equals', 'contains', 'gt', 'lt'] },
            { key: 'value', label: 'Value', type: 'text', placeholder: 'hello' }
        ]
    },
    'google.sheets.read': {
        label: 'Google Sheets',
        fields: [],
        useCustomUI: 'googleSheets'
    }
};

export default function ConfigPanel({ selectedNode, onConfigChange, nodes, edges }) {
    const [config, setConfig] = useState({});
    const [activeField, setActiveField] = useState(null);
    const [mappings, setMappings] = useState([{ variable: '', value: '' }]);

    // Google Sheets state
    const [googleConnected, setGoogleConnected] = useState(false);
    const [spreadsheets, setSpreadsheets] = useState([]);
    const [sheets, setSheets] = useState([]);
    const [loadingSpreadsheets, setLoadingSpreadsheets] = useState(false);
    const [loadingSheets, setLoadingSheets] = useState(false);
    const [sheetsError, setSheetsError] = useState(null);

    useEffect(() => {
        if (selectedNode) {
            setConfig(selectedNode.data.config || {});
            // Initialize mappings from existing config
            const existingMapping = selectedNode.data.config?.mapping;
            if (existingMapping && typeof existingMapping === 'object') {
                const entries = Object.entries(existingMapping);
                if (entries.length > 0) {
                    setMappings(entries.map(([variable, value]) => ({ variable, value })));
                } else {
                    setMappings([{ variable: '', value: '' }]);
                }
            } else {
                setMappings([{ variable: '', value: '' }]);
            }
        }
    }, [selectedNode]);

    // Get available input variables from previous nodes
    const getAvailableInputs = () => {
        if (!selectedNode || !nodes || !edges) return [];

        const incomingEdges = edges.filter(e => e.target === selectedNode.id);
        const inputs = [];

        incomingEdges.forEach(edge => {
            const sourceNode = nodes.find(n => n.id === edge.source);
            if (sourceNode) {
                // For Transform nodes, use the configured mapping variables
                if (sourceNode.data.nodeType === 'transform.map') {
                    const mapping = sourceNode.data.config?.mapping;
                    if (mapping && typeof mapping === 'object') {
                        Object.keys(mapping).forEach(varName => {
                            inputs.push({
                                key: varName,
                                label: varName,
                                type: 'any',
                                expression: `{{input.${varName}}}`,
                                sourceNode: sourceNode.data.label || 'Transform'
                            });
                        });
                    }
                } else {
                    // Use predefined outputs for other node types
                    const outputs = NODE_OUTPUTS[sourceNode.data.nodeType] || [];
                    outputs.forEach(out => {
                        inputs.push({
                            ...out,
                            expression: `{{input.${out.key}}}`,
                            sourceNode: sourceNode.data.label || sourceNode.id
                        });
                    });
                }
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
        if (!fieldKey) return;

        // Handle transform mapping value insertion
        if (fieldKey.startsWith && fieldKey.startsWith('mapping_value_')) {
            const idx = parseInt(fieldKey.replace('mapping_value_', ''));
            if (mappings[idx]) {
                const newMappings = [...mappings];
                newMappings[idx].value = (newMappings[idx].value || '') + expression;
                setMappings(newMappings);
                updateMappingConfig(newMappings);
            }
            return;
        }

        const currentValue = config[fieldKey] || '';
        const newValue = currentValue + expression;
        handleChange(fieldKey, newValue);
    };

    // Update mapping config from table rows
    const updateMappingConfig = (newMappings) => {
        const mappingObj = {};
        newMappings.forEach(m => {
            if (m.variable.trim()) {
                mappingObj[m.variable.trim()] = m.value;
            }
        });
        const newConfig = { ...config, mapping: mappingObj };
        setConfig(newConfig);
        onConfigChange(selectedNode.id, newConfig);
    };

    const handleMappingChange = (idx, field, value) => {
        const newMappings = [...mappings];
        newMappings[idx][field] = value;
        setMappings(newMappings);
        updateMappingConfig(newMappings);
    };

    const addMappingRow = () => {
        setMappings([...mappings, { variable: '', value: '' }]);
    };

    const removeMappingRow = (idx) => {
        if (mappings.length > 1) {
            const newMappings = mappings.filter((_, i) => i !== idx);
            setMappings(newMappings);
            updateMappingConfig(newMappings);
        }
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

    // Render Transform node custom UI
    const renderTransformUI = () => (
        <div>
            <label style={{
                display: 'block',
                fontSize: '12px',
                color: 'var(--text-dim)',
                marginBottom: '8px'
            }}>
                Set Variables
            </label>

            <div style={{
                background: 'var(--bg-dark)',
                border: '1px solid var(--border)',
                borderRadius: '6px',
                overflow: 'hidden'
            }}>
                {/* Header */}
                <div style={{
                    display: 'grid',
                    gridTemplateColumns: '1fr 1fr 30px',
                    gap: '1px',
                    background: 'var(--border)',
                    fontSize: '11px',
                    textTransform: 'uppercase',
                    color: 'var(--text-dim)'
                }}>
                    <div style={{ background: 'var(--bg-node)', padding: '6px 8px' }}>Variable</div>
                    <div style={{ background: 'var(--bg-node)', padding: '6px 8px' }}>Value</div>
                    <div style={{ background: 'var(--bg-node)', padding: '6px 8px' }}></div>
                </div>

                {/* Rows */}
                {mappings.map((mapping, idx) => (
                    <div key={idx} style={{
                        display: 'grid',
                        gridTemplateColumns: '1fr 1fr 30px',
                        gap: '1px',
                        background: 'var(--border)'
                    }}>
                        <div style={{ background: 'var(--bg-dark)' }}>
                            <input
                                type="text"
                                value={mapping.variable}
                                onChange={(e) => handleMappingChange(idx, 'variable', e.target.value)}
                                placeholder="name"
                                style={{
                                    width: '100%',
                                    padding: '8px',
                                    background: 'transparent',
                                    border: 'none',
                                    color: 'var(--text)',
                                    fontSize: '12px'
                                }}
                            />
                        </div>
                        <div style={{ background: 'var(--bg-dark)' }}>
                            <input
                                type="text"
                                value={mapping.value}
                                onChange={(e) => handleMappingChange(idx, 'value', e.target.value)}
                                onFocus={() => setActiveField(`mapping_value_${idx}`)}
                                placeholder="{{input.text}}"
                                style={{
                                    width: '100%',
                                    padding: '8px',
                                    background: 'transparent',
                                    border: 'none',
                                    color: 'var(--accent)',
                                    fontSize: '12px'
                                }}
                            />
                        </div>
                        <div style={{
                            background: 'var(--bg-dark)',
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'center'
                        }}>
                            <button
                                onClick={() => removeMappingRow(idx)}
                                style={{
                                    background: 'none',
                                    border: 'none',
                                    color: 'var(--text-dim)',
                                    cursor: 'pointer',
                                    fontSize: '14px'
                                }}
                            >
                                ×
                            </button>
                        </div>
                    </div>
                ))}
            </div>

            <button
                onClick={addMappingRow}
                style={{
                    marginTop: '8px',
                    padding: '6px 12px',
                    background: 'var(--bg-node)',
                    border: '1px solid var(--border)',
                    borderRadius: '4px',
                    color: 'var(--text)',
                    fontSize: '12px',
                    cursor: 'pointer'
                }}
            >
                + Add Variable
            </button>
        </div>
    );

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
                                onClick={() => insertVariable(input.expression, activeField)}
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
                            Click a variable to insert
                        </p>
                    )}
                </div>
            )}

            {/* Custom Transform UI */}
            {nodeConfig.useCustomUI === 'transform' && renderTransformUI()}

            {nodeConfig.fields.length === 0 && !nodeConfig.useCustomUI && (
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
