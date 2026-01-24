/**
 * Ma                                                                     in App component - Workflow Editor
 */
import { useState, useCallback, useRef } from 'react';
import {
  ReactFlow,
  Background,
  Controls,
  addEdge,
  useNodesState,
  useEdgesState,
} from '@xyflow/react';
import '@xyflow/react/dist/style.css';

import Sidebar from './components/Sidebar';
import ConfigPanel from './components/ConfigPanel';
import CustomNode from './nodes/CustomNode';
import { createWorkflow, listWorkflows, getWorkflow } from './api/client';

const nodeTypes = { custom: CustomNode };

let nodeId = 0;
const getId = () => `node_${nodeId++}`;

export default function App() {
  const reactFlowWrapper = useRef(null);
  const [nodes, setNodes, onNodesChange] = useNodesState([]);
  const [edges, setEdges, onEdgesChange] = useEdgesState([]);
  const [selectedNode, setSelectedNode] = useState(null);
  const [reactFlowInstance, setReactFlowInstance] = useState(null);
  const [workflowName, setWorkflowName] = useState('Untitled Workflow');
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState(null);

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
    // Update selected node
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

      await createWorkflow({
        name: workflowName,
        nodes: workflowNodes,
        edges: workflowEdges
      });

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
          <button className="btn btn-secondary" onClick={handleClear}>
            Clear
          </button>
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
      />
    </div>
  );
}
