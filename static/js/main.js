document.addEventListener("DOMContentLoaded", () => {
    // Mobile navigation drawer
    const navToggle = document.getElementById("navToggle");
    const primaryNav = document.getElementById("primaryNav");
    if (navToggle && primaryNav) {
        navToggle.addEventListener("click", () => {
            const isOpen = primaryNav.classList.toggle("is-open");
            navToggle.setAttribute("aria-expanded", String(isOpen));
        });
    }

    // Dismissible flash alerts
    document.querySelectorAll(".alert .alert-close").forEach((btn) => {
        btn.addEventListener("click", () => {
            const alert = btn.closest(".alert");
            if (alert) {
                alert.remove();
            }
        });
    });

    // Horizontal trending carousel buttons
    document.querySelectorAll("[data-scroll]").forEach((btn) => {
        btn.addEventListener("click", () => {
            const track = document.getElementById(btn.dataset.scroll);
            if (!track) return;
            const direction = Number(btn.dataset.dir) || 1;
            track.scrollBy({ left: direction * 520, behavior: "smooth" });
        });
    });

    // Interactive trailer preview modal on detail page
    const previewModal = document.getElementById("previewModal");
    const openPreviewBtn = document.getElementById("openPreviewBtn");
    const closePreviewBtn = document.getElementById("closePreviewBtn");

    if (previewModal && openPreviewBtn && closePreviewBtn) {
        const closeModal = () => {
            previewModal.hidden = true;
        };
        openPreviewBtn.addEventListener("click", () => {
            previewModal.hidden = false;
        });
        closePreviewBtn.addEventListener("click", closeModal);
        previewModal.addEventListener("click", (event) => {
            if (event.target === previewModal) {
                closeModal();
            }
        });
        document.addEventListener("keydown", (event) => {
            if (event.key === "Escape" && !previewModal.hidden) {
                closeModal();
            }
        });
    }
});

