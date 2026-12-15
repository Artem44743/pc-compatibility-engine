const state = { activeId: null, catalog: [], visibleIds: null, selected: {}, user: null, authMode: "login", savedBuilds: [], authVersion: 0 };
const nativeFetch = window.fetch.bind(window);
window.fetch = (url, options = {}) => {
  const token = localStorage.getItem("pc-access-token");
  const headers = new Headers(options.headers || {});
  if (token && String(url).startsWith("/api/")) headers.set("Authorization", `Bearer ${token}`);
  return nativeFetch(url, {...options, headers});
};

const categoryOrder = ["cpu", "motherboard", "memory", "gpu", "psu", "cooler", "storage", "hdd", "case"];
const componentPageId = location.pathname.startsWith("/components/")
  ? decodeURIComponent(location.pathname.slice("/components/".length))
  : null;
const processorPage = location.pathname === "/processors";
const categoryPageId = location.pathname.startsWith("/categories/") ? decodeURIComponent(location.pathname.slice(12)) : (processorPage ? "cpu" : null);
const comparisonSlot = new URLSearchParams(location.search).get("compare");
const builderPage = !componentPageId && !categoryPageId;

function formatPrice(value) {
  return `${new Intl.NumberFormat("ru-RU").format(value)} ₽`;
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function caseImage(component) {
  const image = component.image || "";
  const safe = /^https?:\/\//i.test(image) ? image : "/static/case-photo.png";
  return `<img class="case-photo" src="${escapeHtml(safe)}" alt="Иллюстрация корпуса ПК">`;
}

function cleanDisplayName(name) {
  return String(name).replace(/^Демо[- ]вариант\s+\d+\s*\((.*)\)$/i, "$1").replace(/\s*\([^)]*\)/g, "").trim();
}

const categoryFilters = {
  cpu: [["socket", "Сокет"], ["memory_type", "Память"], ["cores", "Ядра"], ["threads", "Потоки"], ["boost", "Частота, ГГц"]],
  motherboard: [["socket", "Сокет"], ["form_factor", "Форм-фактор"], ["specifications.chipset", "Чипсет"], ["memory_type", "Память"]],
  gpu: [["specifications.vram_gb", "Видеопамять, ГБ"], ["specifications.memory_type", "Тип памяти"], ["vendor", "Производитель"]],
  memory: [["memory_type", "Тип памяти"], ["specifications.capacity_gb", "Объём, ГБ"], ["specifications.speed_mtps", "Частота"]],
  psu: [["wattage", "Мощность, Вт"], ["specifications.efficiency", "Сертификат"], ["specifications.modular", "Модульность"]],
  storage: [["specifications.capacity_gb", "Объём, ГБ"], ["specifications.interface", "Интерфейс"], ["storage_kind", "Тип"]],
  hdd: [["specifications.capacity_gb", "Объём, ГБ"], ["specifications.interface", "Интерфейс"], ["form_factor", "Тип"]],
  case: [["supported_form_factors", "Форм-фактор"], ["max_gpu_length_mm", "Длина видеокарты, мм"], ["max_cooler_height_mm", "Высота кулера, мм"]],
  cooler: [["supported_sockets", "Сокет"], ["height_mm", "Высота, мм"], ["tdp", "Мощность, Вт"]],
};
function filterValue(item, key) {
  if (key === "vendor") return item.name.split(" ")[0];
  return key.split(".").reduce((value, part) => value?.[part], item);
}
function catalogControls(category) {
  const fields = categoryFilters[category] || [];
  return `<div class="catalog-controls"><label>Поиск<input type="search" data-filter="search" placeholder="Название компонента"></label><label>Цена от<input type="number" min="0" data-filter="min" placeholder="0"></label><label>Цена до<input type="number" min="0" data-filter="max" placeholder="Без ограничений"></label><label>Сортировка<select data-filter="sort"><option value="name-asc">Название: А–Я</option><option value="name-desc">Название: Я–А</option><option value="price-asc">Цена: по возрастанию</option><option value="price-desc">Цена: по убыванию</option>${fields.map(([key, label]) => `<option value="${key}-asc">${label}: по возрастанию</option><option value="${key}-desc">${label}: по убыванию</option>`).join("")}</select></label>${fields.map(([key, label]) => `<label>${label}<select data-spec="${key}"><option value="">Все</option></select></label>`).join("")}</div>`;
}

