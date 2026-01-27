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
    // Telegram triggers
    'trigger.telegram.message': { icon: '💬', label: 'On Message', category: 'trigger' },
    'trigger.telegram.callback': { icon: '🔘', label: 'On Callback Query', category: 'trigger' },
    'trigger.telegram.channel_post': { icon: '📢', label: 'On Channel Post', category: 'trigger' },
    'trigger.telegram.edited_message': { icon: '✏️', label: 'On Edited Message', category: 'trigger' },
    'trigger.telegram.edited_channel_post': { icon: '📝', label: 'On Edited Channel Post', category: 'trigger' },
    'trigger.telegram.inline_query': { icon: '🔍', label: 'On Inline Query', category: 'trigger' },
    'trigger.telegram.poll': { icon: '📊', label: 'On Poll Change', category: 'trigger' },
    'trigger.telegram.pre_checkout': { icon: '🛒', label: 'On Pre Checkout', category: 'trigger' },
    'trigger.telegram.shipping': { icon: '📦', label: 'On Shipping Query', category: 'trigger' },
    // Other triggers
    'trigger.webhook': { icon: '🔗', label: 'Webhook Trigger', category: 'trigger' },
    'trigger.schedule': { icon: '📅', label: 'Scheduled Trigger', category: 'trigger' },
    // Actions
    'telegram.send_message': { icon: '📤', label: 'Telegram Send', category: 'action' },
    'http.request': { icon: '🌐', label: 'HTTP Request', category: 'action' },
    'google.sheets.read': { icon: '📊', label: 'Google Sheets', category: 'action' },
    // Logic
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
                {data.config?.spreadsheet_name && (
                    <div style={{
                        maxWidth: '160px',
                        overflow: 'hidden',
                        textOverflow: 'ellipsis',
                        whiteSpace: 'nowrap',
                        fontSize: '11px',
                        color: 'var(--accent)'
                    }}>
                        {data.config.spreadsheet_name}
                        {data.config.sheet_name && ` → ${data.config.sheet_name}`}
                    </div>
                )}
                {!data.config?.text && !data.config?.url && !data.config?.spreadsheet_name && (
                    <span style={{ opacity: 0.5 }}>Click to configure</span>
                )}
            </div>

            <Handle type="source" position={Position.Bottom} />
        </div>
    );
}
