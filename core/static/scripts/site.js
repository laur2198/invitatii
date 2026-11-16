'use strict';
/* ── Custom select auto-converter (.csel) ───────────────────────────────── */
(function () {
  function buildCsel(sel) {
    if (sel.dataset.noCsel !== undefined) return;
    if (sel.parentElement && sel.parentElement.classList.contains('csel')) return;
    const wrap = document.createElement('div');
    wrap.className = 'csel';

    const trigger = document.createElement('button');
    trigger.type = 'button';
    trigger.className = 'csel-trigger';
    trigger.setAttribute('aria-haspopup', 'listbox');
    trigger.setAttribute('aria-expanded', 'false');

    const valSpan = document.createElement('span');
    valSpan.className = 'csel-val';
    const selectedOpt = sel.options[sel.selectedIndex];
    valSpan.textContent = selectedOpt ? selectedOpt.text : '';

    const arrow = document.createElement('span');
    arrow.className = 'material-symbols-outlined csel-arrow';
    arrow.textContent = 'expand_more';
    arrow.setAttribute('aria-hidden', 'true');

    trigger.appendChild(valSpan);
    trigger.appendChild(arrow);

    const list = document.createElement('ul');
    list.className = 'csel-dropdown';
    list.setAttribute('role', 'listbox');

    Array.from(sel.options).forEach(function (opt) {
      const li = document.createElement('li');
      li.className = 'csel-option' + (opt.selected ? ' is-selected' : '') + (opt.disabled ? ' is-disabled' : '');
      li.setAttribute('role', 'option');
      li.setAttribute('aria-selected', opt.selected ? 'true' : 'false');
      li.dataset.value = opt.value;

      const check = document.createElement('span');
      check.className = 'material-symbols-outlined csel-check';
      check.textContent = 'check';
      check.setAttribute('aria-hidden', 'true');

      li.appendChild(check);
      li.appendChild(document.createTextNode(opt.text));

      if (!opt.disabled) {
        li.addEventListener('click', function () {
          sel.value = opt.value;
          valSpan.textContent = opt.text;
          list.querySelectorAll('.csel-option').forEach(function (o) {
            o.classList.toggle('is-selected', o.dataset.value === opt.value);
            o.setAttribute('aria-selected', o.dataset.value === opt.value ? 'true' : 'false');
          });
          wrap.classList.remove('is-open');
          trigger.setAttribute('aria-expanded', 'false');
          sel.dispatchEvent(new Event('change', { bubbles: true }));
        });
      }
      list.appendChild(li);
    });

    trigger.addEventListener('click', function (e) {
      e.stopPropagation();
      const isOpen = wrap.classList.contains('is-open');
      document.querySelectorAll('.csel.is-open').forEach(function (w) {
        w.classList.remove('is-open');
        w.querySelector('.csel-trigger').setAttribute('aria-expanded', 'false');
      });
      if (!isOpen) {
        wrap.classList.add('is-open');
        trigger.setAttribute('aria-expanded', 'true');
      }
    });

    sel.classList.add('csel-native');
    sel.parentNode.insertBefore(wrap, sel);
    wrap.appendChild(trigger);  // B87: butonul nu era adăugat → orice <select> era invizibil
    wrap.appendChild(sel);
    wrap.appendChild(list);
  }

  window.initCsels = function (root) {
    (root || document).querySelectorAll('select:not(.csel-native):not([data-no-csel])').forEach(buildCsel);
  };

  document.addEventListener('DOMContentLoaded', function () { window.initCsels(); });

  document.addEventListener('click', function () {
    document.querySelectorAll('.csel.is-open').forEach(function (w) {
      w.classList.remove('is-open');
      const t = w.querySelector('.csel-trigger');
      if (t) t.setAttribute('aria-expanded', 'false');
    });
  });

  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') {
      document.querySelectorAll('.csel.is-open').forEach(function (w) {
        w.classList.remove('is-open');
        const t = w.querySelector('.csel-trigger');
        if (t) t.setAttribute('aria-expanded', 'false');
      });
    }
  });
})();

/* ── Header scroll / mobile nav / year / progress ──────────────────────── */
(function () {
  const hdr = document.getElementById('siteHeader');
  if (hdr) {
    const onScroll = function () { hdr.classList.toggle('is-scrolled', window.scrollY > 6); };
    document.addEventListener('scroll', onScroll, { passive: true });
    onScroll();
  }

  const hamb = document.getElementById('navHamb');
  const drawer = document.getElementById('navDrawer');
  if (hamb && drawer) {
    hamb.addEventListener('click', function () {
      const open = drawer.classList.toggle('open');
      hamb.querySelector('.material-symbols-outlined').textContent = open ? 'close' : 'menu';
    });
    drawer.addEventListener('click', function (e) {
      if (e.target.tagName === 'A') {
        drawer.classList.remove('open');
        hamb.querySelector('.material-symbols-outlined').textContent = 'menu';
      }
    });
  }

  const y = document.getElementById('year');
  if (y) y.textContent = new Date().getFullYear();

  const prog = document.getElementById('scrollProgress');
  if (prog) {
    document.addEventListener('scroll', function () {
      const h = document.documentElement;
      prog.style.width = Math.max(0, (window.scrollY / (h.scrollHeight - h.clientHeight)) * 100) + '%';
    }, { passive: true });
  }
})();