function setupCatalogControls(components, render) {
  const controls = document.querySelector(".catalog-controls");
  controls.querySelectorAll("[data-spec]").forEach(select => {
    const values = new Set();
    components.forEach(item => { const value = filterValue(item, select.dataset.spec); (Array.isArray(value) ? value : [value]).forEach(entry => { if (entry !== null && entry !== undefined && entry !== "") values.add(String(entry)); }); });
    [...values].sort((a, b) => a.localeCompare(b, "ru", {numeric: true})).forEach(value => select.add(new Option(value, value)));
  });
  const apply = () => {
    const query = controls.querySelector('[data-filter="search"]').value.trim().toLocaleLowerCase("ru");
    const min = controls.querySelector('[data-filter="min"]').value;
    const max = controls.querySelector('[data-filter="max"]').value;
    const sort = controls.querySelector('[data-filter="sort"]').value;
    const result = components.filter(item => item.name.toLocaleLowerCase("ru").includes(query) && (min === "" || item.price >= Number(min)) && (max === "" || item.price <= Number(max)) && [...controls.querySelectorAll("[data-spec]")].every(select => { const value = filterValue(item, select.dataset.spec); return !select.value || (Array.isArray(value) ? value.map(String).includes(select.value) : String(value ?? "") === select.value); }));
    const key = sort.slice(0, sort.lastIndexOf("-"));
    result.sort((a, b) => { const left = key === "name" ? a.name : filterValue(a, key); const right = key === "name" ? b.name : filterValue(b, key); if (left == null) return right == null ? 0 : 1; if (right == null) return -1; return String(left).localeCompare(String(right), "ru", {numeric: true}) * (sort.endsWith("desc") ? -1 : 1); });
    render(result);
    document.querySelector(".list-count").textContent = result.length;
  };
  controls.addEventListener("input", apply);
  controls.addEventListener("change", apply);
  apply();
}

function saveSelectionDraft() {
  localStorage.setItem("pc-selection-draft", JSON.stringify(state.selected));
}

function restoreSelectionDraft() {
  try {
    const draft = JSON.parse(localStorage.getItem("pc-selection-draft") || "{}");
    if (draft && typeof draft === "object") state.selected = Object.fromEntries(Object.entries(draft).filter(([, id]) => typeof id === "string" && !id.startsWith("training-") && !id.startsWith("demo-") && !id.startsWith("pcparts-")));
  } catch {
    state.selected = {};
  }
}

function specEntries(component) {
  if (component.category === "cpu") {
    const specs = [
      ["Цена", component.price == null ? null : formatPrice(component.price)],
      ["Сокет", component.socket], ["Тип памяти", component.memory_type],
      ["TDP", component.tdp == null ? null : `${component.tdp} Вт`],
      ["Ядер", component.cores], ["Потоков", component.threads],
      ["Boost", component.boost == null ? null : `${component.boost} ГГц`],
      ["Поддерживаемые чипсеты", component.supported_chipsets?.join(", ")],
      ["Performance tier", component.performance_tier],
    ];
    return specs.map(([label, value]) => ({label, value: value ?? "—"}));
  }
  const labels = {
    price: "Цена",
    socket: "Сокет",
    memory_type: "Тип памяти",
    wattage: "Мощность",
    tdp: "TDP",
    form_factor: "Форм-фактор",
    supported_sockets: "Поддерживаемые сокеты",
    length_mm: "Длина",
    height_mm: "Высота",
    max_gpu_length_mm: "Максимальная длина видеокарты",
    max_cooler_height_mm: "Максимальная высота кулера",
    supported_form_factors: "Поддерживаемые форм-факторы",
    storage_kind: "Тип накопителя",
    m2_slots: "Слоты M.2",
    drive_bays_35: "Отсеки 3.5\"",
    drive_bays_25: "Отсеки 2.5\"",
  };
  const extraLabels = {
    cores: "Ядер",
    threads: "Потоков",
    boost_ghz: "Boost",
    chipset: "Чипсет",
    ram_slots: "Слоты памяти",
    ram_max_gb: "Максимальный объём памяти",
    capacity_gb: "Объём",
    kit: "Комплект",
    speed_mtps: "Скорость памяти",
    cas_latency: "CAS Latency",
    vram_gb: "Видеопамять",
    pcie: "PCIe",
    pcie_gen: "PCIe",
    efficiency: "Сертификация",
    modular: "Модульность",
    pcie_5_connectors: "Разъёмы PCIe 5",
    supported_chipsets: "Поддерживаемые чипсеты",
  };
  const units = { wattage: " Вт", tdp: " Вт", length_mm: " мм", height_mm: " мм", max_gpu_length_mm: " мм", max_cooler_height_mm: " мм" };
  const entries = Object.entries(labels)
    .map(([key, label]) => {
      let value = component[key];
      if (Array.isArray(value)) value = value.join(", ");
      if (value === null || value === undefined || value === "" || (Array.isArray(value) && !value.length)) return null;
      if (key === "price") value = formatPrice(value);
      else if (units[key]) value = `${value}${units[key]}`;
      return { label, value };
    })
    .filter(Boolean);
  const covered = new Set(["id", "vendor", "model", "source", "last_verified", "notes", "use_cases", "socket", "ram_type", "tdp_w", "tgp_w", "wattage_w", "form_factor", "length_mm", "max_gpu_length_mm", "max_cpu_cooler_mm", "supports_form_factors"]);
  for (const [key, rawValue] of Object.entries(component.specifications || {})) {
    if (covered.has(key) || rawValue === null || rawValue === undefined || rawValue === "") continue;
    let value = Array.isArray(rawValue) ? rawValue.join(", ") : rawValue;
    if (key.endsWith("_gb")) value = `${value} ГБ`;
    else if (key === "boost_ghz") value = `${value} ГГц`;
    else if (key === "speed_mtps") value = `${value} MT/s`;
    entries.push({ label: extraLabels[key] || key.replaceAll("_", " "), value });
  }
  return entries;
}

