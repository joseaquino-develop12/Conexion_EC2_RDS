document.addEventListener("DOMContentLoaded", () => {
  const toggleBtn = document.getElementById("chatbotToggleBtn");
  const closeBtn = document.getElementById("chatbotCloseBtn");
  const chatWindow = document.getElementById("chatbotWindow");
  const chatForm = document.getElementById("chatbotForm");
  const chatInput = document.getElementById("chatbotInput");
  const messagesBox = document.getElementById("chatbotMessages");

  if (!toggleBtn || !chatWindow || !chatForm) return;

  toggleBtn.addEventListener("click", () => {
    chatWindow.classList.toggle("hidden");
  });

  if (closeBtn) {
    closeBtn.addEventListener("click", () => {
      chatWindow.classList.add("hidden");
    });
  }

  chatForm.addEventListener("submit", (e) => {
    e.preventDefault();
    const text = chatInput.value.trim();
    if (!text) return;

    appendMessage(messagesBox, text, "user");
    chatInput.value = "";

    setTimeout(() => {
      const reply = getBotReply(text);
      appendMessage(messagesBox, reply, "bot");
    }, 300);
  });
});

function appendMessage(container, text, sender) {
  const wrapper = document.createElement("div");
  wrapper.className = sender === "user" ? "flex justify-end" : "flex justify-start";

  const bubble = document.createElement("div");
  bubble.className =
    sender === "user"
      ? "px-4 py-2.5 rounded-2xl bg-red-800 text-white text-sm max-w-[82%] leading-relaxed"
      : "px-4 py-2.5 rounded-2xl bg-stone-200 dark:bg-stone-800 text-stone-950 dark:text-white text-sm max-w-[82%] leading-relaxed";
  bubble.textContent = text;

  wrapper.appendChild(bubble);
  container.appendChild(wrapper);
  container.scrollTop = container.scrollHeight;
}

function getBotReply(rawText) {
  const q = rawText.toLowerCase();
  const isEn = (localStorage.getItem("restaurantLang") || "es") === "en";

  if (q.includes("lomo")) {
    return isEn
      ? "Flame-Grilled Lomo Saltado (S/ 54.00) is available all week (Mon-Sun), with chef grill specials Friday to Sunday."
      : "El Lomo Saltado a las Brasas (S/ 54.00) sale todos los días (Lun-Dom), con brasas especiales de viernes a domingo.";
  }
  if (q.includes("ceviche")) {
    return isEn
      ? "Classic Ceviche (S/ 46.00) is prepared fresh Tuesday through Sunday using morning catch."
      : "El Ceviche Clásico (S/ 46.00) se prepara fresco de martes a domingo con pesca del día.";
  }
  if (q.includes("pato") || q.includes("duck")) {
    return isEn
      ? "Northern Duck & Cilantro Rice (S/ 62.00) is served Thursday through Sunday."
      : "El Arroz con Pato a la Norteña (S/ 62.00) sale de jueves a domingo.";
  }
  if (q.includes("postre") || q.includes("suspiro") || q.includes("dessert")) {
    return isEn
      ? "Our Limeño Caramel & Amazonian Cacao (S/ 26.00) is freshly made every day."
      : "Nuestro Suspiro Limeño & Cacao Amazónico (S/ 26.00) está disponible todos los días.";
  }
  if (q.includes("horario") || q.includes("hora") || q.includes("hour") || q.includes("open")) {
    return isEn
      ? "We are open Monday to Sunday from 12:30 PM to 11:00 PM."
      : "Atendemos de lunes a domingo desde las 12:30 p. m. hasta las 11:00 p. m.";
  }
  if (q.includes("reserva") || q.includes("pedido") || q.includes("order") || q.includes("book")) {
    return isEn
      ? "You can book a table in 'Contact Us' or request dish portions in 'Order Dish'."
      : "Puedes reservar mesa en 'Contáctanos' o solicitar porciones en la sección 'Pedir Plato'.";
  }

  return isEn
    ? "I can help you with dish availability, prices, pairings, or reservations. Which dish would you like to know about?"
    : "Puedo ayudarte con disponibilidad de platos, precios, maridajes o reservas. ¿Sobre qué plato te gustaría consultar?";
}
