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
  // ================================================================ 2026 redesign
  var fine = window.matchMedia && matchMedia('(hover: hover) and (pointer: fine)').matches;

  // ---- opening photos: cross-fade every 6 s; a pause button (WCAG 2.2.2); no movement for people who ask for less
  each('.hero', function (h) {
    var slides = h.querySelectorAll('.hero-slide'), pause = h.querySelector('.hero-pause'), i = 0, timer = null;
    if (slides.length < 2) return;
    var fill = function (s) { var im = s.querySelector('img[data-src]'); if (!im) return; if (im.getAttribute('data-srcset')) im.srcset = im.getAttribute('data-srcset'); im.src = im.getAttribute('data-src'); im.removeAttribute('data-src'); };
    var next = function () {
      var n = (i + 1) % slides.length, im = slides[n].querySelector('img');
      fill(slides[n]);
      if (im && !im.complete) { im.addEventListener('load', next, { once: true }); return; }   // wait for the photo rather than show an empty frame
      slides[i].classList.remove('on'); i = n; slides[i].classList.add('on');
    };
    var play = function (on) { clearInterval(timer); timer = on ? setInterval(next, 6000) : null; if (pause) pause.setAttribute('aria-pressed', on ? 'false' : 'true'); if (pause) pause.querySelector('.sr').textContent = on ? 'Pause the photos' : 'Play the photos'; };
    if (pause) { pause.hidden = false; pause.addEventListener('click', function () { play(!timer); }); }
    // the next photo starts loading once the page has settled
    var later = function () { Array.prototype.forEach.call(slides, fill); };
    if (document.readyState === 'complete') setTimeout(later, 1500); else window.addEventListener('load', function () { setTimeout(later, 1500); });
    play(!reduce);
    document.addEventListener('visibilitychange', function () { if (document.hidden) clearInterval(timer); else if (pause && pause.getAttribute('aria-pressed') === 'false' && !reduce) play(true); });
  });

  // ---- journey: the step being read lights up, its photo shows, and the line fills in
  each('.journey', function (j) {
    var steps = j.querySelectorAll('.jr-step'), pics = j.querySelectorAll('.jr-pic'), list = j.querySelector('.jr-steps');
    var set = function (n) {
      Array.prototype.forEach.call(steps, function (s, k) { s.classList.toggle('on', k === n); s.classList.toggle('past', k < n); });
      Array.prototype.forEach.call(pics, function (p, k) { p.classList.toggle('on', k === n); });
    };
    var upd = function () {
      var vh = window.innerHeight, mid = vh * 0.45, n = 0;
      Array.prototype.forEach.call(steps, function (s, k) { if (s.getBoundingClientRect().top < mid) n = k; });
      var r = list.getBoundingClientRect();
      list.style.setProperty('--jp', Math.max(0, Math.min(1, (mid - r.top) / r.height)).toFixed(3));
      set(n);
    };
    window.addEventListener('scroll', function () { requestAnimationFrame(upd); }, { passive: true });
    upd();
  });

  // ---- sideways scrollers: arrow buttons on wide screens
  each('.hs', function (h) {
    var t = h.querySelector('.hs-track'), c = h.querySelector('.hs-ctl'); if (!t || !c) return;
    var prev = c.querySelector('.hs-prev'), nxt = c.querySelector('.hs-next');
    var upd = function () { prev.disabled = t.scrollLeft < 4; nxt.disabled = t.scrollLeft + t.clientWidth > t.scrollWidth - 4; c.hidden = t.scrollWidth <= t.clientWidth + 4; };
    var go = function (d) { t.scrollBy({ left: d * t.clientWidth * 0.8, behavior: reduce ? 'auto' : 'smooth' }); };
    prev.addEventListener('click', function () { go(-1); }); nxt.addEventListener('click', function () { go(1); });
    t.addEventListener('scroll', upd, { passive: true }); window.addEventListener('resize', upd); upd();
  });

  // ---- finder: filter buttons (one choice per group; "All" clears the group)
  each('.finder', function (f) {
    var box = f.querySelector('.fd-filters'), cards = f.querySelectorAll('.fd-card'), count = f.querySelector('.fd-count'), empty = f.querySelector('.fd-empty');
    if (!box) return;
    box.hidden = false;
    var chosen = {};
    var apply = function () {
      var n = 0;
      Array.prototype.forEach.call(cards, function (c) {
        var tags = {}; try { tags = JSON.parse(c.getAttribute('data-tags') || '{}'); } catch (x) {}
        var ok = Object.keys(chosen).every(function (k) { return !chosen[k] || (tags[k] || []).indexOf(chosen[k]) > -1; });
        c.classList.toggle('out', !ok); if (ok) n++;
      });
      count.textContent = Object.keys(chosen).some(function (k) { return chosen[k]; }) ? 'Showing ' + n + ' of ' + cards.length : '';
      empty.hidden = n > 0;
    };
    box.addEventListener('click', function (e) {
      var b = e.target.closest('.chipbtn'); if (!b) return;
      var k = b.getAttribute('data-k'); chosen[k] = b.getAttribute('data-v');
      each('.chipbtn[data-k="' + k + '"]', function (x) { x.setAttribute('aria-pressed', x === b ? 'true' : 'false'); }, box);
      apply(); track('finder_filter', { filter: k, value: chosen[k] || 'all' });
    });
  });

  // ---- "Find your fit": each answer adds a point to some results; the best matches show, best first
  each('.quiz', function (q) {
    var form = q.querySelector('.qz-form'), out = q.querySelector('.qz-out'), rs = q.querySelector('.qz-rs'), h = q.querySelector('.qz-h');
    if (!form) return;
    form.hidden = false; out.hidden = true;
    var all = Array.prototype.slice.call(rs.children), allHead = h.textContent;
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      var score = {}, answered = 0;
      each('input[type=radio]:checked', function (r) { answered++; r.value.split(' ').forEach(function (id) { if (id) score[id] = (score[id] || 0) + 1; }); }, form);
      if (!answered) { h.textContent = 'Choose at least one answer, then try again.'; out.hidden = false; q.classList.add('done'); all.forEach(function (r) { r.classList.remove('hit', 'best'); }); out.focus(); return; }
      var ranked = all.slice().sort(function (a, b) { return (score[b.getAttribute('data-id')] || 0) - (score[a.getAttribute('data-id')] || 0); });
      var top = score[ranked[0].getAttribute('data-id')] || 0;
      ranked.forEach(function (r, k) { var s = score[r.getAttribute('data-id')] || 0; r.classList.toggle('hit', s > 0 && (k < 3 || s === top)); r.classList.toggle('best', k === 0 && s > 0); rs.appendChild(r); });
      var hits = rs.querySelectorAll('.hit').length;
      h.textContent = hits ? (hits === 1 ? 'Your match' : 'Your top ' + hits + ' matches') : 'Nothing stood out. Here is everything we offer.';
      if (!hits) q.classList.remove('done'); else q.classList.add('done');
      out.hidden = false; out.focus({ preventScroll: true }); out.scrollIntoView({ behavior: reduce ? 'auto' : 'smooth', block: 'start' });
      track('quiz_result', { result: hits ? ranked[0].getAttribute('data-id') : 'none' });
    });
    form.addEventListener('reset', function () { q.classList.remove('done'); out.hidden = true; h.textContent = allHead; all.forEach(function (r) { r.classList.remove('hit', 'best'); rs.appendChild(r); }); });
  });

  // ---- checklists remembered in this browser only
  each('.checklist[data-ck]', function (c) {
    var keyName = 'ywamsc-ck-' + c.getAttribute('data-ck'), boxes = c.querySelectorAll('input[type=checkbox]'), cnt = c.querySelector('.ck-count'), saved = {};
    try { saved = JSON.parse(localStorage.getItem(keyName) || '{}'); } catch (x) {}
    var upd = function () {
      var n = 0; Array.prototype.forEach.call(boxes, function (b) { if (b.checked) n++; });
      c.style.setProperty('--ckp', (n / boxes.length).toFixed(3)); cnt.textContent = n + ' of ' + boxes.length + ' done';
    };
    Array.prototype.forEach.call(boxes, function (b) {
      b.checked = !!saved[b.getAttribute('data-n')];
      b.addEventListener('change', function () { saved[b.getAttribute('data-n')] = b.checked ? 1 : 0; try { localStorage.setItem(keyName, JSON.stringify(saved)); } catch (x) {} upd(); });
    });
    upd();
  });

  // ---- site search: the index (search.json) loads the first time the search opens
  var sd = document.querySelector('dialog.search'), sBtn = document.querySelector('.search-btn');
  if (sd && sd.showModal && sBtn) {
    var sIn = sd.querySelector('input'), sList = sd.querySelector('.search-r'), sN = sd.querySelector('.search-n'), idx = null, sOpener = null;
    var escH = function (t) { return String(t).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };
    var run = function () {
      var q = sIn.value.trim().toLowerCase(); sList.textContent = '';
      if (!idx || q.length < 2) { sN.textContent = q.length ? '' : 'Try “DTS”, “outreach”, “cost” or “Monday”.'; return; }
      var words = q.split(/\s+/), hits = [];
      idx.forEach(function (p) {
        var hay = (p.t + ' ' + p.d + ' ' + p.x).toLowerCase(), s = 0;
        if (!words.every(function (w) { return hay.indexOf(w) > -1; })) return;
        words.forEach(function (w) { if (p.t.toLowerCase().indexOf(w) > -1) s += 5; if (p.d.toLowerCase().indexOf(w) > -1) s += 2; s += 1; });
        hits.push([s, p]);
      });
      hits.sort(function (a, b) { return b[0] - a[0]; });
      sN.textContent = hits.length ? hits.length + (hits.length === 1 ? ' page' : ' pages') : 'No pages match “' + sIn.value.trim() + '”.';
      hits.slice(0, 12).forEach(function (hit) {
        var p = hit[1], low = p.x.toLowerCase(), at = Math.max(0, low.indexOf(words[0]) - 60), snip = (at ? '…' : '') + p.x.slice(at, at + 150) + '…';
        var re = new RegExp('(' + words.map(function (w) { return w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'); }).join('|') + ')', 'gi');
        var li = document.createElement('li');
        li.innerHTML = '<a href="' + escH(p.u) + '"><b>' + escH(p.t) + '</b><span>' + escH(snip).replace(re, '<mark>$1</mark>') + '</span></a>';
        sList.appendChild(li);
      });
    };
    var openS = function () {
      sOpener = document.activeElement; sd.showModal(); sIn.focus(); run();
      if (!idx) fetch(sIn.getAttribute('data-index')).then(function (r) { return r.json(); }).then(function (d) { idx = d; run(); }).catch(function () { sN.textContent = 'Search isn’t available right now.'; });
    };
    sBtn.addEventListener('click', openS);
    sIn.addEventListener('input', run);
    sd.querySelector('.search-x').addEventListener('click', function () { sd.close(); });
    sd.addEventListener('click', function (e) { if (e.target === sd) sd.close(); });
    sd.addEventListener('close', function () { if (sOpener && sOpener.focus) sOpener.focus(); });
    sd.querySelector('form').addEventListener('submit', function (e) { e.preventDefault(); var a = sList.querySelector('a'); if (a) location.href = a.href; });
    document.addEventListener('keydown', function (e) {
      if (e.key === '/' && !sd.open && !/INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName) && !document.activeElement.isContentEditable) { e.preventDefault(); openS(); }
    });
  }

  // ---- the phone Apply button steps aside near the end of the page and while a form is being filled in
  var mApply = document.querySelector('.m-apply'), foot = document.querySelector('.foot');
  if (mApply) {
    var away = { foot: false, form: false };
    var updA = function () { mApply.classList.toggle('away', away.foot || away.form); };
    if (foot && 'IntersectionObserver' in window) new IntersectionObserver(function (es) { away.foot = es[0].isIntersecting; updA(); }).observe(foot);
    document.addEventListener('focusin', function (e) { away.form = !!(e.target.closest && e.target.closest('form')); updA(); });
  }

  // ---- buttons drawn a little toward the pointer, cards that lean (mouse and trackpad only; never with reduced motion)
  if (fine && !reduce && !editing) {
    body.classList.add('has-tilt');
    each('.hero .btn, .ctab .btn, .cta', function (b) {
      b.addEventListener('mousemove', function (e) { var r = b.getBoundingClientRect(); b.style.transform = 'translate(' + ((e.clientX - r.left - r.width / 2) * 0.18).toFixed(1) + 'px,' + ((e.clientY - r.top - r.height / 2) * 0.25).toFixed(1) + 'px)'; });
      b.addEventListener('mouseleave', function () { b.style.transform = ''; });
    });
    each('.tilt', function (c) {
      c.addEventListener('mousemove', function (e) { var r = c.getBoundingClientRect(); c.style.setProperty('--ry', ((e.clientX - r.left) / r.width - 0.5) * 5 + 'deg'); c.style.setProperty('--rx', (0.5 - (e.clientY - r.top) / r.height) * 5 + 'deg'); c.style.setProperty('--ty', '-3px'); });
      c.addEventListener('mouseleave', function () { c.style.setProperty('--ry', '0deg'); c.style.setProperty('--rx', '0deg'); c.style.setProperty('--ty', '0'); });
    });
  }
  if (anim) each('.chap, .bento, .feature, .journey, .hs, .faq, .finder, .quiz, .stepsb, .ctab, .mag, .points, .facts', function (el) {
    if (!el.classList.contains('rv')) { el.classList.add('rv'); io.observe(el); }
  });

  // ---- privacy-friendly counts of the clicks that matter (only if the site owner has turned Google Analytics on in Settings;
  // nothing personal is sent: the event name, the page and the link)
  function track(name, data) { if (typeof window.gtag === 'function') try { window.gtag('event', name, data || {}); } catch (x) {} }
  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('a[href]'); if (!a) return;
    var h = a.getAttribute('href') || '';
    if (/\/apply\/|application\/?$/.test(h)) track('apply_click', { link: h, from: location.pathname });
    else if (/clickandpledge|\/give|\/donate\//.test(h)) track('give_click', { link: h, from: location.pathname });
    else if (/join-us|bring-a-team|staff-opportunities|outreach-inquiry/.test(h)) track('volunteer_click', { link: h, from: location.pathname });
  });
  document.addEventListener('submit', function (e) { var f = e.target; if (f.getAttribute && f.getAttribute('data-form')) track('form_submit', { form: f.getAttribute('data-form') }); }, true);
})();
