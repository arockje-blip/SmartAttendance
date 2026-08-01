/* ==========================================================================
   reports.js — dynamic report generation table + CSV/Excel/PDF export.
   ========================================================================== */

let reportDataTable = null;

document.addEventListener('DOMContentLoaded', () => {
    const today = new Date().toISOString().split('T')[0];
    const monthAgo = new Date(Date.now() - 30 * 86400000).toISOString().split('T')[0];
    document.getElementById('startDate').value = monthAgo;
    document.getElementById('endDate').value = today;

    fetch('/api/meta/filters').then(r => r.json()).then(data => {
        const sel = document.getElementById('reportDept');
        sel.innerHTML = '<option value="all">All</option>' + data.departments.map(d => `<option value="${d}">${d}</option>`).join('');
    });

    generateReport();
});

function generateReport() {
    const payload = {
        report_type: document.getElementById('reportType').value,
        start_date: document.getElementById('startDate').value,
        end_date: document.getElementById('endDate').value,
        department: document.getElementById('reportDept').value,
    };

    fetch('/api/reports/generate', {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload)
    })
    .then(r => r.json())
    .then(data => renderReportTable(data));
}

function renderReportTable(data) {
    if (reportDataTable) { reportDataTable.destroy(); document.getElementById('reportTable').innerHTML = ''; }

    document.getElementById('reportMeta').textContent = `${data.data.length} records`;

    if (!data.columns.length) {
        document.getElementById('reportTable').innerHTML = '<tr><td class="text-secondary text-center py-4">No data found for these filters.</td></tr>';
        return;
    }

    const thead = `<thead><tr>${data.columns.map(c => `<th>${formatColName(c)}</th>`).join('')}</tr></thead>`;
    const tbody = `<tbody>${data.data.map(row => `<tr>${data.columns.map(c => `<td>${formatCell(row[c])}</td>`).join('')}</tr>`).join('')}</tbody>`;
    document.getElementById('reportTable').innerHTML = thead + tbody;

    reportDataTable = $('#reportTable').DataTable({ pageLength: 15, responsive: true });
}

function formatColName(name) {
    return name.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase());
}

function formatCell(val) {
    if (val === null || val === undefined) return '-';
    return val;
}

function exportReport(format) {
    const payload = {
        report_type: document.getElementById('reportType').value,
        start_date: document.getElementById('startDate').value,
        end_date: document.getElementById('endDate').value,
        department: document.getElementById('reportDept').value,
        format: format,
    };

    Swal.fire({ title: 'Preparing export...', didOpen: () => Swal.showLoading(), allowOutsideClick: false });

    fetch('/api/reports/export', {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload)
    })
    .then(res => res.blob())
    .then(blob => {
        Swal.close();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `report.${format === 'excel' ? 'xlsx' : format}`;
        document.body.appendChild(a);
        a.click();
        a.remove();
        showToast('success', 'Report exported successfully');
    })
    .catch(() => Swal.fire({ icon: 'error', title: 'Export failed' }));
}
