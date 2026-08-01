/* ==========================================================================
   analytics.js — statistics cards, top/bottom performers, department
   comparison chart, trend prediction chart, and attendance heatmap.
   ========================================================================== */

document.addEventListener('DOMContentLoaded', () => {
    loadStatistics();
    loadTopBottom();
    loadDeptComparison();
    loadPrediction();
    loadHeatmap();
});

function loadStatistics() {
    fetch('/api/analytics/statistics').then(r => r.json()).then(data => {
        if (!data || Object.keys(data).length === 0) return;
        const cards = [
            { label: 'Mean Attendance', value: data.mean + '%', icon: 'fa-chart-simple', color: 'bg-grad-primary' },
            { label: 'Median Attendance', value: data.median + '%', icon: 'fa-scale-balanced', color: 'bg-grad-info' },
            { label: 'Mode Attendance', value: data.mode + '%', icon: 'fa-star', color: 'bg-grad-warning' },
            { label: 'Std Deviation', value: data.std_dev, icon: 'fa-wave-square', color: 'bg-grad-purple' },
            { label: 'Variance', value: data.variance, icon: 'fa-square-root-variable', color: 'bg-grad-success' },
            { label: 'Range (Min–Max)', value: `${data.min}–${data.max}%`, icon: 'fa-arrows-left-right', color: 'bg-grad-danger' },
        ];
        document.getElementById('statCards').innerHTML = cards.map(c => `
            <div class="col-6 col-md-4 col-xl-2">
                <div class="stat-card">
                    <div class="stat-icon ${c.color}"><i class="fa-solid ${c.icon}"></i></div>
                    <p class="stat-value" style="font-size:20px;">${c.value}</p>
                    <p class="stat-label">${c.label}</p>
                </div>
            </div>
        `).join('');
    });
}

function loadTopBottom() {
    fetch('/api/analytics/top-bottom?n=5').then(r => r.json()).then(data => {
        document.getElementById('topPerformers').innerHTML = renderPerformerList(data.top, true);
        document.getElementById('bottomPerformers').innerHTML = renderPerformerList(data.bottom, false);
    });
}

function renderPerformerList(list, isTop) {
    if (!list.length) return '<p class="text-secondary small">No data available.</p>';
    return list.map((s, i) => `
        <div class="d-flex align-items-center justify-content-between py-2 ${i < list.length - 1 ? 'border-bottom' : ''}">
            <div class="d-flex align-items-center gap-2">
                <div style="width:30px;height:30px;border-radius:50%;background:${isTop ? '#2ec4b6' : '#e63946'};display:flex;align-items:center;justify-content:center;color:#fff;font-size:12px;font-weight:700;">${i + 1}</div>
                <div>
                    <div class="fw-semibold" style="font-size:13.5px;">${s.name}</div>
                    <div class="text-secondary" style="font-size:11.5px;">${s.department}</div>
                </div>
            </div>
            <span class="fw-bold" style="color:${isTop ? '#0d9488' : '#e63946'};">${s.attendance_pct}%</span>
        </div>
    `).join('');
}

function loadDeptComparison() {
    fetch('/api/analytics/department-comparison').then(r => r.json()).then(data => {
        new Chart(document.getElementById('deptCompareChart'), {
            type: 'bar',
            data: { labels: data.labels, datasets: [{ label: 'Attendance %', data: data.data, backgroundColor: '#4361ee', borderRadius: 8 }] },
            options: { indexAxis: 'y', responsive: true, plugins: { legend: { display: false } }, scales: { x: { beginAtZero: true, max: 100 } } }
        });
    });
}

function loadPrediction() {
    fetch('/api/analytics/prediction').then(r => r.json()).then(data => {
        new Chart(document.getElementById('predictionChart'), {
            type: 'line',
            data: {
                labels: data.labels,
                datasets: [
                    { label: 'Actual', data: data.actual, borderColor: '#4361ee', backgroundColor: 'rgba(67,97,238,0.1)', tension: 0.3, spanGaps: false },
                    { label: 'Predicted', data: data.predicted, borderColor: '#ff9f1c', borderDash: [6, 4], tension: 0.3, spanGaps: true }
                ]
            },
            options: { responsive: true, plugins: { legend: { position: 'bottom' } }, scales: { y: { beginAtZero: true, max: 100 } } }
        });
    });
}

function loadHeatmap() {
    fetch('/api/analytics/heatmap').then(r => r.json()).then(data => {
        if (!data.students.length) {
            document.getElementById('heatmapContainer').innerHTML = '<p class="text-secondary small">No attendance data available.</p>';
            return;
        }
        let html = `<table style="border-collapse:collapse;"><thead><tr><th style="text-align:left; padding:4px 8px; position:sticky; left:0; background:var(--bg-surface);">Student</th>`;
        data.dates.forEach(d => html += `<th style="font-size:9px; padding:2px; writing-mode:vertical-lr;">${d}</th>`);
        html += `<th style="padding:4px 8px;">%</th></tr></thead><tbody>`;

        data.students.slice(0, 25).forEach((name, idx) => {
            html += `<tr><td style="font-size:11px; padding:4px 8px; white-space:nowrap; position:sticky; left:0; background:var(--bg-surface);">${name}</td>`;
            data.matrix[idx].forEach(val => {
                const color = val === 1 ? '#2ec4b6' : '#e9ecf5';
                html += `<td style="padding:1px;"><div class="heatmap-cell" style="background:${color};"></div></td>`;
            });
            html += `<td style="font-size:11px; font-weight:700; padding:4px 8px;">${data.row_pct[idx]}%</td></tr>`;
        });
        html += '</tbody></table>';
        if (data.students.length > 25) html += `<p class="text-secondary small mt-2">Showing 25 of ${data.students.length} students.</p>`;
        document.getElementById('heatmapContainer').innerHTML = html;
    });
}
