const AUTH_URL = `${location.protocol}//${location.hostname}:8006`;

const authView = document.getElementById("auth-view");
const authForm = document.getElementById("auth-form");
const email = document.getElementById("email");
const password = document.getElementById("password");
const registerButton = document.getElementById("register-button");
const authStatus = document.getElementById("auth-status");
const logoutButton = document.getElementById("logout-button");

const chatView = document.getElementById("chat-view");
const newChatButton = document.getElementById("new-chat-button");
const conversations = document.getElementById("conversations");
const messages = document.getElementById("messages");
const form = document.getElementById("ask-form");
const button = document.getElementById("ask-button");
const input = document.getElementById("question");
const status = document.getElementById("status");

const ERRORS = {
  404: "That conversation no longer exists.",
  502: "The language model is unavailable.",
  503: "The service is unavailable right now, please try again later.",
};

function waitTime(seconds) {
  if (seconds <= 60) return `${seconds} seconds`;
  if (seconds <= 3600) return `${Math.ceil(seconds / 60)} minutes`;
  return `${Math.ceil(seconds / 3600)} hours`;
}

function chatError(response) {
  const seconds = response.headers.get("Retry-After");
  if (response.status === 429) {
    return `You're sending messages too fast, try again in ${seconds || "a few"} seconds.`;
  }
  // a 503 without Retry-After means search is down, not that the budget is used up
  if (response.status === 503 && seconds) {
    return `The assistant has reached its usage limit, try again in ${waitTime(seconds)}.`;
  }
  return ERRORS[response.status] || `Error ${response.status}`;
}

// the access token lives only in this variable, never in localStorage
let accessToken = null;
let conversationId = null;
let refreshing = null;

function authPost(path, body) {
  return fetch(AUTH_URL + path, {
    method: "POST",
    credentials: "include",             // sends and receives the refresh cookie
    headers: { "Content-Type": "application/json" },
    body: body ? JSON.stringify(body) : undefined,
  });
}

// returns the status, so a wrong password (401) can be told apart from an outage
async function login(emailValue, passwordValue) {
  const response = await authPost("/auth/login", { email: emailValue, password: passwordValue });
  if (response.ok) accessToken = (await response.json()).access_token;
  return response.status;
}

// all tabs share the cookie, so they take turns using it
// (navigator.locks only exists on localhost or https)
function withCookieLock(task) {
  return navigator.locks ? navigator.locks.request("auth-cookie", task) : task();
}

// one refresh at a time: a second call would reuse the old cookie and log the user out
function refresh() {
  if (!refreshing) {
    refreshing = withCookieLock(() => authPost("/auth/refresh"))
      .then(async (response) => {
        if (!response.ok) return false;
        accessToken = (await response.json()).access_token;
        return true;
      })
      .catch(() => false)
      .finally(() => { refreshing = null; });
  }
  return refreshing;
}

async function chatFetch(path, options = {}) {
  const send = () => fetch(path, {
    ...options,
    headers: { ...options.headers, Authorization: `Bearer ${accessToken}` },
  });

  let response = await send();
  if (response.status === 401 && await refresh()) {
    response = await send();
  }
  if (response.status === 401) {
    showLogin("Your session has ended. Please log in again.");
    throw new Error("session ended");
  }
  return response;
}

// "session ended" already showed the login page; anything else means chat is unreachable
function showFailure(err) {
  if (err.message !== "session ended") status.textContent = "The chat service is unavailable.";
}

function showLogin(message = "") {
  accessToken = null;
  conversationId = null;
  messages.replaceChildren();
  conversations.replaceChildren();
  status.textContent = "";
  authStatus.textContent = message;
  chatView.hidden = true;
  logoutButton.hidden = true;
  authView.hidden = false;
}

function showChat() {
  password.value = "";
  authStatus.textContent = "";
  authView.hidden = true;
  chatView.hidden = false;
  logoutButton.hidden = false;
  newChat();
  loadConversations();
}

function addMessage(role, content, citations = []) {
  const item = document.createElement("li");
  item.className = role;

  const text = document.createElement("p");
  text.textContent = content;
  item.append(text);

  if (citations.length) {
    const sources = document.createElement("ol");
    for (const c of citations) {
      const link = document.createElement("a");
      link.href = `${c.url}#page=${c.page}`;
      link.target = "_blank";
      link.rel = "noopener";
      link.textContent = `${c.title}, PDF page ${c.page}`;
      const source = document.createElement("li");
      source.append(link);
      sources.append(source);
    }
    item.append(sources);
  }

  messages.append(item);
}

