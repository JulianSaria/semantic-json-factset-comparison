# Semantic Similarity Frontend

React-based frontend providing a user interface for the semantic similarity comparison pipeline.

The application allows users to:

- upload a base JSON and one or more secondary JSONs  
- configure comparison parameters  
- inspect uploaded data  
- execute the comparison pipeline  
- visualize structured comparison results  

The frontend communicates with the Flask backend via REST API.

---

## Requirements

- Node.js 18 or newer  
- npm 9 or newer  
- Running backend server (see backend [README](semantic-similarity-backend/README.md))

---

## Directory structure

```text
semantic-similarity-frontend/
├── react-app/
│   ├── src/
│   │   ├── components/   # Reusable UI components (tables, JSON viewers, controls)
│   │   ├── context/      # React context providers for shared application state
│   │   ├── hooks/        # Custom React hooks encapsulating reusable logic
│   │   ├── pages/        # Main application pages (Upload, Inspect, Compare)
│   │   ├── App.css       # Global application styles
│   │   ├── App.jsx       # Root React component defining routes and layout
│   │   ├── index.css     # Base CSS styles applied to the entire application
│   │   └── main.jsx      # Application entry point (initializes and mounts React app)
│   │
│   ├── eslint.config.js  # ESLint configuration for code quality and consistency
│   ├── index.html        # HTML template used by the Vite development server
│   ├── package.json      # Project metadata, dependencies, and npm scripts
│   └── vite.config.js    # Vite configuration, including backend API proxy
│
└── README.md             # Frontend documentation
```

## Pages

The frontend consists of three main pages:

| Page | Purpose |
|---|---|
| Upload Page | Upload base and secondary JSON files and configure comparison parameters. |
| Inspect Page | View uploaded JSON files in structured or raw JSON format. |
| Compare Page | Display comparison results, including enriched base JSON, localMissing, and optional metrics. |

Uploaded files are stored in the backend session and remain available during the browser session.

---

## Backend connection

The frontend communicates with the backend via the Vite proxy defined in:

```text
react-app/vite.config.js
```

Default proxy configuration:

```js
proxy: {
  "/api": {
    target: "http://localhost:5000",
    changeOrigin: true
  }
}
```

If the backend runs on a different host or port, update the `target` accordingly.

---

## Quickstart

This section describes how to install dependencies and start the frontend client locally using **Windows Command Prompt (cmd.exe)**.

### 1) Navigate to the React application directory

Change into the folder that contains the React/Vite client:

```bash
cd react-app
```

### 2) Install dependencies

Install all required Node.js packages defined in `package.json`:

```bash
npm install
```

---

### 3) Start the frontend client

Start the development server:

```bash
npm run dev
```

The application will be available at:

```text
http://localhost:5173
```

---

## Usage workflow

- Start the backend server
- Start the frontend development server
- Open the frontend in your browser
- Upload base and secondary JSON files
- Configure comparison parameters
- Run comparison and inspect results

---

## Screenshots

### Upload Page
![Example: Upload Page](images/upload_start.png)

### Inspect Page
![Example: Inspect Page](images/inspect_page_wambo.PNG)

### Compare Page
![Example: Compare Page top](images/compare_page.PNG)
![Example: Compare Page bottom](images/compare_page2.PNG)

---

## Notes

- The frontend does not execute the comparison pipeline directly. All comparison logic is implemented in the backend.
- Comparison execution may incur API costs depending on the selected model and configuration.
- Results are cached during the session to avoid unnecessary recomputation.