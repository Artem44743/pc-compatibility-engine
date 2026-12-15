import React from 'react';

const price = value => new Intl.NumberFormat('ru-RU').format(value) + ' ₽';

export default function ComponentSelector({ catalog, selected }) {
  const board = catalog.find(item => item.id === 'motherboard')?.components.find(item => item.id === selected.motherboard);
  return catalog.flatMap(category => {
    const savedSlots = Object.keys(selected).filter(key => /^memory_\d+$/.test(key)).map(key => Number(key.slice(7)) + 1);
    const count = category.id === 'memory' ? Math.max(Number.isInteger(board?.specifications?.ram_slots) ? Math.min(16, board.specifications.ram_slots) : 1, ...savedSlots, 1) : 1;
    return Array.from({ length: count }, (_, index) => {
      const key = category.id === 'memory' && index ? `memory_${index}` : category.id;
      const item = category.components.find(component => component.id === selected[key]);
      const label = category.id === 'memory' && count > 1 ? `${category.name} ${index + 1}` : category.name;
      const query = category.id === 'memory' ? `?slot=${index}` : '';
      return <div className="component-field" key={key}>
        <span className="field-label"><span>{label}</span><small>{category.id.toUpperCase()}</small></span>
        <div className="slot-wrapper">
          <a className="slot-link slot-value" href={`/categories/${encodeURIComponent(category.id)}${query}`}>{item ? `${item.name} — ${price(item.price)}` : 'Выбрать компонент →'}</a>
          {item && <button type="button" className="remove-component" data-remove-category={key} aria-label={`Удалить ${label}`}>×</button>}
        </div>
      </div>;
    });
  });
}
