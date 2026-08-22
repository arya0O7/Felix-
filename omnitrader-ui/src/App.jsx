import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { Search, Loader2, LayoutDashboard, History, Settings, Shield, Award, Sparkles, Zap, Calendar, Brain, Globe, TrendingUp } from 'lucide-react';
import PortfolioStats from './components/PortfolioStats';
import TradeCard from './components/TradeCard';
import RiskLab from './components/RiskLab';
import MarketCalendar from './components/MarketCalendar';
import TradingAgents from './components/TradingAgents';
import './index.css';

// Axios defaults — OmniTrader runs on :8100 (:8000 is the Hermes X backend).
// Override with VITE_OMNITRADER_URL when pointing at a deployed instance.
axios.defaults.baseURL = import.meta.env.VITE_OMNITRADER_URL || 'http://localhost:8100';

function App() {
  const [activeTab, setActiveTab] = useState('dashboard');
  const [ticker, setTicker] = useState('');
  const [loading, setLoading] = useState(false);
  const [analysisResult, setAnalysisResult] = useState(null);
  const [portfolio, setPortfolio] = useState(null);
  const [journal, setJournal] = useState([]);
  const [policies, setPolicies] = useState([]);
  const [error, setError] = useState(null);
  const [dashboardData, setDashboardData] = useState(null);
  const [dashboardLoading, setDashboardLoading] = useState(false);

  useEffect(() => {
    fetchDashboardData();
    fetchJournal();
    fetchPolicies();
  }, []);

  // Fetch when switching tabs as well to keep data fresh
  useEffect(() => {
    if (activeTab === 'dashboard') fetchDashboardData();
    if (activeTab === 'journal') fetchJournal();
    if (activeTab === 'policy') fetchPolicies();
  }, [activeTab]);

  const fetchDashboardData = async () => {
    setDashboardLoading(true);
    try {
      const res = await axios.get('/api/dashboard/data');
      setDashboardData(res.data);
      if (res.data.portfolio) {
        setPortfolio(res.data.portfolio);
      }
    } catch (err) {
      console.error("Failed to fetch dashboard data", err);
    } finally {
      setDashboardLoading(false);
    }
  };

  const fetchPortfolio = async () => {
    try {
      const res = await axios.get('/api/portfolio');
      setPortfolio(res.data);
    } catch (err) {
      console.error("Failed to fetch portfolio", err);
    }
  };

  const fetchJournal = async () => {
    try {
      const res = await axios.get('/api/journal');
      setJournal(res.data);
    } catch (err) {
      console.error("Failed to fetch journal", err);
    }
  };

  const fetchPolicies = async () => {
    try {
      const res = await axios.get('/api/policy');
      setPolicies(res.data);
    } catch (err) {
      console.error("Failed to fetch policies", err);
    }
  };

  const handleAnalyze = async (e) => {
    e.preventDefault();
    if (!ticker) return;
    
    setLoading(true);
    setError(null);
    setAnalysisResult(null);
    
    try {
      const res = await axios.post(`/api/analyze/${ticker}`);
      setAnalysisResult(res.data);
      fetchDashboardData(); // Refresh holdings, portfolio, watchlist
    } catch (err) {
      setError(err.response?.data?.detail || err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="app-container">
      {/* Sidebar Navigation */}
      <aside className="sidebar">
        <div className="sidebar-logo">
          <span>OmniTrader</span>
        </div>
        

        
        <nav className="nav-links">
          <div 
            className={`nav-link ${activeTab === 'dashboard' ? 'active' : ''}`}
            onClick={() => setActiveTab('dashboard')}
          >
            <LayoutDashboard size={20} />
            Dashboard
          </div>
          <div 
            className={`nav-link ${activeTab === 'journal' ? 'active' : ''}`}
            onClick={() => setActiveTab('journal')}
          >
            <History size={20} />
            Trade Journal
          </div>
          <div
            className={`nav-link ${activeTab === 'policy' ? 'active' : ''}`}
            onClick={() => setActiveTab('policy')}
          >
            <Settings size={20} />
            Policy Engine
          </div>
          <div
            className={`nav-link ${activeTab === 'risk' ? 'active' : ''}`}
            onClick={() => setActiveTab('risk')}
          >
            <Zap size={20} />
            Risk Lab
          </div>
          <div
            className={`nav-link ${activeTab === 'calendar' ? 'active' : ''}`}
            onClick={() => setActiveTab('calendar')}
          >
            <Calendar size={20} />
            Calendar
          </div>
          <div
            className={`nav-link ${activeTab === 'tradingagents' ? 'active' : ''}`}
            onClick={() => setActiveTab('tradingagents')}
          >
            <Brain size={20} />
            Hermes Agent
          </div>
        </nav>
      </aside>

      {/* Main Content Area */}
      <main className="main-content">
        <header style={{ marginBottom: '48px' }}>
          <h1 style={{ fontSize: '2.5rem', marginBottom: '8px' }} className="text-gradient">
            {activeTab === 'dashboard' ? 'Market Terminal' :
             activeTab === 'journal' ? 'Memory Journal' :
             activeTab === 'risk' ? 'Risk Lab' :
             activeTab === 'tradingagents' ? 'Hermes Agent' :
             activeTab === 'calendar' ? 'Market Calendar' :
             activeTab === 'policy' ? 'Policy Engine' : 'OmniTrader'}
          </h1>
          <p style={{ color: 'var(--text-secondary)' }}>
            {activeTab === 'dashboard' && 'AI-Powered Multi-Agent Trading System'}
            {activeTab === 'journal' && 'Hermes-style Trade Persistence & Extracted Lessons'}
            {activeTab === 'risk' && 'Monte Carlo Simulation · Stress Testing · Kelly Sizing'}
            {activeTab === 'calendar' && 'Market Events · FOMC · Earnings · Blackout Windows'}
            {activeTab === 'policy' && 'Zero-Code Risk Policies & Circuit Breakers'}
            {activeTab === 'tradingagents' && 'Multi-Round Consensus Debates & Structured Specialist Analysis'}
          </p>
        </header>

        {activeTab === 'dashboard' && (
          <div className="animate-fade-in" style={{ display: 'flex', flexDirection: 'column', gap: '32px' }}>
            <PortfolioStats portfolio={portfolio} />

            {/* Split Screen Layout */}
            <div className="terminal-grid" style={{ display: 'grid', gridTemplateColumns: '1.2fr 0.8fr', gap: '32px', alignItems: 'start' }}>
              {/* Left Pane: Positions and Terminal */}
              <div style={{ display: 'flex', flexDirection: 'column', gap: '32px' }}>
                
                {/* Active Holdings */}
                <div className="glass-panel" style={{ padding: '24px' }}>
                  <h3 style={{ marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px', color: 'var(--text-primary)' }}>
                    <Shield size={18} color="var(--accent-color)" /> Open Holdings & Asset Weight
                  </h3>
                  
                  {!dashboardData?.holdings || dashboardData.holdings.length === 0 ? (
                    <div style={{ textAlign: 'center', padding: '32px', color: 'var(--text-secondary)' }}>
                      No active holdings. Enter a ticker in the terminal to execute paper trades!
                    </div>
                  ) : (
                    <div style={{ overflowX: 'auto' }}>
                      <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left' }}>
                        <thead>
                          <tr style={{ borderBottom: '1px solid var(--panel-border)', color: 'var(--text-secondary)', fontSize: '0.85rem' }}>
                            <th style={{ padding: '12px' }}>Symbol</th>
                            <th style={{ padding: '12px' }}>Qty</th>
                            <th style={{ padding: '12px' }}>Cost Basis</th>
                            <th style={{ padding: '12px' }}>Last Mark</th>
                            <th style={{ padding: '12px' }}>Market Value</th>
                            <th style={{ padding: '12px' }}>PnL</th>
                            <th style={{ padding: '12px' }}>Weight</th>
                          </tr>
                        </thead>
                        <tbody>
                          {dashboardData.holdings.map((pos) => {
                            const pnlIsPositive = pos.pnl >= 0;
                            return (
                              <tr key={pos.ticker} style={{ borderBottom: '1px solid rgba(255,255,255,0.03)', fontSize: '0.9rem' }}>
                                <td style={{ padding: '12px', fontWeight: '700', color: 'var(--accent-color)' }}>{pos.ticker}</td>
                                <td style={{ padding: '12px' }}>{pos.quantity}</td>
                                <td style={{ padding: '12px' }}>${pos.avg_cost.toFixed(2)}</td>
                                <td style={{ padding: '12px' }}>${pos.current_price.toFixed(2)}</td>
                                <td style={{ padding: '12px' }}>${pos.market_value.toLocaleString(undefined, { maximumFractionDigits: 0 })}</td>
                                <td style={{ padding: '12px', color: pnlIsPositive ? 'var(--success)' : 'var(--danger)', fontWeight: '600' }}>
                                  {pnlIsPositive ? '+' : ''}${pos.pnl.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                                  <span style={{ fontSize: '0.75rem', fontWeight: 'normal', marginLeft: '4px' }}>
                                    ({pnlIsPositive ? '+' : ''}{pos.pnl_pct.toFixed(1)}%)
                                  </span>
                                </td>
                                <td style={{ padding: '12px' }}>
                                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                                    <div style={{ flex: '1', height: '6px', background: 'rgba(255,255,255,0.05)', borderRadius: '3px', overflow: 'hidden' }}>
                                      <div style={{ width: `${Math.min(pos.allocation_pct, 100)}%`, height: '100%', background: 'var(--accent-color)' }} />
                                    </div>
                                    <span style={{ fontSize: '0.75rem' }}>{pos.allocation_pct.toFixed(0)}%</span>
                                  </div>
                                </td>
                              </tr>
                            );
                          })}
                        </tbody>
                      </table>
                    </div>
                  )}
                </div>

                {/* Quick Execution Terminal */}
                <div className="glass-panel" style={{ padding: '24px' }}>
                  <h3 style={{ marginBottom: '16px' }}>Terminal Analysis Input</h3>
                  <form onSubmit={handleAnalyze} className="input-group">
                    <input 
                      type="text" 
                      placeholder="Enter Ticker (e.g., AAPL, NVDA)..." 
                      value={ticker}
                      onChange={(e) => setTicker(e.target.value.toUpperCase())}
                      disabled={loading}
                    />
                    <button type="submit" disabled={loading || !ticker}>
                      {loading ? <Loader2 className="spinner" size={20} /> : <Search size={20} />}
                      Analyze Ticker
                    </button>
                  </form>

                  {error && (
                    <div className="glass-panel" style={{ borderLeft: '4px solid var(--danger)', padding: '16px', marginTop: '16px' }}>
                      <h4 style={{ color: 'var(--danger)' }}>Analysis Failed</h4>
                      <p style={{ color: 'var(--text-secondary)', marginTop: '4px' }}>{error}</p>
                    </div>
                  )}
                </div>

                {/* Live Analysis Display */}
                {analysisResult && <TradeCard data={analysisResult} />}
              </div>

              {/* Right Pane: Watchlist and News Feed */}
              <div style={{ display: 'flex', flexDirection: 'column', gap: '32px' }}>
                
                {/* Watchlist */}
                <div className="glass-panel" style={{ padding: '24px' }}>
                  <h3 style={{ marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <TrendingUp size={18} color="var(--accent-color)" /> Live Ticker Watchlist
                  </h3>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
                    {!dashboardData?.watchlist ? (
                      <div style={{ textAlign: 'center', padding: '16px', color: 'var(--text-secondary)' }}>
                        <Loader2 className="spinner" style={{ margin: '0 auto' }} />
                      </div>
                    ) : (
                      dashboardData.watchlist.map((item) => {
                        const positive = item.change_pct >= 0;
                        return (
                          <div 
                            key={item.ticker} 
                            style={{ 
                              display: 'flex', 
                              justifyContent: 'space-between', 
                              alignItems: 'center',
                              padding: '12px 16px',
                              background: 'rgba(255, 255, 255, 0.02)',
                              border: '1px solid var(--panel-border)',
                              borderRadius: '12px',
                            }}
                          >
                            <div>
                              <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
                                <strong style={{ fontSize: '1.05rem' }}>{item.ticker}</strong>
                                <span style={{ 
                                  fontSize: '0.75rem', 
                                  padding: '2px 6px', 
                                  background: positive ? 'rgba(48,209,88,0.1)' : 'rgba(255,69,58,0.1)',
                                  color: positive ? 'var(--success)' : 'var(--danger)',
                                  borderRadius: '6px'
                                }}>
                                  {positive ? '+' : ''}{item.change_pct.toFixed(2)}%
                                </span>
                              </div>
                              <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>
                                Vol: {(item.volume / 1000000).toFixed(1)}M
                              </span>
                            </div>
                            
                            <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                              <strong style={{ fontSize: '1.1rem' }}>${item.price.toFixed(2)}</strong>
                              <button 
                                onClick={() => {
                                  setTicker(item.ticker);
                                  // Auto trigger form submit
                                  setTimeout(() => {
                                    const btn = document.querySelector('form.input-group button');
                                    if (btn) btn.click();
                                  }, 100);
                                }}
                                style={{
                                  padding: '6px 12px',
                                  fontSize: '0.75rem',
                                  background: 'rgba(10, 132, 255, 0.1)',
                                  border: '1px solid rgba(10, 132, 255, 0.2)',
                                  borderRadius: '8px',
                                  color: 'var(--accent-color)',
                                  cursor: 'pointer'
                                }}
                              >
                                Run
                              </button>
                            </div>
                          </div>
                        );
                      })
                    )}
                  </div>
                </div>

                {/* Market News Feed */}
                <div className="glass-panel" style={{ padding: '24px' }}>
                  <h3 style={{ marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                    <Globe size={18} color="var(--accent-color)" /> Global Market News
                  </h3>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '16px', maxHeight: '420px', overflowY: 'auto', paddingRight: '4px' }}>
                    {!dashboardData?.news || dashboardData.news.length === 0 ? (
                      <div style={{ textAlign: 'center', padding: '16px', color: 'var(--text-secondary)' }}>
                        No global news headlines available.
                      </div>
                    ) : (
                      dashboardData.news.map((item, idx) => (
                        <a 
                          key={idx} 
                          href={item.link} 
                          target="_blank" 
                          rel="noopener noreferrer"
                          style={{ 
                            textDecoration: 'none',
                            color: 'inherit',
                            display: 'block',
                            paddingBottom: '12px',
                            borderBottom: idx < dashboardData.news.length - 1 ? '1px solid rgba(255,255,255,0.03)' : 'none'
                          }}
                        >
                          <h5 style={{ fontSize: '0.9rem', fontWeight: '600', lineHeight: '1.4', marginBottom: '6px', color: '#f5f5f7' }} className="hover-underline">
                            {item.title}
                          </h5>
                          <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.75rem', color: 'var(--text-secondary)' }}>
                            <span>{item.source}</span>
                            <span>{new Date(item.published).toLocaleDateString()}</span>
                          </div>
                        </a>
                      ))
                    )}
                  </div>
                </div>

              </div>
            </div>
          </div>
        )}

        {activeTab === 'journal' && (
          <div className="animate-fade-in" style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
            {journal.length === 0 ? (
              <div className="glass-panel" style={{ textAlign: 'center', padding: '48px' }}>
                <p style={{ color: 'var(--text-secondary)' }}>No trade memory recorded yet. Go to Dashboard and run an analysis!</p>
              </div>
            ) : (
              journal.map((entry, index) => (
                <div key={index} className="glass-panel" style={{ 
                  borderLeft: `4px solid ${entry.direction === 'BUY' ? 'var(--success)' : entry.direction === 'SELL' ? 'var(--danger)' : 'var(--warning)'}` 
                }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
                    <div style={{ display: 'flex', gap: '12px', alignItems: 'center' }}>
                      <h2 style={{ fontSize: '1.75rem' }}>{entry.ticker}</h2>
                      <span className={`status-pill ${entry.direction === 'BUY' ? 'status-buy' : entry.direction === 'SELL' ? 'status-sell' : 'status-hold'}`}>
                        {entry.direction}
                      </span>
                      <span style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>
                        {new Date(entry.timestamp).toLocaleString()}
                      </span>
                    </div>
                    <div style={{ textAlign: 'right' }}>
                      <span style={{ fontWeight: '600' }}>Confidence: {(entry.confidence * 100).toFixed(0)}%</span>
                    </div>
                  </div>

                  <div style={{ background: 'rgba(0,0,0,0.3)', padding: '16px', borderRadius: '12px', marginBottom: '16px' }}>
                    <h5 style={{ color: 'var(--text-secondary)', marginBottom: '8px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                      <Award size={14} /> Decision Rationale
                    </h5>
                    <p style={{ fontSize: '0.92rem', lineHeight: '1.5', whiteSpace: 'pre-wrap', color: '#e5e5e7' }}>
                      {entry.reasoning}
                    </p>
                  </div>

                  {entry.lessons_learned && (
                    <div style={{ background: 'rgba(10, 132, 255, 0.05)', border: '1px solid rgba(10, 132, 255, 0.15)', padding: '16px', borderRadius: '12px' }}>
                      <h5 style={{ color: 'var(--accent-color)', marginBottom: '8px', display: 'flex', alignItems: 'center', gap: '6px' }}>
                        <Sparkles size={14} /> Hermes Extracted Lesson
                      </h5>
                      <p style={{ fontSize: '0.92rem', lineHeight: '1.5', color: 'var(--text-primary)' }}>
                        {entry.lessons_learned}
                      </p>
                    </div>
                  )}
                </div>
              ))
            )}
          </div>
        )}

        {activeTab === 'policy' && (
          <div className="animate-fade-in" style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
            <div className="glass-panel">
              <h3 style={{ marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                <Shield size={22} color="var(--accent-color)" /> Active Guardrails
              </h3>
              <p style={{ color: 'var(--text-secondary)', marginBottom: '24px' }}>
                The Policy Engine evaluates these conditions dynamically against every trade decision before order execution.
              </p>

              <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
                {policies.map((rule, idx) => (
                  <div key={idx} style={{
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center',
                    background: 'rgba(255, 255, 255, 0.02)',
                    border: '1px solid var(--panel-border)',
                    borderRadius: '12px',
                    padding: '20px'
                  }}>
                    <div>
                      <h4 style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '6px' }}>
                        {rule.name}
                        <span style={{
                          fontSize: '0.75rem',
                          padding: '2px 8px',
                          background: rule.enabled ? 'rgba(48, 209, 88, 0.15)' : 'rgba(255, 69, 58, 0.15)',
                          color: rule.enabled ? 'var(--success)' : 'var(--danger)',
                          borderRadius: '8px',
                          border: `1px solid ${rule.enabled ? 'rgba(48, 209, 88, 0.3)' : 'rgba(255, 69, 58, 0.3)'}`
                        }}>
                          {rule.enabled ? 'Enabled' : 'Disabled'}
                        </span>
                      </h4>
                      <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>{rule.description}</p>
                    </div>

                    <div style={{ textAlign: 'right' }}>
                      <span style={{ fontSize: '0.85rem', color: 'var(--text-secondary)' }}>Type</span>
                      <p style={{ fontWeight: '500', textTransform: 'capitalize' }}>{rule.type.replace('_', ' ')}</p>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {activeTab === 'risk' && <RiskLab />}

        {activeTab === 'calendar' && <MarketCalendar />}

        {activeTab === 'tradingagents' && <TradingAgents />}

      </main>
    </div>
  );
}

export default App;
