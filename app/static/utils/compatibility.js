// The API owns compatibility rules so selection and the final check use the same logic.
// TODO: add rules on the server for dependencies whose specifications are unavailable.
window.filterCompatibleComponents = async function (category, selection) {
  const response = await fetch('/api/catalog/filter', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ component_ids: Object.values(selection) }),
  });
  if (!response.ok) throw new Error('Compatibility filter unavailable');
  const data = await response.json();
  return data.categories.find(item => item.id === category);
};
