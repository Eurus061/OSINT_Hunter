'use client';

import { useState } from 'react';
import useSWR from 'swr';
import * as Tabs from '@radix-ui/react-tabs';
import * as Switch from '@radix-ui/react-switch';
import { Card, CardContent } from '@/components/ui/Card';
import { Modal } from '@/components/ui/Modal';
import { ToastProvider, ToastViewport, Toast } from '@/components/ui/Toast';
import { PlusCircle, Play, Edit, Trash2, Clock, Check, Calendar } from 'lucide-react';

const fetcher = async (url: string) => {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`API ${res.status}`);
  return res.json();
};

export default function SchedulesPage() {
  const { data: crawlSchedules, mutate: mutateCrawl } = useSWR('/api/v1/schedules/crawl', fetcher);
  const { data: briefSchedules, mutate: mutateBrief } = useSWR('/api/v1/schedules/briefing', fetcher);
  
  const [toastMessage, setToastMessage] = useState<{ title: string; variant: 'success' | 'error' } | null>(null);
  
  const [isCrawlModalOpen, setIsCrawlModalOpen] = useState(false);
  const [isBriefModalOpen, setIsBriefModalOpen] = useState(false);

  // Crawl schedule form state
  const [crawlName, setCrawlName] = useState('');
  const [crawlEnabled, setCrawlEnabled] = useState(true);
  const [crawlKeywords, setCrawlKeywords] = useState('');
  const [crawlTimeRange, setCrawlTimeRange] = useState('6h');
  const [crawlInterval, setCrawlInterval] = useState(120);

  // Briefing schedule form state
  const [briefName, setBriefName] = useState('');
  const [briefEnabled, setBriefEnabled] = useState(true);
  const [briefTime, setBriefTime] = useState('09:00');
  const [briefWebhook, setBriefWebhook] = useState('');

  const resetCrawlForm = () => {
    setCrawlName(''); setCrawlEnabled(true); setCrawlKeywords('');
    setCrawlTimeRange('6h'); setCrawlInterval(120);
  };

  const resetBriefForm = () => {
    setBriefName(''); setBriefEnabled(true); setBriefTime('09:00'); setBriefWebhook('');
  };

  const handleCreateCrawl = async () => {
    const keywords = crawlKeywords.split(/[,，\s]+/).filter(Boolean);
    if (!crawlName || keywords.length === 0) return;
    try {
      const res = await fetch('/api/v1/schedules/crawl', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: crawlName, enabled: crawlEnabled, keywords,
          time_range: crawlTimeRange, interval_minutes: crawlInterval,
        }),
      });
      if (res.ok) {
        showToast('爬取调度已创建');
        setIsCrawlModalOpen(false);
        resetCrawlForm();
        mutateCrawl();
      } else {
        const data = await res.json();
        showToast(`创建失败: ${data.detail || '未知错误'}`, 'error');
      }
    } catch { showToast('网络错误', 'error'); }
  };

  const handleCreateBriefing = async () => {
    if (!briefName) return;
    try {
      const body: Record<string, unknown> = {
        name: briefName, enabled: briefEnabled, push_time: briefTime,
      };
      if (briefWebhook) body.feishu_webhook_url = briefWebhook;
      const res = await fetch('/api/v1/schedules/briefing', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      });
      if (res.ok) {
        showToast('推送调度已创建');
        setIsBriefModalOpen(false);
        resetBriefForm();
        mutateBrief();
      } else {
        const data = await res.json();
        showToast(`创建失败: ${data.detail || '未知错误'}`, 'error');
      }
    } catch { showToast('网络错误', 'error'); }
  };

  const showToast = (title: string, variant: 'success' | 'error' = 'success') => {
    setToastMessage({ title, variant });
    setTimeout(() => setToastMessage(null), 3000);
  };

  const handleRunCrawl = async (id: string, name: string) => {
    try {
      const res = await fetch(`/api/v1/schedules/crawl/${id}/run`, { method: 'POST' });
      if (res.ok) showToast(`已手动触发调度: ${name}`);
      else showToast(`触发失败`, 'error');
    } catch { showToast(`网络错误`, 'error'); }
  };

  const handleSendBriefing = async (id: string) => {
    try {
      const res = await fetch(`/api/v1/schedules/briefing/${id}/send`, { method: 'POST' });
      if (res.ok) showToast(`已手动发送简报推送`);
      else showToast(`发送失败`, 'error');
    } catch { showToast(`网络错误`, 'error'); }
  };

  const handleDeleteCrawl = async (id: string) => {
    if (!confirm('确定要删除这个爬取调度吗？')) return;
    try {
      const res = await fetch(`/api/v1/schedules/crawl/${id}`, { method: 'DELETE' });
      if (res.ok) { showToast(`调度已删除`); mutateCrawl(); }
      else showToast(`删除失败`, 'error');
    } catch { showToast(`网络错误`, 'error'); }
  };

  const handleDeleteBriefing = async (id: string) => {
    if (!confirm('确定要删除这个推送调度吗？')) return;
    try {
      const res = await fetch(`/api/v1/schedules/briefing/${id}`, { method: 'DELETE' });
      if (res.ok) { showToast(`调度已删除`); mutateBrief(); }
      else showToast(`删除失败`, 'error');
    } catch { showToast(`网络错误`, 'error'); }
  };

  return (
    <ToastProvider>
      <div className="space-y-6 flex flex-col h-full max-w-5xl mx-auto pt-6">
        <header className="mb-6">
          <h1 className="text-3xl font-semibold tracking-tight text-v-ink">
            任务调度
          </h1>
          <p className="text-v-body text-sm mt-2">管理自动化爬取流水线与日报推送任务。</p>
        </header>

        <Tabs.Root defaultValue="crawl" className="flex flex-col w-full flex-1">
          <Tabs.List className="flex border-b border-v-hairline mb-8 gap-8">
            <Tabs.Trigger value="crawl" className="pb-3 text-sm font-medium text-v-body hover:text-v-ink data-[state=active]:text-v-ink data-[state=active]:border-b-2 data-[state=active]:border-v-ink outline-none transition-colors">
              爬取流水线
            </Tabs.Trigger>
            <Tabs.Trigger value="briefing" className="pb-3 text-sm font-medium text-v-body hover:text-v-ink data-[state=active]:text-v-ink data-[state=active]:border-b-2 data-[state=active]:border-v-ink outline-none transition-colors">
              日报推送 Webhooks
            </Tabs.Trigger>
          </Tabs.List>

          <Tabs.Content value="crawl" className="outline-none space-y-6">
            <div className="flex justify-between items-center">
              <h2 className="text-lg font-medium tracking-tight">活跃爬虫</h2>
              <button onClick={() => { resetCrawlForm(); setIsCrawlModalOpen(true); }} className="px-4 py-2 bg-v-primary hover:bg-v-primary/90 text-v-on-primary font-medium rounded-[6px] text-sm transition-colors shadow-sm">
                新建爬虫
              </button>
            </div>
            
            <Card>
              <CardContent className="p-0">
                <div className="overflow-x-auto">
                  <table className="w-full text-sm text-left whitespace-nowrap">
                    <thead className="text-[13px] text-v-mute font-mono bg-v-canvas-soft border-b border-v-hairline">
                      <tr>
                        <th className="px-6 py-4 font-normal">名称</th>
                        <th className="px-6 py-4 font-normal text-center">状态</th>
                        <th className="px-6 py-4 font-normal">标签/关键词</th>
                        <th className="px-6 py-4 font-normal">频率</th>
                        <th className="px-6 py-4 font-normal text-right">操作</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-v-hairline">
                      {crawlSchedules?.map((sched: any) => (
                        <tr key={sched.id} className="hover:bg-v-canvas-soft-2 transition-colors">
                          <td className="px-6 py-4 font-medium text-v-ink">{sched.name}</td>
                          <td className="px-6 py-4 text-center">
                            {sched.enabled ? (
                              <span className="inline-flex items-center justify-center bg-v-success/10 text-v-success border border-v-success/20 rounded-full w-6 h-6"><Check className="w-3.5 h-3.5"/></span>
                            ) : (
                              <span className="inline-flex items-center justify-center bg-v-canvas-soft text-v-mute border border-v-hairline rounded-full w-6 h-6"></span>
                            )}
                          </td>
                          <td className="px-6 py-4">
                            <div className="flex flex-wrap gap-2">
                              {sched.keywords?.map((k: string) => (
                                <span key={k} className="bg-v-canvas-soft text-v-ink text-xs font-mono px-2 py-0.5 rounded border border-v-hairline">{k}</span>
                              ))}
                            </div>
                          </td>
                          <td className="px-6 py-4 text-v-body font-mono text-[13px]">
                            {sched.interval_minutes} 分钟
                          </td>
                          <td className="px-6 py-4">
                            <div className="flex items-center justify-end gap-3 text-v-mute">
                              <button onClick={() => handleRunCrawl(sched.id, sched.name)} className="hover:text-v-link transition-colors" title="立即运行">
                                <Play className="w-4 h-4" />
                              </button>
                              <button className="hover:text-v-ink transition-colors" title="编辑"><Edit className="w-4 h-4" /></button>
                              <button onClick={() => handleDeleteCrawl(sched.id)} className="hover:text-v-error transition-colors" title="删除"><Trash2 className="w-4 h-4" /></button>
                            </div>
                          </td>
                        </tr>
                      ))}
                      {(!crawlSchedules || crawlSchedules.length === 0) && (
                        <tr><td colSpan={5} className="text-center p-8 text-v-mute">暂无活跃的爬取调度</td></tr>
                      )}
                    </tbody>
                  </table>
                </div>
              </CardContent>
            </Card>
          </Tabs.Content>

          <Tabs.Content value="briefing" className="outline-none space-y-6">
            <div className="flex justify-between items-center">
              <h2 className="text-lg font-medium tracking-tight">推送通知目标</h2>
              <button onClick={() => { resetBriefForm(); setIsBriefModalOpen(true); }} className="px-4 py-2 bg-v-primary hover:bg-v-primary/90 text-v-on-primary font-medium rounded-[6px] text-sm transition-colors shadow-sm">
                新建推送目标
              </button>
            </div>
            
            <Card>
              <CardContent className="p-0">
                <div className="overflow-x-auto">
                  <table className="w-full text-sm text-left">
                    <thead className="text-[13px] text-v-mute font-mono bg-v-canvas-soft border-b border-v-hairline">
                      <tr>
                        <th className="px-6 py-4 font-normal">名称</th>
                        <th className="px-6 py-4 font-normal text-center">状态</th>
                        <th className="px-6 py-4 font-normal">推送时间</th>
                        <th className="px-6 py-4 font-normal">WEBHOOK</th>
                        <th className="px-6 py-4 font-normal text-right">操作</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-v-hairline">
                      {briefSchedules?.map((sched: any) => (
                        <tr key={sched.id} className="hover:bg-v-canvas-soft-2 transition-colors">
                          <td className="px-6 py-4 font-medium text-v-ink">{sched.name}</td>
                          <td className="px-6 py-4 text-center">
                            {sched.enabled ? (
                              <span className="inline-flex items-center justify-center bg-v-success/10 text-v-success border border-v-success/20 rounded-full w-6 h-6"><Check className="w-3.5 h-3.5"/></span>
                            ) : (
                              <span className="inline-flex items-center justify-center bg-v-canvas-soft text-v-mute border border-v-hairline rounded-full w-6 h-6"></span>
                            )}
                          </td>
                          <td className="px-6 py-4 text-v-ink font-mono">{sched.push_time}</td>
                          <td className="px-6 py-4 text-v-body font-mono text-[12px] max-w-[250px] truncate">
                            {sched.feishu_webhook_url ? sched.feishu_webhook_url : '默认 Webhook'}
                          </td>
                          <td className="px-6 py-4">
                            <div className="flex items-center justify-end gap-3 text-v-mute">
                              <button onClick={() => handleSendBriefing(sched.id)} className="hover:text-v-link transition-colors" title="立即推送">
                                <Play className="w-4 h-4" />
                              </button>
                              <button className="hover:text-v-ink transition-colors" title="编辑"><Edit className="w-4 h-4" /></button>
                              <button onClick={() => handleDeleteBriefing(sched.id)} className="hover:text-v-error transition-colors" title="删除"><Trash2 className="w-4 h-4" /></button>
                            </div>
                          </td>
                        </tr>
                      ))}
                      {(!briefSchedules || briefSchedules.length === 0) && (
                        <tr><td colSpan={5} className="text-center p-8 text-v-mute">尚未配置日报推送调度</td></tr>
                      )}
                    </tbody>
                  </table>
                </div>
              </CardContent>
            </Card>
          </Tabs.Content>
        </Tabs.Root>

        {/* Keeping modals minimal styling updates, form controls adapt nicely to base styling changes in globals */}
        <Modal open={isCrawlModalOpen} onOpenChange={setIsCrawlModalOpen} title="新建爬取流水线">
          <div className="space-y-5 py-4 max-h-[70vh] overflow-y-auto">
            <div className="space-y-2">
              <label className="text-sm font-medium text-v-ink">名称</label>
              <input type="text" value={crawlName} onChange={(e) => setCrawlName(e.target.value)} className="w-full px-3 py-2 bg-v-canvas border border-v-hairline rounded-md text-sm outline-none focus:border-v-hairline-strong transition-colors text-v-ink" placeholder="例如: 勒索软件监控" />
            </div>
            <div className="flex items-center justify-between">
              <label className="text-sm font-medium text-v-ink">已启用</label>
              <Switch.Root checked={crawlEnabled} onCheckedChange={setCrawlEnabled} className="w-[36px] h-[20px] bg-v-hairline rounded-full relative focus:shadow-[0_0_0_2px] focus:shadow-v-hairline-strong data-[state=checked]:bg-v-success outline-none cursor-pointer">
                <Switch.Thumb className="block w-[16px] h-[16px] bg-white rounded-full shadow-sm transition-transform duration-100 translate-x-0.5 will-change-transform data-[state=checked]:translate-x-[18px]" />
              </Switch.Root>
            </div>
            <div className="space-y-2">
              <label className="text-sm font-medium text-v-ink">关键词 (逗号分隔)</label>
              <input type="text" value={crawlKeywords} onChange={(e) => setCrawlKeywords(e.target.value)} className="w-full px-3 py-2 bg-v-canvas border border-v-hairline rounded-md text-sm outline-none focus:border-v-hairline-strong transition-colors text-v-ink" placeholder="ransomware, APT29..." />
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <label className="text-sm font-medium text-v-ink">时间范围</label>
                <select value={crawlTimeRange} onChange={(e) => setCrawlTimeRange(e.target.value)} className="w-full px-3 py-2 bg-v-canvas border border-v-hairline rounded-md text-sm outline-none focus:border-v-hairline-strong transition-colors text-v-ink appearance-none">
                  <option value="6h">最近 6 小时</option>
                  <option value="24h">最近 24 小时</option>
                  <option value="7d">最近 7 天</option>
                  <option value="30d">最近 30 天</option>
                </select>
              </div>
              <div className="space-y-2">
                <label className="text-sm font-medium text-v-ink">执行间隔 (分钟)</label>
                <input type="number" value={crawlInterval} onChange={(e) => setCrawlInterval(parseInt(e.target.value))} className="w-full px-3 py-2 bg-v-canvas border border-v-hairline rounded-md text-sm outline-none focus:border-v-hairline-strong transition-colors text-v-ink" />
              </div>
            </div>
          </div>
          <div className="flex justify-end gap-3 mt-6 pt-4 border-t border-v-hairline">
            <button onClick={() => setIsCrawlModalOpen(false)} className="px-4 py-2 border border-v-hairline text-sm font-medium rounded-[6px] hover:bg-v-canvas-soft transition-colors text-v-ink">取消</button>
            <button onClick={handleCreateCrawl} className="px-4 py-2 bg-v-primary hover:bg-v-primary/90 text-v-on-primary text-sm font-medium rounded-[6px] transition-colors">创建</button>
          </div>
        </Modal>

        <Modal open={isBriefModalOpen} onOpenChange={setIsBriefModalOpen} title="新建推送目标">
          <div className="space-y-5 py-4">
            <div className="space-y-2">
              <label className="text-sm font-medium text-v-ink">名称</label>
              <input type="text" value={briefName} onChange={(e) => setBriefName(e.target.value)} className="w-full px-3 py-2 bg-v-canvas border border-v-hairline rounded-md text-sm outline-none focus:border-v-hairline-strong transition-colors text-v-ink" placeholder="例如: 飞书安全组推送" />
            </div>
            <div className="flex items-center justify-between">
              <label className="text-sm font-medium text-v-ink">已启用</label>
              <Switch.Root checked={briefEnabled} onCheckedChange={setBriefEnabled} className="w-[36px] h-[20px] bg-v-hairline rounded-full relative focus:shadow-[0_0_0_2px] focus:shadow-v-hairline-strong data-[state=checked]:bg-v-success outline-none cursor-pointer">
                <Switch.Thumb className="block w-[16px] h-[16px] bg-white rounded-full shadow-sm transition-transform duration-100 translate-x-0.5 will-change-transform data-[state=checked]:translate-x-[18px]" />
              </Switch.Root>
            </div>
            <div className="space-y-2">
              <label className="text-sm font-medium text-v-ink">每日推送时间</label>
              <input type="time" value={briefTime} onChange={(e) => setBriefTime(e.target.value)} className="w-full px-3 py-2 bg-v-canvas border border-v-hairline rounded-md text-sm outline-none focus:border-v-hairline-strong transition-colors text-v-ink" />
            </div>
            <div className="space-y-2">
              <label className="text-sm font-medium text-v-ink">飞书 Webhook URL (可选)</label>
              <input type="text" value={briefWebhook} onChange={(e) => setBriefWebhook(e.target.value)} className="w-full px-3 py-2 bg-v-canvas border border-v-hairline rounded-md text-sm outline-none focus:border-v-hairline-strong transition-colors text-v-ink" placeholder="https://open.feishu.cn/open-apis/bot/v2/hook/..." />
            </div>
          </div>
          <div className="flex justify-end gap-3 mt-6 pt-4 border-t border-v-hairline">
            <button onClick={() => setIsBriefModalOpen(false)} className="px-4 py-2 border border-v-hairline text-sm font-medium rounded-[6px] hover:bg-v-canvas-soft transition-colors text-v-ink">取消</button>
            <button onClick={handleCreateBriefing} className="px-4 py-2 bg-v-primary hover:bg-v-primary/90 text-v-on-primary text-sm font-medium rounded-[6px] transition-colors">创建</button>
          </div>
        </Modal>

        {toastMessage && (
          <Toast open={!!toastMessage} onOpenChange={() => setToastMessage(null)} variant={toastMessage.variant}>
            {toastMessage.title}
          </Toast>
        )}
        <ToastViewport />
      </div>
    </ToastProvider>
  );
}
