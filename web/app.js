const form = document.querySelector("#chat-form");
const input = document.querySelector("#message-input");
const sendButton = document.querySelector("#send-button");
const messages = document.querySelector("#messages");
const serviceStatus = document.querySelector("#service-status");
let conversationId = crypto.randomUUID();

function scrollToLatest() {
  messages.scrollTop = messages.scrollHeight;
}

function addMessage(text, sender, isError = false) {
  const row = document.createElement("article");
  row.className = `message-row ${sender}-row`;

  if (sender === "assistant") {
    const avatar = document.createElement("div");
    avatar.className = "message-avatar";
    avatar.setAttribute("aria-hidden", "true");
    avatar.textContent = "t.";
    row.append(avatar);
  }

  const content = document.createElement("div");
  content.className = "message-content";
  const meta = document.createElement("div");
  meta.className = "message-meta";
  meta.textContent = sender === "user" ? "You" : "Trip Buddy";

  const time = document.createElement("time");
  time.textContent = "just now";
  meta.append(time);

  const bubble = document.createElement("div");
  bubble.className = `bubble ${sender}-bubble${isError ? " error-bubble" : ""}`;
  bubble.textContent = text;
  content.append(meta, bubble);
  row.append(content);
  messages.append(row);
  scrollToLatest();
  return row;
}

function addTypingIndicator() {
  const row = document.createElement("article");
  row.className = "message-row assistant-row";
  row.setAttribute("aria-label", "Trip Buddy is responding");

  const avatar = document.createElement("div");
  avatar.className = "message-avatar";
  avatar.setAttribute("aria-hidden", "true");
  avatar.textContent = "t.";

  const indicator = document.createElement("div");
  indicator.className = "typing-indicator";
  indicator.innerHTML = "<span></span><span></span><span></span>";
  row.append(avatar, indicator);
  messages.append(row);
  scrollToLatest();
  return row;
}

async function sendMessage(message) {
  addMessage(message, "user");
  const typing = addTypingIndicator();
  input.disabled = true;
  sendButton.disabled = true;

  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message, conversation_id: conversationId }),
    });
    const result = await response.json();
    typing.remove();
    if (!response.ok) {
      throw new Error(result.error || "Something went wrong. Please try again.");
    }
    addMessage(result.answer, "assistant");
  } catch (error) {
    typing.remove();
    const messageText = error instanceof TypeError
      ? "I couldn't reach the chat server. Make sure Trip Buddy is running, then try again."
      : error.message;
    addMessage(messageText, "assistant", true);
  } finally {
    input.disabled = false;
    sendButton.disabled = false;
    input.focus();
  }
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  const message = input.value.trim();
  if (!message || sendButton.disabled) return;
  input.value = "";
  sendMessage(message);
});

document.querySelectorAll("[data-prompt]").forEach((button) => {
  button.addEventListener("click", () => {
    input.value = button.dataset.prompt;
    form.requestSubmit();
  });
});

document.querySelector("#new-chat").addEventListener("click", () => {
  conversationId = crypto.randomUUID();
  messages.replaceChildren();
  const divider = document.createElement("div");
  divider.className = "day-divider";
  const label = document.createElement("span");
  label.textContent = "LET'S GET GOING";
  divider.append(label);
  messages.append(divider);
  addMessage(
    "Fresh page, fresh plans. Where are you thinking of going?",
    "assistant",
  );
  input.focus();
});

fetch("/api/status")
  .then((response) => response.json())
  .then(({ gemini_enabled }) => {
    serviceStatus.classList.add(gemini_enabled ? "online" : "offline");
    serviceStatus.lastChild.textContent = gemini_enabled
      ? " Gemini enabled"
      : " Offline answers";
  })
  .catch(() => {
    serviceStatus.classList.add("offline");
    serviceStatus.lastChild.textContent = " Server unavailable";
  });
