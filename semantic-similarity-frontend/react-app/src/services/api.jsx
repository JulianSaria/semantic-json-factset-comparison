const API_BASE = '/api';

export const uploadFiles = async (formData) => {
  const response = await fetch(`${API_BASE}/upload`, {
    method: 'POST',
    body: formData
  });
  return response
};

export const fetchInspectData = async () => {
  const response = await fetch(`${API_BASE}/inspect`, {
    method: 'GET',
    credentials: 'include',
  });
  return response;
};

export const fetchCompareData = async (query) => {
  const response = await fetch(`${API_BASE}/compare?${query}`, {
    method: 'GET',
    credentials: 'include',
  });
  return response
};
