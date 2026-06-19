import React,  { useState } from 'react';
import Collapsible from './Collapsible';

// Helper to render cell content.
// If content is a string that appears to contain HTML tags,
// render it as HTML using dangerouslySetInnerHTML.
const renderContent = (content) => {
  if (typeof content === 'string' && /<\/?[a-z][\s\S]*>/i.test(content)) {
    return <span dangerouslySetInnerHTML={{ __html: content }} />;
  }
  return <span>{String(content)}</span>;
};

const TruncatedString = ({ value }) => {
  const [expanded, setExpanded] = useState(false);
  // Collapse newlines into spaces
  const text = value.replace(/\r?\n|\r/g, ' ');
  if (text.length <= 150) {
    return renderContent(value);
  }
  const firstWord = text.split(' ')[0] || '';
  const previewWord = firstWord.length <= 15 ? firstWord : firstWord.slice(0, 8);
  return (
    <span>
      {expanded
        ? renderContent(value)
        : (
          <>
            {previewWord}{' '}
            <span
              onClick={() => setExpanded(true)}
              style={{ cursor: 'pointer', color: 'var(--primary)' }}
            >
              [...]
            </span>
          </>
        )
      }
    </span>
  );
};

const JsonTableView = ({ data, topLevel = true, collapseActive = true }) => {
  // Primitive value
  if (typeof data !== 'object' || data === null) {
    if (typeof data === 'string') {
      return <TruncatedString value={data} />;
    }
    return renderContent(data);
  }

  // Array handling
  if (Array.isArray(data)) {
    const allDicts = data.length > 0 && data.every(
      item => typeof item === 'object' && !Array.isArray(item) && item !== null
    );
    const allScalars = data.length > 0 && data.every(
      item => typeof item !== 'object' || item === null
    );

    // Array of objects → table rows
    if (allDicts) {
      const allKeys = Array.from(new Set(data.flatMap(item => Object.keys(item)))).sort();
      return (
        <table border="1" style={{ borderCollapse: 'collapse' }}>
          <thead>
            <tr>
              {allKeys.map(key => <th key={key}>{key}</th>)}
            </tr>
          </thead>
          <tbody>
            {data.map((item, idx) => (
              <tr key={idx}>
                {allKeys.map(key => (
                  <td key={key}>
                    {typeof item[key] === 'object' && item[key] !== null ? (
                      <Collapsible preview="[...]" active={collapseActive} defaultCollapsed={collapseActive}>
                        <JsonTableView data={item[key]} topLevel={false} collapseActive={collapseActive} />
                      </Collapsible>
                    ) : typeof item[key] === 'string' ? (
                      <TruncatedString value={item[key]} />
                    ) : (
                      renderContent(item[key])
                    )}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      );
    }

    // Array of scalars → single row table
    if (allScalars) {
      return (
        <table border="1" style={{ borderCollapse: 'collapse' }}>
          <tbody>
            <tr>
              {data.map((item, idx) => (
                <td key={idx}>
                  {typeof item === 'string' ? <TruncatedString value={item} /> : renderContent(item)}
                </td>
              ))}
            </tr>
          </tbody>
        </table>
      );
    }

    // Mixed/nested array → each item in its own row
    return (
      <table border="1" style={{ borderCollapse: 'collapse' }}>
        <tbody>
          {data.map((item, idx) => (
            <tr key={idx}>
              <td>
                {typeof item === 'object' && item !== null ? (
                  <Collapsible preview="[...]" active={collapseActive} defaultCollapsed={collapseActive}>
                    <JsonTableView data={item} topLevel={false} collapseActive={collapseActive} />
                  </Collapsible>
                ) : typeof item === 'string' ? (
                  <TruncatedString value={item} />
                ) : (
                  renderContent(item)
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    );
  }

  // Object handling
  const keys = Object.keys(data);
  return (
    <table border="1" style={{ borderCollapse: 'collapse' }}>
      <tbody>
        {keys.map(key => (
          <tr key={key}>
            <th>{key}</th>
            <td>
              {typeof data[key] === 'object' && data[key] !== null ? (
                <Collapsible preview="[...]" active={collapseActive} defaultCollapsed={collapseActive}>
                  <JsonTableView data={data[key]} topLevel={false} collapseActive={collapseActive} />
                </Collapsible>
              ) : typeof data[key] === 'string' ? (
                <TruncatedString value={data[key]} />
              ) : (
                renderContent(data[key])
              )}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
};

export default JsonTableView;
