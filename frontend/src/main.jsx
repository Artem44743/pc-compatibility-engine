import React from 'react';
import { createRoot } from 'react-dom/client';
import ComponentSelector from './ComponentSelector.jsx';
import template from '../../app/templates/index.html?raw';

// The existing interface is mounted as a transitional unit while its screens
// are migrated to React. Load its scripts only after the DOM has been mounted.
const parsed = new DOMParser().parseFromString(template, 'text/html');
parsed.querySelectorAll('script').forEach((script) => script.remove());

function App() {
  return <div dangerouslySetInnerHTML={{ __html: parsed.body.innerHTML }} />;
}

function loadScript(src) {
  return new Promise((resolve, reject) => {
    const script = document.createElement('script');
    script.src = src;
    script.onload = resolve;
    script.onerror = reject;
    document.body.appendChild(script);
  });
}

import { flushSync } from 'react-dom';
flushSync(() => createRoot(document.getElementById('root')).render(<App />));
const selectorRoot = createRoot(document.getElementById('catalog'));
window.renderReactCatalog = (catalog, selected) => {
  selectorRoot.render(<ComponentSelector catalog={catalog} selected={selected} />);
};
loadScript('/static/utils/compatibility.js')
  .then(() => loadScript('/static/utils/performance.js'))
  .then(() => loadScript('/static/app.js'))
  .catch((error) => console.error('Не удалось загрузить интерфейс', error));
