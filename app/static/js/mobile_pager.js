(() => {
    if (window.__stockspaceMobilePagerInit) return;
    window.__stockspaceMobilePagerInit = true;

    const MOBILE_BREAKPOINT = 768;

    function isMobileViewport() {
        return window.innerWidth < MOBILE_BREAKPOINT;
    }

    function initMobilePager() {
        const track = document.getElementById('mobile-pager-track');
        const tabsNav = document.getElementById('mobile-tabs-nav');
        const indicator = document.getElementById('mobile-tab-indicator');
        const mobileDateInput = document.getElementById('mobile-date-input');
        if (!track || !tabsNav || !indicator) return;

        const tabsBar = document.getElementById('mobile-tabs-bar');
        const mobileDateWrapper = document.getElementById('mobile-date-wrapper');
        const panels = Array.from(track.querySelectorAll('.mobile-pager-panel'));
        const tabs = Array.from(tabsNav.querySelectorAll('.mobile-pager-tab'));
        const dockLinks = Array.from(document.querySelectorAll('.mobile-dock a[data-dock-domain]'));
        if (!panels.length || panels.length !== tabs.length) return;

        const initialKey = track.dataset.initialTab || 'market';
        const ssrIndex = Math.max(0, panels.findIndex((p) => p.dataset.panelKey === initialKey));

        let activeIndex = ssrIndex;
        let visibleDomain = panels[ssrIndex]?.dataset.panelDomain || 'market';
        let currentDate = (mobileDateInput && mobileDateInput.value) || track.dataset.initialDate || '';
        let rafId = 0;
        let settleTimer = 0;
        let initializedMobile = false;

        const DOMAIN_DEFAULTS = {
            market: 0,
            stock: 2,
            sector: 5,
            strategy: 6,
        };
        const DOMAIN_LABELS = {
            market: '시장 소메뉴',
            stock: '종목 소메뉴',
            sector: '섹터',
            strategy: '전략',
        };
        const DATE_ENABLED_DOMAINS = new Set(['market', 'stock', 'sector']);

        const savedScrollY = {};
        const lastDomainIndex = { ...DOMAIN_DEFAULTS };
        if (visibleDomain in lastDomainIndex) {
            lastDomainIndex[visibleDomain] = ssrIndex;
        }

        function syncTabsBarHeight() {
            if (tabsBar && tabsBar.offsetHeight > 0) {
                document.documentElement.style.setProperty('--mobile-tabs-height', tabsBar.offsetHeight + 'px');
            }
        }
        syncTabsBarHeight();
        if (tabsBar && typeof ResizeObserver !== 'undefined') {
            new ResizeObserver(syncTabsBarHeight).observe(tabsBar);
        }

        function buildTabUrl(panel) {
            const baseHref = panel.dataset.panelHref || '/market';
            const domain = panel.dataset.panelDomain || 'market';
            if (currentDate && DATE_ENABLED_DOMAINS.has(domain)) {
                return `${baseHref}?date=${encodeURIComponent(currentDate)}`;
            }
            return baseHref;
        }

        function syncTabHrefs() {
            tabs.forEach((tab, idx) => {
                tab.setAttribute('href', buildTabUrl(panels[idx]));
            });
        }

        function setVisibleDomain(domain) {
            if (!domain) return;
            visibleDomain = domain;
            tabs.forEach((tab) => {
                const sameDomain = tab.dataset.pagerDomain === domain;
                tab.classList.toggle('inline-flex', sameDomain);
                tab.classList.toggle('hidden', !sameDomain);
            });
            tabsNav.setAttribute('aria-label', DOMAIN_LABELS[domain] || '소메뉴');
            if (mobileDateWrapper) {
                const showDate = DATE_ENABLED_DOMAINS.has(domain);
                mobileDateWrapper.classList.toggle('flex', showDate);
                mobileDateWrapper.classList.toggle('hidden', !showDate);
            }
        }

        function updateIndicator(progress) {
            if (!isMobileViewport()) return;
            const maxIdx = tabs.length - 1;
            const clamped = Math.max(0, Math.min(maxIdx, progress));
            const low = Math.floor(clamped);
            const high = Math.min(maxIdx, Math.ceil(clamped));
            const frac = clamped - low;

            const lowDomain = panels[low]?.dataset.panelDomain;
            const highDomain = panels[high]?.dataset.panelDomain;

            let left = 0;
            let width = 0;

            if (lowDomain === highDomain) {
                if (lowDomain && lowDomain !== visibleDomain) {
                    setVisibleDomain(lowDomain);
                }
                const tabLow = tabs[low];
                const tabHigh = tabs[high];
                if (!tabLow || !tabHigh) return;
                left = tabLow.offsetLeft + (tabHigh.offsetLeft - tabLow.offsetLeft) * frac;
                width = tabLow.offsetWidth + (tabHigh.offsetWidth - tabLow.offsetWidth) * frac;
            } else {
                // Crossing domain boundary (e.g., ranking [1] <-> rs [2]): anchor to nearest visible tab
                const nearest = Math.round(clamped);
                const nearestDomain = panels[nearest]?.dataset.panelDomain || visibleDomain;
                if (nearestDomain !== visibleDomain) {
                    setVisibleDomain(nearestDomain);
                }
                const activeTab = tabs[nearest];
                if (!activeTab) return;
                left = activeTab.offsetLeft;
                width = activeTab.offsetWidth;
            }

            indicator.style.transform = `translate3d(${left.toFixed(1)}px, 0, 0)`;
            indicator.style.width = `${width.toFixed(1)}px`;
        }

        function centerTabInNav(idx, smooth = true) {
            const tab = tabs[idx];
            if (!tab || !tabsNav || tab.classList.contains('hidden')) return;
            const targetLeft = tab.offsetLeft - (tabsNav.clientWidth - tab.offsetWidth) / 2;
            tabsNav.scrollTo({
                left: Math.max(0, targetLeft),
                behavior: smooth ? 'smooth' : 'auto',
            });
        }

        function updateTabAndDockStyles(idx) {
            const domain = panels[idx]?.dataset.panelDomain || 'market';
            if (domain !== visibleDomain) {
                setVisibleDomain(domain);
            }

            tabs.forEach((tab, i) => {
                const isActive = i === idx;
                tab.classList.toggle('text-base-content', isActive);
                tab.classList.toggle('font-bold', isActive);
                tab.classList.toggle('text-base-content/50', !isActive);
                tab.classList.toggle('font-semibold', !isActive);
                tab.setAttribute('aria-current', isActive ? 'page' : 'false');
            });

            dockLinks.forEach((link) => {
                const isActive = link.dataset.dockDomain === domain;
                link.classList.toggle('dock-active', isActive);
                link.classList.toggle('text-primary', isActive);
            });
        }

        function ensurePanelLoaded(idx) {
            if (!isMobileViewport()) return;
            if (idx < 0 || idx >= panels.length) return;
            const panel = panels[idx];
            if (!panel || !window.htmx) return;

            const loadedState = panel.dataset.loaded;
            const loadedDate = panel.dataset.loadedDate || '';

            if (loadedState === 'loading') return;
            if (loadedState === 'true' && loadedDate === currentDate) return;

            const targetEl = panel.querySelector('.mobile-panel-body');
            if (!targetEl) return;

            const shellBase = panel.dataset.shellUrl;
            if (!shellBase) return;

            const url = currentDate
                ? `${shellBase}?date=${encodeURIComponent(currentDate)}`
                : shellBase;

            panel.dataset.loaded = 'loading';
            panel.dataset.loadedDate = currentDate;

            const onSuccess = (evt) => {
                if (evt.target !== targetEl) return;
                cleanup();
                panel.dataset.loaded = 'true';
            };
            const onError = (evt) => {
                if (evt.target !== targetEl) return;
                cleanup();
                panel.dataset.loaded = 'false';
            };
            const cleanup = () => {
                targetEl.removeEventListener('htmx:afterSwap', onSuccess);
                targetEl.removeEventListener('htmx:responseError', onError);
                targetEl.removeEventListener('htmx:sendError', onError);
            };

            targetEl.addEventListener('htmx:afterSwap', onSuccess);
            targetEl.addEventListener('htmx:responseError', onError);
            targetEl.addEventListener('htmx:sendError', onError);

            const req = window.htmx.ajax('GET', url, {
                target: targetEl,
                swap: 'innerHTML',
            });

            if (req && typeof req.catch === 'function') {
                req.catch(() => {
                    cleanup();
                    panel.dataset.loaded = 'false';
                });
            }
        }

        function preloadNeighbors(idx) {
            if (!isMobileViewport()) return;
            ensurePanelLoaded(idx - 1);
            ensurePanelLoaded(idx + 1);
        }

        function commitActiveIndex(nextIdx, updateHistory = true) {
            const clamped = Math.max(0, Math.min(panels.length - 1, nextIdx));
            const prevIdx = activeIndex;
            const changed = clamped !== prevIdx;

            if (changed) {
                savedScrollY[prevIdx] = window.scrollY || 0;
            }

            activeIndex = clamped;

            panels.forEach((p, i) => {
                p.dataset.activePanel = i === activeIndex ? 'true' : 'false';
                p.style.transform = '';
            });

            if (changed) {
                const targetY = savedScrollY[activeIndex] || 0;
                window.scrollTo({ top: targetY, behavior: 'auto' });
            }

            const panel = panels[activeIndex];
            const domain = panel.dataset.panelDomain || 'market';
            lastDomainIndex[domain] = activeIndex;

            updateTabAndDockStyles(activeIndex);
            updateIndicator(activeIndex);
            centerTabInNav(activeIndex, true);

            if (panel.dataset.panelTitle) {
                document.title = panel.dataset.panelTitle;
            }

            if (updateHistory && changed) {
                const nextUrl = buildTabUrl(panel);
                window.history.replaceState({ pagerIndex: activeIndex }, '', nextUrl);
            }

            ensurePanelLoaded(activeIndex);
            preloadNeighbors(activeIndex);
        }

        function goToIndex(idx, smooth = true) {
            const clamped = Math.max(0, Math.min(panels.length - 1, idx));
            if (clamped === activeIndex) {
                window.scrollTo({ top: 0, behavior: 'smooth' });
                return;
            }

            ensurePanelLoaded(clamped);
            const width = track.clientWidth || window.innerWidth;
            track.scrollTo({
                left: clamped * width,
                behavior: smooth ? 'smooth' : 'auto',
            });

            if (!smooth) {
                commitActiveIndex(clamped, true);
            }
        }

        function onTrackScroll() {
            if (!isMobileViewport()) return;
            const width = track.clientWidth;
            if (!width) return;

            if (!rafId) {
                rafId = window.requestAnimationFrame(() => {
                    rafId = 0;
                    const progress = track.scrollLeft / width;
                    updateIndicator(progress);

                    const nearest = Math.max(0, Math.min(panels.length - 1, Math.round(progress)));
                    updateTabAndDockStyles(nearest);

                    // Preload & align whichever neighbor is being revealed during drag
                    const floorIdx = Math.floor(progress);
                    const ceilIdx = Math.ceil(progress);
                    const scrollY = window.scrollY || 0;
                    if (floorIdx !== activeIndex && panels[floorIdx]) {
                        ensurePanelLoaded(floorIdx);
                        panels[floorIdx].style.transform = scrollY > 0 ? `translateY(${scrollY}px)` : '';
                    }
                    if (ceilIdx !== activeIndex && panels[ceilIdx]) {
                        ensurePanelLoaded(ceilIdx);
                        panels[ceilIdx].style.transform = scrollY > 0 ? `translateY(${scrollY}px)` : '';
                    }
                });
            }

            clearTimeout(settleTimer);
            settleTimer = window.setTimeout(() => {
                const settled = Math.round(track.scrollLeft / (track.clientWidth || 1));
                commitActiveIndex(settled, true);
            }, 120);
        }

        function snapToActiveInstant() {
            if (!isMobileViewport()) return;
            syncTabsBarHeight();
            const width = track.clientWidth || window.innerWidth;
            track.scrollLeft = activeIndex * width;
            panels.forEach((p, i) => {
                p.dataset.activePanel = i === activeIndex ? 'true' : 'false';
            });
            updateTabAndDockStyles(activeIndex);
            updateIndicator(activeIndex);
            centerTabInNav(activeIndex, false);
        }

        function bootstrapMobile() {
            if (!isMobileViewport()) return;
            snapToActiveInstant();
            if (!initializedMobile) {
                initializedMobile = true;
                // Preload adjacent tabs shortly after initial view paints so swiping reveals live content immediately
                window.setTimeout(() => {
                    preloadNeighbors(activeIndex);
                }, 350);
            }
        }

        // Track scroll events
        track.addEventListener('scroll', onTrackScroll, { passive: true });
        if ('onscrollend' in window) {
            track.addEventListener('scrollend', () => {
                if (!isMobileViewport()) return;
                clearTimeout(settleTimer);
                const settled = Math.round(track.scrollLeft / (track.clientWidth || 1));
                commitActiveIndex(settled, true);
            }, { passive: true });
        }

        // Top domain sub-menu tab clicks
        tabs.forEach((tab, idx) => {
            tab.addEventListener('click', (e) => {
                if (!isMobileViewport()) return;
                e.preventDefault();
                goToIndex(idx, true);
            });
        });

        // Bottom Dock clicks
        dockLinks.forEach((link) => {
            link.addEventListener('click', (e) => {
                if (!isMobileViewport()) return;
                e.preventDefault();
                const domain = link.dataset.dockDomain;
                const currentDomain = panels[activeIndex]?.dataset.panelDomain;
                if (domain === currentDomain) {
                    window.scrollTo({ top: 0, behavior: 'smooth' });
                } else {
                    const targetIdx = lastDomainIndex[domain] ?? DOMAIN_DEFAULTS[domain] ?? 0;
                    goToIndex(targetIdx, true);
                }
            });
        });

        // Shared Mobile Date Picker
        if (mobileDateInput) {
            mobileDateInput.addEventListener('change', () => {
                const newDate = mobileDateInput.value;
                currentDate = newDate;
                syncTabHrefs();

                const desktopDate = document.getElementById('domain-date-input');
                if (desktopDate) desktopDate.value = newDate;

                const activePanel = panels[activeIndex];
                if (activePanel) {
                    window.history.replaceState({ pagerIndex: activeIndex }, '', buildTabUrl(activePanel));
                }

                // Mark all panels stale and reload active panel immediately, then neighbors
                panels.forEach((p) => {
                    p.dataset.loaded = 'false';
                    p.dataset.loadedDate = '';
                });
                ensurePanelLoaded(activeIndex);
                window.setTimeout(() => preloadNeighbors(activeIndex), 250);
            });
        }

        // Sync actual date returned by active panel's HTMX partial
        document.body.addEventListener('htmx:afterSwap', (evt) => {
            if (!isMobileViewport()) return;
            const activePanel = panels[activeIndex];
            if (!activePanel || !evt.target || !activePanel.contains(evt.target)) return;
            const actualDateEl = activePanel.querySelector('input[data-actual-date]');
            if (actualDateEl && actualDateEl.value) {
                if (mobileDateInput && mobileDateInput.value !== actualDateEl.value) {
                    mobileDateInput.value = actualDateEl.value;
                }
                if (!currentDate) {
                    currentDate = actualDateEl.value;
                    activePanel.dataset.loadedDate = currentDate;
                    syncTabHrefs();
                }
            }
        });

        // Handle viewport resize / orientation change
        let resizeTimer = 0;
        window.addEventListener('resize', () => {
            clearTimeout(resizeTimer);
            resizeTimer = window.setTimeout(() => {
                if (isMobileViewport()) {
                    bootstrapMobile();
                } else if (activeIndex !== ssrIndex) {
                    // User swiped to another tab on mobile then resized to desktop: navigate to real desktop page
                    window.location.href = buildTabUrl(panels[activeIndex]);
                }
            }, 80);
        });

        bootstrapMobile();
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', initMobilePager);
    } else {
        initMobilePager();
    }
})();
