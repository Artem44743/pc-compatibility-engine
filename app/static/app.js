const state = { catalog: [], visibleIds: null, selected: {}, user: null, authMode: "login", savedBuilds: [], authVersion: 0 };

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
      let components = state.visibleIds?.[category.id]
        ? category.components.filter((component) => state.visibleIds[category.id].includes(component.id))
        : category.components;
      if (selected && !components.some((component) => component.id === selected.id)) components = [selected, ...components];
      const options = components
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
    input.addEventListener("input", async () => {
      const category = state.catalog.find((item) => item.id === input.dataset.category);
      const component = category.components.find((item) => `${item.name} — ${formatPrice(item.price)}` === input.value);
      if (component && state.selected[category.id] === component.id) {
        delete state.selected[category.id];
        input.value = "";
      } else if (component) state.selected[category.id] = component.id;
      else delete state.selected[category.id];
      await updateCheck();
      if (component) await refreshCompatibleOptions();
    });
  });
}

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
  if (!loggedIn) {
    document.querySelector("#account-menu").hidden = true;
    document.querySelector("#account-button").setAttribute("aria-expanded", "false");
  }
  document.querySelector("#build-name").disabled = !loggedIn;
  document.querySelector("#save-build-button").disabled = !loggedIn;
  document.querySelector("#saved-login-note").hidden = loggedIn;
  document.querySelector("#saved-table-wrap").hidden = !loggedIn;
  if (!loggedIn) document.querySelector("#saved-builds-body").innerHTML = "";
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
          <td>${build.items.map((item) => `<div class="saved-component"><span>${escapeHtml(item.name)}</span><strong>${formatPrice(item.price)}</strong></div>`).join("")}</td>
          <td><strong>${formatPrice(build.total_price)}</strong></td>
          <td><button class="table-action" type="button" data-delete-build="${build.id}">Удалить</button></td>
        </tr>`
    )
    .join("");
}

async function loadSavedBuilds() {
  if (!state.user) return;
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
  if (state.user) await loadSavedBuilds();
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
  state.visibleIds = null;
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
  state.user = data;
  state.savedBuilds = [];
  document.querySelector("#auth-dialog").close();
  event.currentTarget.reset();
  renderAuth();
  await loadSavedBuilds();
});

document.querySelector("#logout-button").addEventListener("click", async () => {
  state.authVersion += 1;
  await fetch("/api/auth/logout", { method: "POST" });
  state.user = null;
  state.savedBuilds = [];
  renderAuth();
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

document.querySelector("#save-build-button").addEventListener("click", async () => {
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

document.querySelector("#saved-builds-body").addEventListener("click", async (event) => {
  const button = event.target.closest("[data-delete-build]");
  if (!button) return;
  const response = await fetch(`/api/saved-builds/${button.dataset.deleteBuild}`, { method: "DELETE" });
  if (response.ok) {
    await loadSavedBuilds();
  }
});

renderAuth();
renderAuthMode();
Promise.all([loadCatalog(), loadSession()]).catch(() => {
  document.querySelector("#catalog").innerHTML = '<p class="loading error">Не удалось загрузить каталог. Обновите страницу.</p>';
});
