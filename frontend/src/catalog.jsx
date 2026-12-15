import React, { useMemo, useState } from 'react';

export const price = n => new Intl.NumberFormat('ru-RU').format(n ?? 0) + ' ₽';
export const fields = {
  cpu: [['socket','Сокет'],['memory_type','Память'],['cores','Ядра'],['threads','Потоки'],['boost','Частота']],
  motherboard: [['socket','Сокет'],['form_factor','Форм-фактор'],['specifications.chipset','Чипсет'],['memory_type','Память']],
  gpu: [['specifications.vram_gb','Видеопамять'],['specifications.memory_type','Тип памяти'],['vendor','Производитель']],
  memory: [['memory_type','Тип памяти'],['specifications.capacity_gb','Объём'],['specifications.speed_mtps','Частота']],
  psu: [['wattage','Мощность'],['specifications.efficiency','Сертификат'],['specifications.modular','Модульность']],
  storage: [['specifications.capacity_gb','Объём'],['specifications.interface','Интерфейс'],['storage_kind','Тип']],
  hdd: [['specifications.capacity_gb','Объём'],['specifications.interface','Интерфейс'],['form_factor','Тип']],
  case: [['supported_form_factors','Форм-фактор'],['max_gpu_length_mm','Длина видеокарты'],['max_cooler_height_mm','Высота кулера']],
  cooler: [['supported_sockets','Сокет'],['height_mm','Высота'],['tdp','Мощность']],
};
export function value(item, key) {
  if (key === 'vendor') return item.name.split(' ')[0];
  return key.split('.').reduce((v, k) => v?.[k], item);
}
const labels = {price:'Цена', socket:'Сокет', memory_type:'Тип памяти', tdp:'TDP, Вт', wattage:'Мощность, Вт', cores:'Ядра', threads:'Потоки', boost:'Частота, ГГц', form_factor:'Форм-фактор', length_mm:'Длина, мм', height_mm:'Высота, мм', supported_sockets:'Сокеты', supported_form_factors:'Форм-факторы', max_gpu_length_mm:'Максимальная длина видеокарты, мм', max_cooler_height_mm:'Максимальная высота кулера, мм', storage_kind:'Тип накопителя', m2_slots:'Слоты M.2', drive_bays_35:'Отсеки 3.5', drive_bays_25:'Отсеки 2.5', capacity_gb:'Объём, ГБ', vram_gb:'Видеопамять, ГБ', speed_mtps:'Частота, МТ/с', ram_slots:'Слоты ОЗУ', chipset:'Чипсет', interface:'Интерфейс', efficiency:'Сертификат', modular:'Модульность', boost_ghz:'Частота, ГГц', release_year:'Год выпуска'};
export function specs(item) {
  const result = {};
  for (const [k, label] of Object.entries(labels)) {
    const v = item[k] ?? item.specifications?.[k];
    if (v !== null && v !== undefined && v !== '' && (!Array.isArray(v) || v.length)) result[label] = k === 'price' ? price(v) : Array.isArray(v) ? v.join(', ') : String(v);
  }
  for (const [k,v] of Object.entries(item.specifications || {})) if (!(k in labels) && v != null && v !== '') result[k.replaceAll('_',' ')] = Array.isArray(v) ? v.join(', ') : String(v);
  return result;
}
export function Specs({item}) { return <dl className="spec-list">{Object.entries(specs(item)).map(([key,v]) => <div key={key}><dt>{key}</dt><dd>{v}</dd></div>)}</dl>; }
export function Picture({item}) { return item.category === 'case' && <img className="case-photo" src={/^https?:\/\//i.test(item.image || '') ? item.image : '/static/case-photo.png'} alt="Корпус ПК" />; }
export function CatalogPage({category, items, current, select}) {
  const [search,setSearch] = useState(''), [min,setMin] = useState(''), [max,setMax] = useState(''), [sort,setSort] = useState('name-asc'), [filters,setFilters] = useState({});
  const [open,setOpen] = useState(null);
  const available = useMemo(() => items.filter(item => item.id !== current?.id), [items,current]);
  const result = useMemo(() => available.filter(item => item.name.toLocaleLowerCase('ru').includes(search.toLocaleLowerCase('ru')) && (min === '' || item.price >= Number(min)) && (max === '' || item.price <= Number(max)) && Object.entries(filters).every(([key, wanted]) => !wanted || (Array.isArray(value(item,key)) ? value(item,key).map(String).includes(wanted) : String(value(item,key) ?? '') === wanted))).sort((a,b) => {
    const key=sort.slice(0,sort.lastIndexOf('-')), left=key === 'name' ? a.name : value(a,key), right=key === 'name' ? b.name : value(b,key);
    if (left == null) return right == null ? 0 : 1; if (right == null) return -1;
    return String(left).localeCompare(String(right),'ru',{numeric:true}) * (sort.endsWith('-desc') ? -1 : 1);
  }),[available,search,min,max,sort,filters]);
  return <><section className="processor-page-heading"><a className="back-link" href="/">← Вернуться к сборке</a><h1>{category.name}</h1></section><section className="panel processor-panel"><div className="panel-heading"><h2>Все модели</h2><span className="list-count">{result.length}</span></div>
    {current && <article className="component-card active selected-component"><div className="component-card-heading"><strong>{current.name}</strong><strong>{price(current.price)}</strong></div><span className="selected-component-badge">Выбрано</span><Picture item={current}/><Specs item={current}/></article>}
    <div className="catalog-controls"><label>Поиск<input type="search" value={search} onChange={e=>setSearch(e.target.value)} /></label><label>Цена от<input type="number" min="0" value={min} onChange={e=>setMin(e.target.value)} /></label><label>Цена до<input type="number" min="0" value={max} onChange={e=>setMax(e.target.value)} /></label><label>Сортировка<select value={sort} onChange={e=>setSort(e.target.value)}><option value="name-asc">Название: А–Я</option><option value="name-desc">Название: Я–А</option><option value="price-asc">Цена: по возрастанию</option><option value="price-desc">Цена: по убыванию</option>{(fields[category.id]||[]).flatMap(([key,label])=>[<option key={key+'a'} value={key+'-asc'}>{label}: по возрастанию</option>,<option key={key+'d'} value={key+'-desc'}>{label}: по убыванию</option>])}</select></label>
    {(fields[category.id]||[]).map(([key,label]) => { const choices = [...new Set(available.flatMap(item => { const v=value(item,key); return Array.isArray(v) ? v : v == null ? [] : [v]; }).map(String))].sort((a,b)=>a.localeCompare(b,'ru',{numeric:true})); return <label key={key}>{label}<select value={filters[key]||''} onChange={e=>setFilters({...filters,[key]:e.target.value})}><option value="">Все</option>{choices.map(v=><option key={v}>{v}</option>)}</select></label>; })}</div>
    <div className="component-cards">{result.map(item => <details className="component-card" key={item.id} open={open===item.id} onToggle={e=>{if(e.currentTarget.open && open!==item.id)setOpen(item.id);}}><summary className="component-card-heading"><strong>{item.name}</strong><strong>{price(item.price)}</strong></summary><Picture item={item}/><Specs item={item}/><button className="primary-button" onClick={()=>select(item)}>Выбрать</button></details>)}</div></section></>;
}