function renderSpecList(component, compact = false) {
  const entries = specEntries(component).filter((entry) => !compact || entry.label !== "Цена");
  return entries.length
    ? `<dl class="spec-list">${entries.map((entry) => `<div><dt>${escapeHtml(entry.label)}</dt><dd>${escapeHtml(entry.value)}</dd></div>`).join("")}</dl>`
    : '<p class="muted">Характеристики пока не указаны.</p>';
}

function renderComponentPage(data) {
  const selected = data.component;
  document.querySelector("#app-main").innerHTML = `
    <section class="component-page-heading">
      <a class="back-link" href="/">← Вернуться к сборке</a>
      <p class="eyebrow">КАТАЛОГ / ${escapeHtml(data.category_name).toUpperCase()}</p>
      <h1>${escapeHtml(selected.name)}</h1>
      <p class="intro-copy">Подробные характеристики выбранного компонента и список моделей этой категории.</p>
    </section>
    <section class="component-page-layout">
      <article class="panel component-detail-card">
        ${selected.category === "case" ? caseImage(selected) : ""}
        <div class="component-detail-top"><span class="component-category">${escapeHtml(data.category_name)}</span><strong>${formatPrice(selected.price)}</strong></div>
        <h2>${escapeHtml(selected.name)}</h2>
        ${renderSpecList(selected)}
      </article>
      <section class="component-list-section" aria-labelledby="component-list-title">
        <div class="panel-heading"><div><p class="section-kicker">КАТАЛОГ КАТЕГОРИИ</p><h2 id="component-list-title">Все компоненты</h2></div><span class="list-count">${data.components.length}</span></div>
        ${catalogControls(selected.category)}<div class="component-cards" id="filtered-cards"></div>
      </section>
    </section>`;
  setupCatalogControls(data.components, components => {
    document.querySelector("#filtered-cards").innerHTML = components.map((component) => `
          <a class="component-card${component.id === selected.id ? " active" : ""}" href="/components/${encodeURIComponent(component.id)}">
            ${component.category === "case" ? caseImage(component) : ""}
            <div class="component-card-heading"><h3>${escapeHtml(component.name)}</h3><strong>${formatPrice(component.price)}</strong></div>
            ${renderSpecList(component, true)}
          </a>`).join("");
  });
}

function renderProcessorPage(data) {
  document.querySelector("#app-main").innerHTML = `
    <section class="processor-page-heading">
      <a class="back-link" href="/">← Вернуться к сборке</a>
      <p class="eyebrow">КАТАЛОГ / КОМПОНЕНТЫ</p>
      <h1>Процессор</h1>
      <p class="intro-copy">Выберите процессор, чтобы добавить его на главную страницу и подобрать совместимые компоненты.</p>
    </section>
    <section class="panel processor-panel">
      <div class="panel-heading"><div><p class="section-kicker">КАТАЛОГ ПРОЦЕССОРОВ</p><h2>Все модели</h2></div><span class="list-count">${data.components.length}</span></div>
      <div class="processor-table-wrap"><table class="processor-table"><thead><tr><th>Модель</th><th>Ядра</th><th>Сокет</th><th>Год выпуска</th><th>Цена</th><th></th></tr></thead><tbody>
        ${data.components.map((component) => `<tr>
          <td><a href="/components/${encodeURIComponent(component.id)}">${escapeHtml(component.name)}</a></td>
          <td>${component.cores ?? "Не указано"}</td>
          <td>${escapeHtml(component.socket || "Не указано")}</td>
          <td>${component.release_year ?? "Не указан"}</td>
          <td>${formatPrice(component.price)}</td>
          <td><button class="primary-button processor-select" type="button" data-select-processor="${escapeHtml(component.id)}">Выбрать</button></td>
        </tr>`).join("")}
      </tbody></table></div>
    </section>`;
}

function renderCategoryPage(category, total = category.components.length, filters = [], current = null) {
  document.querySelector("#app-main").innerHTML = `
    <section class="processor-page-heading"><a class="back-link" href="/">← Вернуться к сборке</a><h1>${escapeHtml(category.name)}</h1></section>
    <section class="panel processor-panel"><div class="panel-heading"><h2>Все модели</h2><span class="list-count">${category.components.length}</span></div>
    <p class="muted">Показано ${category.components.length} из ${total}. ${filters.length ? `Учитывается: ${escapeHtml(filters.join(", "))}.` : "Ограничений по выбранным компонентам нет."}</p>
    ${current ? `<article class="component-card active selected-component" aria-label="Выбранный компонент"><div class="component-card-heading"><strong>${escapeHtml(current.name)}</strong><strong>${formatPrice(current.price)}</strong></div><span class="selected-component-badge">Выбрано</span>${!category.components.some(item => item.id === current.id) ? '<p class="muted">Текущий компонент не проходит фильтр совместимости.</p>' : ""}${current.category === "case" ? caseImage(current) : ""}${renderSpecList(current)}</article>` : ""}
    ${catalogControls(category.id)}<div class="component-cards" id="filtered-cards"></div></section>`;
  setupCatalogControls(category.components.filter(item => item.id !== current?.id), components => {
    document.querySelector("#filtered-cards").innerHTML = components.map(component => `
      <details class="component-card" data-accordion-id="${escapeHtml(component.id)}"><summary class="component-card-heading"><strong>${escapeHtml(component.name)}</strong><strong>${component.price == null ? "—" : formatPrice(component.price)}</strong></summary>
      ${component.category === "case" ? caseImage(component) : ""}${renderSpecList(component)}<button class="primary-button" type="button" data-select-component="${escapeHtml(component.id)}" data-category-id="${escapeHtml(category.id)}">Выбрать</button></details>`).join("");
  });
}

