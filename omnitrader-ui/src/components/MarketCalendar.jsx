import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { Calendar, Clock, AlertTriangle, CheckCircle, Plus } from 'lucide-react';

export default function MarketCalendar() {
  const [events, setEvents] = useState([]);
  const [blackout, setBlackout] = useState(null);
  const [marketOpen, setMarketOpen] = useState(null);
  const [loading, setLoading] = useState(true);
  const [addMode, setAddMode] = useState(false);
  const [newEvent, setNewEvent] = useState({ name: '', date: '', event_type: 'custom', description: '' });

  useEffect(() => {
    fetchCalendarData();
  }, []);

  const fetchCalendarData = async () => {
    setLoading(true);
    try {
      const [eventsRes, blackoutRes, openRes] = await Promise.all([
        axios.get('/api/calendar/events', { params: { days: 30 } }),
        axios.get('/api/calendar/blackout'),
        axios.get('/api/calendar/is-open'),
      ]);
      setEvents(eventsRes.data.events || []);
      setBlackout(blackoutRes.data);
      setMarketOpen(openRes.data);
    } catch (err) {
      console.error('Failed to fetch calendar data', err);
    } finally {
      setLoading(false);
    }
  };

  const addEvent = async () => {
    if (!newEvent.name || !newEvent.date) return;
    try {
      await axios.post('/api/calendar/events', {
        ...newEvent,
        date: newEvent.date + 'T00:00:00Z',
      });
      setNewEvent({ name: '', date: '', event_type: 'custom', description: '' });
      setAddMode(false);
      fetchCalendarData();
    } catch (err) {
      console.error('Failed to add event', err);
    }
  };

  const eventIcon = (type) => {
    switch (type) {
      case 'holiday': return '🏛️';
      case 'fomc': return '🏦';
      case 'cpi': return '📊';
      case 'nfp': return '💼';
      case 'earnings': return '📈';
      case 'opex': return '📅';
      case 'quad_witching': return '🔮';
      default: return '📌';
    }
  };

  const impactColor = (impact) => {
    if (impact === 'critical') return 'var(--danger)';
    if (impact === 'high') return '#ff9f0a';
    if (impact === 'medium') return 'var(--warning)';
    return 'var(--success)';
  };

  return (
    <div className="animate-fade-in" style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      {/* Status Row */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '24px' }}>
        {/* Market Status */}
        <div className="glass-panel" style={{ display: 'flex', alignItems: 'center', gap: '20px' }}>
          <div style={{
            width: 56, height: 56, borderRadius: '50%',
            background: marketOpen?.open ? 'rgba(48, 209, 88, 0.15)' : 'rgba(255, 69, 58, 0.15)',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
          }}>
            {marketOpen?.open ? <CheckCircle size={28} color="var(--success)" /> : <Clock size={28} color="var(--danger)" />}
          </div>
          <div>
            <div style={{ fontSize: '1.3rem', fontWeight: 600 }}>
              Market {marketOpen?.open ? 'Open' : 'Closed'}
            </div>
            <div style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>{marketOpen?.date}</div>
          </div>
        </div>

        {/* Blackout Status */}
        <div className="glass-panel" style={{ display: 'flex', alignItems: 'center', gap: '20px' }}>
          <div style={{
            width: 56, height: 56, borderRadius: '50%',
            background: blackout?.blocked ? 'rgba(255, 69, 58, 0.15)' : 'rgba(48, 209, 88, 0.15)',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
          }}>
            {blackout?.blocked ? <AlertTriangle size={28} color="var(--danger)" /> : <CheckCircle size={28} color="var(--success)" />}
          </div>
          <div>
            <div style={{ fontSize: '1.3rem', fontWeight: 600 }}>
              {blackout?.blocked ? 'Blackout Active' : 'No Blackout'}
            </div>
            <div style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>
              {blackout?.reason || 'Trading unrestricted'}
            </div>
          </div>
        </div>
      </div>

      {/* Upcoming Events */}
      <div className="glass-panel">
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px' }}>
          <h3>Upcoming Events (30 days)</h3>
          <button onClick={() => setAddMode(!addMode)} style={{
            padding: '8px 16px', borderRadius: '10px', border: 'none',
            background: 'rgba(255,255,255,0.06)', color: 'var(--text-primary)',
            cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '6px', fontSize: '0.85rem',
          }}>
            <Plus size={16} /> Add Event
          </button>
        </div>

        {/* Add Event Form */}
        {addMode && (
          <div style={{
            display: 'grid', gridTemplateColumns: '2fr 1fr 1fr 2fr auto', gap: '12px',
            padding: '16px', background: 'rgba(0,0,0,0.3)', borderRadius: '12px', marginBottom: '20px',
            alignItems: 'end',
          }}>
            <div>
              <label style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', display: 'block', marginBottom: '4px' }}>Name</label>
              <input value={newEvent.name} onChange={e => setNewEvent({ ...newEvent, name: e.target.value })}
                placeholder="e.g. Fed Meeting"
                style={{ width: '100%', padding: '10px 12px', borderRadius: '8px', border: '1px solid var(--panel-border)', background: 'rgba(0,0,0,0.3)', color: 'var(--text-primary)' }} />
            </div>
            <div>
              <label style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', display: 'block', marginBottom: '4px' }}>Date</label>
              <input type="date" value={newEvent.date} onChange={e => setNewEvent({ ...newEvent, date: e.target.value })}
                style={{ width: '100%', padding: '10px 12px', borderRadius: '8px', border: '1px solid var(--panel-border)', background: 'rgba(0,0,0,0.3)', color: 'var(--text-primary)' }} />
            </div>
            <div>
              <label style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', display: 'block', marginBottom: '4px' }}>Type</label>
              <select value={newEvent.event_type} onChange={e => setNewEvent({ ...newEvent, event_type: e.target.value })}
                style={{ width: '100%', padding: '10px 12px', borderRadius: '8px', border: '1px solid var(--panel-border)', background: 'rgba(0,0,0,0.3)', color: 'var(--text-primary)' }}>
                <option value="custom">Custom</option>
                <option value="fomc">FOMC</option>
                <option value="cpi">CPI</option>
                <option value="earnings">Earnings</option>
                <option value="nfp">NFP</option>
              </select>
            </div>
            <div>
              <label style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', display: 'block', marginBottom: '4px' }}>Description</label>
              <input value={newEvent.description} onChange={e => setNewEvent({ ...newEvent, description: e.target.value })}
                placeholder="Optional description"
                style={{ width: '100%', padding: '10px 12px', borderRadius: '8px', border: '1px solid var(--panel-border)', background: 'rgba(0,0,0,0.3)', color: 'var(--text-primary)' }} />
            </div>
            <button onClick={addEvent} style={{
              padding: '10px 16px', borderRadius: '8px', border: 'none',
              background: 'var(--accent-color)', color: '#fff', fontWeight: 600, cursor: 'pointer',
            }}>Save</button>
          </div>
        )}

        {loading ? (
          <div style={{ textAlign: 'center', padding: '48px', color: 'var(--text-secondary)' }}>Loading events...</div>
        ) : events.length === 0 ? (
          <div style={{ textAlign: 'center', padding: '48px', color: 'var(--text-secondary)' }}>
            <Calendar size={40} style={{ marginBottom: '12px', opacity: 0.3 }} />
            <p>No upcoming events in the next 30 days</p>
          </div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
            {events.map((ev, i) => (
              <div key={i} style={{
                display: 'grid', gridTemplateColumns: 'auto 2fr 1fr auto',
                alignItems: 'center', gap: '16px', padding: '16px 20px',
                background: 'rgba(0,0,0,0.2)', borderRadius: '12px',
                borderLeft: `3px solid ${impactColor(ev.impact)}`,
              }}>
                <div style={{ fontSize: '1.5rem' }}>{eventIcon(ev.type)}</div>
                <div>
                  <div style={{ fontWeight: 600, marginBottom: '2px' }}>{ev.name}</div>
                  <div style={{ fontSize: '0.82rem', color: 'var(--text-secondary)' }}>{ev.description}</div>
                </div>
                <div style={{ textAlign: 'right', fontSize: '0.9rem', color: 'var(--text-secondary)' }}>
                  {new Date(ev.date).toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric' })}
                </div>
                <span style={{
                  padding: '3px 10px', borderRadius: '8px', fontSize: '0.72rem', fontWeight: 600, textTransform: 'uppercase',
                  background: `${impactColor(ev.impact)}15`, color: impactColor(ev.impact),
                  border: `1px solid ${impactColor(ev.impact)}30`,
                }}>{ev.impact}</span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
