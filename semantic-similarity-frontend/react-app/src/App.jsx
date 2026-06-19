import React from 'react';
import { BrowserRouter as Router, Routes, Route, Link, Navigate } from 'react-router-dom';
import UploadPage from './pages/UploadPage';
import InspectPage from './pages/InspectPage';
import ComparePage from './pages/ComparePage';
import { UploadProvider } from './context/UploadContext';
import { AppProvider } from './context/AppContext'

function App() {
  return (
   <AppProvider>
    <UploadProvider>
      <Router>
        <div style={{ display: 'flex', minHeight: '100vh' }}>
          <nav style={{ width: '200px', padding: '1rem', borderRight: '1px solid #ccc' }}>
            <ul style={{ listStyle: 'none', padding: 0 }}>
              <li style={{ marginBottom: '1rem' }}><Link to="/upload">Upload</Link></li>
              <li style={{ marginBottom: '1rem' }}><Link to="/inspect">Inspect</Link></li>
              <li><Link to="/compare">Compare</Link></li>
            </ul>
          </nav>
          <main style={{ flex: 1, padding: '1rem' }}>
            <Routes>
              <Route path="/upload" element={<UploadPage />} />
              <Route path="/inspect" element={<InspectPage />} />
              <Route path="/compare" element={<ComparePage />} />
              <Route path="*" element={<Navigate to="/upload" replace />} />
            </Routes>
          </main>
        </div>
      </Router>
    </UploadProvider>
   </AppProvider>
  );
}

export default App;