document.addEventListener("toggle", (event) => {
  const card = event.target;
  if (!card.matches?.("details[data-accordion-id]")) return;
  if (card.open) {
    state.activeId = card.dataset.accordionId;
    document.querySelectorAll("details[data-accordion-id][open]").forEach(other => {
      if (other !== card) other.open = false;
    });
  } else if (state.activeId === card.dataset.accordionId) {
    state.activeId = null;
  }
}, true);

function renderCatalog() {
  if (window.renderReactCatalog) {
    window.renderReactCatalog(state.catalog, state.selected);
    return;
  }
  document.querySelector("#catalog").innerHTML = state.catalog.map(category => {
    const board = state.catalog.find(item => item.id === "motherboard")?.components.find(item => item.id === state.selected.motherboard);
    const count = category.id === "memory" ? Math.max(Number.isInteger(board?.specifications?.ram_slots) ? Math.min(16, board.specifications.ram_slots) : 1, ...Object.keys(state.selected).filter(key => /^memory_\d+$/.test(key)).map(key => Number(key.slice(7)) + 1), 1) : 1;
    return Array.from({length: count}, (_, index) => {
      const key = category.id === "memory" && index ? `memory_${index}` : category.id;
      const selected = category.components.find(component => component.id === state.selected[key]);
      const query = category.id === "memory" ? `?slot=${index}` : "";
      const label = category.id === "memory" && count > 1 ? `${category.name} ${index + 1}` : category.name;
      return `<div class="component-field"><span class="field-label"><span>${escapeHtml(label)}</span><small>${escapeHtml(category.id.toUpperCase())}</small></span><div class="slot-wrapper"><a class="slot-link slot-value" href="/categories/${encodeURIComponent(category.id)}${query}">${selected ? escapeHtml(selected.name) + " — " + formatPrice(selected.price) : "Выбрать компонент →"}</a>${selected ? `<button type="button" class="remove-component" data-remove-category="${escapeHtml(key)}" aria-label="Удалить ${escapeHtml(label)}">×</button>` : ""}</div></div>`;
    }).join("");
  }).join("");
}

document.addEventListener("click", async (event) => {
  const button = event.target.closest("[data-remove-category]");
  if (!button) return;
  delete state.selected[button.dataset.removeCategory];
  state.visibleIds = null;
  saveSelectionDraft();
  renderCatalog();
  await updateCheck();
  await refreshCompatibleOptions();
});

async function refreshCompatibleOptions() {
  const response = await fetch("/api/catalog/filter", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ component_ids: Object.values(state.selected) }),
  });
  if (!response.ok) return;
  const data = await response.json();
  state.visibleIds = Object.fromEntries(data.categories.map((category) => [category.id, category.components.map((component) => component.id)]));
  renderCatalog();
}

function renderSelected() {
  const list = document.querySelector("#selected-list");
  const selected = Object.entries(state.selected)
    .map(([key, id]) => state.catalog.find((category) => category.id === (key.startsWith("memory_") ? "memory" : key))?.components.find((component) => component.id === id))
    .filter(Boolean);
  list.innerHTML = selected.length
    ? selected.map((component) => `<li><span>${escapeHtml(component.name)}</span><strong>${formatPrice(component.price)}</strong></li>`).join("")
    : '<li class="muted">Пока ничего не выбрано</li>';
}

