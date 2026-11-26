// ── PAGE SWITCHING ───────────────────────────────────────────────────
function showPage(id) {
  document.querySelectorAll('.page').forEach(p => p.classList.remove('visible'));
  document.querySelectorAll('.nav-tab').forEach(t => t.classList.remove('active'));
  document.getElementById('page-' + id).classList.add('visible');
  document.getElementById('tab-' + id).classList.add('active');
  if (id === 'metrics') initCharts();
}

// ── RUN BOT ──────────────────────────────────────────────────────────
function startRun(event) {
  if (event) event.preventDefault();

  var btn   = document.getElementById('runBtn');
  var badge = document.getElementById('logBadge');
  var lbl   = document.getElementById('progressLabel');
  var bar   = document.getElementById('progressBar');
  var box   = document.getElementById('logBox');

  var botName = document.getElementById('botName').value || 'TechnoBoB';
  var serverIp = document.getElementById('serverIp').value || 'MLPVP.serv.gs';
  var botType = btn.dataset.botType || 'techno';
  var difficulty = document.querySelector('select').value || 'Default';

  btn.disabled = true;
  btn.innerHTML = '<span class="spinner"></span> Running…';
  badge.className = 'log-badge running';
  badge.textContent = 'running';
  lbl.textContent = 'Bot is running…';
  bar.style.width = '50%';
  box.innerHTML = '';
  fetch('/run', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username: botName, server_ip: serverIp, bot_type: botType, difficulty: difficulty })
  }).then(function() {
    // connect to stream after run is triggered
    var source = new EventSource('/stream');

    source.onmessage = function(e) {
      if (e.data === '__done__') {
        source.close();
        btn.disabled = false;
        btn.innerHTML = '<svg viewBox="0 0 14 14" fill="none"><polygon points="2,1 12,7 2,13" fill="white"/></svg> Run Again';
        badge.className = 'log-badge done';
        badge.textContent = 'done';
        bar.style.width = '100%';
        lbl.textContent = 'Complete';
        return;
      }

      // append log line
      var el = document.createElement('span');
      el.className = 'll';
      if (e.data.toLowerCase().includes('error') || e.data.toLowerCase().includes('fail')) {
        el.classList.add('ll-err');
      } else if (e.data.toLowerCase().includes('warn')) {
        el.classList.add('ll-warn');
      } else if (e.data.toLowerCase().includes('skip') || e.data.toLowerCase().includes('success') || e.data.toLowerCase().includes('connected')) {
        el.classList.add('ll-ok');
      } else {
        el.classList.add('ll-dim');
      }
      el.textContent = e.data;
      box.appendChild(el);
      box.scrollTop = box.scrollHeight;
    };

    source.onerror = function() {
      source.close();
      badge.className = 'log-badge';
      badge.textContent = 'error';
    };
  });

  // poll /status every 3 seconds as backup
  var poll = setInterval(function() {
    fetch('/status')
      .then(r => r.json())
      .then(data => {
        if (!data.running) {
          clearInterval(poll);
          btn.disabled = false;
          btn.innerHTML = '<svg viewBox="0 0 14 14" fill="none"><polygon points="2,1 12,7 2,13" fill="white"/></svg> Run Again';
          badge.className = 'log-badge done';
          badge.textContent = 'done';
          bar.style.width = '100%';
          lbl.textContent = 'Complete';
        }
      });
  }, 3000);
}

// ── CHARTS ───────────────────────────────────────────────────────────
var chartsReady = false;
var chartDefaults = {
  gridColor: 'rgba(255,255,255,0.05)',
  tickColor: '#555b72',
  font: { family: "'IBM Plex Mono', monospace", size: 10 }
};

function initCharts() {
  if (chartsReady) return;
  chartsReady = true;

  var days = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];

  new Chart(document.getElementById('lineChart'), {
    type: 'line',
    data: {
      labels: days,
      datasets: [
        { label: 'Runs', data: [178,203,191,220,185,140,167], borderColor: '#4f8ef7', backgroundColor: 'rgba(79,142,247,0.08)', tension: 0.4, pointRadius: 4, pointBackgroundColor: '#4f8ef7', pointBorderColor: '#0d0f14', pointBorderWidth: 2, fill: true },
        { label: 'Errors', data: [3,2,4,1,5,2,4], borderColor: '#f04545', backgroundColor: 'rgba(240,69,69,0.06)', tension: 0.4, pointRadius: 4, pointBackgroundColor: '#f04545', pointBorderColor: '#0d0f14', pointBorderWidth: 2, fill: true }
      ]
    },
    options: {
      responsive: true,
      plugins: { legend: { labels: { color: chartDefaults.tickColor, font: chartDefaults.font, boxWidth: 8, padding: 16 } } },
      scales: {
        y: { beginAtZero: false, grid: { color: chartDefaults.gridColor }, ticks: { color: chartDefaults.tickColor, font: chartDefaults.font } },
        x: { grid: { display: false }, ticks: { color: chartDefaults.tickColor, font: chartDefaults.font } }
      }
    }
  });

  new Chart(document.getElementById('doughnutChart'), {
    type: 'doughnut',
    data: { labels: ['Success','Warning','Failed'], datasets: [{ data: [1263,14,7], backgroundColor: ['#22d3a5','#f5a623','#f04545'], borderWidth: 0, hoverOffset: 6 }] },
    options: { cutout: '70%', plugins: { legend: { position: 'bottom', labels: { color: chartDefaults.tickColor, font: chartDefaults.font, boxWidth: 8, padding: 14 } } } }
  });

  new Chart(document.getElementById('barChart'), {
    type: 'bar',
    data: { labels: days, datasets: [{ data: [112,125,108,131,118,95,107], backgroundColor: 'rgba(79,142,247,0.6)', borderRadius: 4, borderSkipped: false }] },
    options: {
      responsive: true,
      plugins: { legend: { display: false } },
      scales: {
        y: { grid: { color: chartDefaults.gridColor }, ticks: { color: chartDefaults.tickColor, font: chartDefaults.font } },
        x: { grid: { display: false }, ticks: { color: chartDefaults.tickColor, font: chartDefaults.font } }
      }
    }
  });

  new Chart(document.getElementById('errorChart'), {
    type: 'line',
    data: { labels: days, datasets: [{ data: [1.7,0.9,2.1,0.5,2.7,1.4,2.4], borderColor: '#f04545', backgroundColor: 'rgba(240,69,69,0.08)', tension: 0.4, pointRadius: 3, pointBackgroundColor: '#f04545', fill: true }] },
    options: {
      responsive: true,
      plugins: { legend: { display: false } },
      scales: {
        y: { beginAtZero: true, grid: { color: chartDefaults.gridColor }, ticks: { color: chartDefaults.tickColor, font: chartDefaults.font, callback: v => v + '%' } },
        x: { grid: { display: false }, ticks: { color: chartDefaults.tickColor, font: chartDefaults.font } }
      }
    }
  });
}