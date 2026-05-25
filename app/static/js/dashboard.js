const CHART_COLORS = {
  total: '#ededed',
  critical: '#ff4444',
  high: '#f5a623',
  grid: 'rgba(255,255,255,0.06)',
  tick: '#737373',
  legend: '#a1a1a1',
  doughnut: ['#ff4444', '#f5a623', '#3291ff', '#22c55e'],
  bar: ['#ededed', '#3291ff', '#7928ca', '#f5a623', '#ff0080', '#22c55e', '#00dfd8'],
};

let activeTaskId = null;

async function fetchJSON(url, options) {
  const response = await fetch(url, options);
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.detail || data.message || `请求失败（${response.status}）`);
  }
  return data;
}

function escHtml(value) {
  const div = document.createElement('div');
  div.textContent = value ?? '';
  return div.innerHTML;
}

function showToast(message, type = 'info') {
  const toast = document.createElement('div');
  toast.className = `toast toast-${type}`;
  toast.textContent = message;
  document.body.appendChild(toast);
  setTimeout(() => {
    toast.style.opacity = '0';
    toast.style.transition = 'opacity 0.25s';
    setTimeout(() => toast.remove(), 300);
  }, 3500);
}

function getKeywordList() {
  const input = document.getElementById('crawl-keywords');
  return (input?.value || '')
    .split(',')
    .map(keyword => keyword.trim())
    .filter(Boolean);
}

function updateKeywordChips() {
  const chipList = document.getElementById('keyword-chip-list');
  if (!chipList) return;

  const keywords = getKeywordList();
  if (!keywords.length) {
    chipList.style.display = 'none';
    chipList.innerHTML = '';
    return;
  }

  chipList.style.display = 'flex';
  chipList.innerHTML = keywords
    .map(keyword => `<span class="keyword-chip">${escHtml(keyword)}</span>`)
    .join('');
}

function clearKeywordConfig() {
  const keywordInput = document.getElementById('crawl-keywords');
  const logic = document.getElementById('crawl-keyword-logic');
  const timeRange = document.getElementById('crawl-time-range');

  if (keywordInput) keywordInput.value = '';
  if (logic) logic.value = 'any';
  if (timeRange) timeRange.value = '24h';

  updateKeywordChips();
  showCrawlStatus('ℹ️', '已清空关键词配置，可重新输入新的抓取条件。');
}

function setCrawlUI(running, mode = 'custom') {
  const latestBtn = document.getElementById('crawl-latest-btn');
  const customBtn = document.getElementById('crawl-start-btn');

  if (latestBtn) {
    latestBtn.disabled = running;
    latestBtn.textContent = running && mode === 'latest'
      ? '抓取中...'
      : '一键抓取今日最新情报';
  }

  if (customBtn) {
    customBtn.disabled = running;
    customBtn.textContent = running && mode === 'custom'
      ? '抓取中...'
      : '按关键词抓取';
  }
}

function renderStatusActions(actions = []) {
  const container = document.getElementById('crawl-status-actions');
  if (!container) return;
  container.innerHTML = '';
  actions.forEach(action => {
    const button = document.createElement('button');
    button.className = `ant-btn ant-btn-sm ${action.type === 'primary' ? 'ant-btn-primary' : 'ant-btn-default'}`;
    button.textContent = action.label;
    button.addEventListener('click', action.handler);
    container.appendChild(button);
  });
}

function showCrawlStatus(icon, text, actions = []) {
  const bar = document.getElementById('crawl-status-bar');
  const iconEl = document.getElementById('crawl-status-icon');
  const textEl = document.getElementById('crawl-status-text');
  if (!bar || !iconEl || !textEl) return;

  bar.style.display = 'flex';
  iconEl.textContent = icon;
  textEl.textContent = text;
  renderStatusActions(actions);
}

function parseTrendData(data) {
  if (Array.isArray(data)) {
    return {
      days: data.map(item => item.date),
      total: data.map(item => item.count),
      critical: data.map(item => item.critical),
      high: data.map(item => item.high),
    };
  }

  return {
    days: data.days || [],
    total: data.total || [],
    critical: data.critical || [],
    high: data.high || [],
  };
}

