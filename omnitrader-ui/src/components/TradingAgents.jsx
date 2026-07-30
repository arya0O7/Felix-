import React, { useState } from 'react';
import axios from 'axios';
import { Loader2, Play, BookOpen, MessageSquare, Shield, Globe, Award, TrendingUp, Brain } from 'lucide-react';

export default function TradingAgents() {
  const [ticker, setTicker] = useState('NVDA');
  const [date, setDate] = useState('2024-05-10');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  
  // Tabs for output details
  const [activeSubTab, setActiveSubTab] = useState('decision');

  const runAnalysis = async (e) => {
    e.preventDefault();
    if (!ticker || !date) return;

    setLoading(true);
    setError(null);
    setResult(null);

    try {
      const res = await axios.post(`/api/tradingagents/analyze/${ticker}?date=${date}`);
      setResult(res.data);
      setActiveSubTab('decision');
    } catch (err) {
      console.error(err);
      setError(err.response?.data?.detail || err.message || 'An error occurred during analysis.');
    } finally {
      setLoading(false);
    }
  };

  const parseDecision = (decisionText) => {
    if (!decisionText) return null;
    const result = {
      action: 'HOLD',
      reasoning: '',
      entryPrice: 'N/A',
      stopLoss: 'N/A',
      positionSize: 'N/A'
    };

    const actionMatch = decisionText.match(/\*\*Action\*\*:\s*([A-Za-z]+)/i) || decisionText.match(/PROPOSAL:\s*\*\*([A-Za-z]+)\*\*/i);
    if (actionMatch) result.action = actionMatch[1].toUpperCase();

    const entryMatch = decisionText.match(/\*\*Entry Price\*\*:\s*([0-9.]+)/i);
    if (entryMatch) result.entryPrice = `$${entryMatch[1]}`;

    const stopMatch = decisionText.match(/\*\*Stop Loss\*\*:\s*([0-9.]+)/i);
    if (stopMatch) result.stopLoss = `$${stopMatch[1]}`;

    const sizeMatch = decisionText.match(/\*\*Position Sizing\*\*:\s*([0-9.%]+)/i);
    if (sizeMatch) result.positionSize = sizeMatch[1];

    const reasoningMatch = decisionText.match(/\*\*Reasoning\*\*:\s*([\s\S]+?)(?=\*\*|$)/i);
    if (reasoningMatch) result.reasoning = reasoningMatch[1].trim();

    return result;
  };

  const formatMarkdown = (text) => {
    if (!text) return <p style={{ color: 'var(--text-secondary)' }}>No information available.</p>;
    return text.split('\n').map((line, idx) => {
      let content = line;
      if (content.startsWith('### ')) {
        return (
          <h4 key={idx} style={{ marginTop: '16px', marginBottom: '8px', color: 'var(--accent-color)', fontWeight: '600' }}>
            {content.replace('### ', '')}
          </h4>
        );
      }
      if (content.startsWith('## ')) {
        return (
          <h3 key={idx} style={{ marginTop: '20px', marginBottom: '10px', color: 'var(--text-primary)', fontWeight: '700' }}>
            {content.replace('## ', '')}
          </h3>
        );
      }
      if (content.startsWith('# ')) {
        return (
          <h2 key={idx} style={{ marginTop: '24px', marginBottom: '12px', fontWeight: '800' }}>
            {content.replace('# ', '')}
          </h2>
        );
      }
      
      const processed = content
        .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
        .replace(/\*(.*?)\*/g, '<em>$1</em>');
      
      if (content.startsWith('- ')) {
        return (
          <li key={idx} style={{ marginLeft: '20px', marginBottom: '6px', color: '#e5e5e7', listStyleType: 'disc' }} dangerouslySetInnerHTML={{ __html: processed.substring(2) }} />
        );
      }
      if (content.trim() === '') {
        return <div key={idx} style={{ height: '12px' }} />;
      }
      return (
        <p key={idx} style={{ marginBottom: '8px', lineHeight: '1.6', color: '#e5e5e7' }} dangerouslySetInnerHTML={{ __html: processed }} />
      );
    });
  };

  const parsedDecision = result ? parseDecision(result.final_trade_decision) : null;

  return (
    <div className="animate-fade-in" style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      {/* Parameter Selection panel */}
      <div className="glass-panel" style={{ padding: '24px' }}>
        <h3 style={{ marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px' }}>
          <TrendingUp size={22} color="var(--accent-color)" /> Hermes Agent (Multi-Agent Debate)
        </h3>
        <p style={{ color: 'var(--text-secondary)', marginBottom: '24px', fontSize: '0.95rem' }}>
          Execute the Hermes Agent to orchestrate the technical, fundamental, sentiment, and macro analysts, followed by a double-round risk debate. Hermes will act as the Chief Portfolio Manager and issue the final trade decision.
        </p>

        <form onSubmit={runAnalysis} style={{ display: 'flex', gap: '16px', flexWrap: 'wrap', alignItems: 'flex-end' }}>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', flex: '1', minWidth: '150px' }}>
            <label style={{ fontSize: '0.85rem', color: 'var(--text-secondary)' }}>Asset Ticker</label>
            <input
              type="text"
              value={ticker}
              onChange={(e) => setTicker(e.target.value.toUpperCase())}
              placeholder="e.g. NVDA, AAPL"
              disabled={loading}
              style={{
                width: '100%',
                padding: '12px 16px',
                background: 'rgba(255, 255, 255, 0.05)',
                border: '1px solid var(--panel-border)',
                borderRadius: '12px',
                color: 'var(--text-primary)',
                outline: 'none',
              }}
            />
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', flex: '1', minWidth: '150px' }}>
            <label style={{ fontSize: '0.85rem', color: 'var(--text-secondary)' }}>Analysis Target Date</label>
            <input
              type="date"
              value={date}
              onChange={(e) => setDate(e.target.value)}
              disabled={loading}
              style={{
                width: '100%',
                padding: '12px 16px',
                background: 'rgba(255, 255, 255, 0.05)',
                border: '1px solid var(--panel-border)',
                borderRadius: '12px',
                color: 'var(--text-primary)',
                outline: 'none',
              }}
            />
          </div>

          <button
            type="submit"
            disabled={loading || !ticker || !date}
            style={{
              padding: '12px 28px',
              background: 'linear-gradient(135deg, var(--accent-color) 0%, #007aff 100%)',
              border: 'none',
              borderRadius: '12px',
              color: '#ffffff',
              fontWeight: '600',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              gap: '8px',
              height: '46px',
            }}
          >
            {loading ? (
              <>
                <Loader2 className="spinner" size={18} /> Running Debate...
              </>
            ) : (
              <>
                <Play size={18} /> Launch Agents
              </>
            )}
          </button>
        </form>

        {loading && (
          <div style={{ marginTop: '24px', textAlign: 'center', padding: '32px' }}>
            <Loader2 className="spinner" size={48} color="var(--accent-color)" style={{ margin: '0 auto 16px' }} />
            <p style={{ color: 'var(--text-secondary)', fontSize: '0.95rem' }}>
              Sequential multi-agent reasoning chain in progress. This process takes 60–90 seconds to propagate analysis and debate rounds.
            </p>
          </div>
        )}
      </div>

      {error && (
        <div className="glass-panel" style={{ borderLeft: '4px solid var(--danger)', padding: '16px' }}>
          <h4 style={{ color: 'var(--danger)' }}>Analysis Failed</h4>
          <p style={{ color: 'var(--text-secondary)', marginTop: '4px' }}>{error}</p>
        </div>
      )}

      {/* Results Workspace */}
      {result && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
          {/* Sub-tabs for output views */}
          <div style={{ display: 'flex', gap: '8px', overflowX: 'auto', paddingBottom: '4px' }}>
            {[
              { key: 'decision', label: 'Consensus Decision', icon: <Award size={16} /> },
              { key: 'hermes', label: 'Hermes Plan', icon: <Brain size={16} /> },
              { key: 'debate', label: 'Debate Arena', icon: <MessageSquare size={16} /> },
              { key: 'analysts', label: 'Specialist Reports', icon: <Globe size={16} /> },
              { key: 'raw', label: 'Raw Decision Log', icon: <BookOpen size={16} /> }
            ].map((sub) => (
              <button
                key={sub.key}
                onClick={() => setActiveSubTab(sub.key)}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '8px',
                  padding: '10px 18px',
                  background: activeSubTab === sub.key ? 'rgba(10, 132, 255, 0.15)' : 'rgba(255, 255, 255, 0.02)',
                  border: `1px solid ${activeSubTab === sub.key ? 'var(--accent-color)' : 'var(--panel-border)'}`,
                  borderRadius: '10px',
                  color: activeSubTab === sub.key ? 'var(--accent-color)' : 'var(--text-secondary)',
                  cursor: 'pointer',
                  fontWeight: '500',
                  whiteSpace: 'nowrap'
                }}
              >
                {sub.icon}
                {sub.label}
              </button>
            ))}
          </div>

          {/* Sub-tab content panes */}
          <div className="glass-panel" style={{ padding: '24px' }}>
            {activeSubTab === 'decision' && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: '16px', borderBottom: '1px solid var(--panel-border)', paddingBottom: '20px' }}>
                  <div>
                    <h2 style={{ fontSize: '2rem', display: 'flex', alignItems: 'center', gap: '12px' }}>
                      {result.ticker}
                      <span className={`status-pill ${parsedDecision?.action === 'BUY' ? 'status-buy' : parsedDecision?.action === 'SELL' ? 'status-sell' : 'status-hold'}`}>
                        {parsedDecision?.action || 'HOLD'}
                      </span>
                    </h2>
                    <p style={{ color: 'var(--text-secondary)', marginTop: '4px' }}>Analysis date: {result.date}</p>
                  </div>

                  <div style={{ display: 'flex', gap: '24px' }}>
                    <div style={{ background: 'rgba(255,255,255,0.02)', padding: '12px 20px', borderRadius: '12px', border: '1px solid var(--panel-border)', textAlign: 'center' }}>
                      <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>Entry Price</span>
                      <p style={{ fontSize: '1.25rem', fontWeight: '700', marginTop: '4px' }}>{parsedDecision?.entryPrice}</p>
                    </div>
                    <div style={{ background: 'rgba(255,255,255,0.02)', padding: '12px 20px', borderRadius: '12px', border: '1px solid var(--panel-border)', textAlign: 'center' }}>
                      <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>Stop Loss</span>
                      <p style={{ fontSize: '1.25rem', fontWeight: '700', marginTop: '4px', color: 'var(--danger)' }}>{parsedDecision?.stopLoss}</p>
                    </div>
                    <div style={{ background: 'rgba(255,255,255,0.02)', padding: '12px 20px', borderRadius: '12px', border: '1px solid var(--panel-border)', textAlign: 'center' }}>
                      <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>Position Sizing</span>
                      <p style={{ fontSize: '1.25rem', fontWeight: '700', marginTop: '4px', color: 'var(--accent-color)' }}>{parsedDecision?.positionSize}</p>
                    </div>
                  </div>
                </div>

                <div>
                  <h4 style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '12px', color: 'var(--text-primary)' }}>
                    <Shield size={16} color="var(--accent-color)" /> Risk-Adjusted Decision Rationale
                  </h4>
                  <div style={{ background: 'rgba(0,0,0,0.2)', padding: '20px', borderRadius: '12px', border: '1px solid rgba(255,255,255,0.03)' }}>
                    {parsedDecision?.reasoning ? (
                      <p style={{ lineHeight: '1.6', color: '#e5e5e7' }}>{parsedDecision.reasoning}</p>
                    ) : (
                      formatMarkdown(result.final_trade_decision)
                    )}
                  </div>
                </div>
              </div>
            )}

            {activeSubTab === 'hermes' && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
                <h3 style={{ display: 'flex', alignItems: 'center', gap: '12px', borderBottom: '1px solid var(--panel-border)', paddingBottom: '16px', color: 'var(--accent-color)' }}>
                  <Brain size={24} /> ☤ Hermes Strategic Plan (Memory-Aware Coordinator)
                </h3>
                <div style={{ background: 'rgba(0,0,0,0.2)', padding: '24px', borderRadius: '12px', border: '1px solid rgba(255,255,255,0.03)' }}>
                  {result.hermes_plan ? (
                    <div style={{ fontSize: '0.95rem', lineHeight: '1.7', color: '#e5e5e7' }}>
                      {formatMarkdown(result.hermes_plan)}
                    </div>
                  ) : (
                    <p style={{ color: 'var(--text-secondary)' }}>No strategic plan was generated.</p>
                  )}
                </div>
              </div>
            )}

            {activeSubTab === 'debate' && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '32px' }}>
                {result.investment_debate && (
                  <div>
                    <h3 style={{ borderBottom: '1px solid var(--panel-border)', paddingBottom: '12px', marginBottom: '20px' }}>
                      I. Research Team Debate
                    </h3>
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
                      {result.investment_debate.bull_history && (
                        <div style={{ background: 'rgba(48, 209, 88, 0.05)', borderLeft: '4px solid var(--success)', padding: '16px', borderRadius: '0 12px 12px 0' }}>
                          <h5 style={{ color: 'var(--success)', marginBottom: '8px' }}>Bull Researcher Argument</h5>
                          <div style={{ fontSize: '0.92rem' }}>{formatMarkdown(result.investment_debate.bull_history)}</div>
                        </div>
                      )}
                      {result.investment_debate.bear_history && (
                        <div style={{ background: 'rgba(255, 69, 58, 0.05)', borderLeft: '4px solid var(--danger)', padding: '16px', borderRadius: '0 12px 12px 0' }}>
                          <h5 style={{ color: 'var(--danger)', marginBottom: '8px' }}>Bear Researcher Argument</h5>
                          <div style={{ fontSize: '0.92rem' }}>{formatMarkdown(result.investment_debate.bear_history)}</div>
                        </div>
                      )}
                      {result.investment_debate.judge_decision && (
                        <div style={{ background: 'rgba(10, 132, 255, 0.05)', borderLeft: '4px solid var(--accent-color)', padding: '16px', borderRadius: '0 12px 12px 0' }}>
                          <h5 style={{ color: 'var(--accent-color)', marginBottom: '8px' }}>Hermes (Chief Coordinator) Judgment</h5>
                          <div style={{ fontSize: '0.92rem' }}>{formatMarkdown(result.investment_debate.judge_decision)}</div>
                        </div>
                      )}
                    </div>
                  </div>
                )}

                {result.risk_debate && (
                  <div>
                    <h3 style={{ borderBottom: '1px solid var(--panel-border)', paddingBottom: '12px', marginBottom: '20px', marginTop: '20px' }}>
                      II. Risk Management Discussion
                    </h3>
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
                      {result.risk_debate.aggressive_history && (
                        <div style={{ background: 'rgba(255, 159, 10, 0.05)', borderLeft: '4px solid #ff9f0a', padding: '16px', borderRadius: '0 12px 12px 0' }}>
                          <h5 style={{ color: '#ff9f0a', marginBottom: '8px' }}>Aggressive Analyst Assessment</h5>
                          <div style={{ fontSize: '0.92rem' }}>{formatMarkdown(result.risk_debate.aggressive_history)}</div>
                        </div>
                      )}
                      {result.risk_debate.conservative_history && (
                        <div style={{ background: 'rgba(255, 69, 58, 0.05)', borderLeft: '4px solid var(--danger)', padding: '16px', borderRadius: '0 12px 12px 0' }}>
                          <h5 style={{ color: 'var(--danger)', marginBottom: '8px' }}>Conservative Analyst Assessment</h5>
                          <div style={{ fontSize: '0.92rem' }}>{formatMarkdown(result.risk_debate.conservative_history)}</div>
                        </div>
                      )}
                      {result.risk_debate.neutral_history && (
                        <div style={{ background: 'rgba(255, 255, 255, 0.03)', borderLeft: '4px solid var(--text-secondary)', padding: '16px', borderRadius: '0 12px 12px 0' }}>
                          <h5 style={{ color: 'var(--text-secondary)', marginBottom: '8px' }}>Neutral Risk Analyst</h5>
                          <div style={{ fontSize: '0.92rem' }}>{formatMarkdown(result.risk_debate.neutral_history)}</div>
                        </div>
                      )}
                      {result.risk_debate.judge_decision && (
                        <div style={{ background: 'rgba(48, 209, 88, 0.05)', borderLeft: '4px solid var(--success)', padding: '16px', borderRadius: '0 12px 12px 0' }}>
                          <h5 style={{ color: 'var(--success)', marginBottom: '8px' }}>Hermes (Portfolio Manager) Final Decision</h5>
                          <div style={{ fontSize: '0.92rem' }}>{formatMarkdown(result.risk_debate.judge_decision)}</div>
                        </div>
                      )}
                    </div>
                  </div>
                )}
              </div>
            )}

            {activeSubTab === 'analysts' && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: '28px' }}>
                {result.market_report && (
                  <div style={{ background: 'rgba(255,255,255,0.01)', border: '1px solid var(--panel-border)', padding: '20px', borderRadius: '12px' }}>
                    <h4 style={{ color: 'var(--accent-color)', marginBottom: '12px' }}>Technical Agent Report</h4>
                    <div style={{ fontSize: '0.92rem' }}>{formatMarkdown(result.market_report)}</div>
                  </div>
                )}
                {result.sentiment_report && (
                  <div style={{ background: 'rgba(255,255,255,0.01)', border: '1px solid var(--panel-border)', padding: '20px', borderRadius: '12px' }}>
                    <h4 style={{ color: 'var(--accent-color)', marginBottom: '12px' }}>Sentiment Agent Report</h4>
                    <div style={{ fontSize: '0.92rem' }}>{formatMarkdown(result.sentiment_report)}</div>
                  </div>
                )}
                {result.news_report && (
                  <div style={{ background: 'rgba(255,255,255,0.01)', border: '1px solid var(--panel-border)', padding: '20px', borderRadius: '12px' }}>
                    <h4 style={{ color: 'var(--accent-color)', marginBottom: '12px' }}>Macro Agent Report</h4>
                    <div style={{ fontSize: '0.92rem' }}>{formatMarkdown(result.news_report)}</div>
                  </div>
                )}
                {result.fundamentals_report && (
                  <div style={{ background: 'rgba(255,255,255,0.01)', border: '1px solid var(--panel-border)', padding: '20px', borderRadius: '12px' }}>
                    <h4 style={{ color: 'var(--accent-color)', marginBottom: '12px' }}>Fundamental Agent Report</h4>
                    <div style={{ fontSize: '0.92rem' }}>{formatMarkdown(result.fundamentals_report)}</div>
                  </div>
                )}
              </div>
            )}

            {activeSubTab === 'raw' && (
              <div style={{ background: 'rgba(0,0,0,0.3)', padding: '20px', borderRadius: '12px', border: '1px solid var(--panel-border)', maxHeight: '600px', overflowY: 'auto' }}>
                <pre style={{ fontSize: '0.85rem', fontFamily: 'monospace', color: '#e5e5e7', whiteSpace: 'pre-wrap' }}>
                  {result.final_trade_decision}
                </pre>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
