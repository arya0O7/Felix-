import React from 'react';
import { Activity, BookOpen, MessageSquare, AlertTriangle, Brain } from 'lucide-react';

const AgentBreakdown = ({ agents }) => {
  if (!agents || agents.length === 0) return null;

  const getIcon = (role) => {
    switch (role.toLowerCase()) {
      case 'technical': return <Activity size={20} />;
      case 'fundamental': return <BookOpen size={20} />;
      case 'sentiment': return <MessageSquare size={20} />;
      case 'risk': return <AlertTriangle size={20} />;
      case 'hermes_planner':
      case 'hermes':
        return <Brain size={20} />;
      default: return <Activity size={20} />;
    }
  };

  const getStatusClass = (direction) => {
    if (direction === 'BUY') return 'status-buy';
    if (direction === 'SELL') return 'status-sell';
    return 'status-hold';
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '16px', marginTop: '24px' }}>
      <h3 style={{ marginBottom: '8px' }}>Agent Breakdown</h3>
      {agents.map((agent, idx) => (
        <div key={idx} className="glass-panel" style={{ padding: '20px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
              <div style={{ color: 'var(--accent-color)' }}>
                {getIcon(agent.agent_role)}
              </div>
              <h4 style={{ textTransform: 'capitalize', fontSize: '1.1rem' }}>{agent.agent_role} Agent</h4>
            </div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
              <span className={`status-pill ${getStatusClass(agent.direction)}`}>
                {agent.direction}
              </span>
              <span style={{ fontSize: '0.9rem', color: 'var(--text-secondary)' }}>
                Conf: {(agent.confidence * 100).toFixed(0)}%
              </span>
            </div>
          </div>
          
          <div style={{ background: 'rgba(0,0,0,0.3)', padding: '16px', borderRadius: '12px', marginBottom: '12px' }}>
            <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem', lineHeight: '1.5' }}>
              {agent.analysis}
            </p>
          </div>

          <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
            {agent.key_factors.map((factor, i) => (
              <span key={i} style={{ 
                background: 'rgba(255,255,255,0.05)', 
                padding: '4px 10px', 
                borderRadius: '6px', 
                fontSize: '0.8rem',
                color: '#ccc'
              }}>
                {factor}
              </span>
            ))}
          </div>
        </div>
      ))}
    </div>
  );
};

export default AgentBreakdown;
