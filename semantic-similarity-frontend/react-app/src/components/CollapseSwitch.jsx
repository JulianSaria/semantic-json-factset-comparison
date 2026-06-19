import React from 'react';
import './CollapseSwitch.css';

/**
 * A Material‑style toggle switch used to enable / disable table collapsing.
 *
 * @param {boolean}  collapsed – current value
 * @param {Function} onToggle  – callback(newValue:boolean)
 */
const CollapseSwitch = ({ collapsed, onToggle }) => (
  <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
    <span>{collapsed ? 'Expand' : 'Collapse'}</span>
    <label className="switch">
      <input
        type="checkbox"
        checked={collapsed}
        onChange={(e) => onToggle(e.target.checked)}
      />
      <span className="slider round" />
    </label>
  </div>
);

export default CollapseSwitch;