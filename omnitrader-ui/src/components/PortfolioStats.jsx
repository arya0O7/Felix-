import React from 'react';
import { DollarSign, TrendingUp, Briefcase } from 'lucide-react';

const PortfolioStats = ({ portfolio }) => {
  if (!portfolio) return null;

  const totalPnL = (portfolio.unrealized_pnl || 0) + (portfolio.realized_pnl || 0);
  const isPositive = totalPnL >= 0;
  
  const invested = portfolio.total_value - portfolio.cash;
  const investedPct = portfolio.total_value > 0 ? (invested / portfolio.total_value * 100) : 0;

  // Calculate dynamic win rate
  const winRate = portfolio.trade_count > 0 
    ? ((portfolio.win_count / portfolio.trade_count) * 100).toFixed(0) 
    : '0';

  return (
    <div className="grid-3">
      <div className="glass-panel" style={{ position: 'relative', overflow: 'hidden' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px', marginBottom: '16px' }}>
          <div style={{ background: 'rgba(10, 132, 255, 0.1)', padding: '10px', borderRadius: '10px' }}>
            <DollarSign color="var(--accent-color)" size={24} />
          </div>
          <h3 style={{ color: 'var(--text-secondary)', fontWeight: '500' }}>Portfolio Net Worth</h3>
        </div>
        <h2 style={{ fontSize: '2.2rem', fontWeight: '700' }}>
          ${portfolio.total_value.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
        </h2>
        <p style={{ 
          color: isPositive ? 'var(--success)' : 'var(--danger)', 
          marginTop: '8px', 
          fontSize: '0.9rem',
          fontWeight: '600',
          display: 'flex',
          alignItems: 'center',
          gap: '4px'
        }}>
          {isPositive ? '▲' : '▼'} {isPositive ? '+' : ''}
          ${totalPnL.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })} All-Time
        </p>
      </div>

      <div className="glass-panel" style={{ position: 'relative', overflow: 'hidden' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px', marginBottom: '16px' }}>
          <div style={{ background: 'rgba(48, 209, 88, 0.1)', padding: '10px', borderRadius: '10px' }}>
            <Briefcase color="var(--success)" size={24} />
          </div>
          <h3 style={{ color: 'var(--text-secondary)', fontWeight: '500' }}>Liquid Cash</h3>
        </div>
        <h2 style={{ fontSize: '2.2rem', fontWeight: '700' }}>
          ${portfolio.cash.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
        </h2>
        <p style={{ color: 'var(--text-secondary)', marginTop: '8px', fontSize: '0.9rem' }}>
          Deployed: <strong style={{ color: 'var(--text-primary)' }}>{investedPct.toFixed(1)}%</strong> (${invested.toLocaleString(undefined, { maximumFractionDigits: 0 })})
        </p>
      </div>

      <div className="glass-panel" style={{ position: 'relative', overflow: 'hidden' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px', marginBottom: '16px' }}>
          <div style={{ background: 'rgba(255, 214, 10, 0.1)', padding: '10px', borderRadius: '10px' }}>
            <TrendingUp color="var(--warning)" size={24} />
          </div>
          <h3 style={{ color: 'var(--text-secondary)', fontWeight: '500' }}>Win Rate</h3>
        </div>
        <h2 style={{ fontSize: '2.2rem', fontWeight: '700' }}>{winRate}%</h2>
        <p style={{ color: 'var(--text-secondary)', marginTop: '8px', fontSize: '0.9rem' }}>
          Wins: <strong style={{ color: 'var(--success)' }}>{portfolio.win_count || 0}</strong> | Losses: <strong style={{ color: 'var(--danger)' }}>{portfolio.loss_count || 0}</strong> | Total: {portfolio.trade_count || 0}
        </p>
      </div>
    </div>
  );
};

export default PortfolioStats;