async function setupComparison() {
  const categorySelect = document.querySelector("#compare-category");
  const first = document.querySelector("#compare-first");
  const second = document.querySelector("#compare-second");
  const slots = document.querySelector("#compare-slots");
  const submit = document.querySelector("#compare-submit");
  const output = document.querySelector("#compare-result");
  const status = document.querySelector("#compare-status");
  const dialog = document.querySelector("#compare-dialog");
  categorySelect.innerHTML = '<option value="">Выберите категорию</option>' + state.catalog.map(category => `<option value="${escapeHtml(category.id)}">${escapeHtml(category.name)}</option>`).join("");
  let draft = {};
  try { draft = JSON.parse(sessionStorage.getItem("pc-comparison") || "{}"); } catch { draft = {}; }
  function refresh() {
    const category = state.catalog.find(item => item.id === categorySelect.value);
    const left = category?.components.find(item => item.id === draft.first);
    const right = category?.components.find(item => item.id === draft.second);
    slots.hidden = !category;
    first.textContent = left ? `Компонент 1: ${left.name}` : "Компонент 1";
    second.textContent = right ? `Компонент 2: ${right.name}` : "Компонент 2";
    submit.hidden = !left || !right;
    status.textContent = "";
  }
  function showComparison() {
    const candidates = state.catalog.find(category => category.id === categorySelect.value)?.components || [];
    const left = candidates.find(item => item.id === draft.first);
    const right = candidates.find(item => item.id === draft.second);
    if (!left || !right) { output.textContent = ""; return; }
    const l = new Map(specEntries(left).map(entry => [entry.label, entry.value]));
    const r = new Map(specEntries(right).map(entry => [entry.label, entry.value]));
    const keys = [...new Set([...l.keys(), ...r.keys()])];
    const comparison = window.comparePerformance(left, right);
    const sources = [left, right].map(item => item.performance_reference).filter(reference => reference && /^https:\/\/technical\.city\//.test(reference.url || ""));
    const sourceLinks = sources.length === 2 && comparison?.method.includes("Technical City") ? `<small>Источники: ${sources.map(reference => `<a href="${escapeHtml(reference.url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(reference.model)}</a>`).join(" · ")}</small>` : "";
    const performance = comparison ? (comparison.unavailable ? '<tr><th>Оценка производительности</th><td colspan="2">Для одной из моделей пока нет сопоставимых результатов тестов.</td></tr>' : `<tr><th>Разница показателей</th><td colspan="2">${comparison.winner ? `${escapeHtml(comparison.winner === 1 ? left.name : right.name)}: показатель выше на ${comparison.difference} %` : "Показатели равны"}<small>${escapeHtml(comparison.method)}</small>${sourceLinks}</td></tr>`) : "";
    output.innerHTML = `<table class="saved-table"><thead><tr><th>Характеристика</th><th>${escapeHtml(left.name)}</th><th>${escapeHtml(right.name)}</th></tr></thead><tbody>${keys.map(key => `<tr><th>${escapeHtml(key)}</th><td>${escapeHtml(l.get(key) ?? "—")}</td><td>${escapeHtml(r.get(key) ?? "—")}</td></tr>`).join("")}${performance}</tbody></table>`;
    if (!dialog.open) dialog.showModal();
  }
  categorySelect.addEventListener("change", () => { draft = {category: categorySelect.value}; sessionStorage.setItem("pc-comparison", JSON.stringify(draft)); refresh(); });
  first.addEventListener("click", () => { window.location.href = `/categories/${encodeURIComponent(categorySelect.value)}?compare=first`; });
  second.addEventListener("click", () => { window.location.href = `/categories/${encodeURIComponent(categorySelect.value)}?compare=second`; });
  submit.addEventListener("click", showComparison);
  if (state.catalog.some(category => category.id === draft.category)) categorySelect.value = draft.category;
  refresh();
}

function renderResult(result) {
  const badge = document.querySelector("#result-badge");
  const icon = document.querySelector(".result-icon");
  badge.textContent = result.status === "compatible" ? "Совместимо" : result.status === "incompatible" ? "Есть проблемы" : "Не завершено";
  badge.className = `result-badge ${result.status}`;
  icon.textContent = result.status === "compatible" ? "✓" : result.status === "incompatible" ? "!" : "—";
  icon.className = `result-icon ${result.status}`;
  document.querySelector("#result-title-text").textContent = result.title;
  document.querySelector("#result-summary").textContent = result.summary;
  document.querySelector("#total-price").textContent = formatPrice(result.total_price);
  document.querySelector("#estimated-power").textContent = `${new Intl.NumberFormat("ru-RU").format(result.estimated_power)} Вт`;

  const issues = document.querySelector("#issues");
  issues.hidden = !result.issues.length;
  document.querySelector("#issues-list").innerHTML = result.issues.map((issue) => `<li>${escapeHtml(issue)}</li>`).join("");
}

function setAuthMessage(message = "") {
  document.querySelector("#auth-error").textContent = message;
}

function renderAuth() {
  const loggedIn = Boolean(state.user);
  const accountName = loggedIn ? state.user.name : "Гость";
  document.querySelector("#user-status").textContent = accountName;
  document.querySelector("#account-avatar").textContent = loggedIn ? accountName.trim().slice(0, 1).toUpperCase() : "?";
  document.querySelector("#login-button").hidden = loggedIn;
  document.querySelector("#account-wrap").hidden = !loggedIn;
  document.querySelector("#admin-button").hidden = state.user?.role !== "admin";
  if (!loggedIn) {
    document.querySelector("#account-menu").hidden = true;
    document.querySelector("#account-button").setAttribute("aria-expanded", "false");
  }
  const buildName = document.querySelector("#build-name");
  const saveBuildButton = document.querySelector("#save-build-button");
  const savedLoginNote = document.querySelector("#saved-login-note");
  const savedTableWrap = document.querySelector("#saved-table-wrap");
  const savedBuildsBody = document.querySelector("#saved-builds-body");
  if (buildName) buildName.disabled = !loggedIn;
  if (saveBuildButton) saveBuildButton.disabled = !loggedIn;
  if (savedLoginNote) savedLoginNote.hidden = loggedIn;
  if (savedTableWrap) savedTableWrap.hidden = !loggedIn;
  if (!loggedIn && savedBuildsBody) savedBuildsBody.innerHTML = "";
}

function renderAuthMode() {
  const register = state.authMode === "register";
  document.querySelector("#auth-title").textContent = register ? "Создать аккаунт" : "Войти в аккаунт";
  document.querySelector("#auth-submit").textContent = register ? "Зарегистрироваться" : "Войти";
  document.querySelector("#auth-mode-login").classList.toggle("active", !register);
  document.querySelector("#auth-mode-register").classList.toggle("active", register);
  document.querySelector("#name-field").hidden = !register;
  document.querySelector("#name-field input").required = register;
  setAuthMessage();
}

function formatSavedDate(timestamp) {
  return new Intl.DateTimeFormat("ru-RU", { day: "2-digit", month: "2-digit", year: "numeric" }).format(new Date(timestamp * 1000));
}

function renderSavedBuilds() {
  const body = document.querySelector("#saved-builds-body");
  if (!state.savedBuilds.length) {
    body.innerHTML = '<tr><td colspan="4" class="muted">Сохранённых сборок пока нет</td></tr>';
    return;
  }
  body.innerHTML = state.savedBuilds
    .map(
      (build) => `
        <tr>
          <td><strong>${escapeHtml(build.name)}</strong><small>${formatSavedDate(build.created_at)}</small></td>
          <td>${build.items.map((item) => `<div class="saved-component"><span>${escapeHtml(item.id?.startsWith("training-") || item.id?.startsWith("demo-") ? "Компонент больше недоступен" : cleanDisplayName(item.name))}</span><strong>${formatPrice(item.price)}</strong></div>`).join("")}</td>
          <td><strong>${formatPrice(build.total_price)}</strong></td>
          <td><button class="table-action" type="button" data-delete-build="${build.id}">Удалить</button></td>
        </tr>`
    )
    .join("");
}

async function loadSavedBuilds() {
  if (!state.user || !builderPage) return;
  const response = await fetch("/api/saved-builds");
  if (!response.ok) return;
  state.savedBuilds = await response.json();
  renderSavedBuilds();
}

async function loadSession() {
  const requestVersion = state.authVersion;
  const response = await fetch("/api/auth/me");
  const data = await response.json();
  if (requestVersion !== state.authVersion) return;
  state.user = data.user;
  renderAuth();
  if (state.user && builderPage) await loadSavedBuilds();
}

async function updateCheck() {
  renderSelected();
  const response = await fetch("/api/check", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ component_ids: Object.values(state.selected) }),
  });
  if (response.ok) renderResult(await response.json());
}

