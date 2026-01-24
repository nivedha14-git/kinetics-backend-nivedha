/**
 * Workflow Editor - Create/edit workflows with node/edge support
 */
import { useState, useCallback, useRef, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
    ReactFlow,
    Background,
    Controls,
    addEdge,
    useNodesState,
    useEdgesState,
} from '@xyflow/react';
import '@xyflow/react/dist/style.css';

import Sidebar from './Sidebar';
import ConfigPanel from './ConfigPanel';
import CustomNode from '../nodes/CustomNode';
import { createWorkflow, updateWorkflow, getWorkflow, listCredentials } from '../api/client';

const nodeTypes = { custom: CustomNode };

let nodeId = 0;
const getId = () => `node_${nodeId++}`;

export default function WorkflowEditor() {
    const { id } = useParams();
    const navigate = useNavigate();
    const reactFlowWrapper = useRef(null);
    const [nodes, setNodes, onNodesChange] = useNodesState([]);
    const [edges, setEdges, onEdgesChange] = useEdgesState([]);
    const [selectedNode, setSelectedNode] = useState(null);
    const [reactFlowInstance, setReactFlowInstance] = useState(null);
    const [workflowId, setWorkflowId] = useState(null);
    const [workflowName, setWorkflowName] = useState('Untitled Workflow');
    const [saving, setSaving] = useState(false);
    const [message, setMessage] = useState(null);
    const [credentials, setCredentials] = useState([]);
    const [selectedBot, setSelectedBot] = useState('');

    // Load credentials
    useEffect(() => {
        loadCredentials();
    }, []);

    const loadCredentials = async () => {
        try {
            const creds = await listCredentials();
            setCredentials(creds);
            if (creds.length > 0 && !selectedBot) {
                setSelectedBot(creds[0].id);
            }
        } catch (err) {
            console.error('Failed to load credentials:', err);
        }
    };

    // Load existing workflow
    useEffect(() => {
        if (id && id !== 'new') {
            loadWorkflow(id);
        }
    }, [id]);

    const loadWorkflow = async (wfId) => {
        try {
            const wf = await getWorkflow(wfId);
            setWorkflowId(wfId);
            setWorkflowName(wf.name || wf.definition?.name || 'Untitled');

            // Load credential ID if workflow has one
            if (wf.credential_id) {
                setSelectedBot(wf.credential_id);
            }

            // Convert workflow nodes to React Flow format
            const definition = wf.definition || wf;
            const rfNodes = (definition.nodes || []).map((n, idx) => ({
                id: n.id,
                type: 'custom',
                position: { x: 250, y: 100 + idx * 150 },
                data: { nodeType: n.type, label: n.type, config: n.config || {} }
            }));

            const rfEdges = (definition.edges || []).map((e, idx) => ({
                id: `edge_${idx}`,
                source: e.from,
                target: e.to
            }));

            setNodes(rfNodes);
            setEdges(rfEdges);
            nodeId = rfNodes.length;
        } catch (err) {
            console.error('Failed to load workflow:', err);
            setMessage({ type: 'error', text: 'Failed to load workflow' });
        }
    };

    // Handle edge connections
    const onConnect = useCallback(
        (params) => setEdges((eds) => addEdge(params, eds)),
        [setEdges]
    );

    // Handle node selection
    const onNodeClick = useCallback((event, node) => {
        setSelectedNode(node);
    }, []);

    // Handle pane click (deselect)
    const onPaneClick = useCallback(() => {
        setSelectedNode(null);
    }, []);

    // Delete selected node
    const deleteSelectedNode = useCallback(() => {
        if (selectedNode) {
            setNodes(nds => nds.filter(n => n.id !== selectedNode.id));
            setEdges(eds => eds.filter(e => e.source !== selectedNode.id && e.target !== selectedNode.id));
            setSelectedNode(null);
        }
    }, [selectedNode, setNodes, setEdges]);

    // Handle keyboard shortcuts
    useEffect(() => {
        const handleKeyDown = (e) => {
            if ((e.key === 'Delete' || e.key === 'Backspace') && selectedNode) {
                deleteSelectedNode();
            }
        };
        window.addEventListener('keydown', handleKeyDown);
        return () => window.removeEventListener('keydown', handleKeyDown);
    }, [selectedNode, deleteSelectedNode]);

    // Handle drag over
    const onDragOver = useCallback((event) => {
        event.preventDefault();
        event.dataTransfer.dropEffect = 'move';
    }, []);

    // Handle drop from palette
    const onDrop = useCallback(
        (event) => {
            event.preventDefault();

            const data = event.dataTransfer.getData('application/reactflow');
            if (!data || !reactFlowInstance) return;

            const nodeType = JSON.parse(data);
            const position = reactFlowInstance.screenToFlowPosition({
                x: event.clientX,
                y: event.clientY,
            });

            const newNode = {
                id: getId(),
                type: 'custom',
                position,
                data: {
                    nodeType: nodeType.type,
                    label: nodeType.label,
                    config: {}
                },
            };

            setNodes((nds) => nds.concat(newNode));
        },
        [reactFlowInstance, setNodes]
    );

    // Update node config
    const onConfigChange = useCallback((nodeId, config) => {
        setNodes((nds) =>
            nds.map((node) =>
                node.id === nodeId
                    ? { ...node, data: { ...node.data, config } }
                    : node
            )
        );
        setSelectedNode((prev) =>
            prev?.id === nodeId
                ? { ...prev, data: { ...prev.data, config } }
                : prev
        );
    }, [setNodes]);

    // Save workflow
    const handleSave = async () => {
        setSaving(true);
        setMessage(null);

        try {
            const workflowNodes = nodes.map(n => ({
                id: n.id,
                type: n.data.nodeType,
                config: n.data.config || {}
            }));

            const workflowEdges = edges.map(e => ({
                from: e.source,
                to: e.target
            }));

            if (workflowId) {
                await updateWorkflow(workflowId, {
                    name: workflowName,
                    nodes: workflowNodes,
                    edges: workflowEdges,
                    credential_id: selectedBot || null
                });
            } else {
                const result = await createWorkflow({
                    name: workflowName,
                    nodes: workflowNodes,
                    edges: workflowEdges,
                    credential_id: selectedBot || null
                });
                setWorkflowId(result.id);
            }

            setMessage({ type: 'success', text: 'Workflow saved!' });
        } catch (err) {
            setMessage({ type: 'error', text: 'Failed to save: ' + err.message });
        }

        setSaving(false);
    };

    // Clear canvas
    const handleClear = () => {
        setNodes([]);
        setEdges([]);
        setSelectedNode(null);
        nodeId = 0;
    };

    return (
        <div className="app">
            <Sidebar />

            <div className="canvas-container" ref={reactFlowWrapper}>
                <div className="toolbar">
                    <button className="btn btn-secondary" onClick={() => navigate('/')}>
                        ← Back
                    </button>
                    <input
                        type="text"
                        value={workflowName}
                        onChange={(e) => setWorkflowName(e.target.value)}
                        style={{
                            padding: '8px 12px',
                            background: 'var(--bg-node)',
                            border: '1px solid var(--border)',
                            borderRadius: '6px',
                            color: 'var(--text)',
                            width: '200px'
                        }}
                    />
                    {credentials.length > 0 && (
                        <select
                            value={selectedBot}
                            onChange={(e) => setSelectedBot(e.target.value)}
                            style={{
                                padding: '8px 12px',
                                background: 'var(--bg-node)',
                                border: '1px solid var(--border)',
                                borderRadius: '6px',
                                color: 'var(--text)',
                                fontSize: '13px'
                            }}
                        >
                            <option value="">No bot selected</option>
                            {credentials.map(c => (
                                <option key={c.id} value={c.id}>
                                    🤖 {c.name}
                                </option>
                            ))}
                        </select>
                    )}
                    <button className="btn btn-secondary" onClick={handleClear}>
                        Clear
                    </button>
                    {selectedNode && (
                        <button className="btn btn-secondary" onClick={deleteSelectedNode}>
                            🗑️ Delete Node
                        </button>
                    )}
                    <button className="btn" onClick={handleSave} disabled={saving}>
                        {saving ? 'Saving...' : 'Save Workflow'}
                    </button>
                </div>

                {message && (
                    <div style={{
                        position: 'absolute',
                        top: '60px',
                        right: '16px',
                        padding: '10px 16px',
                        background: message.type === 'success' ? 'var(--success)' : 'var(--error)',
                        borderRadius: '6px',
                        zIndex: 10,
                        fontSize: '13px'
                    }}>
                        {message.text}
                    </div>
                )}

                <ReactFlow
                    nodes={nodes}
                    edges={edges}
                    onNodesChange={onNodesChange}
                    onEdgesChange={onEdgesChange}
                    onConnect={onConnect}
                    onNodeClick={onNodeClick}
                    onPaneClick={onPaneClick}
                    onDrop={onDrop}
                    onDragOver={onDragOver}
                    onInit={setReactFlowInstance}
                    nodeTypes={nodeTypes}
                    deleteKeyCode={['Backspace', 'Delete']}
                    fitView
                >
                    <Background color="#333" gap={20} />
                    <Controls />
                </ReactFlow>
            </div>

            <ConfigPanel
                selectedNode={selectedNode}
                onConfigChange={onConfigChange}
                nodes={nodes}
                edges={edges}
                onDeleteNode={deleteSelectedNode}
            />
        </div>
    );
}
