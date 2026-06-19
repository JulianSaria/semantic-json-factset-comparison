import React, { useContext, useEffect, useState } from 'react';
import { fetchCompareData } from '../services/api';
import { AppContext } from '../context/AppContext';
import { useNavigate } from 'react-router-dom';

const CompareView = () => {
  const { comparisonResult, setComparisonResult } = useContext(AppContext);
  const [data, setData] = useState(comparisonResult);
  const navigate = useNavigate();

  useEffect(() => {
    const getComparison = async () => {
      const response = await fetchCompareData();
      if (response.error) {
        alert(response.error);
        navigate('/');
      } else {
        setComparisonResult(response.transformed);
        setData(response.transformed);
      }
    };
    if (!comparisonResult) {
      getComparison();
    } else {
      setData(comparisonResult);
    }
  }, [comparisonResult, setComparisonResult, navigate]);

  if (!data) {
    return <div>Loading comparison...</div>;
  }

  const renderObject = (obj) => {
    if (typeof obj !== 'object') return obj.toString();
    return (
      <table border="1">
        <tbody>
          {Object.entries(obj).map(([key, value]) => (
            <tr key={key}>
              <th>{key}</th>
              <td>{typeof value === 'object' ? renderObject(value) : value.toString()}</td>
            </tr>
          ))}
        </tbody>
      </table>
    );
  };

  return (
    <div>
      <h1>Comparison Result</h1>
      <button onClick={() => navigate('/inspect')}>Back to Inspect</button>
      <button onClick={() => navigate('/')}>Back to Upload</button>
      <div>
        {renderObject(data)}
      </div>
    </div>
  );
};

export default CompareView;
