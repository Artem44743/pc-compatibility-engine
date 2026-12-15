import React from 'react';
import { createRoot } from 'react-dom/client';
import App from './App.jsx';
import './react.css';
import '../../app/static/utils/performance.js';

createRoot(document.getElementById('root')).render(<App />);
