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
            marketWeightedReturn: Number(payload?.market_weighted_changes_ratio) || 0,
            sectors: payload?.sectors || [],
            industryGroups: payload?.industry_groups || payload?.industries || [],
            industries: payload?.industries || [],

            viewMode: 'card',             // 'card' (default) | 'heatmap'
            level: 'industry_group',      // 'sector' | 'industry_group' (default)
            sizeMetric: 'amount',         // 'amount' (거래대금) | 'marcap' (시가총액)
            colorMetric: 'changes_ratio', // fixed to changes_ratio

            zoomSectorCode: '',
            zoomIndustryGroupCode: '',
            zoomIndustryCode: '',
            zoomStockLabel: '',
            stockZoomActive: false,
            stockZoomLoading: false,
            _zoomedFromLevel: '',
            _cameFromSectorZoom: false,
            selectedSectorChip: '',
            activeStockCode: '',
            activeStockName: '',
            activeSectorName: '',

            sortCol: 'weighted_changes_ratio',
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
                if (mode === 'heatmap' && (!this.stockZoomActive || this.stockZoomLoading)) {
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

            get zoomedSectorObj() {
                if (!this.zoomSectorCode) return null;
                return this.sectors.find((s) => s.sector_code === this.zoomSectorCode) || null;
            },

            get zoomedIndustryGroupObj() {
                if (!this.zoomIndustryGroupCode) return null;
                return this.industryGroups.find((g) => g.industry_group_code === this.zoomIndustryGroupCode) || null;
            },

            get zoomedIndustryObj() {
                if (!this.zoomIndustryCode) return null;
                return this.industries.find((i) => i.industry_code === this.zoomIndustryCode) || null;
            },

            get isZoomed() {
                return Boolean(this.zoomSectorCode || this.zoomIndustryGroupCode || this.stockZoomActive);
            },

            get canGoBack() {
                return this.stockZoomActive || Boolean(this.zoomIndustryGroupCode) || Boolean(this.zoomSectorCode) || this.level !== 'sector';
            },

            get headerTitle() {
                if (this.stockZoomActive) {
                    return (
                        this.zoomStockLabel ||
                        this.zoomedIndustryGroupObj?.industry_group_name ||
                        this.zoomedSectorObj?.sector_name ||
                        '종목'
                    );
                }
                if (this.zoomedIndustryGroupObj) return this.zoomedIndustryGroupObj.industry_group_name;
                if (this.zoomedSectorObj) return this.zoomedSectorObj.sector_name;
                return this.level === 'sector' ? '섹터' : '산업군';
            },

            get headerCount() {
                if (this.stockZoomActive) {
                    if (this.zoomedIndustryObj) return this.zoomedIndustryObj.stock_count;
                    if (this.zoomedIndustryGroupObj) return this.zoomedIndustryGroupObj.stock_count;
                    if (this.zoomedSectorObj) return this.zoomedSectorObj.stock_count;
                    return '';
                }
                return this.currentItems.length;
            },

            get headerReturn() {
                if (this.stockZoomActive && this.zoomedIndustryObj) {
                    return this.zoomedIndustryObj.weighted_changes_ratio;
                }
                if (this.zoomedIndustryGroupObj) {
                    return this.zoomedIndustryGroupObj.weighted_changes_ratio;
                }
                if (this.zoomedSectorObj) {
                    return this.zoomedSectorObj.weighted_changes_ratio;
                }
                return this.marketWeightedReturn;
            },

            get effectiveLevel() {
                if (this.zoomIndustryGroupCode) return 'industry';
                if (this.zoomSectorCode) return 'industry_group';
                return this.level;
            },

            get effectiveLevelLabel() {
                const lvl = this.effectiveLevel;
                if (lvl === 'sector') return '섹터';
                if (lvl === 'industry_group') return '산업군';
                return '업종';
            },

            itemCode(item, lvl) {
                const target = lvl || this.effectiveLevel;
                if (target === 'sector') return item.sector_code;
                if (target === 'industry_group') return item.industry_group_code;
                return item.industry_code;
            },

            itemName(item, lvl) {
                const target = lvl || this.effectiveLevel;
                if (target === 'sector') return item.sector_name;
                if (target === 'industry_group') return item.industry_group_name;
                return item.industry_name;
            },

            itemSubLabel(item, lvl) {
                const target = lvl || this.effectiveLevel;
                if (target === 'sector') return `${item.child_count || 0}개 산업군`;
                if (target === 'industry_group') {
                    return (item.child_count || 0) > 1 ? `${item.child_count}업종` : '';
                }
                return '';
            },

            itemWillZoom(item, lvl) {
                const target = lvl || this.effectiveLevel;
                if (target === 'sector') return true;
                if (target === 'industry_group') return (Number(item.child_count) || 0) > 1;
                return false;
            },

            itemParentPath(item, lvl) {
                const target = lvl || this.effectiveLevel;
                if (target === 'sector') return '';
                if (target === 'industry_group') return item.sector_name || '';
                return item.sector_name && item.industry_group_name
                    ? `${item.sector_name} > ${item.industry_group_name}`
                    : (item.industry_group_name || item.sector_name || '');
            },

            get currentItems() {
                if (this.zoomIndustryGroupCode) {
                    return this.industries.filter(
                        (i) => i.industry_group_code === this.zoomIndustryGroupCode
                    );
                }
                if (this.zoomSectorCode) {
                    return this.industryGroups.filter((g) => g.sector_code === this.zoomSectorCode);
                }
                if (this.level === 'sector') return this.sectors;
                return this.industryGroups;
            },

            get visibleCards() {
                const key = this.sizeMetric === 'marcap' ? 'total_marcap' : 'total_amount';
                return [...this.currentItems].sort((a, b) => (Number(b[key]) || 0) - (Number(a[key]) || 0));
            },

            cardBarColor(item) {
                const val = this.colorMetric === 'avg_rs' ? item.avg_rs : item.weighted_changes_ratio;
                return getTilePalette(this.colorMetric, val, this.dark).bg;
            },

            cardBgTint(item) {
                if (this.colorMetric === 'avg_rs') {
                    if (item.avg_rs >= 65) return 'bg-error/[0.06] border-error/25';
                    if (item.avg_rs >= 55) return 'bg-warning/[0.06] border-warning/25';
                    return 'bg-base-100 border-base-200';
                }
                if (item.weighted_changes_ratio >= 0.35) return 'bg-error/[0.06] border-error/25';
                if (item.weighted_changes_ratio <= -0.35) return 'bg-info/[0.06] border-info/25';
                return 'bg-base-100 border-base-200';
            },

            cardLeaderText(item) {
                const tops = item.top_stocks || [];
                if (!tops.length) return `${item.stock_count}종목`;
                const rest = Math.max(0, (Number(item.stock_count) || 0) - 1);
                return rest > 0 ? `${tops[0].name} 외 ${rest}` : tops[0].name;
            },

            /**
             * Use nested 10-sector frames on desktop when showing all 28 industry groups unzoomed.
             */
            get useNestedHeatmap() {
                return (
                    !this.isMobile &&
                    !this.isZoomed &&
                    this.level === 'industry_group'
                );
            },

            /**
             * Desktop nested layout: 10 sector frames containing 28 industry groups.
             */
            get desktopNestedLayout() {
                if (!this.useNestedHeatmap || this.containerW <= 0 || this.containerH <= 0) return [];
                const sizeKey = this.sizeMetric === 'amount' ? 'total_amount' : 'total_marcap';
                const childLvl = 'industry_group';

                const sectorInputs = this.sectors.map((s) => ({ ...s, _val: s[sizeKey] || 0 }));
                const outerRects = layoutSquarified(sectorInputs, 0, 0, this.containerW, this.containerH);

                return outerRects.map((outer) => {
                    const sec = outer.item;
                    const showHeader = outer.h >= 46 && outer.w >= 72;
                    const headerH = showHeader ? 22 : 0;
                    const pad = 2;
                    const innerW = Math.max(0, outer.w - pad * 2);
                    const innerH = Math.max(0, outer.h - headerH - pad * 2);

                    const childInputs = (sec.industry_groups || []).map((child) => ({
                        ...child,
                        _val: child[sizeKey] || 0,
                    }));
                    const innerRects = layoutSquarified(childInputs, pad, headerH + pad, innerW, innerH).map((r) => {
                        const child = r.item;
                        const colorVal = this.colorMetric === 'avg_rs' ? child.avg_rs : child.weighted_changes_ratio;
                        const palette = getTilePalette(this.colorMetric, colorVal, this.dark);
                        const typo = computeTileTypography(r.w, r.h);
                        return {
                            ...child,
                            _level: childLvl,
                            _code: this.itemCode(child, childLvl),
                            _name: this.itemName(child, childLvl),
                            _willZoom: this.itemWillZoom(child, childLvl),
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
             * Flat full-canvas treemap layout:
             * - Desktop: when level === 'sector' OR zoomed into a sector/industry_group
             * - Mobile: always renders currentItems directly (starts at 28 industry groups, backs out to 10 sectors)
             */
            get flatHeatmapLayout() {
                if (this.useNestedHeatmap || this.containerW <= 0 || this.containerH <= 0) return [];
                const sizeKey = this.sizeMetric === 'amount' ? 'total_amount' : 'total_marcap';
                const items = this.currentItems;
                const tileLvl = this.effectiveLevel;

                const inputs = items.map((item) => ({ ...item, _val: item[sizeKey] || 0 }));
                return layoutSquarified(inputs, 0, 0, this.containerW, this.containerH).map((r) => {
                    const item = r.item;
                    const colorVal = this.colorMetric === 'avg_rs' ? item.avg_rs : item.weighted_changes_ratio;
                    const palette = getTilePalette(this.colorMetric, colorVal, this.dark);
                    const typo = computeTileTypography(r.w, r.h);
                    return {
                        ...item,
                        _level: tileLvl,
                        _code: this.itemCode(item, tileLvl),
                        _name: this.itemName(item, tileLvl),
                        _willZoom: this.itemWillZoom(item, tileLvl),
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

            clearStockZoom() {
                this.stockZoomActive = false;
                this.stockZoomLoading = false;
                this.zoomIndustryCode = '';
                this.zoomStockLabel = '';
                this._zoomedFromLevel = '';
                this.activeStockCode = '';
                this.activeStockName = '';
                this.activeSectorName = '';
                const slot = document.getElementById('sector-stocks-canvas-slot');
                if (slot) slot.innerHTML = '';
                if (this.viewMode === 'heatmap') {
                    this.$nextTick(() => {
                        if (this._measureFn) this._measureFn();
                    });
                }
            },

            goToSectors() {
                this.clearStockZoom();
                this.level = 'sector';
                this.zoomSectorCode = '';
                this.zoomIndustryGroupCode = '';
                this._cameFromSectorZoom = false;
                this.selectedSectorChip = '';
                this.hovered = null;
            },

            goToAllIndustryGroups() {
                this.clearStockZoom();
                this.level = 'industry_group';
                this.zoomSectorCode = '';
                this.zoomIndustryGroupCode = '';
                this._cameFromSectorZoom = false;
                this.selectedSectorChip = '';
                this.hovered = null;
            },

            resetZoom() {
                this.goToSectors();
            },

            zoomToSector(sectorCode) {
                if (!sectorCode) return;
                this.clearStockZoom();
                this.level = 'industry_group';
                this.zoomSectorCode = sectorCode;
                this.zoomIndustryGroupCode = '';
                this._cameFromSectorZoom = true;
                this.selectedSectorChip = sectorCode;
                this.hovered = null;
            },

            zoomToIndustryGroup(group) {
                if (!group || !group.industry_group_code) return;
                const wasInSectorZoom = Boolean(this.zoomSectorCode && !this.zoomIndustryGroupCode);
                this.clearStockZoom();
                this.level = 'industry_group';
                this.zoomSectorCode = group.sector_code || '';
                this.zoomIndustryGroupCode = group.industry_group_code;
                if (wasInSectorZoom) {
                    this._cameFromSectorZoom = true;
                }
                this.selectedSectorChip = group.sector_code || '';
                this.hovered = null;
            },

            zoomOutOneStep() {
                if (this.stockZoomActive) {
                    const prevFrom = this._zoomedFromLevel;
                    this.clearStockZoom();
                    if (prevFrom === 'single_group') {
                        this.zoomIndustryGroupCode = '';
                        if (!this._cameFromSectorZoom) {
                            this.zoomSectorCode = '';
                            this.selectedSectorChip = '';
                        }
                    }
                    this.hovered = null;
                    return;
                }
                if (this.zoomIndustryGroupCode) {
                    this.zoomIndustryGroupCode = '';
                    if (!this._cameFromSectorZoom) {
                        this.zoomSectorCode = '';
                        this.selectedSectorChip = '';
                    }
                    this.hovered = null;
                    return;
                }
                if (this.zoomSectorCode) {
                    this.goToSectors();
                    return;
                }
                if (this.level === 'industry_group') {
                    this.goToSectors();
                }
            },

            handleItemClick(item, lvl) {
                if (!item) return;
                const targetLvl = lvl || item._level || this.effectiveLevel;
                this.hovered = null;

                if (targetLvl === 'sector') {
                    this.zoomToSector(item.sector_code);
                    return;
                }

                if (targetLvl === 'industry_group') {
                    const children = this.industries.filter(
                        (i) => i.industry_group_code === item.industry_group_code
                    );
                    if (children.length > 1) {
                        this.zoomToIndustryGroup(item);
                        return;
                    }
                    const wasInSectorZoom = Boolean(this.zoomSectorCode);
                    this._cameFromSectorZoom = wasInSectorZoom;
                    this.zoomSectorCode = item.sector_code || '';
                    this.zoomIndustryGroupCode = item.industry_group_code;
                    this._zoomedFromLevel = 'single_group';
                    this.loadStocks({
                        industry_group_code: item.industry_group_code,
                        code: item.industry_group_code,
                        name: item.industry_group_name,
                        sector_name: item.sector_name,
                    });
                    return;
                }

                this.zoomSectorCode = item.sector_code || this.zoomSectorCode;
                this.zoomIndustryGroupCode = item.industry_group_code || this.zoomIndustryGroupCode;
                this.zoomIndustryCode = item.industry_code || '';
                this._zoomedFromLevel = 'industry_child';
                this.loadStocks({
                    industry_code: item.industry_code,
                    industry_group_code: item.industry_group_code,
                    code: item.industry_code,
                    name: item.industry_name,
                    sector_name: item.sector_name,
                });
            },

            selectIndustry(ind) {
                if (!ind) return;
                this.handleItemClick(ind, 'industry_group');
            },

            loadZoomedStocks() {
                if (this.zoomedIndustryGroupObj) {
                    const g = this.zoomedIndustryGroupObj;
                    this._zoomedFromLevel = 'group_all';
                    this.loadStocks({
                        industry_group_code: g.industry_group_code,
                        code: g.industry_group_code,
                        name: g.industry_group_name,
                        sector_name: g.sector_name,
                    });
                } else if (this.zoomedSectorObj) {
                    const s = this.zoomedSectorObj;
                    this._zoomedFromLevel = 'sector_all';
                    this.loadStocks({
                        sector_code: s.sector_code,
                        code: s.sector_code,
                        name: s.sector_name,
                        sector_name: s.sector_name,
                    });
                }
            },

            loadStocks({ sector_code = '', industry_group_code = '', industry_code = '', code = '', name = '', sector_name = '' }) {
                if (!sector_code && !industry_group_code && !industry_code) return;
                this.activeStockCode = code || industry_code || industry_group_code || sector_code;
                this.activeStockName = name;
                this.activeSectorName = sector_name;
                this.zoomStockLabel = industry_code ? name : '';
                this.stockZoomActive = true;
                this.stockZoomLoading = true;
                this.hovered = null;

                const params = new URLSearchParams();
                if (industry_code) {
                    params.set('industry_code', industry_code);
                } else if (industry_group_code) {
                    params.set('industry_group_code', industry_group_code);
                } else if (sector_code) {
                    params.set('sector_code', sector_code);
                }
                params.set('market', this.market);
                if (this.date) params.set('date', this.date);

                const target = document.getElementById('sector-stocks-canvas-slot');
                if (window.htmx && target) {
                    target.innerHTML = '';
                    window.htmx.ajax('GET', `/partials/sectors/stocks?${params.toString()}`, {
                        source: '#sector-stocks-canvas-slot',
                        target: '#sector-stocks-canvas-slot',
                        swap: 'innerHTML',
                    }).finally(() => {
                        this.stockZoomLoading = false;
                    });
                } else {
                    this.stockZoomLoading = false;
                }
            },

            closeDrilldown() {
                this.zoomOutOneStep();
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
                const maxW = Math.max(0, rect.width - 245);
                const maxH = Math.max(0, rect.height - 155);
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
                    this.sortOrder = col === '_name' ? 'asc' : 'desc';
                }
            },

            get sortedTableItems() {
                let list = this.currentItems;
                if (!this.isZoomed && this.effectiveLevel !== 'sector' && this.selectedSectorChip) {
                    list = list.filter((i) => i.sector_code === this.selectedSectorChip);
                }
                const col = this.sortCol;
                const mult = this.sortOrder === 'asc' ? 1 : -1;
                const lvl = this.effectiveLevel;
                return [...list].sort((a, b) => {
                    const av = col === '_name' ? this.itemName(a, lvl) : a[col];
                    const bv = col === '_name' ? this.itemName(b, lvl) : b[col];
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
            showAllCards: false,
            stockCanvasW: 0,
            stockCanvasH: 0,
            hoveredStock: null,
            stockTooltipX: 0,
            stockTooltipY: 0,
            _resizeObs: null,
            _measureFn: null,

            init() {
                const measure = () => {
                    const el = this.$refs.stocksCanvas;
                    if (el && el.clientWidth > 0 && el.clientHeight > 0) {
                        this.stockCanvasW = el.clientWidth;
                        this.stockCanvasH = el.clientHeight;
                    }
                };
                this._measureFn = measure;
                this.$nextTick(measure);

                if (typeof ResizeObserver !== 'undefined' && this.$refs.stocksCanvas) {
                    this._resizeObs = new ResizeObserver(measure);
                    this._resizeObs.observe(this.$refs.stocksCanvas);
                }
                window.addEventListener('resize', measure, { passive: true });

                this.$watch('viewMode', (mode) => {
                    this.hoveredStock = null;
                    if (mode === 'heatmap') {
                        this.$nextTick(() => {
                            if (this._measureFn) this._measureFn();
                            if (typeof ResizeObserver !== 'undefined' && this.$refs.stocksCanvas && !this._resizeObs) {
                                this._resizeObs = new ResizeObserver(this._measureFn);
                                this._resizeObs.observe(this.$refs.stocksCanvas);
                            }
                        });
                    }
                });
            },

            destroy() {
                if (this._resizeObs) this._resizeObs.disconnect();
            },

            get sortedStocks() {
                const sizeKey = this.sizeMetric === 'marcap' ? 'marcap' : 'amount';
                return [...this.items].sort((a, b) => (Number(b[sizeKey]) || 0) - (Number(a[sizeKey]) || 0));
            },

            get visibleStockCards() {
                const sorted = this.sortedStocks;
                return this.showAllCards ? sorted : sorted.slice(0, 30);
            },

            stockBarColor(st) {
                const val = this.colorMetric === 'avg_rs' ? st.rs : st.changes_ratio;
                return getTilePalette(this.colorMetric, val, this.dark).bg;
            },

            stockBgTint(st) {
                if (this.colorMetric === 'avg_rs') {
                    if (st.rs >= 80) return 'bg-error/[0.06] border-error/25';
                    if (st.rs >= 65) return 'bg-warning/[0.06] border-warning/25';
                    return 'bg-base-100 border-base-200';
                }
                if (st.changes_ratio >= 0.35) return 'bg-error/[0.06] border-error/25';
                if (st.changes_ratio <= -0.35) return 'bg-info/[0.06] border-info/25';
                return 'bg-base-100 border-base-200';
            },

            get tiles() {
                if (this.stockCanvasW <= 0 || this.stockCanvasH <= 0 || !this.items.length) return [];
                const sizeKey = this.sizeMetric === 'amount' ? 'amount' : 'marcap';
                const topItems = this.sortedStocks.slice(0, 35);
                const inputs = topItems.map((s) => ({ ...s, _val: Number(s[sizeKey]) || 0 }));
                return layoutSquarified(inputs, 0, 0, this.stockCanvasW, this.stockCanvasH).map((r) => {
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

            showStockTooltip(item, evt) {
                if (this.isMobile) return;
                this.hoveredStock = item;
                this.moveStockTooltip(evt);
            },

            moveStockTooltip(evt) {
                if (!this.hoveredStock || !this.$refs.stocksCanvas) return;
                const rect = this.$refs.stocksCanvas.getBoundingClientRect();
                const rawX = evt.clientX - rect.left + 14;
                const rawY = evt.clientY - rect.top + 14;
                const maxW = Math.max(0, rect.width - 235);
                const maxH = Math.max(0, rect.height - 155);
                this.stockTooltipX = Math.max(8, Math.min(rawX, maxW));
                this.stockTooltipY = Math.max(8, Math.min(rawY, maxH));
            },

            hideStockTooltip() {
                this.hoveredStock = null;
            },

            openStock(item) {
                this.hoveredStock = null;
                openStockDrawerFromItem(item);
            },

            fmtPrice(v) {
                return Number(v || 0).toLocaleString('ko-KR');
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
