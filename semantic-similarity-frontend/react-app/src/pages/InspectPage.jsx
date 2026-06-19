import React, { useContext, useEffect, useState, useRef} from 'react';
import { AppContext } from '../context/AppContext';
import {fetchInspectData} from '../services/api';
import { useNavigate } from 'react-router-dom';
import JsonTextView from '../components/JsonTextView';
import JsonTableView from '../components/JsonTableView';
import CollapseSwitch from '../components/CollapseSwitch';
import SearchBox from '../components/SearchBox';
import useJsonFilter from '../hooks/useJsonFilter';

const InspectPage = () => {

  const [query, setQuery] = useState('');

  const [collapseActive, setCollapseActive] = useState(() => {
    return localStorage.getItem('inspectCollapse') === 'true';
  });
  const handleCollapseToggle = (v) => {
    setCollapseActive(v);
    localStorage.setItem('inspectCollapse', String(v));
  };

  const {baseJson, secondaryJsons, setBaseJson, setSecondaryJsons } = useContext(AppContext);
  const [data, setData] = useState(null);
  const [viewMode, setViewMode] = useState('table'); // 'text' or 'table'
  const navigate = useNavigate();
  const fetchedOnce = useRef(false);

  const loadInspectData = async () => {
    try {
      const res = await fetchInspectData();
      const data = await res.json();
      console.log(data)
      if (res.ok) {
         setBaseJson(data.base_json);
         setSecondaryJsons(data.secondary_jsons);
         setData(data);
      } else {
        alert(data.error || "No files to inspect. Please upload files first.");
        navigate('/upload');
      }
    } catch (err) {
      alert('Failed to load inspection data.');
      navigate('/upload');
    }
  };

useEffect(() => {
  if (fetchedOnce.current) return;
  fetchedOnce.current = true;
  loadInspectData();
}, [data]);

  const filteredBase   = useJsonFilter([data?.base_json ?? {}],    query)[0];
  const filteredSecond = useJsonFilter( data?.secondary_jsons ?? [], query);
  console.log(filteredSecond)

  if (!data) {
    return <div>Loading...</div>;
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
          <JsonTableView data={jsonData} collapseActive={collapseActive} />
        </div>
      );
    }
  };
      return (
          <div>
              {/* Header with switch on the right */}
              <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'center'}}>
                  <h2>Inspect Uploaded JSON Files</h2>
                  <CollapseSwitch collapsed={collapseActive} onToggle={handleCollapseToggle}/>
              </div>

              <SearchBox value={query} onChange={setQuery}/>

              {/* View‑mode buttons */}
              <div style={{marginBottom: '1rem'}}>
                  <button onClick={() => setViewMode('table')} disabled={viewMode === 'table'}>Table</button>
                  <button onClick={() => setViewMode('text')} disabled={viewMode === 'text'}
                          style={{marginLeft: '0.5rem'}}>Text
                  </button>
              </div>

              <button onClick={() => navigate('/upload')}>Back to Upload</button>

              <h3>Base JSON</h3>
              {renderData(filteredBase)}

              <h3>Secondary JSON Files</h3>
              {filteredSecond.map((json, idx) => (
                  <div key={idx}>
                      <h4>{json.source || `Secondary ${idx + 1}`}</h4>
                      {renderData(json)}
                  </div>
              ))}

              <div style={{marginTop: '1rem'}}>
                  <button onClick={() => navigate('/compare')}>Compare Files</button>
              </div>
          </div>
      );


};

export default InspectPage;
