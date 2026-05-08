const chatBox = document.getElementById("chat-box");
const form = document.getElementById("chat-form");
const input = document.getElementById("message-input");

function addMessage(text, sender, meta = "") {
    const div = document.createElement("div");
    div.className = `message ${sender}`;
    div.innerHTML = text;

    if (meta) {
        const metaDiv = document.createElement("div");
        metaDiv.className = "meta";
        metaDiv.textContent = meta;
        div.appendChild(metaDiv);
    }

    chatBox.appendChild(div);
    chatBox.scrollTop = chatBox.scrollHeight;
}

function fillQuestion(question) {
    input.value = question;
    input.focus();
}

form.addEventListener("submit", async function (e) {
    e.preventDefault();

    const message = input.value.trim();
    if (!message) return;

    addMessage(message, "user");
    input.value = "";

    addMessage("Analyzing your support question...", "assistant");

    const response = await fetch("/api/chat", {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
        },
        body: JSON.stringify({ message }),
    });

    const data = await response.json();

    const loadingMessages = document.querySelectorAll(".message.assistant");
    loadingMessages[loadingMessages.length - 1].remove();

    addMessage(
        data.response,
        "assistant",
        `Category: ${data.category} | Confidence: ${data.confidence}%`
    );
});
