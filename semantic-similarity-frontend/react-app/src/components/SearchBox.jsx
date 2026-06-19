import React from 'react';

/**
 * Simple text‑input used for prefix searching.
 */
export default function SearchBox({ value, onChange }) {
  return (
    <input
      type="text"
      placeholder="Filter top‑level keys…"
      value={value}
      onChange={(e) => onChange(e.target.value)}
      /* a dash of inline‑styles so it blends with the existing app */
      style={{
        width: '100%',
        maxWidth: 400,
        padding: '0.5rem 0.75rem',
        marginBottom: '1rem',
        fontSize: '1rem',
        border: '1px solid #ccc',
        borderRadius: '0.25rem',
      }}
    />
  );
}
