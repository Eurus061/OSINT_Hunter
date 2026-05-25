/**
 * OSINT Hunter — Schedule Management
 */

async function fetchJSON(url, opts) {
    const resp = await fetch(url, opts);
    if (!resp.ok) {
        const data = await resp.json().catch(() => ({}));
        throw new Error(data.detail || `HTTP ${resp.status}`);
    }
    return resp.json();
}

function showToast(message, type) {
    const toast = document.createElement('div');
    toast.className = `ant-message ant-message-${type}`;
    toast.innerHTML = `<div class="ant-message-notice">${message}</div>`;
    document.body.appendChild(toast);
    setTimeout(() => {
        toast.style.opacity = '0';
        toast.style.transition = 'opacity 0.3s';
        setTimeout(() => toast.remove(), 300);
    }, 3000);
}

// ═══ Crawl Schedules ═══

async function loadCrawlSchedules() {
    const tbody = document.getElementById('crawl-schedules-tbody');
    try {
        const schedules = await fetchJSON('/api/v1/schedules/crawl');
        if (!schedules.length) {
            tbody.innerHTML = '<tr><td colspan="7"><div class="ant-empty"><div class="ant-empty-image">📭</div><p class="ant-empty-description">暂无爬取调度，点击"新建爬取任务"创建</p></div></td></tr>';
            return;
        }
        tbody.innerHTML = schedules.map(s => {
            const statusTag = s.enabled
                ? '<span class="ant-tag ant-tag-low">启用中</span>'
                : '<span class="ant-tag ant-tag-unknown">已禁用</span>';
            const lastRun = s.last_run_at
                ? `${s.last_run_at.slice(0, 16).replace('T', ' ')} (+${s.last_new_items}条)`
                : '从未运行';
            const keywords = (s.keywords || []).slice(0, 4).join(', ');
            const more = (s.keywords || []).length > 4 ? ` +${s.keywords.length - 4}` : '';
            const timeRangeLabel = formatTimeRange(s.time_range);
            return `<tr>
                <td style="font-weight:600;">${escHtml(s.name)}</td>
                <td style="font-size:12px;max-width:260px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;" title="${escHtml((s.keywords || []).join(', '))}">${escHtml(keywords)}${more}</td>
                <td style="font-size:12px;">每 ${s.interval_minutes} 分钟</td>
                <td style="font-size:12px;">${timeRangeLabel}</td>
                <td>${statusTag}</td>
                <td style="font-size:11px;color:var(--ink-mute);">${lastRun}</td>
                <td>
                    <button class="ant-btn ant-btn-sm ant-btn-link" onclick="runCrawlNow('${s.id}')" title="抓取今日最新情报">▶ 抓取今日</button>
                    <button class="ant-btn ant-btn-sm ant-btn-link" onclick="editCrawlSchedule('${s.id}')">✎ 编辑</button>
                    <button class="ant-btn ant-btn-sm ant-btn-link" onclick="toggleCrawlEnabled('${s.id}', ${!s.enabled})" style="color:${s.enabled ? 'var(--warning)' : 'var(--success)'};">${s.enabled ? '⏸ 禁用' : '▶ 启用'}</button>
                    <button class="ant-btn ant-btn-sm ant-btn-link" onclick="deleteCrawlSchedule('${s.id}')" style="color:var(--danger);">✕ 删除</button>
                </td>
            </tr>`;
        }).join('');
    } catch (e) {
        tbody.innerHTML = `<tr><td colspan="7"><div class="ant-empty"><p class="ant-empty-description">加载失败: ${escHtml(e.message)}</p></div></td></tr>`;
    }
}

async function runCrawlNow(id) {
    try {
        const result = await fetchJSON(`/api/v1/schedules/crawl/${id}/run?latest_only=true`, { method: 'POST' });
        showToast(result.message || `已触发任务：${result.task_id.slice(0, 8)}...`, 'success');
        setTimeout(loadCrawlSchedules, 2000);
    } catch (e) {
        showToast(`触发失败: ${e.message}`, 'error');
    }
}

function showCrawlModal(editData) {
    document.getElementById('crawl-modal-mask').style.display = 'flex';
    if (editData) {
        document.getElementById('crawl-modal-title').textContent = '编辑爬取任务';
        document.getElementById('crawl-edit-id').value = editData.id;
        document.getElementById('crawl-name').value = editData.name || '';
        document.getElementById('crawl-keywords-input').value = (editData.keywords || []).join(', ');
        document.getElementById('crawl-interval').value = editData.interval_minutes || 120;
        document.getElementById('crawl-time-range-input').value = editData.time_range || '24h';
        document.getElementById('crawl-target-type').value = editData.target_type || 'all';
        document.getElementById('crawl-enabled').checked = editData.enabled !== false;
    } else {
        document.getElementById('crawl-modal-title').textContent = '新建爬取任务';
        document.getElementById('crawl-edit-id').value = '';
        document.getElementById('crawl-name').value = '';
        document.getElementById('crawl-keywords-input').value = '';
        document.getElementById('crawl-interval').value = '120';
        document.getElementById('crawl-time-range-input').value = '24h';
        document.getElementById('crawl-target-type').value = 'all';
        document.getElementById('crawl-enabled').checked = true;
    }
}

