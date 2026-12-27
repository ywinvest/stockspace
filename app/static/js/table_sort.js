/**
 * Shared client-side table row sorting utilities for SSR stock tables.
 * Sorts elements by `dataset[col]` with empty/None values pushed to the bottom,
 * numeric comparison when both values are finite numbers, and Korean locale
 * string comparison otherwise.
 */
(() => {
    function isEmptyValue(val) {
        return val === undefined || val === null || val === 'None' || String(val).trim() === '';
    }

    function compareDatasetRows(a, b, col, order = 'asc') {
        const valA = a.dataset?.[col];
        const valB = b.dataset?.[col];

        const emptyA = isEmptyValue(valA);
        const emptyB = isEmptyValue(valB);
        if (emptyA && emptyB) return 0;
        if (emptyA) return 1;
        if (emptyB) return -1;

        const dir = order === 'asc' ? 1 : -1;
        const numA = Number(valA);
        const numB = Number(valB);
        if (Number.isFinite(numA) && Number.isFinite(numB)) {
            return (numA - numB) * dir;
        }

        return String(valA).localeCompare(String(valB), 'ko') * dir;
    }

    function sortRowsByDataset(rows, col, order = 'asc') {
        return rows.sort((a, b) => compareDatasetRows(a, b, col, order));
    }

    function sortTbodyRows(tbody, col, order = 'asc', rowSelector = 'tr.stock-row') {
        if (!tbody) return [];
        const rows = Array.from(tbody.querySelectorAll(rowSelector));
        sortRowsByDataset(rows, col, order);
        const fragment = document.createDocumentFragment();
        rows.forEach((row) => fragment.appendChild(row));
        tbody.appendChild(fragment);
        return rows;
    }

    window.TableSort = {
        compareDatasetRows,
        sortRowsByDataset,
        sortTbodyRows,
    };
})();
