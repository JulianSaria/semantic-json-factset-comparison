import React, { useState, useContext } from 'react';
import { useNavigate } from 'react-router-dom';
import { AppContext } from '../context/AppContext';
import { uploadFiles } from '../services/api';

const FileUpload = () => {
  const { setBaseJson, setSecondaryJsons, setComparisonResult } = useContext(AppContext);
  const navigate = useNavigate();
  const [baseFile, setBaseFile] = useState(null);
  const [secondaryFiles, setSecondaryFiles] = useState([]);

  const handleBaseFileChange = (e) => {
    setBaseFile(e.target.files[0]);
  };

  const handleSecondaryFilesChange = (e) => {
    setSecondaryFiles(e.target.files);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    const formData = new FormData();
    formData.append('base_file', baseFile);
    for (let i = 0; i < secondaryFiles.length; i++) {
      formData.append('secondary_files', secondaryFiles[i]);
    }
    try {
      const result = await uploadFiles(formData);
      if (result.error) {
        alert(result.error);
      } else {
        alert(result.message);
        // Optionally fetch the inspect data and store it in context.
        const inspectResponse = await fetch('/api/inspect');
        const data = await inspectResponse.json();
        console.log(data)
        setBaseJson(data.base_json);
        setSecondaryJsons(data.secondary_jsons);
        setComparisonResult(null); // Clear any previous comparison result.
        navigate('/inspect');
      }
    } catch (error) {
      console.error(error);
      alert("Error uploading files");
    }
  };

  return (
    <div>
      <h1>Upload JSON Files</h1>
      <form onSubmit={handleSubmit}>
        <div>
          <label>Base JSON File:</label>
          <input type="file" accept=".json" onChange={handleBaseFileChange} required />
        </div>
        <div>
          <label>Secondary JSON Files:</label>
          <input type="file" accept=".json" multiple onChange={handleSecondaryFilesChange} required />
        </div>
        <button type="submit">Upload</button>
      </form>
    </div>
  );
};

export default FileUpload;