async function initTrendChart() {
  const canvas = document.getElementById('trendChart');
  if (!canvas) return;

  const ctx = canvas.getContext('2d');
  let labels = [];
  let totalData = [];
  let criticalData = [];
  let highData = [];

  try {
    const trend = parseTrendData(await fetchJSON('/api/v1/stats/trend?days=7'));
    labels = trend.days;
    totalData = trend.total;
    criticalData = trend.critical;
    highData = trend.high;
  } catch (error) {
    labels = Array.from({ length: 7 }, (_, index) => {
      const date = new Date();
      date.setDate(date.getDate() - (6 - index));
      return date.toLocaleDateString('zh-CN', { month: 'short', day: 'numeric' });
    });
    totalData = new Array(7).fill(0);
    criticalData = new Array(7).fill(0);
    highData = new Array(7).fill(0);
  }

  new Chart(ctx, {
    type: 'line',
    data: {
      labels,
      datasets: [
        {
          label: '总情报',
          data: totalData,
          borderColor: CHART_COLORS.total,
          backgroundColor: 'rgba(255,255,255,0.04)',
          fill: true,
          tension: 0.35,
          borderWidth: 2,
          pointRadius: 2,
          pointBackgroundColor: CHART_COLORS.total,
        },
        {
          label: '严重',
          data: criticalData,
          borderColor: CHART_COLORS.critical,
          borderWidth: 2,
          tension: 0.35,
          pointRadius: 2,
          pointBackgroundColor: CHART_COLORS.critical,
        },
        {
          label: '高危',
          data: highData,
          borderColor: CHART_COLORS.high,
          borderWidth: 2,
          tension: 0.35,
          pointRadius: 2,
          pointBackgroundColor: CHART_COLORS.high,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          position: 'bottom',
          labels: { color: CHART_COLORS.legend, usePointStyle: true, padding: 20, font: { size: 11 } },
        },
      },
      scales: {
        x: {
          ticks: { color: CHART_COLORS.tick, font: { size: 10 } },
          grid: { color: CHART_COLORS.grid },
        },
        y: {
          ticks: { color: CHART_COLORS.tick, font: { size: 10 }, precision: 0 },
          grid: { color: CHART_COLORS.grid },
          beginAtZero: true,
        },
      },
      interaction: { intersect: false, mode: 'index' },
    },
  });
}

async function initSeverityChart() {
  const canvas = document.getElementById('severityChart');
  if (!canvas) return;

  const ctx = canvas.getContext('2d');
  let counts = { critical: 0, high: 0, medium: 0, low: 0 };

  try {
    const data = await fetchJSON('/api/v1/stats');
    counts = {
      critical: data.critical || 0,
      high: data.high || 0,
      medium: data.medium || 0,
      low: data.low || 0,
    };
  } catch (error) {
    // ignore and fall back to zero
  }

  new Chart(ctx, {
    type: 'doughnut',
    data: {
      labels: ['严重', '高危', '中危', '低危'],
      datasets: [{
        data: [counts.critical, counts.high, counts.medium, counts.low],
        backgroundColor: CHART_COLORS.doughnut,
        borderColor: '#0a0a0a',
        borderWidth: 2,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          position: 'bottom',
          labels: { color: CHART_COLORS.legend, usePointStyle: true, padding: 14, font: { size: 11 } },
        },
      },
    },
  });
}

