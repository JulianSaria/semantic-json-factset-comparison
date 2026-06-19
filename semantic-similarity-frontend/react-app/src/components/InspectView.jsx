import React, { useContext, useEffect, useState } from 'react';
import { AppContext } from '../context/AppContext';
import { fetchInspectData } from '../services/api';
import { useNavigate } from 'react-router-dom';

const InspectView = () => {
  const { baseJson, secondaryJsons, setBaseJson, setSecondaryJsons } = useContext(AppContext);
  const [data, setData] = useState(null);
  const navigate = useNavigate();

  useEffect(() => {
    const getData = async () => {
      const response = await fetchInspectData();
      if (response.error) {
        alert(response.error);
        navigate('/');
      } else {
        setBaseJson(response.base_json);
        setSecondaryJsons(response.secondary_jsons);
        setData(response);
      }
    };
    if (!baseJson || !secondaryJsons || baseJson === null) {
      getData();
    } else {
      setData({ base_json: baseJson, secondary_jsons: secondaryJsons });
    }
  }, [baseJson, secondaryJsons, setBaseJson, setSecondaryJsons, navigate]);

  if (!data) {
    return <div>Loading...</div>;
  }


  const renderObject = (obj) => {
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
      <h1>Inspect Uploaded JSON Files</h1>
      <button onClick={() => navigate('/')}>Back to Upload</button>
      <div>
        <h2>Base JSON</h2>
        {renderObject(data.base_json)}
      </div>
      <div>
        <h2>Secondary JSON Files</h2>
        {data.secondary_jsons.map((sec, index) => (
          <div key={index}>
            <h3>File {index + 1}</h3>
            {renderObject(sec)}
          </div>
        ))}
      </div>
      <button onClick={() => navigate('/compare')}>Compare Files</button>
    </div>
  );
};

export default InspectView;
