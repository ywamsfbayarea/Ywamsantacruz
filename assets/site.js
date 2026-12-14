/* ywamsantacruz.com: menus, forms (with steps for the long applications), galleries, videos and light motion. No libraries. */
(function () {
  'use strict';
  var each = function (sel, fn, rootEl) { Array.prototype.forEach.call((rootEl || document).querySelectorAll(sel), fn); };
  var reduce = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;

  // ---- phone menu
  var btn = document.querySelector('.menu-btn'), menu = document.getElementById('mobile-menu');
  function setMenu(open) {
    if (!menu) return;
    menu.hidden = !open; btn.setAttribute('aria-expanded', open ? 'true' : 'false');
    document.body.style.overflow = open ? 'hidden' : '';
    if (open) { var f = menu.querySelector('.menu-close'); if (f) f.focus(); } else if (btn) btn.focus();
  }
  if (btn) btn.addEventListener('click', function () { setMenu(true); });
  if (menu) {
    menu.querySelector('.menu-close').addEventListener('click', function () { setMenu(false); });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && !menu.hidden) setMenu(false); });
    // keep Tab inside the open menu
    menu.addEventListener('keydown', function (e) {
      if (e.key !== 'Tab') return;
      var f = menu.querySelectorAll('a, button'), a = f[0], z = f[f.length - 1];
      if (e.shiftKey && document.activeElement === a) { e.preventDefault(); z.focus(); }
      else if (!e.shiftKey && document.activeElement === z) { e.preventDefault(); a.focus(); }
    });
  }

  // ---- dropdown menus: open on click/tap and with the keyboard (hover also works with a mouse); Esc closes
  function closeFolders(except) {
    each('.nav-folder.open', function (o) { if (o !== except) { o.classList.remove('open'); o.firstChild.setAttribute('aria-expanded', 'false'); } });
  }
  each('.nav-folder > .nav-item', function (b) {
    var f = b.parentNode;
    b.addEventListener('click', function () {
      var open = !f.classList.contains('open');
      closeFolders(f);
      f.classList.toggle('open', open); b.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
    f.addEventListener('keydown', function (e) {
      var l = f.querySelectorAll('.nav-sub a'), i = Array.prototype.indexOf.call(l, document.activeElement);
      if (e.key === 'Escape' && f.classList.contains('open')) { closeFolders(); b.focus(); }
      else if (e.key === 'ArrowDown') { e.preventDefault(); if (!f.classList.contains('open')) b.click(); if (l.length) l[Math.min(i + 1, l.length - 1)].focus(); }
      else if (e.key === 'ArrowUp') { e.preventDefault(); if (i > 0) l[i - 1].focus(); else b.focus(); }
    });
    f.addEventListener('focusout', function (e) { if (!f.contains(e.relatedTarget)) { f.classList.remove('open'); b.setAttribute('aria-expanded', 'false'); } });
  });
  document.addEventListener('click', function (e) { if (e.target.closest && !e.target.closest('.nav-folder')) closeFolders(); });

  // ---- forms: sent to the site's form service (a Cloudflare Worker), which emails the team; nothing is kept on this website.
  // Problems are announced (role=status); each field is marked aria-invalid with its own message under it.
  var service = document.body.getAttribute('data-form-service') || '';
  each('form[data-form]', function (form) {
    var msg = form.querySelector('.form-msg'), sendBtn = form.querySelector('button[type=submit]');
    function say(t, bad) { msg.textContent = t; msg.className = 'form-msg' + (bad ? ' bad' : ''); }
    function mark(el, text) {
      var host = el.type === 'radio' || el.type === 'checkbox' ? el.closest('fieldset') || el : el;
      var id = host.id || (host.id = 'fld' + Math.random().toString(36).slice(2, 8)), err = document.getElementById(id + '-err');
      if (!text) { host.removeAttribute('aria-invalid'); if (err) err.remove(); return; }
      host.setAttribute('aria-invalid', 'true');
      if (!err) {
        err = document.createElement('span'); err.className = 'ff-err'; err.id = id + '-err';
        (host.tagName === 'FIELDSET' ? host.querySelector('legend') : host).insertAdjacentElement('afterend', err);
      }
      err.textContent = text;
      var d = (host.getAttribute('aria-describedby') || '').split(' ').filter(function (x) { return x && x !== err.id; });
      host.setAttribute('aria-describedby', d.concat(err.id).join(' '));
    }
    function label(el) {
      var fs = el.closest('fieldset.ff');
      return (fs && (el.type === 'radio' || el.type === 'checkbox') ? fs.querySelector('legend').textContent.replace('*', '').trim() : el.getAttribute('data-label')) || el.name;
    }
    // check the fields in one part of the form; returns the first one with a problem
    function check(scope) {
      var first = null, done = {};
      each('input, textarea, select', function (el) {
        if (el.name === 'website' || el.name === 'cf-turnstile-response') return;
        var problem = '';
        if (el.type === 'radio') {
          if (done[el.name]) return; done[el.name] = 1;
          var group = Array.prototype.filter.call(form.querySelectorAll('input[type=radio]'), function (r) { return r.name === el.name; });
          var req = group.some(function (r) { return r.required; }), any = group.some(function (r) { return r.checked; });
          if (req && !any) problem = 'Please choose an answer for “' + label(el) + '”.';
        } else if (el.type !== 'checkbox') {
          if (el.required && !el.value.trim()) problem = 'Please fill in ' + label(el) + '.';
          else if (el.type === 'email' && el.value && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(el.value.trim())) problem = 'Please enter a valid email address.';
        }
        mark(el, problem);
        if (problem && !first) first = el;
      }, scope);
      return first;
    }
    form.addEventListener('input', function (e) { if (e.target.type !== 'radio' && e.target.getAttribute('aria-invalid')) mark(e.target, ''); });
    form.addEventListener('change', function (e) { if (e.target.type === 'radio') mark(e.target, ''); });

    // long applications: one step at a time, with Back and Next (every step shows when JavaScript is off)
    var steps = form.querySelectorAll('fieldset.step'), at = 0;
    if (steps.length > 1) {
      form.classList.add('stepped');
      var nav = form.querySelectorAll('.steps-nav li'), go = form.querySelector('.form-go');
      var back = document.createElement('button'), next = document.createElement('button'), count = document.createElement('p');
      back.type = next.type = 'button'; back.className = 'btn btn-ghost'; next.className = 'btn';
      back.textContent = 'Back'; next.textContent = 'Next';
      count.className = 'step-count'; count.setAttribute('aria-live', 'polite');
      go.insertBefore(back, go.firstChild); go.insertBefore(next, sendBtn); form.insertBefore(count, form.querySelector('.form-note'));
      var show = function (n, focus) {
        at = n;
        Array.prototype.forEach.call(steps, function (s, i) { s.hidden = i !== n; });
        Array.prototype.forEach.call(nav, function (li, i) { li.className = i < n ? 'done' : i === n ? 'now' : ''; });
        back.hidden = n === 0; next.hidden = n === steps.length - 1; sendBtn.hidden = n !== steps.length - 1;
        var ts = form.querySelector('.cf-turnstile'); if (ts) ts.hidden = n !== steps.length - 1;
        count.textContent = 'Step ' + (n + 1) + ' of ' + steps.length + ': ' + steps[n].querySelector('legend').textContent;
        if (focus) {
          var lg = steps[n].querySelector('legend'); lg.setAttribute('tabindex', '-1'); lg.focus({ preventScroll: true });
          form.scrollIntoView({ behavior: reduce ? 'auto' : 'smooth', block: 'start' });
        }
      };
      next.addEventListener('click', function () {
        var bad = check(steps[at]);
        if (bad) { say('Please check the highlighted fields.', true); bad.focus(); return; }
        say(''); show(at + 1, true);
      });
      back.addEventListener('click', function () { say(''); show(at - 1, true); });
      show(0, false);
    }

    form.addEventListener('submit', function (e) {
      e.preventDefault();
      var first = check(form), token = '', fields = {};
      if (first) {
        for (var i = 0; i < steps.length; i++) if (steps[i].contains(first)) { if (steps.length > 1) { steps[at].hidden = true; steps[i].hidden = false; at = i; } break; }
        say('Please check the highlighted fields.', true); first.focus(); return;
      }
      each('input, textarea, select', function (el) {
        if (el.name === 'website') return;
        if (el.name === 'cf-turnstile-response') { token = el.value; return; }
        if (el.type === 'checkbox') { if (el.checked) (fields[el.name] = fields[el.name] || []).push(el.value); }
        else if (el.type === 'radio') { if (el.checked) fields[el.name] = el.value; else if (!(el.name in fields)) fields[el.name] = ''; }
        else fields[el.name] = el.value.trim();
      }, form);
      if (!service) { say('Sorry, this form isn’t connected yet. Please email us instead.', true); return; }
      if (form.querySelector('.cf-turnstile') && !token) { say('Please complete the “I’m not a robot” check, then send again.', true); return; }
      sendBtn.disabled = true; sendBtn.setAttribute('aria-busy', 'true'); say('Sending…');
      fetch(service.replace(/\/$/, '') + '/form', {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, referrerPolicy: 'no-referrer',
        body: JSON.stringify({ form: form.getAttribute('data-form'), page: location.pathname, fields: fields, turnstile: token,
                               website: (form.querySelector('[name=website]') || {}).value || '' })
      }).then(function (r) {
        return r.json().catch(function () { return {}; }).then(function (d) { if (!r.ok) { var x = new Error('form'); x.server = d.error || ''; throw x; } });
      }).then(function () {
        form.reset(); say(form.getAttribute('data-thanks') || 'Thank you!'); msg.setAttribute('tabindex', '-1'); msg.focus();
        if (steps.length > 1) { Array.prototype.forEach.call(steps, function (s) { s.hidden = true; }); form.querySelector('.form-go').hidden = true; }
      }).catch(function (err) {
        say(err && err.server ? err.server : 'Sorry, that didn’t send. Please try again in a minute, or email us.', true);
      }).then(function () {
        sendBtn.disabled = false; sendBtn.removeAttribute('aria-busy');
        if (window.turnstile && form.querySelector('.cf-turnstile')) try { window.turnstile.reset(form.querySelector('.cf-turnstile')); } catch (x) {}
      });
    });
  });

  // ---- videos: the YouTube player (privacy-enhanced youtube-nocookie.com) loads only when the preview is pressed
  each('button.yt[data-yt]', function (b) {
    b.addEventListener('click', function () {
      var f = document.createElement('iframe');
      f.src = 'https://www.youtube-nocookie.com/embed/' + encodeURIComponent(b.getAttribute('data-yt')) + '?autoplay=1&rel=0';
      f.title = (b.getAttribute('aria-label') || 'Video').replace(/^Play video: /, '');
      f.allow = 'autoplay; encrypted-media; picture-in-picture; fullscreen'; f.allowFullscreen = true;
      b.replaceWith(f); f.focus();
    });
  });

  // ---- photo galleries: the full photo in a dialog (Esc or × closes it; arrow keys move through the gallery)
  var lb = document.querySelector('dialog.lightbox');
  if (lb && lb.showModal) {
    var lbImg = lb.querySelector('img'), lbCap = lb.querySelector('.lb-cap'), lbList = [], lbI = 0, opener = null;
    var lbShow = function (i) {
      var a = lbList[(i + lbList.length) % lbList.length]; lbI = lbList.indexOf(a); lbImg.src = a.href;
      lbImg.alt = a.querySelector('img') ? a.querySelector('img').alt : ''; lbCap.textContent = a.getAttribute('data-caption') || '';
    };
    document.addEventListener('click', function (e) {
      var a = e.target.closest && e.target.closest('a.gal-a');
      if (!a || e.metaKey || e.ctrlKey) return;
      e.preventDefault(); opener = a; lbList = Array.prototype.slice.call(a.closest('.b-gallery').querySelectorAll('a.gal-a'));
      lbShow(lbList.indexOf(a)); lb.showModal();
    });
    lb.querySelector('.lb-close').addEventListener('click', function () { lb.close(); });
    lb.addEventListener('click', function (e) { if (e.target === lb) lb.close(); });
    lb.addEventListener('close', function () { if (opener) opener.focus(); });
    lb.addEventListener('keydown', function (e) { if (e.key === 'ArrowRight') lbShow(lbI + 1); if (e.key === 'ArrowLeft') lbShow(lbI - 1); });
  }

  // ---- countdown to a school's start date
  each('.b-countdown[data-until]', function (c) {
    var end = Date.parse(c.getAttribute('data-until')); if (!end) return;
    var tick = function () {
      var s = Math.max(0, Math.floor((end - Date.now()) / 1000));
      c.querySelector('[data-u=d]').textContent = Math.floor(s / 86400);
      c.querySelector('[data-u=h]').textContent = Math.floor(s % 86400 / 3600);
      c.querySelector('[data-u=m]').textContent = Math.floor(s % 3600 / 60);
    };
    tick(); setInterval(tick, 30000);
  });

  // ---- motion: gentle reveals, a little parallax on photo bands, header shadow, progress bar, back-to-top
  var root = document.documentElement, body = document.body;
  var editing = /[?&]edit=1/.test(location.search);
  var head = document.querySelector('.head'), bar = document.querySelector('.progress'), toTop = document.querySelector('.to-top');
  if (editing) root.classList.add('is-editing');
  if (toTop) toTop.addEventListener('click', function () {
    window.scrollTo({ top: 0, behavior: reduce ? 'auto' : 'smooth' });
    var m = document.getElementById('main'); if (m) { m.setAttribute('tabindex', '-1'); m.focus({ preventScroll: true }); }
  });

  function countUp(n) {
    var raw = n.getAttribute('data-count'), to = parseFloat(raw); if (isNaN(to)) return;
    var dec = (String(raw).split('.')[1] || '').length, suffix = n.textContent.replace(/^[\d.,\s]+/, ''), t0 = null;
    var step = function (t) {
      t0 = t0 || t; var k = Math.min(1, (t - t0) / 1100);
      n.textContent = (to * (1 - Math.pow(1 - k, 3))).toFixed(dec) + suffix; if (k < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  }
  var anim = !editing && !reduce && 'IntersectionObserver' in window;
  if (anim) {
    root.classList.add('motion');
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (!e.isIntersecting) return;
        e.target.classList.add('in'); io.unobserve(e.target);
        var n = e.target.querySelector && e.target.querySelector('.stat-n[data-count]');
        if (n) countUp(n);
      });
    }, { rootMargin: '0px 0px -4% 0px', threshold: 0 });
    each('main .b, main .card, main .tile, .post-title', function (el) {
      if (el.closest('.sec-hero, .sec-title') || el.classList.contains('b-spacer')) return;
      var col = el.closest('.col'), d = 0;
      if (col && col.parentNode) d = Array.prototype.indexOf.call(col.parentNode.children, col) * 0.08;
      if (el.classList.contains('card') || el.classList.contains('tile')) d = (Array.prototype.indexOf.call(el.parentNode.children, el) % 3) * 0.08;
      if (d) el.style.setProperty('--d', Math.min(d, 0.32) + 's');
      el.classList.add('rv'); io.observe(el);
    });
    window.addEventListener('beforeprint', function () { each('.rv', function (el) { el.classList.add('in'); }); });
  }

  var bands = anim ? Array.prototype.slice.call(document.querySelectorAll('.sec-img > .bg')) : [];
  var ticking = false;
  function frame() {
    ticking = false;
    var y = window.pageYOffset || root.scrollTop, vh = window.innerHeight, max = root.scrollHeight - vh;
    if (bar) bar.style.setProperty('--p', max > 0 ? Math.min(1, y / max).toFixed(4) : 0);
    body.classList.toggle('show-top', y > vh * 1.2);
    if (head) head.classList.toggle('scrolled', y > 24);
    bands.forEach(function (img) {
      var r = img.parentNode.getBoundingClientRect();
      if (r.bottom < -50 || r.top > vh + 50) return;
      img.style.setProperty('--py', ((r.top + r.height / 2 - vh / 2) / (vh + r.height) * -10).toFixed(2) + '%');
    });
  }
  function onScroll() { if (!ticking) { ticking = true; requestAnimationFrame(frame); } }
  window.addEventListener('scroll', onScroll, { passive: true });
  window.addEventListener('resize', onScroll);
  frame();
})();
