/* ==========================================================================
   dashboard.js — fetches KPI + chart data from /api/dashboard/summary
   and renders animated counters + Chart.js visualizations.
   ========================================================================== */

const chartColors = {
    primary: '#4361ee', success: '#2ec4b6', danger: '#e63946',
    warning: '#ff9f1c', info: '#4cc9f0', purple: '#7209b7'
};

document.addEventListener('DOMContentLoaded', () => {
    loadDashboard();
    loadActivity();
    renderMiniCalendar();
});

function loadDashboard() {
    fetch('/api/dashboard/summary')
        .then(res => res.json())
        .then(data => {
            animateCounter(document.getElementById('kpiTotalStudents'), data.total_students);
            animateCounter(document.getElementById('kpiPresent'), data.today_present);
            animateCounter(document.getElementById('kpiAbsent'), data.today_absent);
            animateCounter(document.getElementById('kpiPct'), Math.round(data.attendance_pct));
            animateCounter(document.getElementById('kpiLate'), data.today_late);
            animateCounter(document.getElementById('kpiMonthPct'), Math.round(data.month_attendance_pct));

            renderDailyChart(data.daily_labels, data.daily_data);
            renderStatusPie(data.status_labels, data.status_data);
            renderWeeklyChart(data.weekly_labels, data.weekly_data);
            renderMonthlyChart(data.monthly_labels, data.monthly_data);
            renderDeptChart(data.dept_labels, data.dept_data);
        })
        .catch(() => showToast('error', 'Failed to load dashboard data'));
}

function renderDailyChart(labels, data) {
    new Chart(document.getElementById('dailyChart'), {
        type: 'line',
        data: {
            labels: labels,
            datasets: [{
                label: 'Present', data: data, borderColor: chartColors.primary,
                backgroundColor: 'rgba(67,97,238,0.1)', tension: 0.4, fill: true, pointRadius: 3,
            }]
        },
        options: { responsive: true, plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true } } }
    });
}

function renderStatusPie(labels, data) {
    const colorMap = { 'Present': chartColors.success, 'Absent': chartColors.danger, 'Late': chartColors.warning, 'Half Day': chartColors.info, 'Holiday': chartColors.purple, 'Leave': '#6c7293' };
    new Chart(document.getElementById('statusPie'), {
        type: 'doughnut',
        data: { labels: labels, datasets: [{ data: data, backgroundColor: labels.map(l => colorMap[l] || '#999') }] },
        options: { responsive: true, plugins: { legend: { position: 'bottom', labels: { boxWidth: 10, font: { size: 11 } } } } }
    });
}

function renderWeeklyChart(labels, data) {
    new Chart(document.getElementById('weeklyChart'), {
        type: 'bar',
        data: { labels: labels, datasets: [{ label: 'Present', data: data, backgroundColor: chartColors.info, borderRadius: 6 }] },
        options: { responsive: true, plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true } } }
    });
}

function renderMonthlyChart(labels, data) {
    new Chart(document.getElementById('monthlyChart'), {
        type: 'bar',
        data: { labels: labels, datasets: [{ label: 'Present', data: data, backgroundColor: chartColors.purple, borderRadius: 6 }] },
        options: { responsive: true, plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true } } }
    });
}

function renderDeptChart(labels, data) {
    new Chart(document.getElementById('deptChart'), {
        type: 'polarArea',
        data: { labels: labels, datasets: [{ data: data, backgroundColor: [chartColors.primary, chartColors.success, chartColors.warning, chartColors.info, chartColors.purple, chartColors.danger] }] },
        options: { responsive: true, plugins: { legend: { position: 'bottom', labels: { boxWidth: 10, font: { size: 10 } } } } }
    });
}

function loadActivity() {
    fetch('/api/dashboard/recent-activity')
        .then(res => res.json())
        .then(data => {
            const container = document.getElementById('activityList');
            if (!data.length) { container.innerHTML = '<p class="text-secondary small">No recent activity.</p>'; return; }
            container.innerHTML = data.map(row => `
                <div class="d-flex align-items-center justify-content-between py-2 border-bottom">
                    <div class="d-flex align-items-center gap-2">
                        <div style="width:34px;height:34px;border-radius:50%;background:var(--bg-body);display:flex;align-items:center;justify-content:center;">
                            <i class="fa-solid fa-user text-secondary" style="font-size:13px;"></i>
                        </div>
                        <div>
                            <div class="fw-semibold" style="font-size:13.5px;">${row.name || row.student_id}</div>
                            <div class="text-secondary" style="font-size:11.5px;">${row.date} at ${row.time}</div>
                        </div>
                    </div>
                    <span class="badge-status ${statusBadgeClass(row.status)}">${row.status}</span>
                </div>
            `).join('');
        })
        .catch(() => {});
}

function renderMiniCalendar() {
    const now = new Date();
    const year = now.getFullYear(), month = now.getMonth();
    const firstDay = new Date(year, month, 1).getDay();
    const daysInMonth = new Date(year, month + 1, 0).getDate();
    const monthName = now.toLocaleString('default', { month: 'long' });

    let html = `<div class="text-center fw-bold mb-2">${monthName} ${year}</div><table><thead><tr>`;
    ['S','M','T','W','T','F','S'].forEach(d => html += `<th class="text-secondary">${d}</th>`);
    html += '</tr></thead><tbody><tr>';

    for (let i = 0; i < firstDay; i++) html += '<td></td>';
    let dayCount = firstDay;
    for (let d = 1; d <= daysInMonth; d++) {
        const isToday = d === now.getDate();
        html += `<td class="${isToday ? 'today' : ''}">${d}</td>`;
        dayCount++;
        if (dayCount % 7 === 0) html += '</tr><tr>';
    }
    html += '</tr></tbody></table>';
    document.getElementById('miniCalendar').innerHTML = html;
}
