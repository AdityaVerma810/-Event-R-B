const main = document.getElementById("main");
const message = document.getElementById("message");
let token = localStorage.getItem("token");
let me = null;
let flash = null; // a message to show after moving to another page

// ---------- helpers ----------

// Creates an element. Using text (not innerHTML) keeps user input safe.
function el(tag, props = {}, ...children) {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children);
  return node;
}

function show(text, isError = false) {
  message.textContent = text;
  message.className = isError ? "error" : "";
  message.hidden = !text;
}

// Every request to the backend goes through here
async function api(path, options = {}) {
  const headers = {};
  if (token) headers.Authorization = "Bearer " + token;
  let body = options.form;
  if (options.json) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(options.json);
  }
  const response = await fetch(path, { method: options.method || "GET", headers, body });
  const data = await response.json().catch(() => ({}));
  if (response.ok) return data;
  if (response.status === 401 && token) logout();
  const detail = Array.isArray(data.detail)
    ? data.detail.map(e => `${e.loc.at(-1)}: ${e.msg}`).join(", ")
    : data.detail;
  throw new Error(detail || "Something went wrong");
}

function logout() {
  token = null;
  me = null;
  localStorage.removeItem("token");
}

function goTo(hash, text) {
  flash = text;
  if (location.hash === hash) render();
  else location.hash = hash;
}

// A button that is disabled while its action runs, and shows any error
function button(label, action, className = "") {
  const btn = el("button", { textContent: label, className, type: "button" });
  btn.onclick = async () => {
    btn.disabled = true;
    try { await action(); }
    catch (error) { show(error.message, true); }
    btn.disabled = false;
  };
  return btn;
}

// fields: [name, label, type, extra properties]
function form(fields, submitLabel, onSubmit) {
  const node = el("form");
  for (const [name, label, type, extra] of fields) {
    const input = el(type === "textarea" ? "textarea" : "input", { name, required: true, ...extra });
    if (type !== "textarea") input.type = type;
    node.append(el("label", {}, label, input));
  }
  const submit = el("button", { textContent: submitLabel });
  node.append(submit);
  node.onsubmit = async event => {
    event.preventDefault();
    submit.disabled = true;
    try { await onSubmit(Object.fromEntries(new FormData(node))); }
    catch (error) { show(error.message, true); }
    submit.disabled = false;
  };
  return node;
}

const when = value => new Date(value).toLocaleString([], { dateStyle: "medium", timeStyle: "short" });

function eventCard(event) {
  return el("div", { className: "card" },
    el("h3", { textContent: event.title }),
    el("p", { textContent: `${when(event.starts_at)} at ${event.venue}` }),
    el("p", { textContent: event.is_published ? `Capacity: ${event.capacity}` : "Draft (not published)" }),
    el("a", { href: `#/event/${event.id}`, textContent: "View details" }));
}

// ---------- pages ----------

async function eventsPage(view, page = 1) {
  const data = await api(`/events?page=${page}&size=6`);
  const pages = Math.max(1, Math.ceil(data.total / data.size));
  const previous = button("Previous", () => eventsPage(view, page - 1));
  const next = button("Next", () => eventsPage(view, page + 1));
  previous.hidden = page <= 1;
  next.hidden = page >= pages;
  view.replaceChildren(
    el("h1", { textContent: "Upcoming events" }),
    data.items.length ? el("div", { className: "grid" }, ...data.items.map(eventCard))
                      : el("p", { textContent: "No events yet." }),
    el("div", { className: "pager" }, previous, el("span", { textContent: `Page ${page} of ${pages}` }), next));
}

async function eventPage(view, id) {
  const event = await api(`/events/${id}`);
  const { available } = await api(`/events/${id}/availability`);
  view.replaceChildren(
    el("h1", { textContent: event.title }),
    el("p", { textContent: event.description }),
    el("p", { textContent: `When: ${when(event.starts_at)}` }),
    el("p", { textContent: `Venue: ${event.venue}` }),
    el("p", { textContent: `Seats left: ${available} of ${event.capacity}` }));

  if (event.is_published) {
    if (!me) view.append(el("a", { href: "#/login", textContent: "Log in to book seats" }));
    else if (available > 0) view.append(form(
      [["seats", "Seats", "number", { min: 1, max: Math.min(10, available), value: 1 }]],
      "Book",
      async data => {
        await api(`/events/${id}/bookings`, { method: "POST", json: { seats: Number(data.seats) } });
        goTo("#/bookings", "Booking confirmed");
      }));
    else view.append(el("p", { textContent: "Sold out" }));
  }

  if (me && me.id === event.created_by) {
    if (!event.is_published) view.append(button("Publish", async () => {
      await api(`/events/${id}/publish`, { method: "PATCH" });
      goTo(`#/event/${id}`, "Event published");
    }));
    const people = await api(`/events/${id}/attendees`);
    view.append(
      el("h2", { textContent: "Attendees" }),
      people.length
        ? el("ul", {}, ...people.map(p => el("li", { textContent: `${p.name} (${p.email}): ${p.seats} seat(s)` })))
        : el("p", { textContent: "No bookings yet." }));
  }
}

