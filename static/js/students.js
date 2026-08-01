/* ==========================================================================
   students.js — DataTables-powered student list + CRUD modal logic.
   ========================================================================== */

let studentsTable;
let allStudents = [];

document.addEventListener('DOMContentLoaded', () => {
    initTable();
    loadFilters();
    loadStudents();

    document.getElementById('searchInput').addEventListener('keyup', debounce(applySearch, 300));
    document.getElementById('importFile').addEventListener('change', handleImport);
});

function initTable() {
    studentsTable = $('#studentsTable').DataTable({
        columns: [
            { data: 'photo', render: p => `<img src="/static/images/${p || 'default.png'}" class="avatar-sm" onerror="this.src='https://ui-avatars.com/api/?name=S&background=4361ee&color=fff'">` },
            { data: 'student_id' },
            { data: 'name' },
            { data: 'department' },
            { data: 'year' },
            { data: 'section' },
            { data: 'roll_number' },
            { data: 'phone' },
            {
                data: null, orderable: false,
                render: (data, type, row) => `
                    <button class="btn btn-sm btn-outline-primary me-1" onclick='editStudent(${JSON.stringify(row).replace(/'/g, "&#39;")})'><i class="fa-solid fa-pen"></i></button>
                    <button class="btn btn-sm btn-outline-danger" onclick="deleteStudent('${row.student_id}')"><i class="fa-solid fa-trash"></i></button>
                `
            }
        ],
        pageLength: 10,
        responsive: true,
        dom: '<"d-flex justify-content-between mb-2"lf>rtip',
    });
}

function loadFilters() {
    fetch('/api/meta/filters').then(r => r.json()).then(data => {
        fillSelect('filterDept', data.departments, 'All Departments');
        fillSelect('filterYear', data.years, 'All Years');
        fillSelect('filterSection', data.sections, 'All Sections');
        document.getElementById('deptList').innerHTML = data.departments.map(d => `<option value="${d}">`).join('');
    });
}

function fillSelect(id, items, allLabel) {
    const sel = document.getElementById(id);
    sel.innerHTML = `<option value="all">${allLabel}</option>` + items.map(i => `<option value="${i}">${i}</option>`).join('');
}

function loadStudents() {
    fetch('/api/students')
        .then(r => r.json())
        .then(data => {
            allStudents = data;
            applyFiltersAndRender();
        });
}

function applyFiltersAndRender() {
    const dept = document.getElementById('filterDept').value;
    const year = document.getElementById('filterYear').value;
    const section = document.getElementById('filterSection').value;

    let filtered = allStudents;
    if (dept !== 'all') filtered = filtered.filter(s => s.department === dept);
    if (year !== 'all') filtered = filtered.filter(s => s.year === year);
    if (section !== 'all') filtered = filtered.filter(s => s.section === section);

    studentsTable.clear();
    studentsTable.rows.add(filtered);
    studentsTable.draw();
}

function applySearch() {
    const q = document.getElementById('searchInput').value.toLowerCase();
    if (!q) { applyFiltersAndRender(); return; }
    const filtered = allStudents.filter(s =>
        s.name.toLowerCase().includes(q) || s.student_id.toLowerCase().includes(q) ||
        (s.roll_number || '').toLowerCase().includes(q) || s.department.toLowerCase().includes(q)
    );
    studentsTable.clear();
    studentsTable.rows.add(filtered);
    studentsTable.draw();
}

function debounce(fn, delay) {
    let timer;
    return (...args) => { clearTimeout(timer); timer = setTimeout(() => fn(...args), delay); };
}

// ---------- Modal handling ----------
function openAddModal() {
    document.getElementById('studentModalTitle').textContent = 'Add Student';
    document.getElementById('editMode').value = 'add';
    document.getElementById('studentForm').reset();
    document.getElementById('f_student_id').disabled = false;
}

function editStudent(row) {
    document.getElementById('studentModalTitle').textContent = 'Edit Student';
    document.getElementById('editMode').value = 'edit';
    document.getElementById('originalStudentId').value = row.student_id;
    document.getElementById('f_student_id').value = row.student_id;
    document.getElementById('f_student_id').disabled = true;
    document.getElementById('f_name').value = row.name;
    document.getElementById('f_department').value = row.department;
    document.getElementById('f_year').value = row.year;
    document.getElementById('f_section').value = row.section;
    document.getElementById('f_roll_number').value = row.roll_number || '';
    document.getElementById('f_phone').value = row.phone || '';
    document.getElementById('f_email').value = row.email || '';
    new bootstrap.Modal(document.getElementById('studentModal')).show();
}

function saveStudent() {
    const mode = document.getElementById('editMode').value;
    const formData = new FormData();
    formData.append('student_id', document.getElementById('f_student_id').value);
    formData.append('name', document.getElementById('f_name').value);
    formData.append('department', document.getElementById('f_department').value);
    formData.append('year', document.getElementById('f_year').value);
    formData.append('section', document.getElementById('f_section').value);
    formData.append('roll_number', document.getElementById('f_roll_number').value);
    formData.append('phone', document.getElementById('f_phone').value);
    formData.append('email', document.getElementById('f_email').value);

    const photoFile = document.getElementById('f_photo').files[0];
    if (photoFile) formData.append('photo', photoFile);

    if (!document.getElementById('f_name').value || !document.getElementById('f_student_id').value) {
        Swal.fire({ icon: 'warning', title: 'Missing fields', text: 'Student ID and Name are required.' });
        return;
    }

    const url = mode === 'add' ? '/api/students' : `/api/students/${document.getElementById('originalStudentId').value}`;
    const method = mode === 'add' ? 'POST' : 'PUT';

    fetch(url, { method, body: formData })
        .then(r => r.json())
        .then(data => {
            if (data.success) {
                bootstrap.Modal.getInstance(document.getElementById('studentModal')).hide();
                showToast('success', data.message);
                loadStudents();
                loadFilters();
            } else {
                Swal.fire({ icon: 'error', title: 'Error', text: data.message });
            }
        });
}

function deleteStudent(studentId) {
    Swal.fire({
        title: 'Delete student?', text: 'This will also remove their attendance history.',
        icon: 'warning', showCancelButton: true, confirmButtonColor: '#e63946', confirmButtonText: 'Delete'
    }).then(result => {
        if (result.isConfirmed) {
            fetch(`/api/students/${studentId}`, { method: 'DELETE' })
                .then(r => r.json())
                .then(data => { showToast('success', data.message); loadStudents(); });
        }
    });
}

function handleImport(e) {
    const file = e.target.files[0];
    if (!file) return;
    const formData = new FormData();
    formData.append('file', file);

    Swal.fire({ title: 'Importing...', didOpen: () => Swal.showLoading(), allowOutsideClick: false });

    fetch('/api/students/import', { method: 'POST', body: formData })
        .then(r => r.json())
        .then(data => {
            Swal.close();
            if (data.success) {
                Swal.fire({ icon: 'success', title: 'Import Complete', text: data.message });
                loadStudents();
                loadFilters();
            } else {
                Swal.fire({ icon: 'error', title: 'Import Failed', text: data.message });
            }
        });
    e.target.value = '';
}