async function loadCatalog() {
  if (categoryPageId) {
    const response = await fetch("/api/catalog");
    if (!response.ok) throw new Error("Catalog unavailable");
    const data = await response.json();
    const category = data.categories.find(item => item.id === categoryPageId);
    if (!category) throw new Error("Category not found");
    restoreSelectionDraft();
    const filtered = ["first", "second"].includes(comparisonSlot) ? category : await window.filterCompatibleComponents(category.id, state.selected);
    const selected = data.categories.flatMap(item => item.components).filter(item => item.category !== category.id && state.selected[item.category] === item.id);
    const names = {cpu: "процессор", motherboard: "материнская плата", memory: "память", gpu: "видеокарта", psu: "блок питания", cooler: "охлаждение", storage: "SSD", hdd: "HDD", case: "корпус"};
    const slot = Number(new URLSearchParams(location.search).get("slot"));
    const selectionKey = category.id === "memory" && Number.isInteger(slot) && slot > 0 && slot < 16 ? `memory_${slot}` : category.id;
    const current = ["first", "second"].includes(comparisonSlot) ? null : category.components.find(item => item.id === state.selected[selectionKey]);
    renderCategoryPage(filtered, category.components.length, comparisonSlot ? [] : selected.map(item => `${names[item.category]}: ${item.name}${item.socket ? ` (${item.socket})` : ""}`), current);
    return;
  }
  if (componentPageId) {
    const response = await fetch(`/api/components/${encodeURIComponent(componentPageId)}`);
    if (!response.ok) throw new Error("Component not found");
    const data = await response.json();
    restoreSelectionDraft();
    const filtered = await window.filterCompatibleComponents(data.component.category, state.selected);
    data.components = filtered.components;
    renderComponentPage(data);
    return;
  }
  const response = await fetch("/api/catalog");
  const data = await response.json();
  state.catalog = data.categories;
  document.querySelector("#catalog-count").textContent = data.count;
  renderCatalog();
  await setupComparison();
  await updateCheck();
  if (Object.keys(state.selected).length) await refreshCompatibleOptions();
}

if (builderPage) document.querySelector("#reset-button").addEventListener("click", () => {
  state.selected = {};
  state.visibleIds = null;
  saveSelectionDraft();
  renderCatalog();
  updateCheck();
});

document.querySelector("#login-button").addEventListener("click", () => {
  state.authMode = "login";
  renderAuthMode();
  document.querySelector("#auth-dialog").showModal();
});

document.querySelector("#auth-mode-login").addEventListener("click", () => {
  state.authMode = "login";
  renderAuthMode();
});

