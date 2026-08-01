/* ==========================================================================
   app.js — shared behavior across all authenticated pages:
   theme toggling, live clock, sidebar toggle, small helpers.
   ========================================================================== */

// ---------- Theme ----------
(function initTheme() {
    const saved = localStorage.getItem('theme') || 'light';
    document.documentElement.setAttribute('data-theme', saved);
    document.addEventListener('DOMContentLoaded', () => {
        const btn = document.getElementById('themeToggleApp');
        if (btn) {
            updateIcon(saved);
            btn.addEventListener('click', () => {
                const current = document.documentElement.getAttribute('data-theme');
                const next = current === 'light' ? 'dark' : 'light';
                document.documentElement.setAttribute('data-theme', next);
                localStorage.setItem('theme', next);
                updateIcon(next);
            });
        }
    });
    function updateIcon(theme) {
        const btn = document.getElementById('themeToggleApp');
        if (btn) btn.innerHTML = theme === 'light' ? '<i class="fa-solid fa-moon"></i>' : '<i class="fa-solid fa-sun"></i>';
    }
})();

// ---------- Live Clock ----------
function tickClock() {
    const el = document.getElementById('liveClock');
    if (!el) return;
    const now = new Date();
    const options = { weekday: 'short', month: 'short', day: 'numeric' };
    const dateStr = now.toLocaleDateString('en-US', options);
    const timeStr = now.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit', second: '2-digit' });
    el.innerHTML = `<i class="fa-regular fa-clock me-1"></i>${dateStr} • ${timeStr}`;
}
setInterval(tickClock, 1000);
document.addEventListener('DOMContentLoaded', tickClock);

// ---------- Sidebar toggle (mobile) ----------
document.addEventListener('DOMContentLoaded', () => {
    const toggleBtn = document.getElementById('sidebarToggle');
    const sidebar = document.getElementById('sidebar');
    if (toggleBtn && sidebar) {
        toggleBtn.addEventListener('click', () => sidebar.classList.toggle('show'));
    }
});

// ---------- Animated counter helper ----------
function animateCounter(el, target, duration = 900) {
    const start = 0;
    const startTime = performance.now();
    function step(now) {
        const progress = Math.min((now - startTime) / duration, 1);
        const eased = 1 - Math.pow(1 - progress, 3);
        const value = Math.floor(start + (target - start) * eased);
        el.textContent = value;
        if (progress < 1) requestAnimationFrame(step);
        else el.textContent = target;
    }
    requestAnimationFrame(step);
}

// ---------- Toast helper (SweetAlert2 wrapper) ----------
function showToast(icon, title) {
    Swal.fire({
        toast: true, position: 'top-end', icon, title,
        showConfirmButton: false, timer: 2500, timerProgressBar: true,
    });
}

// ---------- Status badge helper ----------
function statusBadgeClass(status) {
    const map = {
        'Present': 'badge-present', 'Absent': 'badge-absent', 'Late': 'badge-late',
        'Half Day': 'badge-halfday', 'Holiday': 'badge-holiday', 'Leave': 'badge-leave',
        'Not Marked': 'badge-notmarked'
    };
    return map[status] || 'badge-notmarked';
}
