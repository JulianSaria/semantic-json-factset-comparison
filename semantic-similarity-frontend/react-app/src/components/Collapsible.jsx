import React, { useState, useEffect } from 'react';

const Collapsible = ({ children, preview = '[...]', active = true, defaultCollapsed = true }) => {

  if (!active) {
    return <>{children}</>;
  }

  const [expanded, setExpanded] = useState(!defaultCollapsed);

  useEffect(() => {
    setExpanded(!defaultCollapsed);
  }, [defaultCollapsed]);


  const toggle = () => setExpanded(prev => !prev);

  return (
    <div style={{ border: '1px dashed #ccc', padding: '0.5rem', margin: '0.5rem 0' }}>
      <button onClick={toggle} style={{ marginBottom: '0.5rem' }}>
        {expanded ? 'Hide' : 'Show'}
      </button>
      <div>
        {expanded ? children : <span>{preview}</span>}
      </div>
    </div>
  );
};

export default Collapsible;
