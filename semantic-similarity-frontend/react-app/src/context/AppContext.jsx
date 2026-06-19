import React, { createContext, useState } from 'react';

export const AppContext = createContext();

export const AppProvider = ({ children }) => {
  // Updated configuration to include enableMetrics toggle.
  const [config, setConfig] = useState({
    domain: "movie",
    detail: "moderate",
    enableMetrics: true,
    runMode: 'func',
    model:  'gpt-4o',
    reasoning_effort: 'low',
    method: 'both',
    temperature: 0.7,
    max_tokens: 5000,
    key_filter: {
        enabled: false,
        value: ''
    }
  });

  const [baseJson, setBaseJson] = useState(null);
  const [secondaryJsons, setSecondaryJsons] = useState([]);
  const [comparisonResult, setComparisonResult] = useState(null);

  return (
    <AppContext.Provider value={{
      baseJson,
      setBaseJson,
      secondaryJsons,
      setSecondaryJsons,
      comparisonResult,
      setComparisonResult,
      config,
      setConfig
    }}>
      {children}
    </AppContext.Provider>
  );
};

