/**
 * Sidebar component with expandable node groups
 */
import { useState } from 'react';

const NODE_GROUPS = {
    triggers: {
        label: 'Triggers',
        icon: '⚡',
        groups: {
            telegram: {
                label: 'Telegram',
                icon: '📱',
                nodes: [
                    { type: 'trigger.telegram.message', label: 'On Message', icon: '💬' },
                    { type: 'trigger.telegram.callback', label: 'On Callback Query', icon: '🔘' },
                    { type: 'trigger.telegram.channel_post', label: 'On Channel Post', icon: '📢' },
                    { type: 'trigger.telegram.edited_message', label: 'On Edited Message', icon: '✏️' },
                    { type: 'trigger.telegram.edited_channel_post', label: 'On Edited Channel Post', icon: '📝' },
                    { type: 'trigger.telegram.inline_query', label: 'On Inline Query', icon: '🔍' },
                    { type: 'trigger.telegram.poll', label: 'On Poll Change', icon: '📊' },
                    { type: 'trigger.telegram.pre_checkout', label: 'On Pre Checkout Query', icon: '🛒' },
                    { type: 'trigger.telegram.shipping', label: 'On Shipping Query', icon: '📦' },
                ]
            },
            webhook: {
                label: 'Webhook',
                icon: '🌐',
                nodes: [
                    { type: 'trigger.webhook', label: 'Webhook Trigger', icon: '🔗' },
                ]
            },
            schedule: {
                label: 'Schedule',
                icon: '⏰',
                nodes: [
                    { type: 'trigger.schedule', label: 'Scheduled Trigger', icon: '📅' },
                ]
            }
        }
    },
    actions: {
        label: 'Actions',
        icon: '▶️',
        nodes: [
            { type: 'telegram.send_message', label: 'Telegram Send', icon: '📤', category: 'action' },
            { type: 'http.request', label: 'HTTP Request', icon: '🌐', category: 'action' },
            { type: 'google.sheets.read', label: 'Google Sheets', icon: '📊', category: 'action' },
        ]
    },
    logic: {
        label: 'Logic',
        icon: '🧠',
        nodes: [
            { type: 'transform.map', label: 'Transform', icon: '🔄', category: 'logic' },
            { type: 'condition.if', label: 'Condition', icon: '❓', category: 'logic' },
        ]
    }
};

export default function Sidebar() {
    const [expanded, setExpanded] = useState({
        triggers: true,
        telegram: true,
        actions: true,
        logic: true
    });

    const toggleExpand = (key) => {
        setExpanded(prev => ({ ...prev, [key]: !prev[key] }));
    };

    const handleDragStart = (event, nodeType, label) => {
        event.dataTransfer.setData('application/reactflow', JSON.stringify({ type: nodeType, label }));
        event.dataTransfer.effectAllowed = 'move';
    };

    const renderNode = (node) => (
        <div
            key={node.type}
            className={`palette-node ${node.category || 'trigger'}`}
            draggable
            onDragStart={(e) => handleDragStart(e, node.type, node.label)}
        >
            <span className="node-icon">{node.icon}</span>
            {node.label}
        </div>
    );

    const renderGroup = (groupKey, group) => (
        <div key={groupKey} style={{ marginLeft: '8px' }}>
            <div
                className="group-header"
                onClick={() => toggleExpand(groupKey)}
                style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '6px',
                    padding: '6px 8px',
                    cursor: 'pointer',
                    fontSize: '12px',
                    color: 'var(--text)',
                    borderRadius: '4px',
                    marginBottom: '4px'
                }}
            >
                <span style={{
                    transform: expanded[groupKey] ? 'rotate(90deg)' : 'rotate(0deg)',
                    transition: 'transform 0.15s',
                    fontSize: '10px'
                }}>▶</span>
                <span>{group.icon}</span>
                <span>{group.label}</span>
                <span style={{
                    marginLeft: 'auto',
                    fontSize: '10px',
                    color: 'var(--text-dim)',
                    background: 'var(--bg-dark)',
                    padding: '2px 6px',
                    borderRadius: '10px'
                }}>
                    {group.nodes.length}
                </span>
            </div>

            {expanded[groupKey] && (
                <div className="node-palette" style={{ marginLeft: '12px' }}>
                    {group.nodes.map(renderNode)}
                </div>
            )}
        </div>
    );

    return (
        <div className="sidebar">
            <div className="sidebar-header">
                <h1>⚡ Kinetics</h1>
            </div>

            {/* Triggers Section */}
            <div className="sidebar-section">
                <div
                    className="section-header"
                    onClick={() => toggleExpand('triggers')}
                    style={{
                        display: 'flex',
                        alignItems: 'center',
                        gap: '6px',
                        cursor: 'pointer',
                        marginBottom: '8px'
                    }}
                >
                    <span style={{
                        transform: expanded.triggers ? 'rotate(90deg)' : 'rotate(0deg)',
                        transition: 'transform 0.15s',
                        fontSize: '10px'
                    }}>▶</span>
                    <h3 style={{ margin: 0 }}>TRIGGERS</h3>
                </div>

                {expanded.triggers && (
                    <>
                        {Object.entries(NODE_GROUPS.triggers.groups).map(([key, group]) =>
                            renderGroup(key, group)
                        )}
                    </>
                )}
            </div>

            {/* Actions Section */}
            <div className="sidebar-section">
                <div
                    className="section-header"
                    onClick={() => toggleExpand('actions')}
                    style={{
                        display: 'flex',
                        alignItems: 'center',
                        gap: '6px',
                        cursor: 'pointer',
                        marginBottom: '8px'
                    }}
                >
                    <span style={{
                        transform: expanded.actions ? 'rotate(90deg)' : 'rotate(0deg)',
                        transition: 'transform 0.15s',
                        fontSize: '10px'
                    }}>▶</span>
                    <h3 style={{ margin: 0 }}>ACTIONS</h3>
                </div>

                {expanded.actions && (
                    <div className="node-palette">
                        {NODE_GROUPS.actions.nodes.map(renderNode)}
                    </div>
                )}
            </div>

            {/* Logic Section */}
            <div className="sidebar-section">
                <div
                    className="section-header"
                    onClick={() => toggleExpand('logic')}
                    style={{
                        display: 'flex',
                        alignItems: 'center',
                        gap: '6px',
                        cursor: 'pointer',
                        marginBottom: '8px'
                    }}
                >
                    <span style={{
                        transform: expanded.logic ? 'rotate(90deg)' : 'rotate(0deg)',
                        transition: 'transform 0.15s',
                        fontSize: '10px'
                    }}>▶</span>
                    <h3 style={{ margin: 0 }}>LOGIC</h3>
                </div>

                {expanded.logic && (
                    <div className="node-palette">
                        {NODE_GROUPS.logic.nodes.map(renderNode)}
                    </div>
                )}
            </div>
        </div>
    );
}