async function loadConversations() {
  let data;
  try {
    const response = await chatFetch("/conversations");
    if (!response.ok) return;
    data = await response.json();
  } catch (err) {
    showFailure(err);
    return;
  }

  conversations.replaceChildren();
  for (const c of data.conversations) {
    const open = document.createElement("button");
    open.className = "open";
    open.textContent = c.title;
    open.addEventListener("click", () => openConversation(c.id));

    const remove = document.createElement("button");
    remove.className = "delete";
    remove.textContent = "Delete";
    remove.addEventListener("click", () => deleteConversation(c.id));

    const item = document.createElement("li");
    if (c.id === conversationId) item.className = "active";
    item.append(open, remove);
    conversations.append(item);
  }
}

async function openConversation(id) {
  let data;
  try {
    const response = await chatFetch(`/conversations/${id}/messages`);
    if (!response.ok) {
      status.textContent = ERRORS[response.status] || `Error ${response.status}`;
      return;
    }
    data = await response.json();
  } catch (err) {
    showFailure(err);
    return;
  }

  conversationId = id;
  messages.replaceChildren();
  status.textContent = "";
  for (const m of data.messages) {
    addMessage(m.role, m.content, m.citations);
  }
  loadConversations();
}

async function deleteConversation(id) {
  try {
    const response = await chatFetch(`/conversations/${id}`, { method: "DELETE" });
    if (!response.ok && response.status !== 404) {
      status.textContent = `Error ${response.status}`;
      return;
    }
  } catch (err) {
    showFailure(err);
    return;
  }
  if (id === conversationId) newChat();
  loadConversations();
}

function newChat() {
  conversationId = null;
  messages.replaceChildren();
  status.textContent = "";
  input.focus();
}

authForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  authStatus.textContent = "Logging in...";
  try {
    const result = await login(email.value, password.value);
    if (result === 200) {
      showChat();
    } else if (result === 401) {
      authStatus.textContent = "Wrong email or password.";
    } else {
      authStatus.textContent = "The login service is unavailable.";
    }
  } catch {
    authStatus.textContent = "The login service is unavailable.";
  }
});

registerButton.addEventListener("click", async () => {
  if (!authForm.reportValidity()) return;
  authStatus.textContent = "Creating your account...";
  try {
    const response = await authPost("/auth/register", { email: email.value, password: password.value });
    if (response.status === 409) {
      authStatus.textContent = "That email is already registered. Log in instead.";
    } else if (response.status === 422) {
      authStatus.textContent = "Enter a valid email and a password of at least 8 characters.";
    } else if (!response.ok) {
      authStatus.textContent = `Error ${response.status}`;
    } else if (await login(email.value, password.value) === 200) {
      showChat();
    } else {
      authStatus.textContent = "Account created, please log in.";
    }
  } catch {
    authStatus.textContent = "The login service is unavailable.";
  }
});

logoutButton.addEventListener("click", async () => {
  try {
    await withCookieLock(() => authPost("/auth/logout"));
  } catch {
    // auth unreachable: still log out here, the refresh cookie expires on its own
  } finally {
    showLogin("You have logged out.");
  }
});

newChatButton.addEventListener("click", () => {
  newChat();
  loadConversations();
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();               // stop the page reloading
  const question = input.value.trim();
  if (!question) return;

  button.disabled = true;               // no double clicks: each one would spend LLM quota
  status.textContent = "Searching...";

  try {
    const response = await chatFetch("/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question, conversation_id: conversationId }),
    });
    // the conversation was deleted in another tab, so start a new one
    if (response.status === 404) {
      newChat();
      loadConversations();
    }
    // on an error the question stays in the input box so it can be sent again
    if (!response.ok) throw new Error(chatError(response));

    const data = await response.json();
    status.textContent = "";
    if (input.value.trim() === question) input.value = "";
    addMessage("user", question);
    addMessage("assistant", data.answer, data.citations);

    const isNew = conversationId === null;
    conversationId = data.conversation_id;
    if (isNew) loadConversations();
  } catch (err) {
    if (err.message !== "session ended") status.textContent = err.message;
  } finally {
    button.disabled = false;
  }
});

// the token is gone after a reload, so ask auth for a new one using the cookie
refresh().then((ok) => (ok ? showChat() : showLogin()));
