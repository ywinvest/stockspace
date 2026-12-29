(() => {
    if (window.__stockspaceBottomSheetSwipeInit) return;
    window.__stockspaceBottomSheetSwipeInit = true;

    const MIN_DRAG_START_PX = 6;
    const DIRECTION_RATIO = 1.15;
    const FLICK_MIN_PX = 40;
    const FLICK_MIN_VELOCITY = 0.45; // px per ms
    const DISMISS_DURATION_MS = 200;
    const SNAPBACK_DURATION_MS = 220;

    let activeSheet = null;
    let activeScrollEl = null;
    let inScrollArea = false;
    let startX = 0;
    let startY = 0;
    let startTime = 0;
    let lastDy = 0;
    let dragging = false;
    let lockedOut = false;

    function clearInlineStyles(sheet) {
        if (!sheet) return;
        sheet.style.removeProperty('transform');
        sheet.style.removeProperty('transition');
    }

    function resetState() {
        activeSheet = null;
        activeScrollEl = null;
        inScrollArea = false;
        dragging = false;
        lockedOut = false;
        lastDy = 0;
    }

    function isIgnoredTarget(target) {
        if (!(target instanceof Element)) return true;
        return Boolean(target.closest('input, textarea, select, [contenteditable]'));
    }

    document.addEventListener('touchstart', (e) => {
        resetState();
        if (e.touches.length !== 1) return;
        if (!(e.target instanceof Element)) return;

        const sheet = e.target.closest('[data-swipe-sheet]');
        if (!sheet) return;

        const maxWidth = Number(sheet.dataset.swipeMaxWidth || 768);
        if (window.innerWidth >= maxWidth) return;

        if (isIgnoredTarget(e.target)) return;

        const scrollEl = sheet.querySelector('[data-swipe-scroll]') || sheet.querySelector('.overflow-y-auto');
        const touchedScrollArea = Boolean(scrollEl && scrollEl.contains(e.target));

        // If user is mid-scroll inside the sheet body, let native vertical scroll win
        if (touchedScrollArea && scrollEl.scrollTop > 1) return;

        const touch = e.touches[0];
        activeSheet = sheet;
        activeScrollEl = scrollEl;
        inScrollArea = touchedScrollArea;
        startX = touch.clientX;
        startY = touch.clientY;
        startTime = Date.now();
    }, { passive: true });

    document.addEventListener('touchmove', (e) => {
        if (!activeSheet || lockedOut) return;
        if (e.touches.length !== 1) {
            lockedOut = true;
            return;
        }

        const touch = e.touches[0];
        const dx = touch.clientX - startX;
        const dy = touch.clientY - startY;

        if (!dragging) {
            if (Math.abs(dx) < MIN_DRAG_START_PX && Math.abs(dy) < MIN_DRAG_START_PX) {
                return;
            }

            if (
                dy <= 0 ||
                dy < Math.abs(dx) * DIRECTION_RATIO ||
                (inScrollArea && activeScrollEl && activeScrollEl.scrollTop > 1)
            ) {
                lockedOut = true;
                return;
            }

            dragging = true;
            activeSheet.style.setProperty('transition', 'none', 'important');
        }

        // Prevent background scroll and browser pull-to-refresh while dragging sheet
        if (e.cancelable) {
            e.preventDefault();
        }

        const clampedDy = Math.max(0, dy);
        lastDy = clampedDy;
        activeSheet.style.setProperty('transform', `translate3d(0, ${clampedDy}px, 0)`, 'important');
    }, { passive: false });

    function handleTouchEnd(e) {
        if (!activeSheet) return;

        const sheet = activeSheet;
        const wasDragging = dragging;
        const dy = lastDy;
        const dt = Math.max(1, Date.now() - startTime);
        const isCancel = e.type === 'touchcancel';

        resetState();

        if (!wasDragging) return;

        const sheetHeight = sheet.offsetHeight || window.innerHeight * 0.7;
        const distanceThreshold = Math.min(120, Math.max(80, sheetHeight * 0.25));
        const velocity = dy / dt;
        const shouldDismiss = !isCancel && (
            dy >= distanceThreshold ||
            (dy >= FLICK_MIN_PX && velocity >= FLICK_MIN_VELOCITY)
        );

        if (shouldDismiss) {
            sheet.style.setProperty('transition', `transform ${DISMISS_DURATION_MS}ms cubic-bezier(0.32, 0.72, 0, 1)`, 'important');
            sheet.style.setProperty('transform', 'translate3d(0, 100%, 0)', 'important');

            window.setTimeout(() => {
                sheet.dispatchEvent(new CustomEvent('swipe-dismiss', { bubbles: true }));
                window.requestAnimationFrame(() => clearInlineStyles(sheet));
            }, DISMISS_DURATION_MS);
        } else {
            sheet.style.setProperty('transition', `transform ${SNAPBACK_DURATION_MS}ms cubic-bezier(0.22, 1, 0.36, 1)`, 'important');
            sheet.style.setProperty('transform', 'translate3d(0, 0, 0)', 'important');

            window.setTimeout(() => {
                clearInlineStyles(sheet);
            }, SNAPBACK_DURATION_MS + 20);
        }
    }

    document.addEventListener('touchend', handleTouchEnd, { passive: true });
    document.addEventListener('touchcancel', handleTouchEnd, { passive: true });
})();
