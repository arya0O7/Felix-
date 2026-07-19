import React from 'react';
import { Target, ShieldAlert, Zap, Brain } from 'lucide-react';
import AgentBreakdown from './AgentBreakdown';

const TradeCard = ({ data }) => {
  if (!data) return null;

  const { ticker, decision, policy, snapshot, agents, order } = data;

  const getStatusClass = (direction) => {
    if (direction === 'BUY') return 'status-buy';
    if (direction === 'SELL') return 'status-sell';
    return 'status-hold';
  };

  // Extract Hermes Planner from specialist agents list
  const hermesAgent = agents?.find(
    a => a.agent_role.toLowerCase() === 'hermes_planner' || a.agent_role.toLowerCase() === 'hermes'
  );
  const otherAgents = agents?.filter(
    a => a.agent_role.toLowerCase() !== 'hermes_planner' && a.agent_role.toLowerCase() !== 'hermes'
  );

  return (
    <div className="animate-fade-in" style={{ marginTop: '32px' }}>
      <div className="glass-panel" style={{ padding: '32px', borderTop: `4px solid ${decision.direction === 'BUY' ? 'var(--success)' : decision.direction === 'SELL' ? 'var(--danger)' : 'var(--warning)'}` }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '24px' }}>
          <div>
            <h1 style={{ fontSize: '3rem', margin: '0 0 8px 0' }}>{ticker}</h1>
            <div style={{ display: 'flex', gap: '12px', alignItems: 'center' }}>
              <span style={{ fontSize: '1.5rem', color: 'var(--text-secondary)' }}>${snapshot.current_price.toFixed(2)}</span>
              <span className={`status-pill ${getStatusClass(decision.direction)}`} style={{ fontSize: '1rem', padding: '6px 16px' }}>
                {decision.direction}
              </span>
              <span style={{ fontWeight: '600' }}>Conf: {(decision.confidence * 100).toFixed(0)}%</span>
            </div>
          </div>
          
          <div style={{ textAlign: 'right' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', justifyContent: 'flex-end', marginBottom: '8px' }}>
              <ShieldAlert size={18} color={policy.decision === 'APPROVED' ? 'var(--success)' : 'var(--danger)'} />
              <span style={{ fontWeight: '600', color: policy.decision === 'APPROVED' ? 'var(--success)' : 'var(--danger)' }}>
                POLICY {policy.decision}
              </span>
            </div>
            <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>{policy.reason}</p>
          </div>
        </div>

        {/* Featured Hermes Strategic Plan (Project Head) */}
        {hermesAgent && (
          <div style={{ 
            background: 'rgba(10, 132, 255, 0.04)', 
            border: '1px solid rgba(10, 132, 255, 0.15)', 
            padding: '24px', 
            borderRadius: '16px',
            marginBottom: '32px'
          }}>
            <h3 style={{ display: 'flex', alignItems: 'center', gap: '10px', color: 'var(--accent-color)', margin: '0 0 16px 0' }}>
              <Brain size={22} /> ☤ Hermes Strategic Plan (Project Head)
            </h3>
            <p style={{ 
              lineHeight: '1.7', 
              fontSize: '0.95rem', 
              color: '#e5e5e7', 
              whiteSpace: 'pre-wrap', 
              background: 'rgba(0,0,0,0.2)', 
              padding: '16px', 
              borderRadius: '12px',
              margin: 0
            }}>
              {hermesAgent.analysis}
            </p>
          </div>
        )}

        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '24px', marginBottom: '32px' }}>
          <div style={{ background: 'rgba(0,0,0,0.3)', padding: '20px', borderRadius: '12px' }}>
            <h4 style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '12px', color: 'var(--text-secondary)' }}>
              <Target size={18} /> Trade Rationale
            </h4>
            <p style={{ lineHeight: '1.6' }}>{decision.reasoning}</p>
          </div>
          
          <div style={{ background: 'rgba(0,0,0,0.3)', padding: '20px', borderRadius: '12px' }}>
            <h4 style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '12px', color: 'var(--text-secondary)' }}>
              <Zap size={18} /> Execution Details
            </h4>
            {order ? (
              <div>
                <p><strong>Action:</strong> {order.direction} {order.quantity} shares</p>
                <p><strong>Value:</strong> ${(order.quantity * order.price).toFixed(2)}</p>
                <p><strong>Status:</strong> <span style={{ color: 'var(--success)' }}>EXECUTED</span></p>
              </div>
            ) : (
              <p style={{ color: 'var(--text-secondary)' }}>No order executed.</p>
            )}
          </div>
        </div>
      </div>

      <AgentBreakdown agents={agents} />

      {data.debate_history && data.debate_history.length > 0 && (
        <div style={{ marginTop: '32px' }} className="animate-fade-in">
          <h3 style={{ marginBottom: '16px' }}>Bull vs Bear Debate Loop</h3>
          <div className="glass-panel" style={{ display: 'flex', flexDirection: 'column', gap: '20px', background: 'rgba(10, 10, 10, 0.4)' }}>
            {data.debate_history.map((msg, index) => {
              const isBull = msg.role.toLowerCase().includes('bull');
              return (
                <div 
                  key={index} 
                  style={{
                    alignSelf: isBull ? 'flex-start' : 'flex-end',
                    maxWidth: '80%',
                    background: isBull ? 'rgba(48, 209, 88, 0.05)' : 'rgba(255, 69, 58, 0.05)',
                    border: `1px solid ${isBull ? 'rgba(48, 209, 88, 0.15)' : 'rgba(255, 69, 58, 0.15)'}`,
                    borderRadius: '16px',
                    padding: '20px',
                    boxShadow: '0 4px 12px rgba(0,0,0,0.1)'
                  }}
                >
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '8px' }}>
                    <span style={{ fontSize: '1.25rem' }}>{isBull ? '🐂' : '🐻'}</span>
                    <strong style={{ color: isBull ? 'var(--success)' : 'var(--danger)' }}>{msg.role}</strong>
                  </div>
                  <p style={{ lineHeight: '1.6', fontSize: '0.95rem', color: '#e5e5e7', whiteSpace: 'pre-wrap' }}>
                    {msg.content}
                  </p>
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
};

export default TradeCard;
