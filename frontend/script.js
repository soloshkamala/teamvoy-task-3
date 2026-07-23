document.addEventListener("DOMContentLoaded", () => {
    const chatForm = document.getElementById("chat-form");
    const userInput = document.getElementById("user-input");
    const chatBox = document.getElementById("chat-box");
    const sendBtn = document.getElementById("send-btn");

    chatForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const message = userInput.value.trim();
        if (!message) return;

        appendMessage(message, "user-message");
        userInput.value = "";
        toggleInputState(true);

        const loadingDiv = appendMessage("Асистент думає...", "agent-message");

        try {
            const response = await fetch("/agent/chat", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({ message: message })
            });

            const data = await response.json();

            if (response.ok && data.response) {
                loadingDiv.textContent = data.response;
            } else {
                loadingDiv.textContent = "Помилка: " + (data.error || "Невідома помилка сервера");
            }
        } catch (error) {
            loadingDiv.textContent = "Помилка з'єднання із сервером.";
            console.error("Fetch Error:", error);
        } finally {
            toggleInputState(false);
            scrollToBottom();
        }
    });

    function appendMessage(text, className) {
        const messageDiv = document.createElement("div");
        messageDiv.classList.add("message", className);
        messageDiv.textContent = text;
        chatBox.appendChild(messageDiv);
        scrollToBottom();
        return messageDiv;
    }

    function toggleInputState(disabled) {
        userInput.disabled = disabled;
        sendBtn.disabled = disabled;
        if (!disabled) userInput.focus();
    }

    function scrollToBottom() {
        chatBox.scrollTop = chatBox.scrollHeight;
    }
});