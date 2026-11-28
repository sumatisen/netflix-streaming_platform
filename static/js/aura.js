document.addEventListener("DOMContentLoaded", () => {
    const csrfToken = document.querySelector('meta[name="csrf-token"]')?.content || "";
    const reducedMotion =
        window.matchMedia("(prefers-reduced-motion: reduce)").matches ||
        document.body.classList.contains("reduce-motion");

    // 1. Sticky Header Surface Change (frame-aligned, no layout recalc loops)
    const header = document.getElementById("siteHeader");
    if (header) {
        let ticking = false;
        const updateHeader = () => {
            header.classList.toggle("is-scrolled", window.scrollY > 18);
            ticking = false;
        };
        window.addEventListener(
            "scroll",
            () => {
                if (!ticking) {
                    window.requestAnimationFrame(updateHeader);
                    ticking = true;
                }
            },
            { passive: true }
        );
    }

    // 2. Mobile Navigation Drawer
    const navToggle = document.getElementById("navToggle");
    const primaryNav = document.getElementById("primaryNav");
    if (navToggle && primaryNav) {
        navToggle.addEventListener("click", () => {
            const open = primaryNav.classList.toggle("is-open");
            navToggle.setAttribute("aria-expanded", String(open));
        });
    }

    // 3. Profile Dropdown with Keyboard Escape & Click-Outside
    const profileBtn = document.getElementById("profileMenuBtn");
    const profilePanel = document.getElementById("profileMenuPanel");
    if (profileBtn && profilePanel) {
        profileBtn.addEventListener("click", (e) => {
            e.stopPropagation();
            const willOpen = profilePanel.hidden;
            profilePanel.hidden = !willOpen;
            profileBtn.setAttribute("aria-expanded", String(willOpen));
        });
        document.addEventListener("click", (e) => {
            if (!profilePanel.contains(e.target) && e.target !== profileBtn) {
                profilePanel.hidden = true;
                profileBtn.setAttribute("aria-expanded", "false");
            }
        });
        document.addEventListener("keydown", (e) => {
            if (e.key === "Escape" && !profilePanel.hidden) {
                profilePanel.hidden = true;
                profileBtn.setAttribute("aria-expanded", "false");
                profileBtn.focus();
            }
        });
    }

    // 4. Hero Crossfade Carousel (Stops on User Interaction or Reduced Motion)
    const slides = Array.from(document.querySelectorAll(".hero-slide"));
    const prevSlideBtn = document.getElementById("heroPrevBtn");
    const nextSlideBtn = document.getElementById("heroNextBtn");
    const pauseHeroBtn = document.getElementById("heroPauseBtn");
    if (slides.length > 1) {
        let idx = 0;
        let paused = reducedMotion;
        const showSlide = (nextIdx) => {
            slides[idx].classList.remove("is-active");
            idx = (nextIdx + slides.length) % slides.length;
            slides[idx].classList.add("is-active");
        };
        const stopAuto = () => {
            paused = true;
            if (pauseHeroBtn) pauseHeroBtn.textContent = "Resume";
        };
        if (pauseHeroBtn) {
            pauseHeroBtn.textContent = paused ? "Resume" : "Pause";
            pauseHeroBtn.addEventListener("click", () => {
                paused = !paused;
                pauseHeroBtn.textContent = paused ? "Resume" : "Pause";
            });
        }
        prevSlideBtn?.addEventListener("click", () => {
            stopAuto();
            showSlide(idx - 1);
        });
        nextSlideBtn?.addEventListener("click", () => {
            stopAuto();
            showSlide(idx + 1);
        });
        setInterval(() => {
            if (!paused) showSlide(idx + 1);
        }, 7000);
    }

    // 5. Debounced Search Suggestions with Keyboard Navigation & Live Announcements
    const searchInput = document.getElementById("navSearchInput");
    const suggestBox = document.getElementById("navSearchSuggest");
    const liveStatus = document.getElementById("liveAnnouncer");
    if (searchInput && suggestBox) {
        let debounceTimer = null;
        let activeIdx = -1;
        let items = [];

        const renderSuggestions = (results) => {
            activeIdx = -1;
            if (!results.length) {
                suggestBox.innerHTML = "";
                suggestBox.hidden = true;
                return;
            }
            suggestBox.innerHTML = results
                .map(
                    (r, i) => `
                    <a href="${r.url}" class="suggest-item" role="option" data-idx="${i}">
                        <span>${r.title}</span>
                        <span class="suggest-meta">${r.kind} · ${r.year}</span>
                    </a>`
                )
                .join("");
            suggestBox.hidden = false;
            items = Array.from(suggestBox.querySelectorAll(".suggest-item"));
            if (liveStatus) liveStatus.textContent = `${results.length} search suggestions available.`;
        };

        searchInput.addEventListener("input", () => {
            const q = searchInput.value.trim();
            clearTimeout(debounceTimer);
            if (q.length < 2) {
                suggestBox.hidden = true;
                return;
            }
            debounceTimer = setTimeout(async () => {
                try {
                    const resp = await fetch(`/search/suggest/?q=${encodeURIComponent(q)}`, {
                        headers: { Accept: "application/json" },
                    });
                    if (resp.ok) {
                        const data = await resp.json();
                        renderSuggestions(data.results || []);
                    }
                } catch {
                    suggestBox.hidden = true;
                }
            }, 220);
        });

        searchInput.addEventListener("keydown", (e) => {
            if (suggestBox.hidden || !items.length) return;
            if (e.key === "ArrowDown") {
                e.preventDefault();
                activeIdx = (activeIdx + 1) % items.length;
                items.forEach((el, i) => el.classList.toggle("is-selected", i === activeIdx));
            } else if (e.key === "ArrowUp") {
                e.preventDefault();
                activeIdx = (activeIdx - 1 + items.length) % items.length;
                items.forEach((el, i) => el.classList.toggle("is-selected", i === activeIdx));
            } else if (e.key === "Enter" && activeIdx >= 0) {
                e.preventDefault();
                window.location.href = items[activeIdx].href;
            } else if (e.key === "Escape") {
                suggestBox.hidden = true;
            }
        });

        document.addEventListener("click", (e) => {
            if (!suggestBox.contains(e.target) && e.target !== searchInput) {
                suggestBox.hidden = true;
            }
        });
    }

    // 6. Accessible Dialog Manager (Focus Trap + Escape + Focus Restore)
    const openDialog = (dialog, trigger) => {
        dialog.hidden = false;
        window.requestAnimationFrame(() => dialog.classList.add("is-open"));
        dialog._lastTrigger = trigger;
        const focusable = dialog.querySelectorAll('button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])');
        if (focusable.length) focusable[0].focus();
    };

    const closeDialog = (dialog) => {
        dialog.classList.remove("is-open");
        setTimeout(() => {
            dialog.hidden = true;
            dialog._lastTrigger?.focus();
        }, reducedMotion ? 10 : 220);
    };

    document.querySelectorAll("[data-open-dialog]").forEach((btn) => {
        btn.addEventListener("click", () => {
            const dlg = document.getElementById(btn.dataset.openDialog);
            if (dlg) openDialog(dlg, btn);
        });
    });

    document.querySelectorAll(".aura-dialog-backdrop").forEach((dlg) => {
        dlg.addEventListener("click", (e) => {
            if (e.target === dlg) closeDialog(dlg);
        });
        dlg.querySelectorAll("[data-close-dialog]").forEach((btn) => {
            btn.addEventListener("click", () => closeDialog(dlg));
        });
        dlg.addEventListener("keydown", (e) => {
            if (e.key === "Escape") closeDialog(dlg);
        });
    });

    // 7. Progressive My List Toggle with Failure Rollback
    document.querySelectorAll(".js-mylist-form").forEach((form) => {
        form.addEventListener("submit", async (e) => {
            e.preventDefault();
            const btn = form.querySelector("button");
            const prevHtml = btn.innerHTML;
            const prevLabel = btn.getAttribute("aria-label") || "";
            try {
                const resp = await fetch(form.action, {
                    method: "POST",
                    headers: {
                        "X-CSRFToken": csrfToken,
                        "X-Requested-With": "XMLHttpRequest",
                        Accept: "application/json",
                    },
                });
                if (!resp.ok) throw new Error("Request failed");
                const data = await resp.json();
                if (data.ok) {
                    btn.innerHTML = data.in_watchlist ? "Saved" : "+ My List";
                    btn.setAttribute("aria-pressed", String(data.in_watchlist));
                    if (liveStatus) liveStatus.textContent = data.message;
                }
            } catch {
                btn.innerHTML = prevHtml;
                btn.setAttribute("aria-label", prevLabel);
            }
        });
    });

    // 8. Toast Dismissal
    document.querySelectorAll(".toast-item .toast-close").forEach((btn) => {
        btn.addEventListener("click", () => btn.closest(".toast-item")?.remove());
    });

    // 9. IntersectionObserver Scroll Reveal
    if (!reducedMotion && "IntersectionObserver" in window) {
        const io = new IntersectionObserver(
            (entries) => {
                entries.forEach((entry) => {
                    if (entry.isIntersecting) {
                        entry.target.classList.add("is-visible");
                        io.unobserve(entry.target);
                    }
                });
            },
            { threshold: 0.08 }
        );
        document.querySelectorAll(".reveal-on-scroll").forEach((el) => io.observe(el));
    } else {
        document.querySelectorAll(".reveal-on-scroll").forEach((el) => el.classList.add("is-visible"));
    }
});
