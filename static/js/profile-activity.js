(() => {
    const monthFormatter = new Intl.DateTimeFormat('uz-UZ', { month: 'short' });

    function initializeCalendar(scrollArea) {
        const grid = scrollArea.querySelector('.activity-calendar-grid');
        const months = scrollArea.querySelector('.activity-months');
        if (!grid || !months) return;

        const days = Array.from(grid.querySelectorAll('[data-activity-date]'));
        if (!days.length) return;

        const columnCount = Math.ceil(grid.children.length / 7);
        months.style.gridTemplateColumns = `repeat(${columnCount}, 14px)`;
        let lastMonth = '';
        days.forEach((cell, index) => {
            const dateValue = cell.dataset.activityDate;
            const [year, month, day] = dateValue.split('-').map(Number);
            const date = new Date(Date.UTC(year, month - 1, day));
            const monthKey = `${year}-${month}`;
            const column = Math.floor((grid.querySelectorAll('.activity-day-spacer').length + index) / 7) + 1;
            const count = Number(cell.dataset.activityCount || 0);

            cell.title = `${dateValue}: ${count} ta urinish`;
            cell.setAttribute('aria-label', `${dateValue}: ${count} ta urinish`);
            if (monthKey !== lastMonth) {
                const label = document.createElement('span');
                label.className = 'activity-month';
                label.style.gridColumn = String(column);
                label.textContent = monthFormatter.format(date);
                months.appendChild(label);
                lastMonth = monthKey;
            }
        });

        requestAnimationFrame(() => {
            scrollArea.scrollLeft = scrollArea.scrollWidth;
        });
    }

    function initialize() {
        document.querySelectorAll('.activity-calendar-scroll').forEach(initializeCalendar);
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', initialize, { once: true });
    } else {
        initialize();
    }
})();
