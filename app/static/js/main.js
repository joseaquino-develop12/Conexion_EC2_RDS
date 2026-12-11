document.addEventListener("DOMContentLoaded", () => {
  initThemeToggle();
  initSidebarToggle();
  initFlashDismiss();
  initHeroSlider();
});

function initThemeToggle() {
  const htmlEl = document.documentElement;
  const toggleBtn = document.getElementById("themeToggleBtn");
  const themeIcon = document.getElementById("themeIcon");
  const themeLabel = document.getElementById("themeLabel");

  const syncThemeUI = () => {
    const isDark = htmlEl.classList.contains("dark");
    const isEn = (localStorage.getItem("restaurantLang") || "es") === "en";
    if (themeIcon) themeIcon.textContent = isDark ? "☀️" : "🌙";
    if (themeLabel) {
      themeLabel.textContent = isDark
        ? (isEn ? "Light" : "Claro")
        : (isEn ? "Dark" : "Oscuro");
    }
  };

  if (localStorage.getItem("restaurantTheme") === "dark") {
    htmlEl.classList.add("dark");
  }
  syncThemeUI();

  if (!toggleBtn) return;

  toggleBtn.addEventListener("click", () => {
    htmlEl.classList.toggle("dark");
    const isDark = htmlEl.classList.contains("dark");
    localStorage.setItem("restaurantTheme", isDark ? "dark" : "light");
    syncThemeUI();
  });
}

function initSidebarToggle() {
  const sidebar = document.getElementById("mobileSidebar");
  const overlay = document.getElementById("sidebarOverlay");
  const openBtn = document.getElementById("openSidebarBtn");
  const closeBtn = document.getElementById("closeSidebarBtn");

  if (!sidebar || !overlay) return;

  const openMenu = () => {
    sidebar.classList.remove("-translate-x-full");
    overlay.classList.remove("hidden");
  };

  const closeMenu = () => {
    sidebar.classList.add("-translate-x-full");
    overlay.classList.add("hidden");
  };

  if (openBtn) openBtn.addEventListener("click", openMenu);
  if (closeBtn) closeBtn.addEventListener("click", closeMenu);
  overlay.addEventListener("click", closeMenu);
}

function initFlashDismiss() {
  const closeButtons = document.querySelectorAll("[data-dismiss-flash]");
  closeButtons.forEach((btn) => {
    btn.addEventListener("click", () => {
      const alertBox = btn.closest("[data-flash-alert]");
      if (alertBox) {
        alertBox.remove();
      }
    });
  });
}

function initHeroSlider() {
  const slides = document.querySelectorAll("[data-hero-slide]");
  const prevBtn = document.getElementById("sliderPrevBtn");
  const nextBtn = document.getElementById("sliderNextBtn");
  const indicators = document.querySelectorAll("[data-slide-dot]");

  if (slides.length === 0) return;

  let currentIndex = 0;

  const showSlide = (index) => {
    currentIndex = (index + slides.length) % slides.length;
    slides.forEach((slide, idx) => {
      slide.classList.toggle("hidden", idx !== currentIndex);
    });
    indicators.forEach((dot, idx) => {
      dot.classList.toggle("bg-amber-400", idx === currentIndex);
      dot.classList.toggle("w-8", idx === currentIndex);
      dot.classList.toggle("bg-white/50", idx !== currentIndex);
    });
  };

  if (prevBtn) prevBtn.addEventListener("click", () => showSlide(currentIndex - 1));
  if (nextBtn) nextBtn.addEventListener("click", () => showSlide(currentIndex + 1));

  indicators.forEach((dot, idx) => {
    dot.addEventListener("click", () => showSlide(idx));
  });

  setInterval(() => showSlide(currentIndex + 1), 6500);
}
