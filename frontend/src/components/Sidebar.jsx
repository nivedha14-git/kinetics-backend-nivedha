                                                                                       /**
 * Sidebar component with node palette
 */
import { useState } from 'react';

const NODE_TYPES = [
    { type: 'trigger.telegram.message', label: 'Telegram Trigger', icon: '📩', category: 'trigger' },
    { type: 'telegram.send_message', label: 'Telegram Send', icon: '📤', category: 'action' },
    { type: 'http.request', label: 'HTTP Request', icon: '🌐', category: 'action' },
    { type: 'transform.map', label: 'Transform', icon: '🔄', category: 'logic' },
    { type: 'condition.if', label: 'Condition', icon: '❓', category: 'logic' },
];

export default function Sidebar({ onDragStart }) {
    const triggers = NODE_TYPES.filter(n => n.category === 'trigger');
    const actions = NODE_TYPES.filter(n => n.category === 'action');
    const logic = NODE_TYPES.filter(n => n.category === 'logic');

    const handleDragStart = (event, nodeType) => {
        event.dataTransfer.setData('application/reactflow', JSON.stringify(nodeType));
        event.dataTransfer.effectAllowed = 'move';
    };

    return (
        <div className="sidebar">
            <div className="sidebar-header">
                <h1>⚡ Kinetics</h1>
            </div>

            <div className="sidebar-section">
                <h3>Triggers</h3>
                <div className="node-palette">
                    {triggers.map(node => (
                        <div
                            key={node.type}
                            className={`palette-node ${node.category}`}
                            draggable
                            onDragStart={(e) => handleDragStart(e, node)}
                        >
                            <span className="node-icon">{node.icon}</span>
                            {node.label}
                        </div>
                    ))}
                </div>
            </div>

            <div className="sidebar-section">
                <h3>Actions</h3>
                <div className="node-palette">
                    {actions.map(node => (
                        <div
                            key={node.type}
                            className={`palette-node ${node.category}`}
                            draggable
                            onDragStart={(e) => handleDragStart(e, node)}
                        >
                            <span className="node-icon">{node.icon}</span>
                            {node.label}
                        </div>
                    ))}
                </div>
            </div>

            <div className="sidebar-section">
                <h3>Logic</h3>
                <div className="node-palette">
                    {logic.map(node => (
                        <div
                            key={node.type}
                            className={`palette-node ${node.category}`}
                            draggable
                            onDragStart={(e) => handleDragStart(e, node)}
                        >
                            <span className="node-icon">{node.icon}</span>
                            {node.label}
                        </div>
                    ))}
                </div>
            </div>
        </div>
    );
}
