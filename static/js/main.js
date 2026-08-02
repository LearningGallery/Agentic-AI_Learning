// main.js — Spendly UI interactions
(function () {
    'use strict';

    var STORAGE_KEY = 'spendly-theme';
    var root = document.documentElement;

    /* ------------------------------------------------------------------ */
    /* Dark mode toggle                                                    */
    /* ------------------------------------------------------------------ */
    var themeToggle = document.getElementById('theme-toggle');

    function currentTheme() {
        return root.getAttribute('data-theme') === 'dark' ? 'dark' : 'light';
    }

    function applyTheme(theme, persist) {
        var isDark = theme === 'dark';
        root.setAttribute('data-theme', theme);
        if (isDark) {
            root.classList.add('dark');
        } else {
            root.classList.remove('dark');
        }
        if (persist) {
            try { localStorage.setItem(STORAGE_KEY, theme); } catch (e) { /* ignore */ }
        }
        if (themeToggle) {
            themeToggle.setAttribute(
                'aria-label',
                isDark ? 'Switch to light mode' : 'Switch to dark mode'
            );
        }
        // Toggle the sun/moon glyphs
        var moon = document.getElementById('icon-moon');
        var sun = document.getElementById('icon-sun');
        if (moon && sun) {
            // moon icon shown in light mode, sun icon shown in dark mode
            moon.classList.toggle('hidden', isDark);
            sun.classList.toggle('hidden', !isDark);
        }
    }

    if (themeToggle) {
        themeToggle.addEventListener('click', function () {
            applyTheme(currentTheme() === 'dark' ? 'light' : 'dark', true);
        });
    }

    // Theme toggle on the Preferences page
    var themePrefBtn = document.getElementById('theme-toggle-pref');
    if (themePrefBtn) {
        var themePrefIcon = document.getElementById('theme-toggle-label');
        var themePrefText = document.getElementById('theme-toggle-text');

        function updatePrefButton() {
            var isDark = currentTheme() === 'dark';
            if (themePrefIcon) { themePrefIcon.textContent = isDark ? '🌙' : '☀️'; }
            if (themePrefText) { themePrefText.textContent = isDark ? 'Dark' : 'Light'; }
        }

        themePrefBtn.addEventListener('click', function () {
            applyTheme(currentTheme() === 'dark' ? 'light' : 'dark', true);
            updatePrefButton();
        });
        updatePrefButton();
    }

    /* ------------------------------------------------------------------ */
    /* Mobile navigation                                                   */
    /* ------------------------------------------------------------------ */
    var navToggle = document.getElementById('nav-toggle');
    var mobileMenu = document.getElementById('mobile-menu');

    if (navToggle && mobileMenu) {
        navToggle.addEventListener('click', function () {
            var opening = mobileMenu.classList.contains('hidden');
            mobileMenu.classList.toggle('hidden', !opening);
            navToggle.setAttribute('aria-expanded', String(opening));
            var menuIcon = document.getElementById('icon-menu');
            var closeIcon = document.getElementById('icon-close');
            if (menuIcon) { menuIcon.classList.toggle('hidden', opening); }
            if (closeIcon) { closeIcon.classList.toggle('hidden', !opening); }
        });
    }

    /* ------------------------------------------------------------------ */
    /* User dropdown menu (avatar → Profile / Preferences / Log out)       */
    /* ------------------------------------------------------------------ */
    var userMenuBtn = document.getElementById('user-menu-btn');
    var userMenu = document.getElementById('user-menu');

    if (userMenuBtn && userMenu) {
        function closeUserMenu() {
            userMenu.classList.add('hidden');
            userMenuBtn.setAttribute('aria-expanded', 'false');
        }

        userMenuBtn.addEventListener('click', function (e) {
            e.stopPropagation();
            var opening = userMenu.classList.contains('hidden');
            userMenu.classList.toggle('hidden', !opening);
            userMenuBtn.setAttribute('aria-expanded', String(opening));
        });

        // Close on outside click or Escape
        document.addEventListener('click', function (e) {
            if (!userMenuBtn.contains(e.target) && !userMenu.contains(e.target)) {
                closeUserMenu();
            }
        });
        document.addEventListener('keydown', function (e) {
            if (e.key === 'Escape') { closeUserMenu(); }
        });
    }

    /* ------------------------------------------------------------------ */
    /* Toasts (flash messages)                                             */
    /* ------------------------------------------------------------------ */
    function ensureToastContainer() {
        var container = document.getElementById('toast-container');
        if (!container) {
            container = document.createElement('div');
            container.id = 'toast-container';
            container.className = 'toast-container';
            document.body.appendChild(container);
        }
        return container;
    }

    function dismissToast(toast) {
        if (toast.classList.contains('toast-leave')) { return; }
        toast.classList.add('toast-leave');
        setTimeout(function () { toast.remove(); }, 300);
    }

    document.querySelectorAll('[data-toast]').forEach(function (toast) {
        var closeBtn = toast.querySelector('[data-toast-close]');
        if (closeBtn) {
            closeBtn.addEventListener('click', function () { dismissToast(toast); });
        }
        setTimeout(function () { dismissToast(toast); }, 5000);
    });

    // Small helper so other scripts can surface a toast.
    window.SpendlyToast = function (message, category) {
        var icons = { success: '✓', error: '✕', danger: '✕', warning: '⚠', info: 'ℹ' };
        var toast = document.createElement('div');
        toast.className = 'toast toast-' + (category || 'info');
        toast.setAttribute('data-toast', '');
        toast.setAttribute('role', 'status');

        var icon = document.createElement('span');
        icon.className = 'toast-icon';
        icon.setAttribute('aria-hidden', 'true');
        icon.textContent = icons[category] || 'ℹ';

        var text = document.createElement('span');
        text.className = 'flex-1';
        text.textContent = message;

        var close = document.createElement('button');
        close.type = 'button';
        close.className = 'toast-close';
        close.setAttribute('data-toast-close', '');
        close.setAttribute('aria-label', 'Dismiss');
        close.textContent = '×';
        close.addEventListener('click', function () { dismissToast(toast); });

        toast.appendChild(icon);
        toast.appendChild(text);
        toast.appendChild(close);
        ensureToastContainer().appendChild(toast);
        setTimeout(function () { dismissToast(toast); }, 5000);
    };

    /* ------------------------------------------------------------------ */
    /* Smooth scroll for same-page anchors                                  */
    /* ------------------------------------------------------------------ */
    document.querySelectorAll('a[href^="#"]').forEach(function (link) {
        link.addEventListener('click', function (event) {
            var href = link.getAttribute('href');
            if (href && href.length > 1) {
                var target = document.querySelector(href);
                if (target) {
                    event.preventDefault();
                    target.scrollIntoView({ behavior: 'smooth', block: 'start' });
                }
            }
        });
    });

    /* ------------------------------------------------------------------ */
    /* Form validation feedback                                             */
    /* ------------------------------------------------------------------ */
    document.querySelectorAll('form[data-validate]').forEach(function (form) {
        form.querySelectorAll('input, select, textarea').forEach(function (field) {
            field.addEventListener('invalid', function () {
                field.classList.add('input-error');
            });
            field.addEventListener('input', function () {
                field.classList.remove('input-error');
            });
            field.addEventListener('change', function () {
                if (field.checkValidity && field.checkValidity()) {
                    field.classList.remove('input-error');
                }
            });
        });

        // The category input is a hidden field — browsers skip constraint
        // validation on hidden inputs, so guard it manually on submit.
        form.addEventListener('submit', function (event) {
            var hiddenCat = form.querySelector('input[type="hidden"][name="category"]');
            var grid = document.getElementById('category-grid');
            if (hiddenCat && grid && !hiddenCat.value) {
                event.preventDefault();
                grid.classList.remove('cat-grid-error');
                void grid.offsetWidth; // restart the shake animation
                grid.classList.add('cat-grid-error');
                var firstOption = grid.querySelector('.cat-option');
                if (firstOption) { firstOption.focus(); }
            }
        });
    });

    /* ------------------------------------------------------------------ */
    /* Category grid selection                                              */
    /* ------------------------------------------------------------------ */
    var categoryInput = document.querySelector('input[name="category"][type="hidden"]');
    var categoryOptions = document.querySelectorAll('[data-category]');

    function highlightCategory(value) {
        categoryOptions.forEach(function (option) {
            var selected = option.getAttribute('data-category') === value;
            option.classList.toggle('cat-selected', selected);
            option.setAttribute('aria-pressed', String(selected));
        });
        var grid = document.getElementById('category-grid');
        if (grid) { grid.classList.remove('cat-grid-error'); }
    }

    if (categoryInput && categoryOptions.length) {
        categoryOptions.forEach(function (option) {
            option.addEventListener('click', function () {
                categoryInput.value = option.getAttribute('data-category');
                highlightCategory(categoryInput.value);
            });
        });
        // Pre-select the current value (edit form / re-rendered form).
        highlightCategory(categoryInput.value);
    }

    /* ------------------------------------------------------------------ */
    /* Submit button loading state                                          */
    /* ------------------------------------------------------------------ */
    document.querySelectorAll('form[data-loading]').forEach(function (form) {
        form.addEventListener('submit', function () {
            var button = form.querySelector('button[type="submit"][data-loading-label]');
            if (button && !button.disabled) {
                button.disabled = true;
                var label = button.getAttribute('data-loading-label');
                button.innerHTML = '<span class="btn-spinner" aria-hidden="true"></span>' + label;
            }
        });
    });
})();
