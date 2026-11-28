document.addEventListener("DOMContentLoaded", () => {
    const csrfToken = document.querySelector('meta[name="csrf-token"]')?.content || "";

    // Sticky header darkness on scroll
    const siteHeader = document.getElementById("siteHeader");
    if (siteHeader && siteHeader.classList.contains("header-app")) {
        const onScroll = () => {
            siteHeader.classList.toggle("is-scrolled", window.scrollY > 24);
        };
        window.addEventListener("scroll", onScroll, { passive: true });
        onScroll();
    }

    // Mobile drawer
    const navToggle = document.getElementById("navToggle");
    const primaryNav = document.getElementById("primaryNav");
    if (navToggle && primaryNav) {
        navToggle.addEventListener("click", () => {
            const isOpen = primaryNav.classList.toggle("is-open");
            navToggle.setAttribute("aria-expanded", String(isOpen));
        });
    }

    // Expandable search bar
    const searchBtn = document.getElementById("searchExpandBtn");
    const searchInput = document.getElementById("headerSearchInput");
    const searchForm = document.getElementById("headerSearchForm");
    if (searchBtn && searchInput && searchForm) {
        searchBtn.addEventListener("click", () => {
            if (!searchInput.classList.contains("is-open")) {
                searchInput.classList.add("is-open");
                searchInput.focus();
            } else if (searchInput.value.trim()) {
                searchForm.submit();
            } else {
                searchInput.classList.remove("is-open");
            }
        });
    }

    // Dropdown toggles (Notifications + Profile switcher)
    const setupDropdown = (btnId, menuId) => {
        const btn = document.getElementById(btnId);
        const menu = document.getElementById(menuId);
        if (!btn || !menu) return;
        btn.addEventListener("click", (e) => {
            e.stopPropagation();
            const willOpen = menu.hidden;
            document.querySelectorAll(".dropdown-menu").forEach((m) => (m.hidden = true));
            menu.hidden = !willOpen;
        });
        document.addEventListener("click", (e) => {
            if (!menu.contains(e.target) && e.target !== btn) {
                menu.hidden = true;
            }
        });
    };
    setupDropdown("notifToggleBtn", "notifMenu");
    setupDropdown("profileMenuBtn", "profileDropdown");

    // Dismissible flash messages + auto fade
    document.querySelectorAll(".alert").forEach((alertEl) => {
        const closeBtn = alertEl.querySelector(".alert-close");
        if (closeBtn) {
            closeBtn.addEventListener("click", () => alertEl.remove());
        }
        setTimeout(() => {
            if (alertEl.isConnected) alertEl.remove();
        }, 5500);
    });

    // Password SHOW / HIDE toggle
    document.querySelectorAll("[data-toggle-pwd]").forEach((btn) => {
        btn.addEventListener("click", () => {
            const input = document.getElementById(btn.dataset.togglePwd);
            if (!input) return;
            const show = input.type === "password";
            input.type = show ? "text" : "password";
            btn.textContent = show ? "HIDE" : "SHOW";
        });
    });

    // Horizontal swimlane carousel scrolling
    document.querySelectorAll("[data-scroll]").forEach((btn) => {
        btn.addEventListener("click", () => {
            const track = document.getElementById(btn.dataset.scroll);
            if (!track) return;
            const dir = Number(btn.dataset.dir) || 1;
            track.scrollBy({ left: dir * Math.max(480, track.clientWidth * 0.72), behavior: "smooth" });
        });
    });

    // AJAX My List toggle on Browse cards
    document.querySelectorAll(".js-watchlist-form").forEach((form) => {
        form.addEventListener("submit", async (e) => {
            e.preventDefault();
            const btn = form.querySelector("button");
            try {
                const resp = await fetch(form.action, {
                    method: "POST",
                    headers: {
                        "X-CSRFToken": csrfToken,
                        "X-Requested-With": "XMLHttpRequest",
                        Accept: "application/json",
                    },
                });
                const data = await resp.json();
                if (data.ok && btn) {
                    btn.innerHTML = data.in_watchlist ? "&check;" : "+";
                }
            } catch {
                form.submit();
            }
        });
    });

    // Profiles modal
    const addProfileModal = document.getElementById("addProfileModal");
    const openAddProf = document.getElementById("openAddProfileBtn");
    const closeAddProf = document.getElementById("closeAddProfileBtn");
    if (addProfileModal && openAddProf && closeAddProf) {
        openAddProf.addEventListener("click", () => (addProfileModal.hidden = false));
        closeAddProf.addEventListener("click", () => (addProfileModal.hidden = true));
    }

    // Shared Netflix "More Info" Modal
    const infoModal = document.getElementById("infoModal");
    const infoClose = document.getElementById("infoModalClose");
    if (infoModal && infoClose) {
        let activeData = null;

        const closeModal = () => {
            infoModal.hidden = true;
            document.body.style.overflow = "";
        };

        infoClose.addEventListener("click", closeModal);
        infoModal.addEventListener("click", (e) => {
            if (e.target === infoModal) closeModal();
        });
        document.addEventListener("keydown", (e) => {
            if (e.key === "Escape" && !infoModal.hidden) closeModal();
        });

        const openInfoModal = async (apiUrl) => {
            try {
                const resp = await fetch(apiUrl, { headers: { Accept: "application/json" } });
                if (!resp.ok) return false;
                const d = await resp.json();
                activeData = d;

                document.getElementById("infoModalHero").style.backgroundImage = `url('${d.backdrop_url}')`;
                document.getElementById("infoModalOrig").textContent = `${d.is_original ? "N " : ""}${d.media_type.toUpperCase()}`;
                document.getElementById("infoModalTitle").textContent = d.title;
                document.getElementById("infoModalPlayBtn").href = d.watch_url;
                document.getElementById("infoModalDetailLink").href = d.detail_url;

                const wlBtn = document.getElementById("infoModalWatchlistBtn");
                wlBtn.innerHTML = d.in_watchlist ? "&check;" : "+";

                const thumbBtn = document.getElementById("infoModalThumbUpBtn");
                thumbBtn.classList.toggle("is-rated", d.user_rating === 1);

                document.getElementById("infoModalSpecs").innerHTML = `
                    <span class="match-green">${d.match_score}% Match</span>
                    <span>${d.release_year}</span>
                    <span class="rating-box">${d.maturity_rating}</span>
                    <span>${d.duration_label}</span>
                    <span class="rating-box">${d.language}</span>
                `;
                document.getElementById("infoModalDesc").textContent = d.description;
                document.getElementById("infoModalMetaSide").innerHTML = `
                    <div>Cast: <strong>${d.cast}</strong></div>
                    <div>Genres: <strong>${d.genre}</strong></div>
                    <div>This ${d.media_type.toLowerCase()} is: <strong>${d.tags.join(", ")}</strong></div>
                `;

                const epWrap = document.getElementById("infoModalEpisodesWrap");
                const epList = document.getElementById("infoModalEpisodes");
                if (d.episodes && d.episodes.length) {
                    epWrap.hidden = false;
                    epList.innerHTML = d.episodes
                        .slice(0, 4)
                        .map(
                            (ep) => `
                            <a href="${ep.watch_url}" class="nf-modal-ep-row">
                                <span class="ep-idx">${ep.episode}</span>
                                <img src="${ep.thumbnail}" alt="${ep.title}">
                                <div>
                                    <strong>S${ep.season}:E${ep.episode} ${ep.title}</strong>
                                    <div class="section-muted">${ep.duration}</div>
                                </div>
                            </a>`
                        )
                        .join("");
                } else {
                    epWrap.hidden = true;
                    epList.innerHTML = "";
                }

                const relWrap = document.getElementById("infoModalRelatedWrap");
                const relGrid = document.getElementById("infoModalRelated");
                if (d.related && d.related.length) {
                    relWrap.hidden = false;
                    relGrid.innerHTML = d.related
                        .map(
                            (r) => `
                            <a href="${r.detail_url}" class="nf-modal-rel-card">
                                <img src="${r.backdrop_url}" alt="${r.title}">
                                <div class="nf-modal-rel-body">
                                    <strong>${r.title}</strong>
                                    <div class="section-muted">${r.match}% Match &bull; ${r.rating}</div>
                                </div>
                            </a>`
                        )
                        .join("");
                } else {
                    relWrap.hidden = true;
                }

                infoModal.hidden = false;
                document.body.style.overflow = "hidden";
                return true;
            } catch {
                return false;
            }
        };

        document.getElementById("infoModalWatchlistBtn")?.addEventListener("click", async () => {
            if (!activeData) return;
            const resp = await fetch(activeData.watchlist_url, {
                method: "POST",
                headers: { "X-CSRFToken": csrfToken, "X-Requested-With": "XMLHttpRequest", Accept: "application/json" },
            });
            const res = await resp.json();
            if (res.ok) {
                document.getElementById("infoModalWatchlistBtn").innerHTML = res.in_watchlist ? "&check;" : "+";
            }
        });

        document.getElementById("infoModalThumbUpBtn")?.addEventListener("click", async () => {
            if (!activeData) return;
            const resp = await fetch(activeData.rate_url, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "X-CSRFToken": csrfToken,
                    "X-Requested-With": "XMLHttpRequest",
                    Accept: "application/json",
                },
                body: JSON.stringify({ rating: 1 }),
            });
            const res = await resp.json();
            if (res.ok) {
                document.getElementById("infoModalThumbUpBtn").classList.toggle("is-rated", res.rating === 1);
            }
        });

        document.querySelectorAll(".js-open-info").forEach((trigger) => {
            trigger.addEventListener("click", async (e) => {
                if (e.metaKey || e.ctrlKey) return;
                const apiUrl = trigger.dataset.api;
                if (!apiUrl) return;
                e.preventDefault();
                const opened = await openInfoModal(apiUrl);
                if (!opened && trigger.href) {
                    window.location.href = trigger.href;
                }
            });
        });
    }
});
