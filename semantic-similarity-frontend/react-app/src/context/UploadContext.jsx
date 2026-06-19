import React, { createContext, useState, useEffect } from 'react';

export const UploadContext = createContext();

const STORAGE_KEY = 'uploadFiles';

const readFileAsDataURL = (file) => {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onerror = () => {
      reader.abort();
      reject(new Error("Error reading file."));
    };
    reader.onload = () => {
      resolve(reader.result);
    };
    reader.readAsDataURL(file);
  });
};

export const UploadProvider = ({ children }) => {
  const [baseFile, setBaseFile] = useState(null); // file meta object or null
  const [secondaryFiles, setSecondaryFiles] = useState([]); // array of file meta objects
  const [uploadSummary, setUploadSummary] = useState(null); // summary of uploaded file names

  // Load from sessionStorage on mount
  useEffect(() => {
    const stored = sessionStorage.getItem(STORAGE_KEY);
    if (stored) {
      try {
        const parsed = JSON.parse(stored);
        setBaseFile(parsed.baseFile || null);
        setSecondaryFiles(parsed.secondaryFiles || []);
        setUploadSummary(parsed.uploadSummary || null);
      } catch (e) {
        console.error("Error parsing stored file data", e);
      }
    }
  }, []);

  // Save to sessionStorage whenever files or summary change
  useEffect(() => {
    const toStore = JSON.stringify({ baseFile, secondaryFiles, uploadSummary });
    sessionStorage.setItem(STORAGE_KEY, toStore);
  }, [baseFile, secondaryFiles, uploadSummary]);

  const updateBaseFile = async (file) => {
    try {
      const dataUrl = await readFileAsDataURL(file);
      const fileMeta = {
        name: file.name,
        type: file.type,
        lastModified: file.lastModified,
        dataUrl
      };
      setBaseFile(fileMeta);
    } catch (error) {
      console.error("Error reading base file", error);
    }
  };

  const addSecondaryFiles = async (files) => {
    const newFiles = [];
    for (const file of files) {
      // Avoid duplicates based on name.
      if (secondaryFiles.some(f => f.name === file.name)) continue;
      try {
        const dataUrl = await readFileAsDataURL(file);
        newFiles.push({
          name: file.name,
          type: file.type,
          lastModified: file.lastModified,
          dataUrl
        });
      } catch (error) {
        console.error("Error reading secondary file", file.name, error);
      }
    }
    setSecondaryFiles(prev => [...prev, ...newFiles]);
  };

  const removeBaseFile = () => {
    setBaseFile(null);
  };

  const removeSecondaryFile = (fileName) => {
    setSecondaryFiles(prev => prev.filter(file => file.name !== fileName));
  };

  const clearFiles = () => {
    setBaseFile(null);
    setSecondaryFiles([]);
    setUploadSummary(null);
  };

  return (
    <UploadContext.Provider
      value={{
        baseFile,
        secondaryFiles,
        uploadSummary,
        setUploadSummary,
        updateBaseFile,
        addSecondaryFiles,
        removeBaseFile,
        removeSecondaryFile,
        clearFiles
      }}
    >
      {children}
    </UploadContext.Provider>
  );
};
