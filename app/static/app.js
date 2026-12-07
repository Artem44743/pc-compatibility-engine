const state = { catalog: [], selected: {} };

const categoryOrder = ["cpu", "motherboard", "memory", "gpu", "psu", "cooler", "storage", "hdd", "case"];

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
      const selected = category.components.find((component) => component.id === selectedId);
      const options = category.components
        .map(
          (component) =>
            `<option value="${escapeHtml(component.name)} — ${formatPrice(component.price)}"></option>`,
        )
        .join("");
      return `
        <label class="component-field">
          <span class="field-label"><span>${escapeHtml(category.name)}</span><small>${category.id.toUpperCase()}</small></span>
          <input type="text" data-category="${category.id}" list="options-${category.id}" placeholder="Не выбрано" aria-label="${escapeHtml(category.name)}" value="${selected ? escapeHtml(`${selected.name} — ${formatPrice(selected.price)}`) : ''}" autocomplete="off">
          <datalist id="options-${category.id}">
            ${options}
          </datalist>
        </label>`;
    })
    .join("");

  root.querySelectorAll("input[data-category]").forEach((input) => {
    input.addEventListener("focus", () => {
      if (state.selected[input.dataset.category]) input.value = "";
    });
    input.addEventListener("blur", () => {
      const category = state.catalog.find((item) => item.id === input.dataset.category);
      const selected = category.components.find((item) => item.id === state.selected[category.id]);
      if (selected && !input.value) input.value = `${selected.name} — ${formatPrice(selected.price)}`;
    });
    input.addEventListener("input", () => {
      const category = state.catalog.find((item) => item.id === input.dataset.category);
      const component = category.components.find((item) => `${item.name} — ${formatPrice(item.price)}` === input.value);
      if (component && state.selected[category.id] === component.id) {
        delete state.selected[category.id];
        input.value = "";
      } else if (component) state.selected[category.id] = component.id;
      else delete state.selected[category.id];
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