async function bookingsPage(view) {
  const bookings = await api("/users/me/bookings");
  const events = await Promise.all(bookings.map(b => api(`/events/${b.event_id}`)));
  const cards = bookings.map((booking, i) => {
    const card = el("div", { className: "card" },
      el("h3", { textContent: events[i].title }),
      el("p", { textContent: when(events[i].starts_at) }),
      el("p", { textContent: `Seats: ${booking.seats} (${booking.status})` }));
    if (booking.status === "confirmed") card.append(button("Cancel booking", async () => {
      await api(`/bookings/${booking.id}/cancel`, { method: "PATCH" });
      goTo("#/bookings", "Booking cancelled");
    }, "danger"));
    return card;
  });
  view.replaceChildren(
    el("h1", { textContent: "My bookings" }),
    cards.length ? el("div", { className: "grid" }, ...cards) : el("p", { textContent: "No bookings yet." }));
}

async function myEventsPage(view) {
  const events = await api("/users/me/events");
  view.replaceChildren(
    el("h1", { textContent: "My events" }),
    events.length ? el("div", { className: "grid" }, ...events.map(eventCard))
                  : el("p", { textContent: "You have not created any events." }));
}

function createPage(view) {
  view.replaceChildren(el("h1", { textContent: "Create event" }), form(
    [["title", "Title", "text", { maxLength: 200 }],
     ["description", "Description", "textarea", { maxLength: 2000 }],
     ["venue", "Venue", "text", { maxLength: 200 }],
     ["starts_at", "Date and time", "datetime-local"],
     ["capacity", "Capacity", "number", { min: 1 }]],
    "Save draft",
    async data => {
      const event = await api("/events", { method: "POST", json: { ...data, capacity: Number(data.capacity) } });
      goTo(`#/event/${event.id}`, "Draft saved. Publish it to make it public.");
    }));
}

async function login(email, password) {
  const data = await api("/auth/login", { method: "POST", form: new URLSearchParams({ username: email, password }) });
  token = data.access_token;
  localStorage.setItem("token", token);
}

function loginPage(view) {
  view.replaceChildren(el("h1", { textContent: "Log in" }), form(
    [["email", "Email", "email"], ["password", "Password", "password"]],
    "Log in",
    async data => {
      await login(data.email, data.password);
      goTo("#/", "Logged in");
    }));
}

function registerPage(view) {
  view.replaceChildren(el("h1", { textContent: "Register" }), form(
    [["name", "Name", "text"], ["email", "Email", "email"],
     ["password", "Password (8 or more characters)", "password", { minLength: 8 }]],
    "Create account",
    async data => {
      await api("/auth/register", { method: "POST", json: data });
      await login(data.email, data.password);
      goTo("#/", "Account created");
    }));
}

// ---------- navigation ----------

function drawNav() {
  const link = (href, text) => el("a", { href, textContent: text });
  const nav = document.getElementById("nav");
  if (me) nav.replaceChildren(
    link("#/", "Events"), link("#/bookings", "My bookings"), link("#/mine", "My events"),
    link("#/create", "Create event"), button("Log out", () => { logout(); goTo("#/", "Logged out"); }));
  else nav.replaceChildren(link("#/", "Events"), link("#/login", "Log in"), link("#/register", "Register"));
}

// Shows the page that matches the address, for example #/event/3
async function render() {
  show(flash);
  flash = null;
  const view = el("div", {}, el("p", { textContent: "Loading..." }));
  main.replaceChildren(view);
  try {
    if (token && !me) me = await api("/auth/me").catch(() => null);
    drawNav();
    const [, page, id] = location.hash.split("/");
    const needsLogin = ["bookings", "mine", "create"].includes(page);
    if (needsLogin && !me) return loginPage(view);
    const pages = { event: eventPage, bookings: bookingsPage, mine: myEventsPage,
                    create: createPage, login: loginPage, register: registerPage };
    if (page === "event") await eventPage(view, id);
    else await (pages[page] || eventsPage)(view);
  } catch (error) {
    view.replaceChildren();
    show(error.message, true);
  }
}

window.addEventListener("hashchange", render);
render();