const state = { catalog: [], selected: {}, savedBuild: null };

const categoryOrder = ["cpu", "motherboard", "memory", "gpu", "psu"];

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

function renderCatalog() {
  const root = document.querySelector("#catalog");
  root.innerHTML = state.catalog
    .map((category) => {
      const selectedId = state.selected[category.id] || "";
      const options = category.components
        .map(
          (component) =>
            `<option value="${escapeHtml(component.id)}" ${component.id === selectedId ? "selected" : ""}>${escapeHtml(component.name)} — ${formatPrice(component.price)}</option>`,
        )
        .join("");
      return `
        <label class="component-field">
          <span class="field-label"><span>${escapeHtml(category.name)}</span><small>${category.id.toUpperCase()}</small></span>
          <select data-category="${category.id}">
            <option value="">Не выбрано</option>
            ${options}
          </select>
        </label>`;
    })
    .join("");

  root.querySelectorAll("select").forEach((select) => {
    select.addEventListener("change", () => {
      if (select.value) state.selected[select.dataset.category] = select.value;
      else delete state.selected[select.dataset.category];
      updateCheck();
    });
  });
}

function renderSelected() {
  const list = document.querySelector("#selected-list");
  const selected = categoryOrder
    .map((categoryId) => state.catalog.find((category) => category.id === categoryId)?.components.find((component) => component.id === state.selected[categoryId]))
    .filter(Boolean);
  list.innerHTML = selected.length
    ? selected.map((component) => `<li><span>${escapeHtml(component.name)}</span><strong>${formatPrice(component.price)}</strong></li>`).join("")
    : '<li class="muted">Пока ничего не выбрано</li>';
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

function selectedIds(selection = state.selected) {
  return Object.values(selection);
}

function isComplete(selection) {
  return categoryOrder.every((category) => selection[category]);
}

function setBuildStatus(message, kind = "") {
  const status = document.querySelector("#build-status");
  status.textContent = message;
  status.className = `build-status ${kind}`;
}

function formatDelta(value) {
  if (value === 0) return "Без изменений";
  return `${value > 0 ? "+" : "−"}${formatPrice(Math.abs(value))}`;
}

function renderComparison(comparison) {
  const first = comparison.first;
  const second = comparison.second;
  const panel = document.querySelector("#comparison-panel");
  panel.hidden = false;
  const badge = document.querySelector("#comparison-badge");
  badge.textContent = second.status === "compatible" ? "B совместима" : "B требует проверки";
  badge.className = `result-badge ${second.status}`;

  [
    ["a", first],
    ["b", second],
  ].forEach(([key, result]) => {
    const status = result.status === "compatible" ? "Совместимо" : result.status === "incompatible" ? "Есть проблемы" : "Не завершено";
    document.querySelector(`#build-${key}-status`).textContent = status;
    document.querySelector(`#build-${key}-summary`).textContent = result.summary;
    document.querySelector(`#build-${key}-price`).textContent = formatPrice(result.total_price);
    document.querySelector(`#build-${key}-power`).textContent = `${new Intl.NumberFormat("ru-RU").format(result.estimated_power)} Вт`;
    document.querySelector(`#build-${key}-card`).className = `build-card ${result.status}`;
  });

  document.querySelector("#comparison-rows").innerHTML = comparison.rows
    .map((row) => `
      <tr>
        <th>${escapeHtml(row.category_name)}</th>
        <td>${escapeHtml(row.first_name)}</td>
        <td>${escapeHtml(row.second_name)}</td>
        <td class="delta ${row.price_delta > 0 ? "positive" : row.price_delta < 0 ? "negative" : ""}">${formatDelta(row.price_delta)}</td>
      </tr>`)
    .join("");
  panel.scrollIntoView({ behavior: "smooth", block: "start" });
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

async function compareBuilds() {
  if (!state.savedBuild || !isComplete(state.selected)) {
    setBuildStatus("Сначала сохраните сборку A и полностью соберите вариант B.", "error");
    return;
  }
  const response = await fetch("/api/compare", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      first: { component_ids: selectedIds(state.savedBuild) },
      second: { component_ids: selectedIds(state.selected) },
    }),
  });
  if (response.ok) {
    renderComparison(await response.json());
    setBuildStatus("Сравнение обновлено: сохранённая сборка A сопоставлена с текущей сборкой B.", "success");
  }
}

async function loadCatalog() {
  const response = await fetch("/api/catalog");
  const data = await response.json();
  state.catalog = data.categories;
  document.querySelector("#catalog-count").textContent = data.count;
  renderCatalog();
  await updateCheck();
}

document.querySelector("#reset-button").addEventListener("click", () => {
  state.selected = {};
  renderCatalog();
  updateCheck();
});

document.querySelector("#save-build-button").addEventListener("click", () => {
  if (!isComplete(state.selected)) {
    setBuildStatus("Чтобы сохранить сборку A, выберите все пять категорий.", "error");
    return;
  }
  state.savedBuild = { ...state.selected };
  document.querySelector("#compare-button").disabled = false;
  document.querySelector("#save-build-button").textContent = "Обновить сборку A";
  setBuildStatus("Сборка A сохранена. Теперь измените компоненты и получите вариант B.", "success");
});

document.querySelector("#compare-button").addEventListener("click", compareBuilds);

loadCatalog().catch(() => {
  document.querySelector("#catalog").innerHTML = '<p class="loading error">Не удалось загрузить каталог. Обновите страницу.</p>';
});
