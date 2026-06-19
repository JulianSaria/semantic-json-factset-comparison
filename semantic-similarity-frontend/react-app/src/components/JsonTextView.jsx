import React from 'react';

const JsonTextView = ({ data, indent = 0 }) => {
  const spacing = '  '.repeat(indent);

  if (typeof data !== 'object' || data === null) {
    return <span>{String(data)}</span>;
  }

  if (Array.isArray(data)) {
    if (data.length === 0) {
      return <span>[]</span>;
    }
    const allScalars = data.every(item => typeof item !== 'object' || item === null);
    if (allScalars) {
      return (
        <span>
          [
          {data.map((item, idx) => (
            <React.Fragment key={idx}>
              {idx > 0 && ', '}
              {String(item)}
            </React.Fragment>
          ))}
          ]
        </span>
      );
    }
    return (
      <span>
        [
        {data.map((item, idx) => (
          <div key={idx}>
            {spacing}  - <JsonTextView data={item} indent={indent + 1} />
          </div>
        ))}
        ]
      </span>
    );
  }

  const keys = Object.keys(data);
  if (keys.length === 0) {
    return <span>{{}}</span>;
  }
  return (
    <span>
      {'{'}
      {keys.map(key => (
        <div key={key}>
          {spacing}  {key}: <JsonTextView data={data[key]} indent={indent + 1} />
        </div>
      ))}
      {'}'}
    </span>
  );
};

export default JsonTextView;
