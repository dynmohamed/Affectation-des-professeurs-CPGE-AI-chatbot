document.addEventListener("DOMContentLoaded", () => {
    const chatForm = document.getElementById("chat-form");
    const userInput = document.getElementById("user-input");
    const chatBox = document.getElementById("chat-box");

    // Gérer l'envoi avec la touche Entrée (et Shift+Entrée pour nouvelle ligne)
    userInput.addEventListener('input', () => {
        userInput.style.height = 'auto';
        userInput.style.height = (userInput.scrollHeight) + 'px';
    });

    chatForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const userMessage = userInput.value.trim();

        if (userMessage === "") return;

        // Affiche le message de l'utilisateur
        appendMessage(userMessage, "user");
        userInput.value = "";
        userInput.style.height = 'auto'; // Réinitialise la hauteur du champ de saisie

        // Affiche l'indicateur de frappe animé
        const typingIndicator = showTypingIndicator();

        try {
            // Envoie le message au backend
            const response = await fetch("/get", {
                method: "POST",
                body: new URLSearchParams({ msg: userMessage }),
            });

            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }

            const botResponse = await response.text();
            
            // Supprime l'indicateur et affiche la réponse avec un effet de frappe
            typingIndicator.remove();
            typeBotResponse(botResponse);

        } catch (error) {
            console.error("Error fetching bot response:", error);
            typingIndicator.querySelector("p").innerHTML = "Désolé, une erreur est survenue.";
        }
    });

    function appendMessage(content, sender) {
        const messageWrapper = document.createElement("div");
        messageWrapper.classList.add("chat-message", `${sender}-message`);
        
        const messageElement = document.createElement("p");
        // Utilise innerHTML pour permettre le rendu du Markdown
        messageElement.innerHTML = parseSimpleMarkdown(content);
        
        messageWrapper.appendChild(messageElement);
        chatBox.appendChild(messageWrapper);
        chatBox.scrollTop = chatBox.scrollHeight;
        return messageWrapper;
    }

    function showTypingIndicator() {
        const messageWrapper = document.createElement("div");
        messageWrapper.classList.add("chat-message", "bot-message");
        
        const messageElement = document.createElement("p");
        messageElement.classList.add("typing-indicator");
        messageElement.innerHTML = `<span>.</span><span>.</span><span>.</span>`;
        
        messageWrapper.appendChild(messageElement);
        chatBox.appendChild(messageWrapper);
        chatBox.scrollTop = chatBox.scrollHeight;
        return messageWrapper;
    }

    function typeBotResponse(text) {
        const messageWrapper = appendMessage("", "bot");
        const p = messageWrapper.querySelector("p");
        let i = 0;
        const speed = 20; // Vitesse de frappe en millisecondes

        function type() {
            if (i < text.length) {
                p.innerHTML = parseSimpleMarkdown(text.substring(0, i + 1));
                i++;
                chatBox.scrollTop = chatBox.scrollHeight;
                setTimeout(type, speed);
            }
        }
        type();
    }

    function parseSimpleMarkdown(text) {
        // Convertit **gras** en <strong>gras</strong>
        let html = text.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
        // Convertit les listes à puces
        html = html.replace(/^\s*[-*]\s+(.*)/gm, '<li>$1</li>');
        // Encadre les listes dans <ul>
        if (html.includes('<li>')) {
            html = '<ul>' + html.replace(/<\/li><li>/g, '</li><li>') + '</ul>';
            html = html.replace(/<\/li>\n/g, '</li>').replace(/<ul>\n/g, '<ul>');
        }
        return html;
    }
});