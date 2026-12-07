const state = { catalog: [], selected: {} };

const categoryOrder = ["cpu", "motherboard", "memory", "gpu", "psu", "cooler", "storage", "hdd", "case"];

function formatPrice(value) {
  return `≈ ${new Intl.NumberFormat("ru-RU").format(value)} ₽`;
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
          <input type="search" data-search="${category.id}" placeholder="Поиск по названию" aria-label="Поиск: ${escapeHtml(category.name)}" autocomplete="off">
          <select data-category="${category.id}">
            <option value="">Не выбрано</option>
            ${options}
          </select>
        </label>`;
    })
    .join("");

  root.querySelectorAll("input[data-search]").forEach((input) => {
    input.addEventListener("input", () => {
      const select = root.querySelector(`select[data-category="${input.dataset.search}"]`);
      const query = input.value.trim().toLocaleLowerCase("ru-RU");
      for (const option of select.options) {
        option.hidden = Boolean(option.value) && !option.textContent.toLocaleLowerCase("ru-RU").includes(query);
      }
    });
  });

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

loadCatalog().catch(() => {
  document.querySelector("#catalog").innerHTML = '<p class="loading error">Не удалось загрузить каталог. Обновите страницу.</p>';
});
