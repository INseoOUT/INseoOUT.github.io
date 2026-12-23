// 위키에서만 쓰는 스크립트: 글의 그래프, 단계 넘겨 보기. 없어도 글은 다 읽힌다.
(function () {
  var NS = 'http://www.w3.org/2000/svg';
  function el(name, attrs, parent) {
    var e = document.createElementNS(NS, name);
    for (var k in attrs) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  }

  // ---------- 그래프: 글은 점, 링크는 선. 자리는 한 번 계산해 두고 움직이지 않는다
  function layout(nodes, links, w, h) {
    var n = nodes.length, i, j, t;
    nodes.forEach(function (d, k) {
      var a = (k / n) * Math.PI * 2 - Math.PI / 2;
      d.x = Math.cos(a) * 120; d.y = Math.sin(a) * 90;
    });
    var by = {}; nodes.forEach(function (d) { by[d.id] = d; d.deg = 0; });
    var ls = links.filter(function (l) { return by[l[0]] && by[l[1]]; }).map(function (l) { by[l[0]].deg++; by[l[1]].deg++; return { s: by[l[0]], t: by[l[1]] }; });
    for (t = 0; t < 320; t++) {
      var cool = 1 - t / 320;
      nodes.forEach(function (d) { d.fx = -d.x * 0.02; d.fy = -d.y * 0.03; });
      for (i = 0; i < n; i++) for (j = i + 1; j < n; j++) {
        var a = nodes[i], b = nodes[j], dx = a.x - b.x, dy = a.y - b.y, d2 = dx * dx + dy * dy + 0.01, d = Math.sqrt(d2), f = 5200 / d2;
        a.fx += dx / d * f; a.fy += dy / d * f; b.fx -= dx / d * f; b.fy -= dy / d * f;
      }
      ls.forEach(function (l) {
        var dx = l.t.x - l.s.x, dy = l.t.y - l.s.y, d = Math.sqrt(dx * dx + dy * dy) + 0.01, f = (d - 120) * 0.06;
        l.s.fx += dx / d * f; l.s.fy += dy / d * f; l.t.fx -= dx / d * f; l.t.fy -= dy / d * f;
      });
      nodes.forEach(function (d) { d.x += Math.max(-12, Math.min(12, d.fx)) * cool; d.y += Math.max(-12, Math.min(12, d.fy)) * cool; });
    }
    // 상자에 맞춘다 (이름표 자리만큼 여백)
    var x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
    nodes.forEach(function (d) { x0 = Math.min(x0, d.x); x1 = Math.max(x1, d.x); y0 = Math.min(y0, d.y); y1 = Math.max(y1, d.y); });
    var px = 90, py = 52, sx = (w - px * 2) / Math.max(1, x1 - x0), sy = (h - py * 2 - 14) / Math.max(1, y1 - y0), s = Math.min(sx, sy, 3.4);
    nodes.forEach(function (d) { d.x = w / 2 + (d.x - (x0 + x1) / 2) * s; d.y = (h - 14) / 2 + (d.y - (y0 + y1) / 2) * s; });
    return ls;
  }
  function draw(box) {
    var src = box.querySelector('script[type="application/json"]');
    if (!src) return;
    var data; try { data = JSON.parse(src.textContent); } catch (e) { return; }
    if (!data.nodes || !data.nodes.length) return;
    var old = box.querySelector('svg'); if (old) old.remove();
    var w = box.clientWidth, h = box.clientHeight || 360;
    var nodes = data.nodes.map(function (d) { return { id: d.id, title: d.title, url: d.url }; });
    var ls = layout(nodes, data.links || [], w, h), k = w < 520 ? 0.68 : 1;
    var svg = el('svg', { viewBox: '0 0 ' + w + ' ' + h, role: 'group', 'aria-label': '글의 그래프' }, box);
    var gl = el('g', {}, svg), gn = el('g', {}, svg);
    ls.forEach(function (l) { l.el = el('line', { x1: l.s.x, y1: l.s.y, x2: l.t.x, y2: l.t.y }, gl); });
    nodes.forEach(function (d) {
      var me = d.id === data.focus;
      d.a = el('a', { href: d.url, class: 'gnode' + (me ? ' is-me' : ''), 'aria-label': d.title }, gn);
      el('circle', { cx: d.x, cy: d.y, r: Math.min(20, 9 + d.deg * 1.8) * k }, d.a);
      var t = el('text', { x: d.x, y: d.y + Math.min(20, 9 + d.deg * 1.8) * k + 17 }, d.a); t.textContent = d.title;
      function on(v) {
        svg.classList.toggle('is-hot', v);
        d.a.classList.toggle('is-hot', v);
        ls.forEach(function (l) { var hit = v && (l.s === d || l.t === d); l.el.classList.toggle('is-hot', hit); (l.s === d ? l.t : l.s).a.classList.toggle('is-near', hit); });
      }
      d.a.addEventListener('mouseenter', function () { on(true); });
      d.a.addEventListener('mouseleave', function () { on(false); });
      d.a.addEventListener('focus', function () { on(true); });
      d.a.addEventListener('blur', function () { on(false); });
    });
  }
  var boxes = document.querySelectorAll('[data-graph]');
  boxes.forEach(draw);
  var timer;
  window.addEventListener('resize', function () { clearTimeout(timer); timer = setTimeout(function () { boxes.forEach(draw); }, 150); });

  // ---------- 단계 넘겨 보기: <div class="steps" data-steps><ol><li><b>이름</b><p>설명</p></li>…</ol></div>
  document.querySelectorAll('[data-steps]').forEach(function (box) {
    var items = Array.prototype.slice.call(box.querySelectorAll(':scope > ol > li'));
    if (items.length < 2) return;
    var loop = box.hasAttribute('data-loop'), cur = 0;
    var track = document.createElement('div'); track.className = 'steps-track'; track.setAttribute('role', 'group'); track.setAttribute('aria-label', '단계');
    var tabs = items.map(function (li, i) {
      var b = document.createElement('button'); b.type = 'button';
      b.innerHTML = '<i>' + (i + 1) + '</i>' + li.querySelector('b').textContent;
      b.addEventListener('click', function () { go(i); });
      track.appendChild(b); return b;
    });
    var nav = document.createElement('div'); nav.className = 'steps-nav';
    var prev = document.createElement('button'), next = document.createElement('button');
    prev.type = next.type = 'button'; prev.className = next.className = 'btn btn--line btn--sm';
    prev.textContent = '← 이전';
    prev.addEventListener('click', function () { go(cur - 1); });
    next.addEventListener('click', function () { go(cur + 1 >= items.length && loop ? 0 : cur + 1); });
    nav.appendChild(prev); nav.appendChild(next);
    box.insertBefore(track, box.firstChild); box.appendChild(nav); box.classList.add('is-live');
    function go(i) {
      cur = Math.max(0, Math.min(items.length - 1, i));
      items.forEach(function (li, k) { li.classList.toggle('is-on', k === cur); });
      tabs.forEach(function (b, k) { b.classList.toggle('is-on', k === cur); b.classList.toggle('is-done', k < cur); b.setAttribute('aria-pressed', k === cur ? 'true' : 'false'); });
      prev.disabled = cur === 0;
      var last = cur === items.length - 1;
      next.disabled = last && !loop;
      next.textContent = last && loop ? '다시 처음으로 ↺' : '다음 →';
    }
    go(0);
  });
})();
