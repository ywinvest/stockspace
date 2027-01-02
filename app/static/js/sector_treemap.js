(() => {
    if (window.__stockspaceSectorTreemapRegistered) return;
    window.__stockspaceSectorTreemapRegistered = true;

    const MOBILE_BREAKPOINT = 768;

    function getActiveDateValue() {
        const mobileInput = document.getElementById('mobile-date-input');
        if (window.innerWidth < MOBILE_BREAKPOINT && mobileInput && mobileInput.value) {
            return mobileInput.value;
        }
        const desktopInput = document.getElementById('domain-date-input');
        if (desktopInput && desktopInput.value) {
            return desktopInput.value;
        }
        return (mobileInput && mobileInput.value) || '';
    }

    function isDarkTheme() {
        return document.documentElement.getAttribute('data-theme') === 'dark';
    }

    /**
     * Korean market convention: red/rose = up, blue/indigo = down, neutral = flat.
     * Returns { bg, fg, subFg, border } with WCAG-friendly contrast in both themes.
     */
    function getReturnPalette(val, dark) {
        const v = Number(val) || 0;
        if (v >= 3.0) {
            return { bg: dark ? '#BE123C' : '#E11D48', fg: '#FFFFFF', subFg: 'rgba(255,255,255,0.88)' };
        }
        if (v >= 1.5) {
            return { bg: dark ? '#E11D48' : '#F43F5E', fg: '#FFFFFF', subFg: 'rgba(255,255,255,0.9)' };
        }
        if (v >= 0.35) {
            return dark
                ? { bg: '#9F1239', fg: '#FFE4E6', subFg: 'rgba(255,228,230,0.82)' }
                : { bg: '#FDA4AF', fg: '#4C0519', subFg: 'rgba(76,5,25,0.78)' };
        }
        if (v > -0.35) {
            return dark
                ? { bg: '#334155', fg: '#E2E8F0', subFg: 'rgba(226,232,240,0.72)' }
                : { bg: '#E6DFD3', fg: '#283C54', subFg: 'rgba(40,60,84,0.72)' };
        }
        if (v > -1.5) {
            return dark
                ? { bg: '#1E3A8A', fg: '#DBEAFE', subFg: 'rgba(219,234,254,0.82)' }
                : { bg: '#93C5FD', fg: '#172554', subFg: 'rgba(23,37,84,0.78)' };
        }
        if (v > -3.0) {
            return { bg: dark ? '#1D4ED8' : '#2563EB', fg: '#FFFFFF', subFg: 'rgba(255,255,255,0.9)' };
        }
        return { bg: dark ? '#1E40AF' : '#1D4ED8', fg: '#FFFFFF', subFg: 'rgba(255,255,255,0.88)' };
    }

    /**
     * Trend-following RS strength heatmap scale (0-99).
     */
    function getRsPalette(val, dark) {
        const v = Number(val) || 0;
        if (v >= 75) {
            return { bg: dark ? '#C2410C' : '#DC2626', fg: '#FFFFFF', subFg: 'rgba(255,255,255,0.9)' };
        }
        if (v >= 65) {
            return { bg: dark ? '#EA580C' : '#EA580C', fg: '#FFFFFF', subFg: 'rgba(255,255,255,0.9)' };
        }
        if (v >= 55) {
            return dark
                ? { bg: '#B45309', fg: '#FEF3C7', subFg: 'rgba(254,243,199,0.85)' }
                : { bg: '#F59E0B', fg: '#451A03', subFg: 'rgba(69,26,3,0.8)' };
        }
        if (v >= 45) {
            return dark
                ? { bg: '#334155', fg: '#E2E8F0', subFg: 'rgba(226,232,240,0.75)' }
                : { bg: '#E6DFD3', fg: '#283C54', subFg: 'rgba(40,60,84,0.75)' };
        }
        if (v >= 35) {
            return dark
                ? { bg: '#3B526B', fg: '#CBD5E1', subFg: 'rgba(203,213,225,0.78)' }
                : { bg: '#94A3B8', fg: '#0F172A', subFg: 'rgba(15,23,42,0.78)' };
        }
        return { bg: dark ? '#1E293B' : '#475569', fg: '#F1F5F9', subFg: 'rgba(241,245,249,0.78)' };
    }

    function getTilePalette(metric, val, dark) {
        return metric === 'avg_rs' ? getRsPalette(val, dark) : getReturnPalette(val, dark);
    }

    /**
     * Standard Squarified Treemap layout (Bruls, Huizing, van Wijk).
     * Expects items with numeric `_val > 0`. Returns array of { item, x, y, w, h }.
     */
    function layoutSquarified(rawItems, x, y, w, h) {
        if (!rawItems || !rawItems.length || w <= 0 || h <= 0) return [];
        const positive = rawItems
            .map((item) => ({ item, v: Math.max(0, Number(item._val) || 0) }))
            .filter((d) => d.v > 0)
            .sort((a, b) => b.v - a.v);

        if (!positive.length) return [];

        const total = positive.reduce((acc, d) => acc + d.v, 0);
        const totalArea = w * h;
        const scaled = positive.map((d) => ({
            item: d.item,
            area: (d.v / total) * totalArea,
        }));

        const rects = [];
        let rx = x;
        let ry = y;
        let rw = w;
        let rh = h;
        let idx = 0;

        function worstAspect(row, side) {
            if (!row.length || side <= 0) return Infinity;
            let sum = 0;
            let maxA = 0;
            let minA = Infinity;
            for (const r of row) {
                sum += r.area;
                if (r.area > maxA) maxA = r.area;
                if (r.area < minA) minA = r.area;
            }
            if (sum <= 0 || minA <= 0) return Infinity;
            const s2 = side * side;
            const sum2 = sum * sum;
            return Math.max((s2 * maxA) / sum2, sum2 / (s2 * minA));
        }

        function placeRow(row) {
            const rowSum = row.reduce((acc, r) => acc + r.area, 0);
            if (rowSum <= 0) return;
            if (rw >= rh) {
                // Vertical strip on left
                const stripW = rowSum / rh;
                let curY = ry;
                for (const r of row) {
                    const tileH = r.area / stripW;
                    rects.push({ item: r.item, x: rx, y: curY, w: stripW, h: tileH });
                    curY += tileH;
                }
                rx += stripW;
                rw = Math.max(0, rw - stripW);
            } else {
                // Horizontal strip on top
                const stripH = rowSum / rw;
                let curX = rx;
                for (const r of row) {
                    const tileW = r.area / stripH;
                    rects.push({ item: r.item, x: curX, y: ry, w: tileW, h: stripH });
                    curX += tileW;
                }
                ry += stripH;
                rh = Math.max(0, rh - stripH);
            }
        }

        while (idx < scaled.length) {
            const shortSide = Math.min(rw, rh);
            if (shortSide <= 0) break;
            const row = [scaled[idx]];
            idx += 1;
            while (idx < scaled.length) {
                const candidate = row.concat([scaled[idx]]);
                if (worstAspect(candidate, shortSide) <= worstAspect(row, shortSide)) {
                    row.push(scaled[idx]);
                    idx += 1;
                } else {
                    break;
                }
            }
            placeRow(row);
        }

        return rects;
    }

    function formatSignedPct(val) {
        const n = Number(val) || 0;
        const sign = n > 0 ? '+' : '';
        return `${sign}${n.toFixed(2)}%`;
    }

    /**
     * Compute responsive font sizes and visibility flags from tile pixel dimensions.
     * Ensures small tiles shrink text smoothly and truncate with ellipsis instead of clipping.
     */
    function computeTileTypography(w, h) {
        const shortSide = Math.min(w, h);
        const titlePx = Math.max(9, Math.min(15, Math.round(Math.min(w / 7.5, h / 2.6, shortSide / 3.0))));
        const metricPx = Math.max(8, Math.min(13, titlePx - 1));
        const subPx = Math.max(8, Math.min(11, metricPx - 1));
        const showLabel = w >= 34 && h >= 20;
        const showMetric = w >= 42 && h >= 34;
        const showSecondary = w >= 104 && h >= 64;
        const singleLine = h < 48 || w < 64;
        return { titlePx, metricPx, subPx, showLabel, showMetric, showSecondary, singleLine };
    }

    function openStockDrawerFromItem(item) {
        if (!item || !item.code) return;
        window.dispatchEvent(
            new CustomEvent('open-stock-drawer', {
                detail: {
                    name: item.name || '',
                    code: item.code || '',
                    market: item.market || '',
                    close: String(item.close ?? ''),
                    changes: String(item.changes ?? ''),
                    changes_ratio: String(item.changes_ratio ?? ''),
                    marcap: String(item.marcap ?? ''),
                    amount: String(item.amount ?? ''),
                    rs: String(item.rs ?? ''),
                    rs_1m: String(item.rs_1m ?? ''),
                    rs_3m: String(item.rs_3m ?? ''),
                    rs_6m: String(item.rs_6m ?? ''),
                    rs_12m: String(item.rs_12m ?? ''),
                    prev_high_52w: String(item.prev_high_52w ?? ''),
                    prev_high_all_time: String(item.prev_high_all_time ?? ''),
                    is_52w_high: item.is_52w_high ? 'true' : 'false',
                    is_all_time_high: item.is_all_time_high ? 'true' : 'false',
                    pct_from_52w_high: String(item.from_52w_high ?? ''),
                    pct_from_all_time_high: String(item.from_all_time_high ?? ''),
                },
            })
        );
    }

    function registerSectorControllers(Alpine) {
        Alpine.data('sectorControls', (initialMarket) => ({
            market: initialMarket || 'ALL',

            selectMarket(nextMarket) {
                if (this.market === nextMarket) return;
                this.market = nextMarket;
                this.fetchOverview();
            },

            fetchOverview() {
                const dateVal = getActiveDateValue();
                const params = new URLSearchParams();
                params.set('market', this.market);
                if (dateVal) params.set('date', dateVal);

                if (window.location.pathname === '/sector') {
                    const pageUrl = new URL(window.location.href);
                    if (this.market !== 'ALL') {
                        pageUrl.searchParams.set('market', this.market);
                    } else {
                        pageUrl.searchParams.delete('market');
                    }
                    if (dateVal) {
                        pageUrl.searchParams.set('date', dateVal);
                    } else {
                        pageUrl.searchParams.delete('date');
                    }
                    window.history.replaceState({}, '', pageUrl);
                }

                if (window.htmx) {
                    window.htmx.ajax('GET', `/partials/sectors/overview?${params.toString()}`, {
                        source: '#sector-overview-container',
                        target: '#sector-overview-container',
                    });
                }
            },
        }));

        Alpine.data('sectorDashboard', (payload) => ({
            date: payload?.date || '',
            market: payload?.market || 'ALL',
            sectors: payload?.sectors || [],
            industries: payload?.industries || [],

            viewMode: 'card',             // 'card' (default) | 'heatmap'
            sizeMetric: 'amount',         // 'amount' (거래대금) | 'marcap' (시가총액)
            colorMetric: 'changes_ratio', // 'changes_ratio' | 'avg_rs'
            mobileZoomSector: '',
            selectedSectorChip: '',
            activeIndustryCode: '',
            activeIndustryName: '',
            activeSectorName: '',

            sortCol: 'avg_rs',
            sortOrder: 'desc',

            isMobile: window.innerWidth < MOBILE_BREAKPOINT,
            dark: isDarkTheme(),
            containerW: 0,
            containerH: 0,

            hovered: null,
            tooltipX: 0,
            tooltipY: 0,

            _resizeObs: null,
            _themeObs: null,
            _measureFn: null,

            init() {
                const measure = () => {
                    this.isMobile = window.innerWidth < MOBILE_BREAKPOINT;
                    const el = this.$refs.treemapCanvas;
                    if (el && el.clientWidth > 0 && el.clientHeight > 0) {
                        this.containerW = el.clientWidth;
                        this.containerH = el.clientHeight;
                    }
                };
                this._measureFn = measure;
                this.$nextTick(measure);

                if (typeof ResizeObserver !== 'undefined' && this.$refs.treemapCanvas) {
                    this._resizeObs = new ResizeObserver(measure);
                    this._resizeObs.observe(this.$refs.treemapCanvas);
                }
                window.addEventListener('resize', measure, { passive: true });

                if (typeof MutationObserver !== 'undefined') {
                    this._themeObs = new MutationObserver(() => {
                        this.dark = isDarkTheme();
                    });
                    this._themeObs.observe(document.documentElement, {
                        attributes: true,
                        attributeFilter: ['data-theme'],
                    });
                }
            },

            destroy() {
                if (this._resizeObs) this._resizeObs.disconnect();
                if (this._themeObs) this._themeObs.disconnect();
            },

            setViewMode(mode) {
                if (this.viewMode === mode) return;
                this.viewMode = mode;
                this.hovered = null;
                if (mode === 'heatmap') {
                    this.$nextTick(() => {
                        if (this._measureFn) this._measureFn();
                        if (typeof ResizeObserver !== 'undefined' && this.$refs.treemapCanvas && !this._resizeObs) {
                            this._resizeObs = new ResizeObserver(this._measureFn);
                            this._resizeObs.observe(this.$refs.treemapCanvas);
                        }
                    });
                }
            },

            setSizeMetric(metric) {
                this.sizeMetric = metric;
            },

            setColorMetric(metric) {
                this.colorMetric = metric;
            },

            get cardIndustries() {
                const key = this.sizeMetric === 'marcap' ? 'total_marcap' : 'total_amount';
                return [...this.industries].sort((a, b) => (Number(b[key]) || 0) - (Number(a[key]) || 0));
            },

            cardBarColor(ind) {
                const val = this.colorMetric === 'avg_rs' ? ind.avg_rs : ind.weighted_changes_ratio;
                return getTilePalette(this.colorMetric, val, this.dark).bg;
            },

            cardBgTint(ind) {
                if (this.colorMetric === 'avg_rs') {
                    if (ind.avg_rs >= 65) return 'bg-error/[0.06] border-error/25';
                    if (ind.avg_rs >= 55) return 'bg-warning/[0.06] border-warning/25';
                    return 'bg-base-100 border-base-200';
                }
                if (ind.weighted_changes_ratio >= 0.35) return 'bg-error/[0.06] border-error/25';
                if (ind.weighted_changes_ratio <= -0.35) return 'bg-info/[0.06] border-info/25';
                return 'bg-base-100 border-base-200';
            },

            cardLeaderText(ind) {
                const tops = ind.top_stocks || [];
                if (!tops.length) return `${ind.stock_count}종목`;
                const rest = Math.max(0, (Number(ind.stock_count) || 0) - 1);
                return rest > 0 ? `${tops[0].name} 외 ${rest}` : tops[0].name;
            },

            get zoomedSectorObj() {
                if (!this.mobileZoomSector) return null;
                return this.sectors.find((s) => s.sector_code === this.mobileZoomSector) || null;
            },

            /**
             * Desktop: nested 10 sector frames containing 28 industry tiles.
             */
            get desktopLayout() {
                if (this.isMobile || this.containerW <= 0 || this.containerH <= 0) return [];
                const sizeKey = this.sizeMetric === 'amount' ? 'total_amount' : 'total_marcap';
                const sectorInputs = this.sectors.map((s) => ({ ...s, _val: s[sizeKey] || 0 }));
                const outerRects = layoutSquarified(sectorInputs, 0, 0, this.containerW, this.containerH);

                return outerRects.map((outer) => {
                    const sec = outer.item;
                    const showHeader = outer.h >= 46 && outer.w >= 72;
                    const headerH = showHeader ? 22 : 0;
                    const pad = 2;
                    const innerW = Math.max(0, outer.w - pad * 2);
                    const innerH = Math.max(0, outer.h - headerH - pad * 2);

                    const childInputs = (sec.industries || []).map((ind) => ({
                        ...ind,
                        _val: ind[sizeKey] || 0,
                    }));
                    const innerRects = layoutSquarified(childInputs, pad, headerH + pad, innerW, innerH).map((r) => {
                        const ind = r.item;
                        const colorVal = this.colorMetric === 'avg_rs' ? ind.avg_rs : ind.weighted_changes_ratio;
                        const palette = getTilePalette(this.colorMetric, colorVal, this.dark);
                        const typo = computeTileTypography(r.w, r.h);
                        return {
                            ...ind,
                            ...typo,
                            x: r.x,
                            y: r.y,
                            w: r.w,
                            h: r.h,
                            bg: palette.bg,
                            fg: palette.fg,
                            subFg: palette.subFg,
                        };
                    });

                    return {
                        sector_code: sec.sector_code,
                        sector_name: sec.sector_name,
                        weighted_changes_ratio: sec.weighted_changes_ratio,
                        avg_rs: sec.avg_rs,
                        x: outer.x,
                        y: outer.y,
                        w: outer.w,
                        h: outer.h,
                        showHeader,
                        children: innerRects,
                    };
                });
            },

            /**
             * Mobile: 10 sector tiles -> tap to zoom into child industry tiles.
             */
            get mobileLayout() {
                if (!this.isMobile || this.containerW <= 0 || this.containerH <= 0) return [];
                const sizeKey = this.sizeMetric === 'amount' ? 'total_amount' : 'total_marcap';
                const zoomed = this.zoomedSectorObj;

                if (!zoomed) {
                    const inputs = this.sectors.map((s) => ({ ...s, _val: s[sizeKey] || 0 }));
                    return layoutSquarified(inputs, 0, 0, this.containerW, this.containerH).map((r) => {
                        const sec = r.item;
                        const colorVal = this.colorMetric === 'avg_rs' ? sec.avg_rs : sec.weighted_changes_ratio;
                        const palette = getTilePalette(this.colorMetric, colorVal, this.dark);
                        const typo = computeTileTypography(r.w, r.h);
                        return {
                            kind: 'sector',
                            code: sec.sector_code,
                            name: sec.sector_name,
                            raw: sec,
                            ...typo,
                            x: r.x,
                            y: r.y,
                            w: r.w,
                            h: r.h,
                            bg: palette.bg,
                            fg: palette.fg,
                            subFg: palette.subFg,
                            weighted_changes_ratio: sec.weighted_changes_ratio,
                            avg_rs: sec.avg_rs,
                            stock_count: sec.stock_count,
                        };
                    });
                }

                const inputs = (zoomed.industries || []).map((ind) => ({ ...ind, _val: ind[sizeKey] || 0 }));
                return layoutSquarified(inputs, 0, 0, this.containerW, this.containerH).map((r) => {
                    const ind = r.item;
                    const colorVal = this.colorMetric === 'avg_rs' ? ind.avg_rs : ind.weighted_changes_ratio;
                    const palette = getTilePalette(this.colorMetric, colorVal, this.dark);
                    const typo = computeTileTypography(r.w, r.h);
                    return {
                        kind: 'industry',
                        code: ind.industry_group_code,
                        name: ind.industry_group_name,
                        raw: ind,
                        ...typo,
                        x: r.x,
                        y: r.y,
                        w: r.w,
                        h: r.h,
                        bg: palette.bg,
                        fg: palette.fg,
                        subFg: palette.subFg,
                        weighted_changes_ratio: ind.weighted_changes_ratio,
                        avg_rs: ind.avg_rs,
                        stock_count: ind.stock_count,
                    };
                });
            },

            handleMobileTileClick(tile) {
                if (tile.kind === 'sector') {
                    this.mobileZoomSector = tile.code;
                    this.selectedSectorChip = tile.code;
                } else {
                    this.selectIndustry(tile.raw);
                }
            },

            resetMobileZoom() {
                this.mobileZoomSector = '';
                this.selectedSectorChip = '';
            },

            selectIndustry(ind) {
                if (!ind || !ind.industry_group_code) return;
                this.activeIndustryCode = ind.industry_group_code;
                this.activeIndustryName = ind.industry_group_name;
                this.activeSectorName = ind.sector_name;
                this.hovered = null;

                const params = new URLSearchParams();
                params.set('industry_group_code', ind.industry_group_code);
                params.set('market', this.market);
                if (this.date) params.set('date', this.date);

                const target = document.getElementById('sector-drilldown-container');
                if (window.htmx && target) {
                    window.htmx.ajax('GET', `/partials/sectors/stocks?${params.toString()}`, {
                        source: '#sector-drilldown-container',
                        target: '#sector-drilldown-container',
                        swap: 'innerHTML',
                    });
                    this.$nextTick(() => {
                        target.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
                    });
                }
            },

            closeDrilldown() {
                this.activeIndustryCode = '';
                this.activeIndustryName = '';
                this.activeSectorName = '';
                const target = document.getElementById('sector-drilldown-container');
                if (target) target.innerHTML = '';
            },

            showTooltip(item, evt) {
                if (this.isMobile) return;
                this.hovered = item;
                this.moveTooltip(evt);
            },

            moveTooltip(evt) {
                if (!this.hovered || !this.$refs.treemapCanvas) return;
                const rect = this.$refs.treemapCanvas.getBoundingClientRect();
                const rawX = evt.clientX - rect.left + 14;
                const rawY = evt.clientY - rect.top + 14;
                const maxW = Math.max(0, rect.width - 235);
                const maxH = Math.max(0, rect.height - 135);
                this.tooltipX = Math.max(8, Math.min(rawX, maxW));
                this.tooltipY = Math.max(8, Math.min(rawY, maxH));
            },

            hideTooltip() {
                this.hovered = null;
            },

            toggleSort(col) {
                if (this.sortCol === col) {
                    this.sortOrder = this.sortOrder === 'desc' ? 'asc' : 'desc';
                } else {
                    this.sortCol = col;
                    this.sortOrder = col === 'industry_group_name' ? 'asc' : 'desc';
                }
            },

            get sortedIndustries() {
                let list = this.industries;
                if (this.selectedSectorChip) {
                    list = list.filter((i) => i.sector_code === this.selectedSectorChip);
                }
                const col = this.sortCol;
                const mult = this.sortOrder === 'asc' ? 1 : -1;
                return [...list].sort((a, b) => {
                    const av = a[col];
                    const bv = b[col];
                    if (typeof av === 'string' && typeof bv === 'string') {
                        return av.localeCompare(bv, 'ko') * mult;
                    }
                    return ((Number(av) || 0) - (Number(bv) || 0)) * mult;
                });
            },

            fmtPct: formatSignedPct,
        }));

        Alpine.data('sectorStocksTreemap', (items) => ({
            items: items || [],
            sizeMetric: 'marcap',
            colorMetric: 'changes_ratio',
            dark: isDarkTheme(),
            containerW: 0,
            containerH: 0,
            _resizeObs: null,
            _themeObs: null,

            init() {
                const measure = () => {
                    const el = this.$refs.stocksCanvas;
                    if (el) {
                        this.containerW = el.clientWidth;
                        this.containerH = el.clientHeight;
                    }
                };
                this.$nextTick(measure);
                if (typeof ResizeObserver !== 'undefined' && this.$refs.stocksCanvas) {
                    this._resizeObs = new ResizeObserver(measure);
                    this._resizeObs.observe(this.$refs.stocksCanvas);
                }
                if (typeof MutationObserver !== 'undefined') {
                    this._themeObs = new MutationObserver(() => {
                        this.dark = isDarkTheme();
                    });
                    this._themeObs.observe(document.documentElement, {
                        attributes: true,
                        attributeFilter: ['data-theme'],
                    });
                }
            },

            destroy() {
                if (this._resizeObs) this._resizeObs.disconnect();
                if (this._themeObs) this._themeObs.disconnect();
            },

            get tiles() {
                if (this.containerW <= 0 || this.containerH <= 0 || !this.items.length) return [];
                const sizeKey = this.sizeMetric === 'amount' ? 'amount' : 'marcap';
                const inputs = this.items.map((s) => ({ ...s, _val: s[sizeKey] || 0 }));
                return layoutSquarified(inputs, 0, 0, this.containerW, this.containerH).map((r) => {
                    const st = r.item;
                    const colorVal = this.colorMetric === 'avg_rs' ? st.rs : st.changes_ratio;
                    const palette = getTilePalette(this.colorMetric, colorVal, this.dark);
                    const typo = computeTileTypography(r.w, r.h);
                    return {
                        ...st,
                        ...typo,
                        x: r.x,
                        y: r.y,
                        w: r.w,
                        h: r.h,
                        bg: palette.bg,
                        fg: palette.fg,
                        subFg: palette.subFg,
                    };
                });
            },

            openStock(item) {
                openStockDrawerFromItem(item);
            },

            fmtPct: formatSignedPct,
        }));
    }

    if (window.Alpine) {
        registerSectorControllers(window.Alpine);
    } else {
        document.addEventListener('alpine:init', () => registerSectorControllers(window.Alpine));
    }
})();
