import React, {useContext, useState, useEffect, useRef} from 'react';
import FileUploadBox from '../components/FileUploadBox';
import { useNavigate } from 'react-router-dom';
import { UploadContext } from '../context/UploadContext';
import { AppContext } from '../context/AppContext';
import styles from './UploadPage.module.css';
import { uploadFiles } from '../services/api';
import { fetchInspectData } from '../services/api';

// helper to convert data‑URL → File
const dataURLtoFile = (dataurl, filename, mimeType) => {
  const arr = dataurl.split(',');
  const bstr = atob(arr[1]);
  let n = bstr.length;
  const u8arr = new Uint8Array(n);
  while (n--) u8arr[n] = bstr.charCodeAt(n);
  return new File([u8arr], filename, { type: mimeType });
};

export default function UploadPage() {
  const navigate = useNavigate();
  const {
    baseFile, secondaryFiles,
    updateBaseFile, addSecondaryFiles,
    removeBaseFile, removeSecondaryFile,
    uploadSummary, setUploadSummary
  } = useContext(UploadContext);
  const { config, setConfig } = useContext(AppContext);
  const [error, setError] = useState('');
  const chatgptDisabled = config.method === 'logic';
  const hasSessionFiles = uploadSummary && uploadSummary.base?.length && uploadSummary.secondary?.length &&
                    uploadSummary.base[0] !== 'None' &&  uploadSummary.secondary[0] !== 'None';
  const fetchedOnce = useRef(false);

  const handleUpload = async () => {
    setError('');
    if (!baseFile) return setError('Please select a base file.');
    if (secondaryFiles.length === 0) return setError('Please select at least one secondary file.');

    const formData = new FormData();
    formData.append('base_file', dataURLtoFile(baseFile.dataUrl, baseFile.name, baseFile.type));
    secondaryFiles.forEach(fm =>
      formData.append('secondary_files', dataURLtoFile(fm.dataUrl, fm.name, fm.type))
    );

    try {
      const res = await uploadFiles(formData);
      if (res.status === 500) { throw new Error('Server not reachable (Internal Server Error).')};
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || 'Upload failed');
      setUploadSummary({
        base: [baseFile.name],
        secondary: secondaryFiles.map(f => f.name)
      });
    } catch (e) {
      setError(e.message);
    }
  };

  const requireUploadedFiles = (action) => {
    if (!hasSessionFiles) {
      setError('Please upload files first.');
      return;
    }
    action();
  };

   const fetchSessionSummary = async () => {
    try {
      const response = await fetchInspectData();
      const data = await response.json();
      console.log(data)
      if(response.ok) {
        if (data?.base_filename || data?.secondary_filenames?.length) {
          setUploadSummary({
            base: data.base_filename
                ? [data.base_filename]
                : [],
            secondary: data.secondary_filenames || []
          });
        } else {
          alert(data.error || "Error reading uploaded files.");
        }
      } else {
        setUploadSummary({
          base: ['None'],
          secondary: ['None']
        });
      }
    } catch {
      setUploadSummary({
        base: ['None'],
        secondary: ['None']
      });
    }
  };

  useEffect(() => {
    if (fetchedOnce.current) return;
    fetchedOnce.current = true;
    fetchSessionSummary();
}, [setUploadSummary]);

  return (
    <div className={styles.container}>
      {error && (
        <div className={styles.modalOverlay} onClick={() => setError('')}>
          <div
            className={styles.modalBox}
            onClick={e => e.stopPropagation()}
          >
            <h3>Error</h3>
            <p>{error}</p>
            <button
              className={styles.primaryBtn}
              onClick={() => setError('')}
            >
              OK
            </button>
          </div>
        </div>
      )}

      {/* ─── Column 1: File Upload ──────────────────────────────────── */}
      <div className={styles.column}>
        <FileUploadBox
          title="Base JSON File (only one allowed)"
          multiple={false}
          accept=".json"
          files={baseFile ? [baseFile] : []}
          onFilesChange={async files => { if (files[0]) await updateBaseFile(files[0]); }}
          onRemoveFile={() => removeBaseFile()}
        />

        <FileUploadBox
          title="Secondary JSON Files (multiple allowed)"
          multiple
          accept=".json"
          files={secondaryFiles}
          onFilesChange={addSecondaryFiles}
          onRemoveFile={removeSecondaryFile}
        />

        <button
          className={styles.primaryBtn}
          onClick={handleUpload}
          disabled={!baseFile || secondaryFiles.length === 0}
        >
          Upload
        </button>
      </div>
      {/* ─── Column 2: Upload Summary ──────────────────────────────── */}
      {uploadSummary && (
        <div className={`${styles.column} ${styles.summaryPanel}`}>
          <h3>Currently uploaded Files</h3>
          <p><strong>Base File:</strong> {uploadSummary.base.join(', ')}</p>
          <p><strong>Secondary Files:</strong> {uploadSummary.secondary.join(', ')}</p>
          <button
            onClick={() => requireUploadedFiles(() => navigate('/inspect'))}
            style={{ marginRight: '0.5rem' }}
          >
            Inspect
          </button>
          <button
            onClick={() => requireUploadedFiles(() => navigate('/compare'))}
            style={{ marginRight: '0.5rem' }}
          >
            Compare
          </button>

        </div>
      )}
      {/* ─── Column 3: Configuration ───────────────────────────────── */}
      <div className={styles.column}>
        <h3>Method & Metrics</h3>
        <fieldset className={styles.configGroup}>
          <legend>Evaluation Method</legend>

          {[
            { value: 'logic',   label: 'Logic' },
            { value: 'chatgpt', label: 'ChatGPT' },
            { value: 'both',    label: 'Both' }
          ].map(({ value, label }) => (
            <label key={value} className={styles.radioLabel}>
              <input
                type="radio"
                name="method"
                value={value}
                checked={config.method === value}
                onChange={e => setConfig({ ...config, method: e.target.value })}
              />
              {label}
            </label>
          ))}
        </fieldset>
        <div className={styles.configGroup}>
          <label>
            <input
              type="checkbox"
              checked={config.enableMetrics}
              onChange={e => setConfig({ ...config, enableMetrics: e.target.checked })}
            />
            Calculate Time/Cost Metrics
          </label>
        </div>
        <h3>Domain</h3>
        <fieldset className={styles.configGroup}>
          <legend>Choose Domain</legend>

          {['movie', 'book'].map(dom => (
            <label key={dom} className={styles.radioLabel}>
              <input
                type="radio"
                name="domain"
                value={dom}
                checked={config.domain === dom}
                onChange={e => setConfig({ ...config, domain: e.target.value })}
              />
              {dom.charAt(0).toUpperCase() + dom.slice(1)}
            </label>
          ))}

          {/* Custom domain option */}
          <label className={styles.inlineOption}>
  <input
    type="radio"
    name="domain"
    value="__custom__"
    checked={!['movie', 'book'].includes(config.domain)}
    onChange={() => setConfig({ ...config, domain: '' })}
  />
  Custom:
  <input
    type="text"
    className={styles.inlineInput}
    placeholder="Enter domain (e.g. physics)"
    value={
      ['movie', 'book'].includes(config.domain)
        ? ''
        : config.domain
    }
    disabled={['movie', 'book'].includes(config.domain)}
    onChange={e =>
      setConfig({ ...config, domain: e.target.value })
    }
  />
</label>

        </fieldset>
        <h3>Analysis Detail Level</h3>

        <fieldset className={styles.configGroup}>
          <legend>Comparison Detail</legend>
          {['short','moderate','detailed','in_depth'].map(d => (
            <label key={d} className={styles.radioLabel}>
              <input
                type="radio"
                name="detail"
                value={d}
                checked={config.detail === d}
                onChange={e => setConfig({ ...config, detail: e.target.value })}
              />
              {d.replace('_',' ').replace(/\b\w/g,c=>c.toUpperCase())}
            </label>
          ))}
        </fieldset>

        <h3>Comparison Scope</h3>
        <fieldset className={styles.configGroup}>
          <legend>Key Filter</legend>

          <label style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <input
              type="checkbox"
              checked={config.key_filter.enabled}
              onChange={e =>
                setConfig({
                  ...config,
                  key_filter: {
                    ...config.key_filter,
                    enabled: e.target.checked
                  }
                })
              }
            />
            Enable key filter
          </label>

          <input
            type="text"
            placeholder="Filter key (case insensitive)"
            value={config.key_filter.value}
            disabled={!config.key_filter.enabled}
            onChange={e =>
              setConfig({
                ...config,
                key_filter: {
                  ...config.key_filter,
                  value: e.target.value
                }
              })
            }
            style={{ marginTop: '0.5rem', width: '100%' }}
          />
        </fieldset>





      </div>

          <div
            className={`${styles.column} ${
              chatgptDisabled ? styles.disabled : ''
            }`}
          >
        {/* ─── Column 4: Configuration ───────────────────────────────── */}
        <h3>ChatGPT Settings</h3>
        <fieldset className={styles.configGroup}>
          <legend>Run Mode</legend>

          {[
            { val: 'func',       label: 'Function (Parallel)     –  one function call per key\n'  },
            { val: 'prompt_par',    label: 'Prompt (Parallel)       –  one prompt per key \n'    },
            { val: 'prompt_single', label: 'Prompt (Single)         –  all keys in one prompt' }
          ].map(({ val, label }) => (
            <label key={val} style={{ marginRight: '1.8rem' }}>
              <input
                type="radio"
                name="runMode"
                value={val}
                checked={config.runMode === val}
                onChange={e => setConfig({ ...config, runMode: e.target.value })}
              />
              {label}
            </label>
          ))}
        </fieldset>
        <div className={styles.configGroup}>
          <label>Model:&nbsp;
            <select
              value={config.model}
              onChange={e => setConfig({ ...config, model: e.target.value })}
            >
              <option value="gpt-4.1-nano">gpt-4.1-nano                   (in $0.10 / out $0.40)</option>
              <option value="gpt-4o-mini">gpt-4o-mini                     (in $0.15 / out $0.60)</option>
              <option value="saria-gpt-5-mini">gpt-5-mini-Azure           (in $0.25 / out $2.00)</option>
              <option value="gpt-5-mini">gpt-5-mini                       (in $0.25 / out $2.00)</option>
              <option value="gpt-4.1-mini">gpt-4.1-mini                   (in $0.40 / out $1.60)</option>
              <option value="o4-mini">o4-mini                             (in $1.10 / out $4.40)</option>
              <option value="o3-mini">o3-mini                             (in $1.10 / out $4.40)</option>
              <option value="Saria-o3-mini">o3-mini-Azure                 (in $1.10 / out $4.40)</option>
              <option value="o1-mini">o1-mini                             (in $1.10 / out $4.40)</option>
              <option value="saria-gpt-5">gpt-5-Azure                     (in $1.25 / out $10.00)</option>
              <option value="gpt-5">gpt-5                                 (in $1.25 / out $10.00)</option>
              <option value="saria-gpt-4.1">gpt-4.1-Azure                 (in $2.00 / out $8.00)</option>
              <option value="gpt-4.1">gpt-4.1                             (in $2.00 / out $8.00)</option>
              <option value="saria-gpt-4o">gpt-4o-Azure                   (in $2.50 / out $10.00)</option>
              <option value="gpt-4o">gpt-4o                               (in $2.50 / out $10.00)</option>
              <option value="o3">o3                                       (in $10.00 / out $40.00)</option>
              <option value="o1">o1                                       (in $15.00 / out $60.00)</option>
            </select>
          </label>
        </div>
         <fieldset className={styles.configGroup}>
          <legend>Reasoning Effort</legend>
          {['minimal', 'low','medium','high'].map(r => (
            <label key={r} style={{ marginRight: '1rem' }}>
              <input
                type="radio"
                name="reasoning_effort"
                value={r}
                checked={config.reasoning_effort === r}
                onChange={e => setConfig({ ...config, reasoning_effort: e.target.value })}
              />
              {r.charAt(0).toUpperCase() + r.slice(1)}
            </label>
          ))}
        </fieldset>
        <div className={styles.configGroup}>
          <label>
            Temperature: {'\u00A0\u00A0\u00A0\u00A0'}
            <input
              type="range"
              min="0"
              max="2"
              step="0.1"
              value={config.temperature}
              onChange={e => setConfig({ ...config, temperature: parseFloat(e.target.value) })}
            />
            {'\u00A0\u00A0'}{config.temperature.toFixed(1)}
          </label>
        </div>

        <div className={styles.configGroup}>
          <label>
            Max Out Tokens:
            <input
              type="range"
              min="1"
              max="10"
              step="1"
              value={config.max_tokens === 100000 ? 10 : config.max_tokens / 1000}
              onChange={e => {
                const idx = Number(e.target.value);
                const tokens = idx < 10 ? idx * 1000 : 100000;
                setConfig({ ...config, max_tokens: tokens });
              }}
            />
            {'\u00A0\u00A0'}{config.max_tokens}
          </label>
        </div>
          </div>

    </div>

  );
}
