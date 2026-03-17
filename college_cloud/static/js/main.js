/**
 * Unified Smart College Cloud — Luxury UI Behaviors
 * Intersection Observer, countUp, live clock, flash dismiss, table hover, sidebar active, page loader
 */

(function () {
    'use strict';

    // ─── Page loader: fade out after 600ms ───────────────────────────────────
    function initPageLoader() {
        var loader = document.getElementById('page-loader');
        if (loader) {
            setTimeout(function () {
                loader.classList.add('hidden');
                setTimeout(function () {
                    loader.remove();
                }, 600);
            }, 600);
        }
    }

    // ─── Live clock in navbar (updates every second) ─────────────────────────
    function initLiveClock() {
        var el = document.getElementById('live-clock');
        if (!el) return;

        function update() {
            var now = new Date();
            var dateStr = now.toLocaleDateString('en-IN', { weekday: 'short', day: 'numeric', month: 'short' });
            var timeStr = now.toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit', second: '2-digit' });
            el.textContent = dateStr + ' · ' + timeStr;
        }
        update();
        setInterval(update, 1000);
    }

    // ─── Flash messages: auto-dismiss 4000ms with slide-out ──────────────────
    function initFlashMessages() {
        var flashes = document.querySelectorAll('.flash');
        flashes.forEach(function (el) {
            setTimeout(function () {
                el.style.transform = 'translateX(120%)';
                el.style.opacity = '0';
                el.style.transition = 'transform 0.35s ease, opacity 0.35s ease';
                setTimeout(function () {
                    el.remove();
                }, 350);
            }, 4000);
        });
    }

    // ─── Intersection Observer: scroll-triggered fade-in for .reveal ──────────
    function initReveal() {
        var elements = document.querySelectorAll('.reveal');
        if (!elements.length) return;

        var observer = new IntersectionObserver(
            function (entries) {
                entries.forEach(function (entry) {
                    if (entry.isIntersecting) {
                        entry.target.classList.add('visible');
                    }
                });
            },
            { rootMargin: '0px 0px -40px 0px', threshold: 0.1 }
        );

        elements.forEach(function (el) {
            observer.observe(el);
        });
    }

    // ─── countUp: animate number from 0 to final value ───────────────────────
    function countUp(el, final, duration) {
        if (!el || final === undefined) return;
        var start = 0;
        var startTime = null;
        var isFloat = (final % 1) !== 0;

        function step(timestamp) {
            if (!startTime) startTime = timestamp;
            var progress = Math.min((timestamp - startTime) / duration, 1);
            var easeOut = 1 - Math.pow(1 - progress, 2);
            var current = start + (final - start) * easeOut;
            el.textContent = isFloat ? current.toFixed(1) : Math.round(current);
            if (progress < 1) requestAnimationFrame(step);
        }
        requestAnimationFrame(step);
    }

    function initStatCardCountUp() {
        document.querySelectorAll('.stat-card-value[data-count]').forEach(function (el) {
            var final = parseFloat(el.getAttribute('data-count'), 10);
            if (isNaN(final)) return;
            el.setAttribute('data-count', ''); // prevent double run
            countUp(el, final, 1200);
        });
    }

    // Expose countUp for use in templates if needed
    window.countUp = countUp;

    // ─── Table row hover: add class for border animation ─────────────────────
    function initTableRowHover() {
        document.querySelectorAll('.table-wrap tbody tr').forEach(function (row) {
            row.addEventListener('mouseenter', function () {
                this.classList.add('row-hover');
            });
            row.addEventListener('mouseleave', function () {
                this.classList.remove('row-hover');
            });
        });
    }

    // ─── Sidebar active link from current URL ─────────────────────────────────
    function initSidebarActive() {
        var path = window.location.pathname;
        document.querySelectorAll('.sidebar-nav .nav-item').forEach(function (a) {
            var href = a.getAttribute('href');
            if (!href || href === '#') return;
            if (path === href || (path.indexOf(href) === 0 && href !== '/')) {
                a.classList.add('active');
            } else {
                a.classList.remove('active');
            }
        });
    }

    // ─── Attendance form: mark attendance via API ────────────────────────────
    function initAttendanceForm() {
        var form = document.getElementById('attendance-mark-form');
        if (!form) return;

        form.addEventListener('submit', function (e) {
            e.preventDefault();
            var input = document.getElementById('student-id-input');
            var sid = input && input.value.trim();
            if (!sid) {
                alert('Enter Student ID');
                return;
            }
            fetch('/api/attendance/mark', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ student_id: parseInt(sid, 10) })
            })
                .then(function (r) { return r.json(); })
                .then(function (data) {
                    if (data.success) {
                        alert(data.message);
                        if (input) input.value = '';
                    } else {
                        alert(data.message || 'Failed');
                    }
                })
                .catch(function () { alert('Request failed'); });
        });
    }

    // ─── Camera for QR (optional) ────────────────────────────────────────────
    function initCamera() {
        var video = document.getElementById('qr-video');
        if (!video || !navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) return;

        navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' } })
            .then(function (stream) {
                video.srcObject = stream;
                video.play();
            })
            .catch(function () {
                var wrap = document.getElementById('camera-wrap');
                if (wrap) wrap.innerHTML = '<p class="text-muted">Camera not available. Use Student ID field below.</p>';
            });
    }

    // ─── Floating labels: add .filled when input has value ───────────────────
    function initFloatingLabels() {
        document.querySelectorAll('.form-group input, .form-group textarea').forEach(function (input) {
            function check() {
                if (input.value && input.value.trim() !== '') {
                    input.classList.add('filled');
                } else {
                    input.classList.remove('filled');
                }
            }
            input.addEventListener('input', check);
            input.addEventListener('blur', check);
            check();
        });
        document.querySelectorAll('.form-group select').forEach(function (sel) {
            function check() {
                if (sel.value && sel.value !== '') {
                    sel.classList.add('has-value');
                } else {
                    sel.classList.remove('has-value');
                }
            }
            sel.addEventListener('change', check);
            check();
        });
    }

    // ─── Run all inits ───────────────────────────────────────────────────────
    function init() {
        initPageLoader();
        initLiveClock();
        initFlashMessages();
        initReveal();
        initSidebarActive();
        initTableRowHover();
        initAttendanceForm();
        initFloatingLabels();
        initCamera();

        // CountUp after a short delay so reveal has run
        setTimeout(initStatCardCountUp, 400);
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }
})();
