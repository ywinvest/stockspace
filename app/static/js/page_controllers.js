(() => {
    if (window.__stockspacePageControllersRegistered) return;
    window.__stockspacePageControllersRegistered = true;

    const PAGE_SIZE = 50;

    function getActiveDateValue() {
        const mobileInput = document.getElementById('mobile-date-input');
        if (window.innerWidth < 768 && mobileInput && mobileInput.value) {
            return mobileInput.value;
        }
        const desktopInput = document.getElementById('domain-date-input');
        if (desktopInput && desktopInput.value) {
            return desktopInput.value;
        }
        return (mobileInput && mobileInput.value) || '';
    }

    function calcBucketDist(items, getKey, keys) {
        const counts = Object.fromEntries(keys.map((k) => [k, 0]));
        for (const item of items) {
            const k = getKey(item);
            if (k in counts) counts[k] += 1;
        }
        const total = items.length;
        const pcts = Object.fromEntries(
            keys.map((k) => [k, total > 0 ? (counts[k] / total) * 100 : 0])
        );
        return { counts, pcts, total };
    }

    function registerControllers(Alpine) {
        Alpine.data('marketRankingControls', (initialTab, initialMarket) => ({
            tab: initialTab || 'rs',
            market: initialMarket || 'ALL',

            init() {
                const header = document.getElementById('ranking-sticky-header');
                const updateHeight = () => {
                    if (header && header.offsetHeight > 0) {
                        document.documentElement.style.setProperty('--ranking-header-height', header.offsetHeight + 'px');
                    }
                };
                updateHeight();
                if (header && typeof ResizeObserver !== 'undefined') {
                    new ResizeObserver(updateHeight).observe(header);
                }
            },

            selectTab(nextTab) {
                if (this.tab === nextTab) return;
                this.tab = nextTab;
                this.fetchRanking();
            },

            selectMarket(nextMarket) {
                if (this.market === nextMarket) return;
                this.market = nextMarket;
                this.fetchRanking();
            },

            fetchRanking() {
                const dateVal = getActiveDateValue();

                const params = new URLSearchParams();
                params.set('tab', this.tab);
                params.set('market', this.market);
                if (dateVal) {
                    params.set('date', dateVal);
                }

                if (window.location.pathname === '/market/ranking') {
                    const pageUrl = new URL(window.location.href);
                    pageUrl.searchParams.set('tab', this.tab);
                    pageUrl.searchParams.set('market', this.market);
                    if (dateVal) {
                        pageUrl.searchParams.set('date', dateVal);
                    } else {
                        pageUrl.searchParams.delete('date');
                    }
                    window.history.replaceState({}, '', pageUrl);
                }

                if (window.htmx) {
                    window.htmx.ajax('GET', `/partials/markets/ranking?${params.toString()}`, {
                        source: '#market-ranking-container',
                        target: '#market-ranking-container',
                    });
                }
            },
        }));

        Alpine.data('rsDashboard', (itemsMeta) => ({
            itemsMeta: itemsMeta || [],
            accelOnly: false,
            market: '',
            amountBucket: '',
            marcapBucket: '',
            viewMode: (() => {
                try {
                    return localStorage.getItem('rsViewMode') === 'card' ? 'card' : 'table';
                } catch (_) {
                    return 'table';
                }
            })(),
            sortCol: 'rs_rank',
            sortOrder: 'asc',
            renderedCount: 0,
            filteredTotal: 0,

            _allRows: [],
            _allCards: [],
            _filteredItems: [],
            _observer: null,
            _payloadMap: null,

            init() {
                const rowTpl = document.getElementById('rs-rows-template');
                if (rowTpl) {
                    this._allRows = Array.from(rowTpl.content.querySelectorAll('tr.stock-row'));
                }
                const cardTpl = document.getElementById('rs-cards-template');
                if (cardTpl) {
                    this._allCards = Array.from(cardTpl.content.querySelectorAll('article.rs-card'));
                }

                this.$nextTick(() => {
                    this.rebuildList();
                    this.setupInfiniteScroll();
                });
            },

            destroy() {
                if (this._observer) {
                    this._observer.disconnect();
                    this._observer = null;
                }
            },

            setupInfiniteScroll() {
                if (this._observer) {
                    this._observer.disconnect();
                }
                const sentinel = document.getElementById('rs-scroll-sentinel');
                if (!sentinel || typeof IntersectionObserver === 'undefined') return;

                this._observer = new IntersectionObserver(
                    (entries) => {
                        if (entries[0] && entries[0].isIntersecting) {
                            this.appendNextBatch();
                        }
                    },
                    { rootMargin: '250px' }
                );
                this._observer.observe(sentinel);
            },

            setViewMode(mode) {
                const next = mode === 'card' ? 'card' : 'table';
                if (this.viewMode === next) return;
                this.viewMode = next;
                try {
                    localStorage.setItem('rsViewMode', this.viewMode);
                } catch (_) {}
                this.$nextTick(() => this.rebuildList());
            },

            setSort(col) {
                if (this.sortCol === col) {
                    this.sortOrder = this.sortOrder === 'desc' ? 'asc' : 'desc';
                } else {
                    this.sortCol = col;
                    this.sortOrder = (col === 'rs_rank' || col === 'name' || col === 'market') ? 'asc' : 'desc';
                }
                this.rebuildList();
            },

            setAccelOnly(val) {
                this.accelOnly = val;
                this.rebuildList();
            },

            toggleAccelOnly() {
                this.accelOnly = !this.accelOnly;
                this.rebuildList();
            },

            toggleMarket(m) {
                this.market = this.market === m ? '' : m;
                this.rebuildList();
            },

            toggleAmount(b) {
                this.amountBucket = this.amountBucket === b ? '' : b;
                this.rebuildList();
            },

            toggleMarcap(b) {
                this.marcapBucket = this.marcapBucket === b ? '' : b;
                this.rebuildList();
            },

            resetFilters() {
                this.accelOnly = false;
                this.market = '';
                this.amountBucket = '';
                this.marcapBucket = '';
                this.rebuildList();
            },

            get hasActiveFilters() {
                return this.accelOnly || this.market !== '' || this.amountBucket !== '' || this.marcapBucket !== '';
            },

            getAmountBucket(amount) {
                const n = Number(amount || 0);
                if (n >= 50000000000) return 'over500';
                if (n >= 10000000000) return '100to500';
                return 'under100';
            },

            getMarcapBucket(marcap) {
                const n = Number(marcap || 0);
                if (n >= 1000000000000) return 'over10000';
                if (n >= 200000000000) return '2000to10000';
                return 'under2000';
            },

            get baseScopedItems() {
                return this.itemsMeta.filter((m) => {
                    if (this.accelOnly && !m.accel) return false;
                    if (this.market && m.market !== this.market) return false;
                    return true;
                });
            },

            get marketDist() {
                const scoped = this.itemsMeta.filter((m) => !this.accelOnly || m.accel);
                return calcBucketDist(
                    scoped,
                    (m) => (m.market === 'KOSPI' ? 'KOSPI' : 'KOSDAQ'),
                    ['KOSPI', 'KOSDAQ']
                );
            },

            get amountDist() {
                return calcBucketDist(
                    this.baseScopedItems,
                    (m) => this.getAmountBucket(m.amount),
                    ['under100', '100to500', 'over500']
                );
            },

            get marcapDist() {
                return calcBucketDist(
                    this.baseScopedItems,
                    (m) => this.getMarcapBucket(m.marcap),
                    ['under2000', '2000to10000', 'over10000']
                );
            },

            matches(isAccel, market, amount, marcap) {
                if (this.accelOnly && !isAccel) return false;
                if (this.market && market !== this.market) return false;
                if (this.amountBucket && this.getAmountBucket(amount) !== this.amountBucket) return false;
                if (this.marcapBucket && this.getMarcapBucket(marcap) !== this.marcapBucket) return false;
                return true;
            },

            get visibleCount() {
                return this.itemsMeta.filter((m) => this.matches(m.accel, m.market, m.amount, m.marcap)).length;
            },

            get hasMore() {
                return this.renderedCount < this.filteredTotal;
            },

            rebuildList() {
                const source = this.viewMode === 'card' ? this._allCards : this._allRows;
                const matched = source.filter((el) =>
                    this.matches(
                        el.dataset.accel === 'true',
                        el.dataset.market || '',
                        el.dataset.amount || 0,
                        el.dataset.marcap || 0
                    )
                );

                if (window.TableSort) {
                    window.TableSort.sortRowsByDataset(matched, this.sortCol, this.sortOrder);
                }

                this._filteredItems = matched;
                this.filteredTotal = matched.length;
                this.renderedCount = 0;

                const tbody = document.getElementById('rs-leader-table-body');
                const cardGrid = document.getElementById('rs-leader-card-grid');
                if (tbody) tbody.textContent = '';
                if (cardGrid) cardGrid.textContent = '';

                this.appendNextBatch();
            },

            appendNextBatch() {
                if (this.renderedCount >= this.filteredTotal) return;
                const container =
                    this.viewMode === 'card'
                        ? document.getElementById('rs-leader-card-grid')
                        : document.getElementById('rs-leader-table-body');
                if (!container) return;

                const nextEnd = Math.min(this.renderedCount + PAGE_SIZE, this.filteredTotal);
                const frag = document.createDocumentFragment();
                for (let i = this.renderedCount; i < nextEnd; i++) {
                    frag.appendChild(this._filteredItems[i].cloneNode(true));
                }
                container.appendChild(frag);
                this.renderedCount = nextEnd;
            },

            handleListClick(event) {
                const target = event.target.closest('[data-code]');
                if (!target) return;
                const code = target.dataset.code;
                if (code) this.openStock(code);
            },

            openStock(code) {
                if (!this._payloadMap) {
                    const el = document.getElementById('rs-drawer-payloads');
                    try {
                        this._payloadMap = el ? JSON.parse(el.textContent || '{}') : {};
                    } catch (_) {
                        this._payloadMap = {};
                    }
                }
                const payload = this._payloadMap[code];
                if (payload) {
                    this.$dispatch('open-stock-drawer', payload);
                }
            },
        }));

        Alpine.data('newHighsDashboard', (history, itemsMeta) => ({
            history: history || [],
            itemsMeta: itemsMeta || [],
            athOnly: false,
            market: '',
            amountBucket: '',
            marcapBucket: '',
            hovered: null,
            viewMode: (() => {
                try {
                    return localStorage.getItem('newHighsViewMode') === 'table' ? 'table' : 'card';
                } catch (_) {
                    return 'card';
                }
            })(),
            sortCol: 'amount',
            sortOrder: 'desc',

            viewWidth: 640,
            viewHeight: 108,
            chartTop: 10,
            chartBottom: 104,

            setViewMode(mode) {
                this.viewMode = mode === 'table' ? 'table' : 'card';
                try {
                    localStorage.setItem('newHighsViewMode', this.viewMode);
                } catch (_) {}
            },
            setSort(col) {
                if (this.sortCol === col) {
                    this.sortOrder = this.sortOrder === 'desc' ? 'asc' : 'desc';
                } else {
                    this.sortCol = col;
                    this.sortOrder = (col === 'name' || col === 'market') ? 'asc' : 'desc';
                }
                const tbody = document.getElementById('new-highs-table-body');
                if (window.TableSort) {
                    window.TableSort.sortTbodyRows(tbody, col, this.sortOrder);
                }
            },
            toggleMarket(m) {
                this.market = this.market === m ? '' : m;
            },
            toggleAmount(b) {
                this.amountBucket = this.amountBucket === b ? '' : b;
            },
            toggleMarcap(b) {
                this.marcapBucket = this.marcapBucket === b ? '' : b;
            },
            resetFilters() {
                this.athOnly = false;
                this.market = '';
                this.amountBucket = '';
                this.marcapBucket = '';
            },
            get hasActiveFilters() {
                return this.athOnly || this.market !== '' || this.amountBucket !== '' || this.marcapBucket !== '';
            },
            getAmountBucket(amount) {
                const n = Number(amount || 0);
                if (n >= 50000000000) return 'over500';
                if (n >= 10000000000) return '100to500';
                return 'under100';
            },
            getMarcapBucket(marcap) {
                const n = Number(marcap || 0);
                if (n >= 1000000000000) return 'over10000';
                if (n >= 200000000000) return '2000to10000';
                return 'under2000';
            },
            getSeriesCounts(day) {
                if (this.market === 'KOSPI') {
                    return { h52: day.kospi_52w_count || 0, ath: day.kospi_ath_count || 0 };
                }
                if (this.market === 'KOSDAQ') {
                    return { h52: day.kosdaq_52w_count || 0, ath: day.kosdaq_ath_count || 0 };
                }
                return { h52: day.high_52w_count || 0, ath: day.ath_count || 0 };
            },
            get chartMax() {
                if (!this.history.length) return 0;
                return this.history.reduce((max, day) => {
                    const c = this.getSeriesCounts(day);
                    const v = this.athOnly ? c.ath : c.h52;
                    return v > max ? v : max;
                }, 0);
            },
            get chartAvg() {
                if (!this.history.length) return 0;
                const sum = this.history.reduce((acc, day) => {
                    const c = this.getSeriesCounts(day);
                    return acc + (this.athOnly ? c.ath : c.h52);
                }, 0);
                return sum / this.history.length;
            },
            get chartAvgLabel() {
                return Number(this.chartAvg.toFixed(1)).toString();
            },
            get chartAvgY() {
                const scaleMax = Math.max(this.chartMax, 1);
                const chartHeight = this.chartBottom - this.chartTop;
                const y = this.chartBottom - (this.chartAvg / scaleMax) * chartHeight;
                return Number(y.toFixed(2));
            },
            get chartBars() {
                const n = this.history.length;
                if (!n) return [];
                const scaleMax = Math.max(this.chartMax, 1);
                const chartHeight = this.chartBottom - this.chartTop;
                const slotWidth = this.viewWidth / n;
                const barWidth = Math.max(8, Math.min(22, slotWidth * 0.64));

                return this.history.map((day, idx) => {
                    const { h52, ath } = this.getSeriesCounts(day);
                    const h52Px = !this.athOnly && h52 > 0 ? (h52 / scaleMax) * chartHeight : 0;
                    const athVal = this.athOnly ? ath : Math.min(ath, h52);
                    const athPx = athVal > 0 ? (athVal / scaleMax) * chartHeight : 0;
                    const x = idx * slotWidth + (slotWidth - barWidth) / 2;

                    return {
                        date: day.date,
                        short_date: day.short_date,
                        h52,
                        ath,
                        x: Number(x.toFixed(2)),
                        width: Number(barWidth.toFixed(2)),
                        y52: Number((this.chartBottom - h52Px).toFixed(2)),
                        h52Px: Number(h52Px.toFixed(2)),
                        yAth: Number((this.chartBottom - athPx).toFixed(2)),
                        athPx: Number(athPx.toFixed(2)),
                        isLatest: idx === n - 1,
                    };
                });
            },
            get baseScopedItems() {
                return this.itemsMeta.filter((m) => {
                    if (this.athOnly && !m.ath) return false;
                    if (this.market && m.market !== this.market) return false;
                    return true;
                });
            },
            get marketDist() {
                const scoped = this.itemsMeta.filter((m) => !this.athOnly || m.ath);
                return calcBucketDist(
                    scoped,
                    (m) => (m.market === 'KOSPI' ? 'KOSPI' : 'KOSDAQ'),
                    ['KOSPI', 'KOSDAQ']
                );
            },
            get amountDist() {
                return calcBucketDist(
                    this.baseScopedItems,
                    (m) => this.getAmountBucket(m.amount),
                    ['under100', '100to500', 'over500']
                );
            },
            get marcapDist() {
                return calcBucketDist(
                    this.baseScopedItems,
                    (m) => this.getMarcapBucket(m.marcap),
                    ['under2000', '2000to10000', 'over10000']
                );
            },
            matches(isAth, market, amount, marcap) {
                if (this.athOnly && !isAth) return false;
                if (this.market && market !== this.market) return false;
                if (this.amountBucket && this.getAmountBucket(amount) !== this.amountBucket) return false;
                if (this.marcapBucket && this.getMarcapBucket(marcap) !== this.marcapBucket) return false;
                return true;
            },
            get visibleCount() {
                return this.itemsMeta.filter((m) => this.matches(m.ath, m.market, m.amount, m.marcap)).length;
            },
        }));

        Alpine.data('stockScreener', (initialFilters, presets) => ({
            f: {
                q: initialFilters.q || '',
                market: initialFilters.market || 'ALL',
                min_rs: initialFilters.min_rs || '',
                rs_accel: initialFilters.rs_accel || '',
                ma_trend: initialFilters.ma_trend || '',
                ma_rising: initialFilters.ma_rising || '',
                new_high: initialFilters.new_high || '',
                from_52w_low: initialFilters.from_52w_low || '',
                vol_ratio: initialFilters.vol_ratio || '',
                marcap: initialFilters.marcap || '',
                min_amount: initialFilters.min_amount || '',
                preset: initialFilters.preset || '',
            },
            presetsMap: Object.fromEntries((presets || []).map((p) => [p.key, p.filters || {}])),
            presetDetailsMap: Object.fromEntries((presets || []).map((p) => [p.key, p])),
            helpPreset: null,
            marketCounts: { ALL: null, KOSPI: null, KOSDAQ: null },
            mobileFiltersOpen: false,
            _searchTimer: null,

            init() {
                const syncCounts = () => {
                    const el = document.getElementById('screener-market-counts');
                    if (!el) return;
                    this.marketCounts = {
                        ALL: Number(el.dataset.all || 0),
                        KOSPI: Number(el.dataset.kospi || 0),
                        KOSDAQ: Number(el.dataset.kosdaq || 0),
                    };
                };
                const container = document.getElementById('screener-results-container');
                if (container) {
                    container.addEventListener('htmx:afterSwap', syncCounts);
                }
                syncCounts();
            },

            get activeDetailCount() {
                let count = 0;
                if (this.f.min_rs) count++;
                if (this.f.rs_accel === '1') count++;
                if (this.f.ma_trend) count++;
                if (this.f.ma_rising) count++;
                if (this.f.new_high) count++;
                if (this.f.from_52w_low) count++;
                if (this.f.vol_ratio) count++;
                if (this.f.marcap) count++;
                if (this.f.min_amount) count++;
                return count;
            },

            openPresetHelp(key) {
                const target = this.presetDetailsMap[key];
                if (!target) return;
                this.helpPreset = target;
            },

            closePresetHelp() {
                this.helpPreset = null;
            },

            applyHelpPreset() {
                if (!this.helpPreset) return;
                const key = this.helpPreset.key;
                this.closePresetHelp();
                if (this.f.preset !== key) {
                    this.applyPreset(key);
                }
            },

            onSearchInput() {
                clearTimeout(this._searchTimer);
                this._searchTimer = setTimeout(() => this.fetchResults(), 300);
            },

            onManualFilterChange() {
                this.f.preset = '';
                this.fetchResults();
            },

            selectMarket(mkt) {
                if (this.f.market === mkt) return;
                this.f.market = mkt;
                this.fetchResults();
            },

            applyPreset(key) {
                if (this.f.preset === key) {
                    this.f.preset = '';
                    this.f.min_rs = '';
                    this.f.rs_accel = '';
                    this.f.ma_trend = '';
                    this.f.ma_rising = '';
                    this.f.new_high = '';
                    this.f.from_52w_low = '';
                    this.f.vol_ratio = '';
                    this.f.marcap = 'over2000';
                    this.f.min_amount = '';
                    this.fetchResults();
                    return;
                }
                const pf = this.presetsMap[key] || {};
                this.f.preset = key;
                this.f.min_rs = pf.min_rs || '';
                this.f.rs_accel = pf.rs_accel || '';
                this.f.ma_trend = pf.ma_trend || '';
                this.f.ma_rising = pf.ma_rising || '';
                this.f.new_high = pf.new_high || '';
                this.f.from_52w_low = pf.from_52w_low || '';
                this.f.vol_ratio = pf.vol_ratio || '';
                this.f.marcap = pf.marcap || '';
                this.f.min_amount = pf.min_amount || '';
                this.fetchResults();
            },

            resetAllFilters() {
                this.f.q = '';
                this.f.market = 'ALL';
                this.f.min_rs = '';
                this.f.rs_accel = '';
                this.f.ma_trend = '';
                this.f.ma_rising = '';
                this.f.new_high = '';
                this.f.from_52w_low = '';
                this.f.vol_ratio = '';
                this.f.marcap = '';
                this.f.min_amount = '';
                this.f.preset = '';
                this.fetchResults();
            },

            buildQueryParams() {
                const params = new URLSearchParams();
                params.set('market', this.f.market);
                params.set('marcap', this.f.marcap);
                if (this.f.q) params.set('q', this.f.q);
                if (this.f.min_rs) params.set('min_rs', this.f.min_rs);
                if (this.f.rs_accel === '1') params.set('rs_accel', '1');
                if (this.f.ma_trend) params.set('ma_trend', this.f.ma_trend);
                if (this.f.ma_rising) params.set('ma_rising', this.f.ma_rising);
                if (this.f.new_high) params.set('new_high', this.f.new_high);
                if (this.f.from_52w_low) params.set('from_52w_low', this.f.from_52w_low);
                if (this.f.vol_ratio) params.set('vol_ratio', this.f.vol_ratio);
                if (this.f.min_amount) params.set('min_amount', this.f.min_amount);
                if (this.f.preset) params.set('preset', this.f.preset);

                const dateVal = getActiveDateValue();
                if (dateVal) {
                    params.set('date', dateVal);
                }
                return params;
            },

            fetchResults() {
                const params = this.buildQueryParams();
                if (window.location.pathname === '/stock/screener') {
                    const pageUrl = new URL(window.location.href);
                    pageUrl.search = params.toString();
                    window.history.replaceState({}, '', pageUrl);
                }

                if (window.htmx) {
                    window.htmx.ajax('GET', `/partials/stocks/screener?${params.toString()}`, {
                        source: '#screener-results-container',
                        target: '#screener-results-container',
                    });
                }
            },
        }));

        Alpine.data('screenerTable', () => ({
            sortCol: 'rank',
            sortOrder: 'asc',
            renderedCount: 0,
            totalRows: 0,
            _allRows: [],
            _observer: null,
            _payloadMap: null,

            init() {
                const tpl = document.getElementById('screener-rows-template');
                if (tpl) {
                    this._allRows = Array.from(tpl.content.querySelectorAll('tr.stock-row'));
                }
                this.totalRows = this._allRows.length;
                this.$nextTick(() => {
                    this.renderFromScratch();
                    this.setupObserver();
                });
            },

            destroy() {
                if (this._observer) {
                    this._observer.disconnect();
                    this._observer = null;
                }
            },

            setupObserver() {
                const sentinel = document.getElementById('screener-scroll-sentinel');
                if (!sentinel || typeof IntersectionObserver === 'undefined') return;
                this._observer = new IntersectionObserver(
                    (entries) => {
                        if (entries[0] && entries[0].isIntersecting) {
                            this.appendNextBatch();
                        }
                    },
                    { rootMargin: '250px' }
                );
                this._observer.observe(sentinel);
            },

            get hasMore() {
                return this.renderedCount < this.totalRows;
            },

            setSort(col) {
                if (this.sortCol === col) {
                    this.sortOrder = this.sortOrder === 'desc' ? 'asc' : 'desc';
                } else {
                    this.sortCol = col;
                    this.sortOrder = (col === 'rank' || col === 'name' || col === 'market') ? 'asc' : 'desc';
                }
                if (window.TableSort) {
                    window.TableSort.sortRowsByDataset(this._allRows, this.sortCol, this.sortOrder);
                }
                this.renderFromScratch();
            },

            renderFromScratch() {
                const tbody = document.getElementById('screener-table-body');
                if (tbody) tbody.textContent = '';
                this.renderedCount = 0;
                this.appendNextBatch();
            },

            appendNextBatch() {
                if (this.renderedCount >= this.totalRows) return;
                const tbody = document.getElementById('screener-table-body');
                if (!tbody) return;

                const nextEnd = Math.min(this.renderedCount + PAGE_SIZE, this.totalRows);
                const frag = document.createDocumentFragment();
                for (let i = this.renderedCount; i < nextEnd; i++) {
                    frag.appendChild(this._allRows[i].cloneNode(true));
                }
                tbody.appendChild(frag);
                this.renderedCount = nextEnd;
            },

            handleListClick(event) {
                const target = event.target.closest('[data-code]');
                if (!target) return;
                const code = target.dataset.code;
                if (!code) return;
                if (!this._payloadMap) {
                    const el = document.getElementById('screener-drawer-payloads');
                    try {
                        this._payloadMap = el ? JSON.parse(el.textContent || '{}') : {};
                    } catch (_) {
                        this._payloadMap = {};
                    }
                }
                const payload = this._payloadMap[code];
                if (payload) {
                    this.$dispatch('open-stock-drawer', payload);
                }
            },
        }));
    }

    window.selectStockspaceDate = function selectStockspaceDate(nextDate) {
        if (!nextDate) return;
        const isMobile = window.innerWidth < 768;
        const mobileInput = document.getElementById('mobile-date-input');
        const desktopInput = document.getElementById('domain-date-input');
        const primaryInput = isMobile && mobileInput ? mobileInput : (desktopInput || mobileInput);

        if (primaryInput) {
            primaryInput.value = nextDate;
            if (mobileInput && mobileInput !== primaryInput) {
                mobileInput.value = nextDate;
            }
            if (desktopInput && desktopInput !== primaryInput) {
                desktopInput.value = nextDate;
            }
            primaryInput.dispatchEvent(new Event('change', { bubbles: true }));
            return;
        }

        const url = new URL(window.location.href);
        url.searchParams.set('date', nextDate);
        window.location.href = url.toString();
    };

    document.addEventListener('click', (event) => {
        const btn = event.target.closest('[data-select-date]');
        if (!btn) return;
        const targetDate = btn.getAttribute('data-select-date');
        if (targetDate) {
            window.selectStockspaceDate(targetDate);
        }
    });

    if (window.Alpine) {
        registerControllers(window.Alpine);
    } else {
        document.addEventListener('alpine:init', () => {
            registerControllers(window.Alpine);
        });
    }
})();