document.querySelector("#auth-mode-register").addEventListener("click", () => {
  state.authMode = "register";
  renderAuthMode();
});

document.querySelector("#auth-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  state.authVersion += 1;
  const form = new FormData(event.currentTarget);
  const payload = { email: form.get("email"), password: form.get("password") };
  if (state.authMode === "register") payload.name = form.get("name");
  const response = await fetch(`/api/auth/${state.authMode}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await response.json();
  if (!response.ok) {
    setAuthMessage(data.detail || "Не удалось выполнить вход.");
    return;
  }
  localStorage.setItem("pc-access-token", data.access_token);
  window.location.reload();
});

document.querySelector("#logout-button").addEventListener("click", async () => {
  state.authVersion += 1;
  await fetch("/api/auth/logout", { method: "POST" });
  localStorage.removeItem("pc-access-token");
  state.user = null;
  state.savedBuilds = [];
  renderAuth();
});

const adminFields = {
  cpu: [["socket", "Сокет", "text"], ["memory_type", "Тип памяти", "text"], ["cores", "Ядра", "number"], ["specifications.threads", "Потоки", "number"], ["specifications.boost_ghz", "Частота, ГГц", "number"], ["tdp", "TDP, Вт", "number"]],
  motherboard: [["socket", "Сокет", "text"], ["memory_type", "Тип памяти", "text"], ["form_factor", "Форм-фактор", "text"], ["specifications.chipset", "Чипсет", "text"], ["specifications.ram_slots", "Слоты ОЗУ", "number"], ["m2_slots", "Слоты M.2", "number"]],
  memory: [["memory_type", "Тип памяти", "text"], ["specifications.capacity_gb", "Объём, ГБ", "number"], ["specifications.speed_mtps", "Частота, МТ/с", "number"]], gpu: [["tdp", "Потребление, Вт", "number"], ["length_mm", "Длина, мм", "number"], ["specifications.vram_gb", "Видеопамять, ГБ", "number"]],
  psu: [["wattage", "Мощность, Вт", "number"], ["specifications.efficiency", "Сертификат", "text"], ["specifications.modular", "Модульность", "text"]], cooler: [["supported_sockets", "Сокеты через запятую", "text"], ["tdp", "Мощность охлаждения, Вт", "number"], ["height_mm", "Высота, мм", "number"]],
  storage: [["storage_kind", "Тип: M.2 или 2.5", "text"], ["specifications.capacity_gb", "Объём, ГБ", "number"], ["specifications.interface", "Интерфейс", "text"]], hdd: [["form_factor", "Форм-фактор", "text"], ["specifications.capacity_gb", "Объём, ГБ", "number"], ["specifications.interface", "Интерфейс", "text"]],
  case: [["image", "Ссылка на изображение (https://)", "url"], ["supported_form_factors", "Форм-факторы через запятую", "text"], ["max_gpu_length_mm", "Длина видеокарты, мм", "number"], ["max_cooler_height_mm", "Высота кулера, мм", "number"], ["drive_bays_35", "Отсеки 3.5", "number"], ["drive_bays_25", "Отсеки 2.5", "number"], ["m2_slots", "Слоты M.2", "number"]],
};
function renderAdminFields(item = {}) {
  const category = document.querySelector("#admin-category").value;
  const fields = [...(adminFields[category] || [])];
  if (["cpu", "gpu"].includes(category)) fields.push(["specifications.benchmark_name", "Название теста", "text"], ["specifications.benchmark_score", "Результат теста", "number"]);
  document.querySelector("#admin-fields").innerHTML = fields.map(([key, label, type]) => { const value = filterValue(item, key); return `<label>${escapeHtml(label)}<input data-admin-field="${key}" type="${type}" ${type === "number" ? 'min="0" step="any"' : ""} value="${escapeHtml(Array.isArray(value) ? value.join(", ") : value ?? "")}"></label>`; }).join("");
}
document.querySelector("#admin-button").addEventListener("click", async () => {
  const response = await fetch("/api/catalog");
  const data = await response.json();
  state.adminItems = data.categories.flatMap(category => category.components);
  document.querySelector("#admin-component").innerHTML = '<option value="">Новый компонент</option>' + state.adminItems.map(item => `<option value="${escapeHtml(item.id)}">${escapeHtml(item.name)}</option>`).join("");
  document.querySelector("#admin-category").innerHTML = data.categories.map(category => `<option value="${escapeHtml(category.id)}">${escapeHtml(category.name)}</option>`).join("");
  document.querySelector("#admin-name").value = "";
  document.querySelector("#admin-price").value = "";
  renderAdminFields();
  document.querySelector("#admin-dialog").showModal();
});
document.querySelector("#admin-component").addEventListener("change", event => {
  const item = state.adminItems.find(component => component.id === event.target.value);
  document.querySelector("#admin-category").value = item?.category || "cpu";
  document.querySelector("#admin-name").value = item?.name || "";
  document.querySelector("#admin-price").value = item?.price ?? "";
  renderAdminFields(item);
});
document.querySelector("#admin-category").addEventListener("change", () => { const item = state.adminItems.find(component => component.id === document.querySelector("#admin-component").value); renderAdminFields(item?.category === document.querySelector("#admin-category").value ? item : {}); });
document.querySelector("#admin-save").addEventListener("click", async () => {
  const feedback = document.querySelector("#admin-feedback");
  try {
    const existing = state.adminItems.find(component => component.id === document.querySelector("#admin-component").value);
    const name = document.querySelector("#admin-name").value.trim();
    const price = document.querySelector("#admin-price").value;
    const category = document.querySelector("#admin-category").value;
    if (!name || price === "" || Number(price) < 0) throw new Error("Укажите название и цену.");
    const item = {...(existing || {}), id: existing?.id || `custom-${crypto.randomUUID()}`, name, price: Number(price), category};
    item.specifications = {...(item.specifications || {})};
    document.querySelectorAll("[data-admin-field]").forEach(input => { const key = input.dataset.adminField; const value = input.value.trim(); const parsed = key.startsWith("supported_") ? value.split(",").map(part => part.trim()).filter(Boolean) : value === "" ? null : input.type === "number" ? Number(value) : value; if (key.startsWith("specifications.")) item.specifications[key.slice(15)] = parsed; else item[key] = parsed; });
    const response = await fetch(`/api/admin/components/${encodeURIComponent(item.id)}`, {method: "PUT", headers: {"Content-Type": "application/json"}, body: JSON.stringify(item)});
    if (!response.ok) { const error = await response.json(); throw new Error(typeof error.detail === "string" ? error.detail : "Не удалось сохранить. Проверьте данные."); }
    window.location.reload();
  } catch (error) { feedback.textContent = error.message; }
});
document.querySelector("#admin-delete").addEventListener("click", async () => {
  const id = document.querySelector("#admin-component").value;
  if (!id || !window.confirm("Удалить выбранный компонент?")) return;
  const response = await fetch(`/api/admin/components/${encodeURIComponent(id)}`, {method: "DELETE"});
  if (response.ok) window.location.reload();
  else document.querySelector("#admin-feedback").textContent = "Не удалось удалить компонент.";
});

document.querySelector("#account-button").addEventListener("click", () => {
  const menu = document.querySelector("#account-menu");
  menu.hidden = !menu.hidden;
  document.querySelector("#account-button").setAttribute("aria-expanded", String(!menu.hidden));
});

document.addEventListener("click", (event) => {
  const account = document.querySelector("#account-wrap");
  if (!account.contains(event.target)) {
    document.querySelector("#account-menu").hidden = true;
    document.querySelector("#account-button").setAttribute("aria-expanded", "false");
  }
});

if (builderPage) document.querySelector("#save-build-button").addEventListener("click", async () => {
  const nameInput = document.querySelector("#build-name");
  const name = nameInput.value.trim();
  if (!name) {
    document.querySelector("#saved-feedback").textContent = "Введите название сборки.";
    return;
  }
  if (!Object.keys(state.selected).length) {
    document.querySelector("#saved-feedback").textContent = "Сначала выберите компоненты.";
    return;
  }
  const response = await fetch("/api/saved-builds", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name, component_ids: Object.values(state.selected) }),
  });
  const data = await response.json();
  document.querySelector("#saved-feedback").textContent = response.ok ? "Сборка сохранена." : (data.detail || "Не удалось сохранить сборку.");
  if (response.ok) {
    nameInput.value = "";
    await loadSavedBuilds();
  }
});

if (builderPage) document.querySelector("#saved-builds-body").addEventListener("click", async (event) => {
  const button = event.target.closest("[data-delete-build]");
  if (!button) return;
  const response = await fetch(`/api/saved-builds/${button.dataset.deleteBuild}`, { method: "DELETE" });
  if (response.ok) {
    await loadSavedBuilds();
  }
});

renderAuth();
renderAuthMode();
if (builderPage) restoreSelectionDraft();
document.addEventListener("click", (event) => {
  const button = event.target.closest("[data-select-component]");
  if (!button) return;
  if (["first", "second"].includes(comparisonSlot)) {
    let draft = {};
    try { draft = JSON.parse(sessionStorage.getItem("pc-comparison") || "{}"); } catch { draft = {}; }
    if (draft.category !== button.dataset.categoryId) draft = {category: button.dataset.categoryId};
    draft[comparisonSlot] = button.dataset.selectComponent;
    sessionStorage.setItem("pc-comparison", JSON.stringify(draft));
    window.location.href = "/#compare-panel";
    return;
  }
  restoreSelectionDraft();
  const slot = Number(new URLSearchParams(location.search).get("slot"));
  const selectionKey = button.dataset.categoryId === "memory" && Number.isInteger(slot) && slot > 0 && slot < 16 ? `memory_${slot}` : button.dataset.categoryId;
  state.selected[selectionKey] = button.dataset.selectComponent;
  saveSelectionDraft();
  window.location.href = "/";
});
Promise.all([loadCatalog(), loadSession()]).catch(() => {
  const catalog = document.querySelector("#catalog");
  if (catalog) catalog.innerHTML = '<p class="loading error">Не удалось загрузить каталог. Обновите страницу.</p>';
});
