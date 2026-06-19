import React, { useContext, useEffect, useState, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import JsonTextView from '../components/JsonTextView';
import JsonTableView from '../components/JsonTableView';
import { AppContext } from '../context/AppContext';
import { UploadContext} from "../context/UploadContext";
import CollapseSwitch from '../components/CollapseSwitch';
import { fetchCompareData } from '../services/api';
import styles from './UploadPage.module.css';

const ComparePage = () => {

  const [collapseActive, setCollapseActive] = useState(() => {
    return localStorage.getItem('compareCollapse') === 'true';
  });
  const handleCollapseToggle = (v) => {
    setCollapseActive(v);
    localStorage.setItem('compareCollapse', String(v));
  };
  const [compareData, setCompareData] = useState(null);
  const [viewMode, setViewMode] = useState('table');
  const [confirmed, setConfirmed] = useState(false);
  const navigate = useNavigate();
  const { config } = useContext(AppContext);
  const { uploadSummary } = useContext(UploadContext);
  const LAST_COMPARE_KEY = 'lastCompareKey';
  const buildCompareKey = (config, uploadSummary) => {
    return JSON.stringify({
      config: {
        domain: config.domain,
        detail: config.detail,
        method: config.method,
        model: config.model,
        runMode: config.runMode,
        temperature: config.temperature,
        max_tokens: config.max_tokens,
        metrics: config.enableMetrics,
        filter: config.key_filter
      },
      files: {
        base: uploadSummary?.base ?? [],
        secondary: uploadSummary?.secondary ?? []
      }
    });
  };
  const currentCompareKey = buildCompareKey(config, uploadSummary);
  const lastCompareKey = sessionStorage.getItem(LAST_COMPARE_KEY);

  const willTriggerNewCompare = !lastCompareKey || lastCompareKey !== currentCompareKey;


  const loadCompareData = async () => {
    try {
      const query = new URLSearchParams({
        domain: config.domain,
        detail: config.detail,
        method: config.method,
        model: config.model,
        run_mode: config.runMode,
        metrics: config.enableMetrics ? "true" : "false",
        parallel: config.enableParallel ? "true" : "false",
        temperature: config.temperature,
        max_tokens: config.max_tokens,
        filter:  config.key_filter.enabled ? config.key_filter.value : "*",
        refresh: "true"
      }).toString();

      const res = await fetchCompareData(query);
      const data = await res.json();
      if (res.ok) {
        sessionStorage.setItem(LAST_COMPARE_KEY, currentCompareKey);
        setCompareData(data);
      } else {
        alert(data.error || "No files to compare. Please upload files first.");
        navigate('/upload');
      }
    } catch (err) {
      alert("Error fetching compare data: " + err.message);
      navigate('/upload');
    }
  };

  const fetchedConfig = useRef(null);

  useEffect(() => {
  console.log(confirmed)
  console.log(willTriggerNewCompare)
  if (!confirmed && willTriggerNewCompare) return;
  const key = JSON.stringify(config);
  if (fetchedConfig.current !== key) {
      fetchedConfig.current = key;
      loadCompareData();
    }
}, [confirmed, willTriggerNewCompare, config]);


if (willTriggerNewCompare && !confirmed) {
  return (
  <div className={styles.modalOverlay}>
    <div className={styles.modalBox} onClick={e => e.stopPropagation()}>
      <h3>⚠️ Cost Warning</h3>
      <p>
        This comparison will run the comparison pipeline and may incur cost.
      </p>

      <div style={{ marginTop: '1rem' }}>
        <button
          className={styles.primaryBtn}
          onClick={() => setConfirmed(true)}
          style={{ marginRight: '0.5rem' }}
        >
          Continue
        </button>

        <button
          className={styles.primaryBtn}
          onClick={() => navigate('/upload')}
        >
          Cancel
        </button>
      </div>
    </div>
  </div>
)
}

  if (!compareData) {
    return <div>Loading comparison...</div>;
  }

  const renderData = (jsonData) => {
    if (viewMode === 'text') {
      return (
        <pre style={{ background: '#f4f4f4', padding: '1rem' }}>
          <JsonTextView data={jsonData} />
        </pre>
      );
    } else {
      return (
        <div style={{ overflowX: 'auto' }}>
          <JsonTableView data={jsonData} collapseActive={collapseActive}/>
        </div>
      );
    }
  };



return (
    <div>
      {/* Header with switch */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <h2>Compare Uploaded Files</h2>
        <CollapseSwitch collapsed={collapseActive} onToggle={handleCollapseToggle} />
      </div>
      <div style={{ marginBottom: '1rem' }}>
        <button onClick={() => setViewMode('table')} disabled={viewMode==='table'}>Table</button>
        <button onClick={() => setViewMode('text')} disabled={viewMode==='text'} style={{ marginLeft: '0.5rem' }}>Text</button>
      </div>
      <div>
        {renderData(compareData.transformed)}
        <h3>Local Missing Keys</h3>
        {renderData(compareData.localMissing)}
      </div>
      {compareData.metrics && (
        <div style={{ marginTop: '1rem', background: '#eef', padding: '1rem', borderRadius: '5px' }}>
          <h3>Computation Metrics</h3>
          <p><strong>Total Time:</strong> {compareData.metrics.total_time} seconds</p>
          <p><strong>Normalization Time:</strong> {compareData.metrics.normalization_time} seconds</p>
          <p><strong>Key Matching Time:</strong> {compareData.metrics.key_matching_time} seconds</p>
          <p><strong>Rule-based:</strong> {compareData.metrics.rule_based_time} seconds</p>
          <p><strong>ChatGPT:</strong> {compareData.metrics.chatgpt_time} seconds</p>
          <p><strong>Token Usage:</strong> {compareData.metrics.input_tokens} in, {compareData.metrics.output_tokens} out</p>
          <p><strong>Cost ($):</strong> {compareData.metrics.cost_dollars}</p>
        </div>
      )}
      <div style={{ marginTop: '1rem' }}>
        <button onClick={() => navigate('/upload')} style={{ marginRight: '0.5rem' }}>Back to Upload</button>
        <button onClick={() => navigate('/inspect')}>Go to Inspect</button>
      </div>
    </div>
  );
};

export default ComparePage;
