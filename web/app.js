const form = document.querySelector("#chat-form");
const input = document.querySelector("#message-input");
const sendButton = document.querySelector("#send-button");
const messages = document.querySelector("#messages");
const serviceStatus = document.querySelector("#service-status");
let conversationId = crypto.randomUUID();
let staticMode =
  window.location.hostname.endsWith(".github.io") ||
  new URLSearchParams(window.location.search).get("mode") === "static";

const localResponses = [
  {
    keywords: ["pack", "packing", "luggage", "suitcase"],
    answer: "For most trips, pack weather-appropriate clothes, comfortable shoes, any medicines, chargers, toiletries, and your travel documents. Check the forecast and baggage limits before you leave.",
  },
  {
    keywords: ["budget", "cost", "expensive", "cheap", "money"],
    answer: "Set a daily budget for lodging, food, transport, activities, and extras. Compare prices for your dates, keep a small emergency fund, and check foreign transaction fees if you are traveling abroad.",
  },
  {
    keywords: ["itinerary", "plan", "days", "things to do", "activities"],
    answer: "A balanced itinerary usually has one or two main activities each day, time for meals and travel, and a little flexibility. Tell me your destination, trip length, and interests for a more tailored plan.",
  },
  {
    keywords: ["transport", "transit", "getting around", "train", "bus", "drive"],
    answer: "Compare public transit, walking, and rideshare options for your destination. Check routes, operating hours, and ticket rules before you travel; renting a car may require an international driving permit.",
  },
  {
    keywords: ["visa", "passport", "document", "entry requirement", "travel document"],
    answer: "Entry rules depend on your citizenship and destination. Check the destination government's official immigration site and make sure your passport is valid for the required period.",
  },
  {
    keywords: ["safe", "safety", "emergency"],
    answer: "Review your government's current travel advice, save local emergency numbers, keep copies of important documents, and share your itinerary with someone you trust. For emergencies, contact local authorities.",
  },
  {
    keywords: ["weather", "when should", "best time", "season", "climate"],
    answer: "The best time depends on the destination and what you want to do. Check a current forecast close to departure and look into seasonal closures, local holidays, and peak-season prices.",
  },
  {
    keywords: ["food", "eat", "restaurant", "diet"],
    answer: "Look for well-reviewed local places and check opening hours. If you have allergies or dietary needs, learn how to explain them locally and confirm ingredients with the restaurant.",
  },
];

function getLocalResponse(message) {
  const text = message.toLowerCase().trim();
  if (!text) {
    return "Please type a trip question, or type 'help' to see what I can do.";
  }
  if (/^(help|what can you do|what can you help with)[?.! ]*$/.test(text)) {
    return "Ask me about packing, budgets, itineraries, transport, travel documents, safety, weather, or food. For tailored suggestions, include your destination and trip dates.";
  }

  const words = text.match(/[a-z']+/g) || [];
  const match = localResponses.find(({ keywords }) =>
    keywords.some((keyword) =>
      keyword.includes(" ") ? text.includes(keyword) : words.includes(keyword),
    ),
  );
  if (match) return match.answer;
  if (/\b(hello|hi|hey)\b/.test(text)) {
    return "Hi! I can help with trip planning. Ask about packing, budgeting, itineraries, transport, travel documents, safety, or when to go.";
  }
  return "I can help with packing, budgets, itineraries, transport, travel documents, safety, weather, and food. Try asking about one of those, and include your destination if you have one.";
}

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
    let answer;
    if (staticMode) {
      answer = getLocalResponse(message);
    } else {
      const response = await fetch("api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message, conversation_id: conversationId }),
      });
      const result = await response.json();
      if (!response.ok) {
        throw new Error(result.error || "Something went wrong. Please try again.");
      }
      answer = result.answer;
    }
    typing.remove();
    addMessage(answer, "assistant");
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

if (staticMode) {
  serviceStatus.classList.add("offline");
  serviceStatus.lastChild.textContent = " Static FAQs";
} else {
  fetch("api/status")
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
}
