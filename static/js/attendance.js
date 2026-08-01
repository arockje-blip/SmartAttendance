/* ==========================================================================
   attendance.js — attendance marking grid: load students, mark status,
   bulk-select actions, duplicate-safe via server-side UPSERT.
   ========================================================================== */

const STATUS_OPTIONS = ['Present', 'Absent', 'Late', 'Half Day', 'Holiday', 'Leave'];
let currentStudents = [];

document.addEventListener('DOMContentLoaded', () => {
    loadFilterOptions();
    loadAttendanceGrid();
    document.getElementById('selectAll').addEventListener('change', function() {
        document.querySelectorAll('.row-select').forEach(cb => cb.checked = this.checked);
        updateSummary();
    });
});

function loadFilterOptions() {
    fetch('/api/meta/filters').then(r => r.json()).then(data => {
        fillOptions('attDept', data.departments);
        fillOptions('attYear', data.years);
        fillOptions('attSection', data.sections);
    });
}

function fillOptions(id, items) {
    const sel = document.getElementById(id);
    sel.innerHTML = '<option value="all">All</option>' + items.map(i => `<option value="${i}">${i}</option>`).join('');
}

function loadAttendanceGrid() {
    const date = document.getElementById('attDate').value;
    const dept = document.getElementById('attDept').value;
    const year = document.getElementById('attYear').value;
    const section = document.getElementById('attSection').value;

    const params = new URLSearchParams({ date, department: dept, year, section });
    document.getElementById('attendanceBody').innerHTML = `<tr><td colspan="7" class="text-center py-4"><div class="spinner-border text-primary"></div></td></tr>`;

    fetch(`/api/attendance/students-for-marking?${params}`)
        .then(r => r.json())
        .then(data => {
            currentStudents = data;
            renderGrid(data);
        });
}

function renderGrid(students) {
    const tbody = document.getElementById('attendanceBody');
    if (!students.length) {
        tbody.innerHTML = `<tr><td colspan="7" class="text-center text-secondary py-4">No students match these filters.</td></tr>`;
        updateSummary();
        return;
    }

    tbody.innerHTML = students.map(s => `
        <tr id="row-${s.student_id}">
            <td><input type="checkbox" class="row-select" data-id="${s.student_id}" onchange="updateSummary()"></td>
            <td><img src="/static/images/${s.photo || 'default.png'}" class="avatar-sm" onerror="this.src='https://ui-avatars.com/api/?name=${encodeURIComponent(s.name)}&background=4361ee&color=fff'"></td>
            <td class="fw-semibold">${s.student_id}</td>
            <td>${s.name}</td>
            <td class="text-secondary small">${s.department} / ${s.year} / ${s.section}</td>
            <td><span class="badge-status ${statusBadgeClass(s.attendance_status)}" id="badge-${s.student_id}">${s.attendance_status}</span></td>
            <td>
                <div class="d-flex gap-1 flex-wrap" id="btns-${s.student_id}">
                    ${STATUS_OPTIONS.map(st => `
                        <button class="status-btn ${s.attendance_status === st ? selClass(st) : ''}"
                            onclick="markOne('${s.student_id}', '${st}')">${st}</button>
                    `).join('')}
                </div>
            </td>
        </tr>
    `).join('');
    updateSummary();
}

function selClass(status) {
    const map = { 'Present': 'selected-present', 'Absent': 'selected-absent', 'Late': 'selected-late', 'Half Day': 'selected-halfday', 'Holiday': 'selected-holiday', 'Leave': 'selected-leave' };
    return map[status] || '';
}

function markOne(studentId, status) {
    const date = document.getElementById('attDate').value;
    fetch('/api/attendance/mark', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ student_id: studentId, date, status })
    })
    .then(r => r.json())
    .then(data => {
        document.getElementById(`badge-${studentId}`).textContent = status;
        document.getElementById(`badge-${studentId}`).className = `badge-status ${statusBadgeClass(status)}`;
        document.querySelectorAll(`#btns-${studentId} .status-btn`).forEach(btn => {
            btn.className = 'status-btn' + (btn.textContent === status ? ' ' + selClass(status) : '');
        });
        showToast('success', data.message);
    });
}

function bulkMark(status) {
    const selected = Array.from(document.querySelectorAll('.row-select:checked')).map(cb => cb.dataset.id);
    if (!selected.length) {
        Swal.fire({ icon: 'warning', title: 'No students selected', text: 'Please select at least one student.' });
        return;
    }
    const date = document.getElementById('attDate').value;
    fetch('/api/attendance/bulk-mark', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ student_ids: selected, date, status })
    })
    .then(r => r.json())
    .then(data => {
        showToast('success', data.message);
        loadAttendanceGrid();
    });
}

function markAllPresent() {
    if (!currentStudents.length) return;
    Swal.fire({
        title: 'Mark all as Present?', text: `This will mark ${currentStudents.length} students as Present.`,
        icon: 'question', showCancelButton: true, confirmButtonColor: '#2ec4b6', confirmButtonText: 'Yes, mark all'
    }).then(result => {
        if (result.isConfirmed) {
            const date = document.getElementById('attDate').value;
            const ids = currentStudents.map(s => s.student_id);
            fetch('/api/attendance/bulk-mark', {
                method: 'POST', headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ student_ids: ids, date, status: 'Present' })
            })
            .then(r => r.json())
            .then(data => { showToast('success', data.message); loadAttendanceGrid(); });
        }
    });
}

function updateSummary() {
    const selected = document.querySelectorAll('.row-select:checked').length;
    document.getElementById('gridSummary').textContent = `${selected} of ${currentStudents.length} selected`;
}
