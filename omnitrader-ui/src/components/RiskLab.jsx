import React, { useState } from 'react';
import axios from 'axios';
import { Loader2, Zap, TrendingDown, Calculator, AlertTriangle } from 'lucide-react';

export default function RiskLab() {
  const [tab, setTab] = useState('simulate');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  // Simulate form
  const [simTicker, setSimTicker] = useState('AAPL');
  const [simDirection, setSimDirection] = useState('BUY');
  const [simPrice, setSimPrice] = useState('');
  const [simResult, setSimResult] = useState(null);

  // Stress test
  const [stressResult, setStressResult] = useState(null);

  // Position sizing
  const [sizeTicker, setSizeTicker] = useState('AAPL');
  const [sizePrice, setSizePrice] = useState('');
  const [sizeWinRate, setSizeWinRate] = useState('0.55');
  const [sizeResult, setSizeResult] = useState(null);

  const runSimulation = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const res = await axios.post('/api/risk/simulate', {
        ticker: simTicker,
        direction: simDirection,
        current_price: parseFloat(simPrice) || 0,
        n_simulations: 10000,
        horizon_days: 20,
      });
      setSimResult(res.data.simulation);
    } catch (err) {
      setError(err.response?.data?.detail || err.message);
    } finally {
      setLoading(false);
    }
  };

  const runStressTest = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await axios.post('/api/risk/stress-test', {});
      setStressResult(res.data.results);
    } catch (err) {
      setError(err.response?.data?.detail || err.message);
    } finally {
      setLoading(false);
    }
  };

  const runSizeCalc = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const res = await axios.post('/api/risk/size', {
        ticker: sizeTicker,
        direction: 'BUY',
        current_price: parseFloat(sizePrice) || 100,
        win_rate: parseFloat(sizeWinRate) || 0.55,
        avg_win: 0.03,
        avg_loss: 0.02,
      });
      setSizeResult(res.data.sizing);
    } catch (err) {
      setError(err.response?.data?.detail || err.message);
    } finally {
      setLoading(false);
    }
  };

  const riskColor = (score) => {
    if (score >= 70) return 'var(--danger)';
    if (score >= 40) return 'var(--warning)';
    return 'var(--success)';
  };

  const severityColor = (s) => {
    if (s === 'CRITICAL') return 'var(--danger)';
    if (s === 'HIGH') return '#ff9f0a';
    if (s === 'MEDIUM') return 'var(--warning)';
    return 'var(--success)';
  };

  return (
    <div className="animate-fade-in" style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      {/* Sub-tabs */}
      <div style={{ display: 'flex', gap: '8px' }}>
        {[
          { key: 'simulate', label: 'Monte Carlo', icon: <Zap size={16} /> },
          { key: 'stress', label: 'Stress Test', icon: <TrendingDown size={16} /> },
          { key: 'size', label: 'Position Sizer', icon: <Calculator size={16} /> },
        ].map((t) => (
          <button
            key={t.key}
            onClick={() => setTab(t.key)}
            style={{
              display: 'flex', alignItems: 'center', gap: '6px',
              padding: '10px 18px', borderRadius: '12px', border: 'none',
              background: tab === t.key ? 'var(--accent-color)' : 'rgba(255,255,255,0.05)',
              color: tab === t.key ? '#fff' : 'var(--text-secondary)',
              cursor: 'pointer', fontSize: '0.9rem', fontWeight: 500,
            }}
          >
            {t.icon} {t.label}
          </button>
        ))}
      </div>

      {error && (
        <div className="glass-panel" style={{ borderLeft: '4px solid var(--danger)', padding: '16px' }}>
          <p style={{ color: 'var(--danger)' }}>{error}</p>
        </div>
      )}

      {/* Monte Carlo */}
      {tab === 'simulate' && (
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '24px' }}>
          <div className="glass-panel">
            <h3 style={{ marginBottom: '20px' }}>Run Simulation</h3>
            <form onSubmit={runSimulation} style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
              <div>
                <label style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', marginBottom: '6px', display: 'block' }}>Ticker</label>
                <input value={simTicker} onChange={e => setSimTicker(e.target.value.toUpperCase())}
                  style={{ width: '100%', padding: '12px 16px', borderRadius: '12px', border: '1px solid var(--panel-border)', background: 'rgba(0,0,0,0.3)', color: 'var(--text-primary)', fontSize: '1rem' }} />
              </div>
              <div style={{ display: 'flex', gap: '12px' }}>
                <div style={{ flex: 1 }}>
                  <label style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', marginBottom: '6px', display: 'block' }}>Direction</label>
                  <select value={simDirection} onChange={e => setSimDirection(e.target.value)}
                    style={{ width: '100%', padding: '12px 16px', borderRadius: '12px', border: '1px solid var(--panel-border)', background: 'rgba(0,0,0,0.3)', color: 'var(--text-primary)', fontSize: '1rem' }}>
                    <option value="BUY">BUY</option>
                    <option value="SELL">SELL</option>
                  </select>
                </div>
                <div style={{ flex: 1 }}>
                  <label style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', marginBottom: '6px', display: 'block' }}>Current Price</label>
                  <input type="number" step="0.01" placeholder="e.g. 192.50" value={simPrice} onChange={e => setSimPrice(e.target.value)}
                    style={{ width: '100%', padding: '12px 16px', borderRadius: '12px', border: '1px solid var(--panel-border)', background: 'rgba(0,0,0,0.3)', color: 'var(--text-primary)', fontSize: '1rem' }} />
                </div>
              </div>
              <button type="submit" disabled={loading} style={{
                padding: '12px', borderRadius: '12px', border: 'none',
                background: 'var(--accent-color)', color: '#fff', fontWeight: 600,
                cursor: 'pointer', fontSize: '1rem', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '8px',
              }}>
                {loading ? <Loader2 className="spinner" size={18} /> : <Zap size={18} />}
                Run 10K Simulations
              </button>
            </form>
          </div>

          <div className="glass-panel">
            <h3 style={{ marginBottom: '20px' }}>Results</h3>
            {simResult ? (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
                {/* Risk Score */}
                <div style={{ textAlign: 'center', padding: '20px', background: 'rgba(0,0,0,0.3)', borderRadius: '12px' }}>
                  <div style={{ fontSize: '3rem', fontWeight: 700, color: riskColor(simResult.risk_score) }}>
                    {simResult.risk_score}
                  </div>
                  <div style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>Risk Score / 100</div>
                </div>

                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
                  {[
                    { label: 'Expected Return', value: `${(simResult.expected_return * 100).toFixed(2)}%` },
                    { label: 'Volatility', value: `${(simResult.volatility * 100).toFixed(2)}%` },
                    { label: 'Sharpe Ratio', value: simResult.sharpe_ratio.toFixed(2) },
                    { label: 'Prob. of Loss', value: `${(simResult.probability_of_loss * 100).toFixed(1)}%` },
                    { label: 'VaR (95%)', value: `$${Math.abs(simResult.var['0.95']).toLocaleString()}` },
                    { label: 'CVaR (95%)', value: `$${Math.abs(simResult.cvar['0.95']).toLocaleString()}` },
                  ].map((item, i) => (
                    <div key={i} style={{ background: 'rgba(0,0,0,0.3)', padding: '14px', borderRadius: '10px' }}>
                      <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', marginBottom: '4px' }}>{item.label}</div>
                      <div style={{ fontSize: '1.15rem', fontWeight: 600 }}>{item.value}</div>
                    </div>
                  ))}
                </div>
              </div>
            ) : (
              <div style={{ textAlign: 'center', padding: '48px', color: 'var(--text-secondary)' }}>
                <Zap size={40} style={{ marginBottom: '12px', opacity: 0.3 }} />
                <p>Run a simulation to see risk metrics</p>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Stress Test */}
      {tab === 'stress' && (
        <div className="glass-panel">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px' }}>
            <h3>Portfolio Stress Test</h3>
            <button onClick={runStressTest} disabled={loading} style={{
              padding: '10px 20px', borderRadius: '12px', border: 'none',
              background: 'var(--danger)', color: '#fff', fontWeight: 600,
              cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '8px',
            }}>
              {loading ? <Loader2 className="spinner" size={16} /> : <AlertTriangle size={16} />}
              Run Stress Test
            </button>
          </div>

          {stressResult ? (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              {stressResult.map((r, i) => (
                <div key={i} style={{
                  display: 'grid', gridTemplateColumns: '2fr 1fr 1fr 1fr',
                  alignItems: 'center', padding: '18px 20px', borderRadius: '12px',
                  background: 'rgba(0,0,0,0.25)', borderLeft: `4px solid ${severityColor(r.severity)}`,
                }}>
                  <div>
                    <div style={{ fontWeight: 600, marginBottom: '4px' }}>{r.scenario}</div>
                    <div style={{ fontSize: '0.82rem', color: 'var(--text-secondary)' }}>{r.description}</div>
                  </div>
                  <div style={{ textAlign: 'right' }}>
                    <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>Impact</div>
                    <div style={{ fontWeight: 600, color: severityColor(r.severity) }}>{(r.impact_pct * 100).toFixed(1)}%</div>
                  </div>
                  <div style={{ textAlign: 'right' }}>
                    <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>P&L</div>
                    <div style={{ fontWeight: 600, color: r.total_impact < 0 ? 'var(--danger)' : 'var(--success)' }}>
                      ${r.total_impact.toLocaleString(undefined, { maximumFractionDigits: 0 })}
                    </div>
                  </div>
                  <div style={{ textAlign: 'right' }}>
                    <span style={{
                      padding: '4px 10px', borderRadius: '8px', fontSize: '0.75rem', fontWeight: 600,
                      background: `${severityColor(r.severity)}20`, color: severityColor(r.severity),
                      border: `1px solid ${severityColor(r.severity)}40`,
                    }}>{r.severity}</span>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div style={{ textAlign: 'center', padding: '48px', color: 'var(--text-secondary)' }}>
              <TrendingDown size={40} style={{ marginBottom: '12px', opacity: 0.3 }} />
              <p>Run a stress test to see portfolio impact under extreme scenarios</p>
            </div>
          )}
        </div>
      )}

      {/* Position Sizer */}
      {tab === 'size' && (
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '24px' }}>
          <div className="glass-panel">
            <h3 style={{ marginBottom: '20px' }}>Kelly Criterion Sizer</h3>
            <form onSubmit={runSizeCalc} style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
              <div>
                <label style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', marginBottom: '6px', display: 'block' }}>Ticker</label>
                <input value={sizeTicker} onChange={e => setSizeTicker(e.target.value.toUpperCase())}
                  style={{ width: '100%', padding: '12px 16px', borderRadius: '12px', border: '1px solid var(--panel-border)', background: 'rgba(0,0,0,0.3)', color: 'var(--text-primary)', fontSize: '1rem' }} />
              </div>
              <div style={{ display: 'flex', gap: '12px' }}>
                <div style={{ flex: 1 }}>
                  <label style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', marginBottom: '6px', display: 'block' }}>Current Price</label>
                  <input type="number" step="0.01" placeholder="192.50" value={sizePrice} onChange={e => setSizePrice(e.target.value)}
                    style={{ width: '100%', padding: '12px 16px', borderRadius: '12px', border: '1px solid var(--panel-border)', background: 'rgba(0,0,0,0.3)', color: 'var(--text-primary)', fontSize: '1rem' }} />
                </div>
                <div style={{ flex: 1 }}>
                  <label style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', marginBottom: '6px', display: 'block' }}>Win Rate</label>
                  <input type="number" step="0.01" min="0" max="1" placeholder="0.55" value={sizeWinRate} onChange={e => setSizeWinRate(e.target.value)}
                    style={{ width: '100%', padding: '12px 16px', borderRadius: '12px', border: '1px solid var(--panel-border)', background: 'rgba(0,0,0,0.3)', color: 'var(--text-primary)', fontSize: '1rem' }} />
                </div>
              </div>
              <button type="submit" disabled={loading} style={{
                padding: '12px', borderRadius: '12px', border: 'none',
                background: 'var(--success)', color: '#fff', fontWeight: 600,
                cursor: 'pointer', fontSize: '1rem', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '8px',
              }}>
                {loading ? <Loader2 className="spinner" size={18} /> : <Calculator size={18} />}
                Calculate Size
              </button>
            </form>
          </div>

          <div className="glass-panel">
            <h3 style={{ marginBottom: '20px' }}>Optimal Size</h3>
            {sizeResult ? (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
                <div style={{ textAlign: 'center', padding: '24px', background: 'rgba(0,0,0,0.3)', borderRadius: '12px' }}>
                  <div style={{ fontSize: '3rem', fontWeight: 700, color: 'var(--success)' }}>{sizeResult.quantity}</div>
                  <div style={{ color: 'var(--text-secondary)' }}>shares</div>
                  <div style={{ fontSize: '1.1rem', marginTop: '8px', fontWeight: 600 }}>
                    ${sizeResult.value?.toLocaleString(undefined, { maximumFractionDigits: 0 })} ({(sizeResult.pct_of_portfolio * 100).toFixed(1)}%)
                  </div>
                </div>

                <div style={{ background: 'rgba(0,0,0,0.3)', padding: '16px', borderRadius: '10px' }}>
                  <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', marginBottom: '4px' }}>Kelly Raw</div>
                  <div style={{ fontWeight: 600 }}>{(sizeResult.kelly_raw * 100).toFixed(2)}%</div>
                </div>
                <div style={{ background: 'rgba(0,0,0,0.3)', padding: '16px', borderRadius: '10px' }}>
                  <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', marginBottom: '4px' }}>Binding Constraint</div>
                  <div style={{ fontWeight: 600 }}>{sizeResult.binding_constraint}</div>
                </div>

                {sizeResult.constraints && (
                  <div style={{ background: 'rgba(0,0,0,0.3)', padding: '16px', borderRadius: '10px' }}>
                    <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', marginBottom: '8px' }}>Constraint Breakdown</div>
                    {Object.entries(sizeResult.constraints).map(([k, v]) => (
                      <div key={k} style={{ display: 'flex', justifyContent: 'space-between', padding: '4px 0', fontSize: '0.88rem' }}>
                        <span style={{ color: 'var(--text-secondary)' }}>{k.replace(/_/g, ' ')}</span>
                        <span style={{ fontWeight: 500 }}>{v ?? 'N/A'}</span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            ) : (
              <div style={{ textAlign: 'center', padding: '48px', color: 'var(--text-secondary)' }}>
                <Calculator size={40} style={{ marginBottom: '12px', opacity: 0.3 }} />
                <p>Calculate optimal position size using Kelly criterion</p>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
