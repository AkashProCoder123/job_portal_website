// Sends every form and action button to the API, with the CSRF token.
const token = document.querySelector('meta[name="csrf-token"]').content;
const flash = document.getElementById("flash");

function show(message, kind) {
  flash.textContent = message;
  flash.className = kind;
  flash.hidden = false;
  flash.scrollIntoView({ block: "nearest" });
}

// Storage can be unavailable (for example in some private windows), so failures are ignored.
function remember(message) {
  try { sessionStorage.setItem("flash", message); } catch (error) { /* optional */ }
}
try {
  const saved = sessionStorage.getItem("flash");
  if (saved) {
    sessionStorage.removeItem("flash");
    show(saved, "ok");
  }
} catch (error) { /* optional */ }

function errorText(data) {
  if (Array.isArray(data.detail)) {
    return data.detail
      .map((item) => `${String(item.loc[item.loc.length - 1]).replaceAll("_", " ")}: ${item.msg}`)
      .join(". ");
  }
  return data.detail || "Something went wrong. Please try again.";
}

async function send(element, body) {
  const headers = { "X-CSRF-Token": token };
  if (body && !(body instanceof FormData)) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(body);
  }
  const buttons = element.matches("form") ? element.querySelectorAll("button") : [element];
  buttons.forEach((button) => { button.disabled = true; });
  try {
    const response = await fetch(element.dataset.api, {
      method: element.dataset.method, headers, body, credentials: "same-origin",
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      show(errorText(data), "bad");
      return;
    }
    if (element.dataset.success) remember(element.dataset.success);
    const next = element.dataset.next || data.redirect;
    if (next) window.location.assign(next);
    else window.location.reload();
  } catch (error) {
    show("The server could not be reached.", "bad");
  } finally {
    buttons.forEach((button) => { button.disabled = false; });
  }
}

document.querySelectorAll("form[data-api]").forEach((form) => {
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    const fields = new FormData(form);
    if (form.hasAttribute("data-upload")) {
      send(form, fields);
      return;
    }
    const body = Object.fromEntries(fields.entries());
    form.querySelectorAll("[data-int]").forEach((input) => { body[input.name] = Number(input.value); });
    send(form, body);
  });
});

document.querySelectorAll("button[data-api]").forEach((button) => {
  button.addEventListener("click", () => {
    if (button.dataset.confirm && !window.confirm(button.dataset.confirm)) return;
    send(button, button.dataset.body ? JSON.parse(button.dataset.body) : null);
  });
});
