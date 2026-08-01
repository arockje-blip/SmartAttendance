/* ==========================================================================
   settings.js — institute profile save, theme selection, DB backup/restore.
   ========================================================================== */

document.addEventListener('DOMContentLoaded', () => {
    const currentTheme = localStorage.getItem('theme') || 'light';
    document.getElementById(currentTheme === 'dark' ? 'themeDark' : 'themeLight').checked = true;
});

function saveSettings() {
    const formData = new FormData();
    formData.append('institute_name', document.getElementById('instituteName').value);
    formData.append('theme', document.querySelector('input[name="theme"]:checked').value);

    const logoFile = document.getElementById('logoFile').files[0];
    if (logoFile) formData.append('logo', logoFile);

    fetch('/api/settings', { method: 'POST', body: formData })
        .then(r => r.json())
        .then(data => {
            if (data.success) {
                localStorage.setItem('theme', document.querySelector('input[name="theme"]:checked').value);
                document.documentElement.setAttribute('data-theme', document.querySelector('input[name="theme"]:checked').value);
                showToast('success', data.message);
            } else {
                Swal.fire({ icon: 'error', title: 'Error', text: data.message });
            }
        });
}

function restoreDatabase() {
    const file = document.getElementById('restoreFile').files[0];
    if (!file) {
        Swal.fire({ icon: 'warning', title: 'No file selected', text: 'Please choose a .db backup file first.' });
        return;
    }

    Swal.fire({
        title: 'Restore database?', text: 'This will overwrite all current data with the backup file.',
        icon: 'warning', showCancelButton: true, confirmButtonColor: '#e63946', confirmButtonText: 'Restore'
    }).then(result => {
        if (result.isConfirmed) {
            const formData = new FormData();
            formData.append('backup_file', file);
            fetch('/api/settings/restore', { method: 'POST', body: formData })
                .then(r => r.json())
                .then(data => {
                    if (data.success) {
                        Swal.fire({ icon: 'success', title: 'Restored', text: data.message }).then(() => location.reload());
                    } else {
                        Swal.fire({ icon: 'error', title: 'Error', text: data.message });
                    }
                });
        }
    });
}
