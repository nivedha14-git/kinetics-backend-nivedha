                        /**
 * Custom node component for React Flow
 */
import { Handle, Position } from '@xyflow/react';

const CATEGORY_COLORS = {
    trigger: 'var(--trigger)',
    action: 'var(--action)',
    logic: 'var(--logic)'
};

const NODE_INFO = {
    'trigger.telegram.message': { icon: '📩', label: 'Telegram Trigger', category: 'trigger' },
    'telegram.send_message': { icon: '📤', label: 'Telegram Send', category: 'action' },
    'http.request': { icon: '🌐', label: 'HTTP Request', category: 'action' },
    'transform.map': { icon: '🔄', label: 'Transform', category: 'logic' },
    'condition.if': { icon: '❓', label: 'Condition', category: 'logic' },
};

export default function CustomNode({ data, selected }) {
    const info = NODE_INFO[data.nodeType] || { icon: '⚙️', label: 'Unknown', category: 'action' };
    const borderColor = selected ? 'var(--accent)' : 'var(--border)';

    return (
        <div
            className="custom-node"
            style={{ border: `1px solid ${borderColor}` }}
        >
            <Handle type="target" position={Position.Top} />

            <div
                className={`custom-node-header ${info.category}`}
                style={{ borderLeftColor: CATEGORY_COLORS[info.category] }}
            >
                <span>{info.icon}</span>
                {info.label}
            </div>

            <div className="custom-node-body">
                {data.config?.text && (
                    <div style={{
                        maxWidth: '160px',
                        overflow: 'hidden',
                        textOverflow: 'ellipsis',
                        whiteSpace: 'nowrap'
                    }}>
                        {data.config.text.slice(0, 30)}...
                    </div>
                )}
                {data.config?.url && (
                    <div style={{
                        maxWidth: '160px',
                        overflow: 'hidden',
                        textOverflow: 'ellipsis'
                    }}>
                        {data.config.method || 'GET'} {data.config.url.slice(0, 20)}...
                    </div>
                )}
                {!data.config?.text && !data.config?.url && (
                    <span style={{ opacity: 0.5 }}>Click to configure</span>
                )}
            </div>

            <Handle type="source" position={Position.Bottom} />
        </div>
    );
}
