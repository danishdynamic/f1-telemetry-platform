# Formula 1 Analytics Dashboard

The frontend is a React-based dashboard that visualizes Formula 1 driver performance and session analytics.

It consumes data from the FastAPI backend and presents analytical results through interactive tables, metric cards, and charts.

## Technology Stack

- React
- JavaScript
- Vite
- Tailwind CSS
- Recharts
- Fetch API

## Features

### Session Selection

- Retrieves available Formula 1 sessions from the backend.
- Allows users to select a session.
- Loads analytics for the selected session.

### Session Overview

Displays key session metrics, including:

- Number of drivers with recorded lap data
- Total valid recorded laps
- Fastest lap
- Average best lap across drivers

### Driver Performance Rankings

Displays driver performance ranked by fastest recorded lap.

Metrics include:

- Driver number
- Best lap time
- Average lap time
- Valid lap count
- Time gap to the fastest driver

### Sector Analysis

Visualizes driver sector performance using chart components.

## Project Structure

```text
frontend/
│
├── public/
├── src/
│   ├── components/
│   │   ├── charts/
│   │   │   └── SectorChart.jsx
│   │   │
│   │   ├── dashboard/
│   │   │   ├── DashboardHeader.jsx
│   │   │   ├── SessionSelector.jsx
│   │   │   └── StatCard.jsx
│   │   │
│   │   └── drivers/
│   │       ├── DriverRow.jsx
│   │       └── DriverTable.jsx
│   │
│   ├── services/
│   │   └── driverService.js
│   │
│   ├── App.jsx
│   ├── index.css
│   └── main.jsx
│
├── package.json
└── vite.config.js
```

## Application Architecture

```text
React Components
       |
       v
Service Layer
       |
       v
FastAPI REST API
       |
       v
PostgreSQL
```

The service layer handles API requests and keeps data-fetching logic separate from the presentation components.

## Running the Frontend

### 1. Navigate to the frontend directory

```bash
cd frontend
```

### 2. Install dependencies

```bash
npm install
```

### 3. Start the development server

```bash
npm run dev
```

Vite will display the local development URL, usually:

```text
http://localhost:5173
```

Make sure the backend is running before loading dashboard data.

## Available Scripts

| Command | Description |
|---|---|
| `npm run dev` | Starts the Vite development server |
| `npm run build` | Builds the production frontend |
| `npm run preview` | Previews the production build |
| `npm run lint` | Runs Oxlint |

## Backend Connection

The frontend communicates with the FastAPI backend through the service layer.

The API base URL is currently configured in:

```text
src/services/driverService.js
```

Current local development configuration:

```javascript
const API_URL = "http://localhost:8000/api/v1";
```

## Data Visualization

Charts are implemented using Recharts, while Tailwind CSS is used for styling and layout.

The dashboard is designed to provide a clear overview of Formula 1 session performance and driver comparisons.