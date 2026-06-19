import React, { useState } from 'react';
import styles from './FileUploadBox.module.css';

export default function FileUploadBox({
  title, multiple, files, onFilesChange, onRemoveFile, accept
}) {
  const [dragging, setDragging] = useState(false);

  const handleDragOver = e => {
    e.preventDefault();
    setDragging(true);
  };
  const handleDrop = e => {
    e.preventDefault();
    setDragging(false);
    const dropped = Array.from(e.dataTransfer.files)
      .filter(f => f.name.toLowerCase().endsWith(accept));
    onFilesChange(multiple ? [...files, ...dropped] : dropped.slice(0,1));
  };

  const handleDragLeave = () => setDragging(false);

  return (
    <div
      className={`${styles.uploadBox} ${dragging ? styles.dragging : ''}`}
      onDragOver={handleDragOver}
      onDragLeave={handleDragLeave}
      onDrop={handleDrop}
    >
      <h3>{title}</h3>
      <label className={styles.fileInputLabel}>
        Datei auswählen
        <input
          type="file"
          accept={accept}
          multiple={multiple}
          onChange={e => onFilesChange(Array.from(e.target.files))}
          className={styles.hiddenFileInput}
        />
      </label>
      <div style={{ display: 'flex', flexWrap: 'wrap', marginTop: '1rem' }}>
        {files.map((file, i) => (
          <div key={i} className={styles.fileCard}>
            <div className={styles.fileIcon}>📄</div>
            <div className={styles.fileName}>{file.name}</div>
            {onRemoveFile && (
              <button
                className={styles.removeBtn}
                onClick={() => onRemoveFile(file.name)}
              >
                ×
              </button>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