function closeCrawlModal(event) {
    if (event && event.target !== document.getElementById('crawl-modal-mask')) return;
    document.getElementById('crawl-modal-mask').style.display = 'none';
}

async function saveCrawlSchedule() {
    const id = document.getElementById('crawl-edit-id').value;
    const name = document.getElementById('crawl-name').value.trim();
    const keywordsStr = document.getElementById('crawl-keywords-input').value.trim();
    const interval = parseInt(document.getElementById('crawl-interval').value) || 120;
    const timeRange = document.getElementById('crawl-time-range-input').value;
    const targetType = document.getElementById('crawl-target-type').value;
    const enabled = document.getElementById('crawl-enabled').checked;

    if (!name || !keywordsStr) {
        showToast('请填写任务名称和关键字', 'warning');
        return;
    }

    const keywords = keywordsStr.split(',').map(k => k.trim()).filter(Boolean);
    if (!keywords.length) {
        showToast('请至少输入一个关键字', 'warning');
        return;
    }

    const body = { name, keywords, interval_minutes: interval, time_range: timeRange, target_type: targetType, enabled };

    try {
        if (id) {
            await fetchJSON(`/api/v1/schedules/crawl/${id}`, { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
            showToast('爬取任务已更新', 'success');
        } else {
            await fetchJSON('/api/v1/schedules/crawl', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
            showToast('爬取任务已创建', 'success');
        }
        closeCrawlModal();
        loadCrawlSchedules();
    } catch (e) {
        showToast(`保存失败: ${e.message}`, 'error');
    }
}

async function editCrawlSchedule(id) {
    try {
        const schedules = await fetchJSON('/api/v1/schedules/crawl');
        const s = schedules.find(s => s.id === id);
        if (s) showCrawlModal(s);
    } catch (e) {
        showToast(`加载失败: ${e.message}`, 'error');
    }
}

async function toggleCrawlEnabled(id, enabled) {
    try {
        await fetchJSON(`/api/v1/schedules/crawl/${id}`, {
            method: 'PUT', headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ enabled }),
        });
        loadCrawlSchedules();
        showToast(enabled ? '爬取任务已启用' : '爬取任务已禁用', 'success');
    } catch (e) {
        showToast(`操作失败: ${e.message}`, 'error');
    }
}

async function deleteCrawlSchedule(id) {
    if (!confirm('确定删除此爬取调度？')) return;
    try {
        await fetchJSON(`/api/v1/schedules/crawl/${id}`, { method: 'DELETE' });
        showToast('爬取任务已删除', 'success');
        loadCrawlSchedules();
    } catch (e) {
        showToast(`删除失败: ${e.message}`, 'error');
    }
}

// ═══ Briefing Schedules ═══

async function loadBriefingSchedules() {
    const tbody = document.getElementById('briefing-schedules-tbody');
    try {
        const schedules = await fetchJSON('/api/v1/schedules/briefing');
        if (!schedules.length) {
            tbody.innerHTML = '<tr><td colspan="6"><div class="ant-empty"><div class="ant-empty-image">📭</div><p class="ant-empty-description">暂无推送调度，点击"新建推送任务"创建</p></div></td></tr>';
            return;
        }
        tbody.innerHTML = schedules.map(s => {
            const statusTag = s.enabled
                ? '<span class="ant-tag ant-tag-low">启用中</span>'
                : '<span class="ant-tag ant-tag-unknown">已禁用</span>';
            const lastSent = s.last_sent_at
                ? s.last_sent_at.slice(0, 16).replace('T', ' ')
                : '从未推送';
            const webhookDisplay = s.feishu_webhook_url
                ? s.feishu_webhook_url.slice(0, 30) + '...'
                : '使用全局配置';
            return `<tr>
                <td style="font-weight:600;">${escHtml(s.name)}</td>
                <td style="font-size:13px;">${s.push_time}</td>
                <td style="font-size:11px;color:var(--ink-mute);max-width:200px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;" title="${escHtml(s.feishu_webhook_url || '')}">${escHtml(webhookDisplay)}</td>
                <td>${statusTag}</td>
                <td style="font-size:11px;color:var(--ink-mute);">${lastSent}</td>
                <td>
                    <button class="ant-btn ant-btn-sm ant-btn-link" onclick="sendBriefingNow('${s.id}')" title="立即推送">📤 推送</button>
                    <button class="ant-btn ant-btn-sm ant-btn-link" onclick="editBriefingSchedule('${s.id}')">✎ 编辑</button>
                    <button class="ant-btn ant-btn-sm ant-btn-link" onclick="toggleBriefingEnabled('${s.id}', ${!s.enabled})" style="color:${s.enabled ? 'var(--warning)' : 'var(--success)'};">${s.enabled ? '⏸ 禁用' : '▶ 启用'}</button>
                    <button class="ant-btn ant-btn-sm ant-btn-link" onclick="deleteBriefingSchedule('${s.id}')" style="color:var(--danger);">✕ 删除</button>
                </td>
            </tr>`;
        }).join('');
    } catch (e) {
        tbody.innerHTML = `<tr><td colspan="6"><div class="ant-empty"><p class="ant-empty-description">加载失败: ${escHtml(e.message)}</p></div></td></tr>`;
    }
}

async function sendBriefingNow(id) {
    try {
        const result = await fetchJSON(`/api/v1/schedules/briefing/${id}/send`, { method: 'POST' });
        showToast(`日报已推送: ${result.date}`, 'success');
        loadBriefingSchedules();
    } catch (e) {
        showToast(`推送失败: ${e.message}`, 'error');
    }
}

function showBriefingModal(editData) {
    document.getElementById('briefing-modal-mask').style.display = 'flex';
    if (editData) {
        document.getElementById('briefing-modal-title').textContent = '编辑推送任务';
        document.getElementById('briefing-edit-id').value = editData.id;
        document.getElementById('briefing-name').value = editData.name || '';
        document.getElementById('briefing-push-time').value = editData.push_time || '09:00';
        document.getElementById('briefing-webhook').value = editData.feishu_webhook_url || '';
        document.getElementById('briefing-enabled').checked = editData.enabled !== false;
    } else {
        document.getElementById('briefing-modal-title').textContent = '新建推送任务';
        document.getElementById('briefing-edit-id').value = '';
        document.getElementById('briefing-name').value = '';
        document.getElementById('briefing-push-time').value = '09:00';
        document.getElementById('briefing-webhook').value = '';
        document.getElementById('briefing-enabled').checked = true;
    }
}

function closeBriefingModal(event) {
    if (event && event.target !== document.getElementById('briefing-modal-mask')) return;
    document.getElementById('briefing-modal-mask').style.display = 'none';
}

async function saveBriefingSchedule() {
    const id = document.getElementById('briefing-edit-id').value;
    const name = document.getElementById('briefing-name').value.trim();
    const pushTime = document.getElementById('briefing-push-time').value;
    const webhookUrl = document.getElementById('briefing-webhook').value.trim();
    const enabled = document.getElementById('briefing-enabled').checked;

    if (!name || !pushTime) {
        showToast('请填写任务名称和推送时间', 'warning');
        return;
    }

    const body = { name, push_time: pushTime, enabled };
    if (webhookUrl) body.feishu_webhook_url = webhookUrl;

    try {
        if (id) {
            await fetchJSON(`/api/v1/schedules/briefing/${id}`, { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
            showToast('推送任务已更新', 'success');
        } else {
            await fetchJSON('/api/v1/schedules/briefing', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
            showToast('推送任务已创建', 'success');
        }
        closeBriefingModal();
        loadBriefingSchedules();
    } catch (e) {
        showToast(`保存失败: ${e.message}`, 'error');
    }
}

async function editBriefingSchedule(id) {
    try {
        const schedules = await fetchJSON('/api/v1/schedules/briefing');
        const s = schedules.find(s => s.id === id);
        if (s) showBriefingModal(s);
    } catch (e) {
        showToast(`加载失败: ${e.message}`, 'error');
    }
}

async function toggleBriefingEnabled(id, enabled) {
    try {
        await fetchJSON(`/api/v1/schedules/briefing/${id}`, {
            method: 'PUT', headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ enabled }),
        });
        loadBriefingSchedules();
        showToast(enabled ? '推送任务已启用' : '推送任务已禁用', 'success');
    } catch (e) {
        showToast(`操作失败: ${e.message}`, 'error');
    }
}

async function deleteBriefingSchedule(id) {
    if (!confirm('确定删除此推送调度？')) return;
    try {
        await fetchJSON(`/api/v1/schedules/briefing/${id}`, { method: 'DELETE' });
        showToast('推送任务已删除', 'success');
        loadBriefingSchedules();
    } catch (e) {
        showToast(`删除失败: ${e.message}`, 'error');
    }
}

// ═══ Util ═══

function escHtml(str) {
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
}

function formatTimeRange(value) {
    const labels = {
        '6h': '最近 6 小时',
        '24h': '最近 24 小时',
        '7d': '最近 7 天',
        '30d': '最近 30 天',
    };
    return labels[value] || value || '-';
}

// ═══ Boot ═══
document.addEventListener('DOMContentLoaded', () => {
    loadCrawlSchedules();
    loadBriefingSchedules();

    // Close modals on Escape
    document.addEventListener('keydown', e => {
        if (e.key === 'Escape') {
            closeCrawlModal();
            closeBriefingModal();
        }
    });
});