async function initSourceChart() {
  const canvas = document.getElementById('sourceChart');
  if (!canvas) return;

  const ctx = canvas.getContext('2d');
  let labels = [];
  let values = [];

  try {
    const data = await fetchJSON('/api/v1/stats/sources');
    if (Array.isArray(data)) {
      labels = data.map(item => item.source);
      values = data.map(item => item.count);
    } else {
      labels = Object.keys(data);
      values = Object.values(data);
    }
  } catch (error) {
    // ignore and fall back to empty
  }

  new Chart(ctx, {
    type: 'bar',
    data: {
      labels,
      datasets: [{
        label: '情报数量',
        data: values,
        backgroundColor: labels.map((_, index) => CHART_COLORS.bar[index % CHART_COLORS.bar.length]),
        borderRadius: 4,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        x: {
          ticks: { color: CHART_COLORS.tick, font: { size: 10 }, maxRotation: 45 },
          grid: { display: false },
        },
        y: {
          ticks: { color: CHART_COLORS.tick, font: { size: 10 }, precision: 0 },
          grid: { color: CHART_COLORS.grid },
          beginAtZero: true,
        },
      },
    },
  });
}

async function startTask(url, payload, mode) {
  setCrawlUI(true, mode);
  showCrawlStatus('⏳', mode === 'latest' ? '正在抓取今日最新威胁情报...' : '正在按关键词抓取威胁情报...');

  try {
    const data = await fetchJSON(url, payload ? {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    } : { method: 'POST' });
    activeTaskId = data.task_id;
    showToast(data.message || '任务已提交', 'success');
    await pollTaskStatus(data.task_id);
  } catch (error) {
    setCrawlUI(false);
    showCrawlStatus('❌', `任务提交失败：${error.message}`);
    showToast(error.message, 'error');
  }
}

function triggerLatestCrawl() {
  startTask('/api/v1/tasks/latest', null, 'latest');
}

function triggerCustomCrawl() {
  const keywords = getKeywordList();
  if (!keywords.length) {
    showToast('请先输入至少一个关键词，或点击上方快捷模板。', 'warning');
    return;
  }

  const keywordLogic = document.getElementById('crawl-keyword-logic')?.value || 'any';
  const timeRange = document.getElementById('crawl-time-range')?.value || '24h';

  startTask('/api/v1/tasks', {
    keywords,
    time_range: timeRange,
    target_type: 'all',
    keyword_logic: keywordLogic,
    run_mode: 'custom',
  }, 'custom');
}

async function retryTask(taskId) {
  if (!taskId) return;
  setCrawlUI(true, 'custom');
  showCrawlStatus('⏳', '正在重新抓取，请稍候...');

  try {
    const data = await fetchJSON(`/api/v1/tasks/${taskId}/retry`, { method: 'POST' });
    activeTaskId = data.task_id;
    showToast('已提交重试任务', 'success');
    await pollTaskStatus(data.task_id);
  } catch (error) {
    setCrawlUI(false);
    showCrawlStatus('❌', `重试失败：${error.message}`);
    showToast(error.message, 'error');
  }
}

async function pollTaskStatus(taskId) {
  let attempts = 0;
  const maxAttempts = 90;
  const interval = 2000;

  while (attempts < maxAttempts) {
    await new Promise(resolve => setTimeout(resolve, interval));
    attempts += 1;

    try {
      const data = await fetchJSON(`/api/v1/tasks/${taskId}`);
      if (data.status === 'completed' || data.status === 'done') {
        setCrawlUI(false);
        activeTaskId = taskId;
        if ((data.new_items || 0) > 0) {
          showCrawlStatus('✅', `抓取完成，新增 ${data.new_items || 0} 条情报。`);
        } else {
          showCrawlStatus('⚠️', data.error
            ? `抓取完成，但未发现新增情报：${data.error}`
            : '抓取完成，但本次未发现新增情报。', [
            { label: '重新抓取', type: 'default', handler: () => retryTask(taskId) },
          ]);
        }
        loadRecentTasks();
        return;
      }

      if (data.status === 'completed_partial') {
        setCrawlUI(false);
        activeTaskId = taskId;
        showCrawlStatus('⚠️', data.error || '任务已完成，但部分数据源异常。', [
          { label: '重新抓取', type: 'default', handler: () => retryTask(taskId) },
        ]);
        loadRecentTasks();
        return;
      }

      if (data.status === 'failed') {
        setCrawlUI(false);
        activeTaskId = taskId;
        showCrawlStatus('❌', `抓取失败：${data.error || '未知错误'}`, [
          { label: '失败重抓', type: 'primary', handler: () => retryTask(taskId) },
        ]);
        loadRecentTasks();
        return;
      }

      if (attempts % 5 === 0) {
        showCrawlStatus('⏳', `任务运行中，已持续 ${Math.round((attempts * interval) / 1000)} 秒...`);
      }
    } catch (error) {
      // continue polling to tolerate transient failures
    }
  }

  setCrawlUI(false);
  showCrawlStatus('⚠️', '任务执行超时，可稍后刷新页面查看结果。', activeTaskId ? [
    { label: '重新抓取', type: 'default', handler: () => retryTask(activeTaskId) },
  ] : []);
  loadRecentTasks();
}

function buildTaskSummary(params) {
  if (!params || typeof params !== 'object') {
    return '未记录任务参数';
  }

  if (params.run_mode === 'today_latest') {
    return '一键抓取今日最新情报';
  }

  const keywords = (params.keywords || []).slice(0, 3).join('、');
  const suffix = (params.keywords || []).length > 3 ? ` 等 ${params.keywords.length} 个关键词` : '';
  const logic = params.keyword_logic === 'all' ? '全部匹配' : '任一匹配';
  const timeRangeMap = { '6h': '最近 6 小时', '24h': '最近 24 小时', '7d': '最近 7 天', '30d': '最近 30 天' };
  return `${keywords || '自定义抓取'}${suffix} · ${logic} · ${timeRangeMap[params.time_range] || params.time_range || '最近 24 小时'}`;
}

async function loadRecentTasks() {
  const tbody = document.getElementById('recent-tasks-tbody');
  const container = document.getElementById('recent-tasks-container');
  if (!tbody || !container) return;

  try {
    const tasks = await fetchJSON('/api/v1/tasks?limit=5');
    if (!Array.isArray(tasks) || tasks.length === 0) {
      container.style.display = 'none';
      return;
    }

    container.style.display = '';
    const statusIcon = {
      completed: '✅',
      completed_partial: '⚠️',
      done: '✅',
      running: '⏳',
      failed: '❌',
      pending: '⬜',
    };
    const statusText = {
      completed: '已完成',
      completed_partial: '部分完成',
      done: '已完成',
      running: '运行中',
      failed: '失败',
      pending: '等待中',
    };

    tbody.innerHTML = tasks.map(task => {
      let params = {};
      try {
        params = JSON.parse(task.params_json || '{}');
      } catch (error) {
        params = {};
      }

      const summary = buildTaskSummary(params);
      const time = task.created_at
        ? new Date(task.created_at).toLocaleString('zh-CN', {
            month: '2-digit',
            day: '2-digit',
            hour: '2-digit',
            minute: '2-digit',
          })
        : '-';

      return `<tr>
        <td style="font-size:11px;color:var(--text-muted);">${escHtml(time)}</td>
        <td style="font-size:12px;max-width:360px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;" title="${escHtml(summary)}">${escHtml(summary)}</td>
        <td style="font-size:12px;font-weight:600;color:var(--primary);">${task.new_items || 0}</td>
        <td><span style="font-size:11px;">${statusIcon[task.status] || '⬜'} ${statusText[task.status] || escHtml(task.status || '未知')}</span></td>
      </tr>`;
    }).join('');
  } catch (error) {
    // ignore
  }
}

document.addEventListener('click', event => {
  const preset = event.target.closest('.crawl-preset-btn');
  if (!preset) return;

  const keywordInput = document.getElementById('crawl-keywords');
  if (!keywordInput) return;

  keywordInput.value = preset.dataset.keywords || '';
  updateKeywordChips();
  showToast('已填入快捷模板关键词，可直接发起抓取。', 'info');
});

document.addEventListener('DOMContentLoaded', () => {
  initTrendChart();
  initSeverityChart();
  initSourceChart();
  loadRecentTasks();
  updateKeywordChips();

  const keywordInput = document.getElementById('crawl-keywords');
  keywordInput?.addEventListener('input', updateKeywordChips);
  keywordInput?.addEventListener('keydown', event => {
    if (event.key === 'Enter') {
      event.preventDefault();
      triggerCustomCrawl();
    }
  });
});
