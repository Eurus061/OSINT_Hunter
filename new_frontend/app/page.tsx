'use client';

import { useState, useEffect, useRef } from 'react';
import useSWR from 'swr';
import Link from 'next/link';
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/Card';
import { SeverityBadge } from '@/components/ui/Badges';
import { Modal } from '@/components/ui/Modal';
import { ToastProvider, ToastViewport, Toast } from '@/components/ui/Toast';
import { cn, formatDate } from '@/lib/utils';
import { Database, Target, TrendingUp, Network, ArrowRight, PlusCircle, FileText } from 'lucide-react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip as RechartsTooltip, ResponsiveContainer, BarChart, Bar, Cell } from 'recharts';

const fetcher = async (url: string) => {
  const res = await fetch(url);
  if (!res.ok) {
    const body = await res.text();
    try { JSON.parse(body); } catch { /* not json, discard */ }
    throw new Error(`API ${res.status}`);
  }
  return res.json();
};

export default function DashboardPage() {
  const { data: stats, mutate: mutateStats, isLoading: statsLoading } = useSWR('/api/v1/stats', fetcher);
  const { data: trend, isLoading: trendLoading } = useSWR('/api/v1/stats/trend?days=7', fetcher);
  const { data: sources, isLoading: sourcesLoading } = useSWR('/api/v1/stats/sources', fetcher);
  const { data: intelList, mutate: mutateIntel, isLoading: intelLoading } = useSWR('/api/v1/intel?page_size=10', fetcher);
  const { data: recentTasks, mutate: mutateTasks } = useSWR('/api/v1/tasks?limit=5', fetcher, { refreshInterval: 5000 });

  const runningTaskIdsRef = useRef<Set<string>>(new Set());

  useEffect(() => {
    if (!recentTasks || !Array.isArray(recentTasks)) return;

    const currRunning = new Set<string>(
      recentTasks.filter((t: any) => t.status === 'running').map((t: any) => t.task_id)
    );

    for (const taskId of runningTaskIdsRef.current) {
      if (!currRunning.has(taskId)) {
        mutateIntel();
        mutateStats();
        break;
      }
    }

    runningTaskIdsRef.current = currRunning;
  }, [recentTasks, mutateIntel, mutateStats]);

  const [isTaskModalOpen, setIsTaskModalOpen] = useState(false);
  const [taskKeywords, setTaskKeywords] = useState('');
  const [taskTimeRange, setTaskTimeRange] = useState('24h');
  const [taskTargetType, setTaskTargetType] = useState('all');
  const [taskKeywordLogic, setTaskKeywordLogic] = useState('any');
  const [isCrawlLoading, setIsCrawlLoading] = useState(false);
  const [toastMessage, setToastMessage] = useState<{ title: string; variant: 'success' | 'error' } | null>(null);

  const showToast = (title: string, variant: 'success' | 'error' = 'success') => {
    setToastMessage({ title, variant });
    setTimeout(() => setToastMessage(null), 4000);
  };

  const handleCreateTask = async () => {
    const keywords = taskKeywords.split(/[,，\s]+/).filter(Boolean);
    if (keywords.length === 0) return;
    setIsCrawlLoading(true);
    try {
      const res = await fetch('/api/v1/tasks', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ 
          keywords, 
          time_range: taskTimeRange, 
          target_type: taskTargetType,
          keyword_logic: taskKeywordLogic
        }),
      });
      const data = await res.json();
      if (res.ok) {
        showToast(`任务已创建: ${data.task_id.slice(0, 8)}...`);
        setIsTaskModalOpen(false);
        setTaskKeywords('');
        mutateTasks();
      } else {
        showToast(`创建失败: ${data.detail || '未知错误'}`, 'error');
      }
    } catch {
      showToast('创建失败: 网络错误', 'error');
    } finally {
      setIsCrawlLoading(false);
    }
  };

  const handleOneClickCrawl = async () => {
    setIsCrawlLoading(true);
    try {
      const res = await fetch('/api/v1/tasks/latest', { method: 'POST' });
      const data = await res.json();
      if (res.ok) {
        showToast('今日最新情报抓取任务已启动');
        mutateTasks();
      } else {
        showToast(`启动失败: ${data.detail || '未知错误'}`, 'error');
      }
    } catch {
      showToast('网络错误', 'error');
    } finally {
      setIsCrawlLoading(false);
    }
  };

  const handleRetryTask = async (taskId: string) => {
    try {
      const res = await fetch(`/api/v1/tasks/${taskId}/retry`, { method: 'POST' });
      if (res.ok) {
        showToast('重试任务已提交');
        mutateTasks();
      } else {
        const data = await res.json();
        showToast(`重试失败: ${data.detail || '未知错误'}`, 'error');
      }
    } catch { showToast('网络错误', 'error'); }
  };

  const COLORS = ['#ededed', '#888888', '#444444', '#333333', '#666666', '#a1a1aa', '#d4d4d8'];

  return (
    <ToastProvider>
    <div className="space-y-6">
      {/* 1a. Stats Row */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <Card>
          <CardContent className="p-6 flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-os-text2">情报总数</p>
              <h3 className="text-3xl font-bold mt-2 tracking-tight">{statsLoading ? '-' : stats?.total_intel?.toLocaleString()}</h3>
            </div>
            <div className="text-os-text2">
              <Database className="w-5 h-5" />
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-6 flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-os-text2">IOC 总数</p>
              <h3 className="text-3xl font-bold mt-2 tracking-tight">{statsLoading ? '-' : stats?.total_iocs?.toLocaleString()}</h3>
            </div>
            <div className="text-os-text2">
              <Target className="w-5 h-5" />
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-6 flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-os-text2">今日新增</p>
              <h3 className="text-3xl font-bold mt-2 tracking-tight text-white">{statsLoading ? '-' : `+${stats?.today_new}`}</h3>
            </div>
            <div className="text-os-text2">
              <TrendingUp className="w-5 h-5" />
            </div>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-6 flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-os-text2">监控情报源</p>
              <h3 className="text-3xl font-bold mt-2 tracking-tight">{statsLoading ? '-' : stats?.total_sources}</h3>
            </div>
            <div className="text-os-text2">
              <Network className="w-5 h-5" />
            </div>
          </CardContent>
        </Card>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* 1b & 1c. Severity & Trend */}
        <Card className="lg:col-span-8 flex flex-col">
          <CardHeader className="pb-2">
            <CardTitle>情报趋势与严重度</CardTitle>
          </CardHeader>
          <CardContent className="flex-1 flex flex-col gap-6">
            <div className="flex gap-4">
              <div className="flex-1 flex flex-col justify-between p-4 border border-os-border bg-os-surface2 rounded-md">
                <span className="text-os-text2 font-medium text-sm">Critical</span>
                <span className="text-2xl font-semibold mt-2 tracking-tight">{stats?.critical_count || 0}</span>
              </div>
              <div className="flex-1 flex flex-col justify-between p-4 border border-os-border bg-os-surface2 rounded-md">
                <span className="text-os-text2 font-medium text-sm">High</span>
                <span className="text-2xl font-semibold mt-2 tracking-tight">{stats?.high_count || 0}</span>
              </div>
              <div className="flex-1 flex flex-col justify-between p-4 border border-os-border bg-os-surface2 rounded-md">
                <span className="text-os-text2 font-medium text-sm">Medium</span>
                <span className="text-2xl font-semibold mt-2 tracking-tight">{stats?.medium_count || 0}</span>
              </div>
              <div className="flex-1 flex flex-col justify-between p-4 border border-os-border bg-os-surface2 rounded-md">
                <span className="text-os-text2 font-medium text-sm">Low</span>
                <span className="text-2xl font-semibold mt-2 tracking-tight">{stats?.low_count || 0}</span>
              </div>
            </div>
            
            <div className="h-[240px] w-full mt-2">
              {trendLoading ? (
                <div className="w-full h-full animate-pulse bg-os-surface2 rounded-md" />
              ) : (
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={trend} margin={{ top: 5, right: 10, left: -20, bottom: 0 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#333333" vertical={false} />
                    <XAxis dataKey="date" stroke="#888888" fontSize={12} tickLine={false} axisLine={false} tickFormatter={(val) => val.slice(5)} />
                    <YAxis stroke="#888888" fontSize={12} tickLine={false} axisLine={false} />
                    <RechartsTooltip 
                      contentStyle={{ backgroundColor: '#000000', borderColor: '#333333', borderRadius: '6px' }}
                      itemStyle={{ color: '#ededed' }}
                    />
                    <Line type="monotone" dataKey="count" name="情报梳理" stroke="#ffffff" strokeWidth={2} dot={{ r: 4, fill: '#000000', strokeWidth: 2 }} activeDot={{ r: 6 }} />
                  </LineChart>
                </ResponsiveContainer>
              )}
            </div>
          </CardContent>
        </Card>

        {/* 1d. Source Distribution */}
        <Card className="lg:col-span-4 flex flex-col">
          <CardHeader>
            <CardTitle>情报源分布</CardTitle>
          </CardHeader>
          <CardContent className="flex-1">
            <div className="h-[300px] w-full">
              {sourcesLoading ? (
                <div className="w-full h-full animate-pulse bg-os-surface2 rounded-md" />
              ) : (
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={sources} layout="vertical" margin={{ top: 0, right: 0, left: 10, bottom: 0 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#333333" horizontal={true} vertical={false} />
                    <XAxis type="number" hide />
                    <YAxis dataKey="source" type="category" stroke="#ededed" fontSize={12} tickLine={false} axisLine={false} width={80} />
                    <RechartsTooltip 
                      cursor={{fill: '#111111'}}
                      contentStyle={{ backgroundColor: '#000000', borderColor: '#333333', borderRadius: '6px' }}
                    />
                    <Bar dataKey="count" name="数量" radius={[0, 4, 4, 0]} barSize={20}>
                      {sources?.map((entry: any, index: number) => (
                        <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              )}
            </div>
          </CardContent>
        </Card>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* 1e. Recent Intelligence */}
        <Card className="lg:col-span-8">
          <CardHeader className="flex flex-row items-center justify-between">
            <CardTitle>最近情报</CardTitle>
            <Link href="/intel" className="text-sm text-os-text2 hover:text-white flex items-center gap-1 transition-colors">
              查看全部 <ArrowRight className="w-4 h-4" />
            </Link>
          </CardHeader>
          <CardContent>
            <div className="overflow-x-auto">
              <table className="w-full text-sm text-left">
                <thead className="text-xs text-os-text2 uppercase bg-os-surface2/50 border-b border-os-border">
                  <tr>
                    <th className="px-4 py-3 font-medium rounded-tl-lg">标题</th>
                    <th className="px-4 py-3 font-medium">严重度</th>
                    <th className="px-4 py-3 font-medium">来源</th>
                    <th className="px-4 py-3 font-medium rounded-tr-lg">发布时间</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-os-border">
                  {intelLoading ? (
                    Array.from({ length: 5 }).map((_, i) => (
                      <tr key={i} className="animate-pulse">
                        <td className="px-4 py-4"><div className="h-4 bg-os-surface2 rounded w-3/4"></div></td>
                        <td className="px-4 py-4"><div className="h-5 bg-os-surface2 rounded-full w-16"></div></td>
                        <td className="px-4 py-4"><div className="h-4 bg-os-surface2 rounded w-16"></div></td>
                        <td className="px-4 py-4"><div className="h-4 bg-os-surface2 rounded w-20"></div></td>
                      </tr>
                    ))
                  ) : (
                    intelList?.items?.map((intel: any) => (
                      <tr key={intel.id} className="hover:bg-os-surface2/30 transition-colors">
                        <td className="px-4 py-3 font-medium overflow-hidden text-ellipsis whitespace-nowrap max-w-[300px]">
                          <Link href={`/intel/${intel.id}`} className="hover:text-white transition-colors">
                            {intel.title}
                          </Link>
                        </td>
                        <td className="px-4 py-3"><SeverityBadge level={intel.severity} /></td>
                        <td className="px-4 py-3 text-os-text2">{intel.source_name}</td>
                        <td className="px-4 py-3 text-os-text2 whitespace-nowrap">{formatDate(intel.published_at)}</td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </CardContent>
        </Card>

        {/* 1f. Quick Actions & Recent Tasks */}
        <div className="lg:col-span-4 space-y-6">
          <Card>
            <CardHeader>
              <CardTitle>快速操作</CardTitle>
            </CardHeader>
            <CardContent className="flex flex-col gap-3">
              <button 
                onClick={handleOneClickCrawl}
                disabled={isCrawlLoading}
                className="flex items-center justify-center gap-2 w-full py-2.5 px-4 bg-os-green hover:bg-os-green/90 text-black font-semibold rounded-md transition-colors text-sm disabled:opacity-50"
              >
                <TrendingUp className="w-4 h-4" />
                {isCrawlLoading ? '正在启动...' : '一键抓取今日最新情报'}
              </button>
              <button 
                onClick={() => setIsTaskModalOpen(true)} 
                className="flex items-center justify-center gap-2 w-full py-2.5 px-4 bg-white hover:bg-zinc-200 text-black font-medium rounded-md transition-colors text-sm"
              >
                <PlusCircle className="w-4 h-4" />
                按关键词抓取情报
              </button>
              <Link href="/briefing" className="flex items-center justify-center gap-2 w-full py-2.5 px-4 bg-black hover:bg-zinc-900 text-white border border-os-border font-medium rounded-md transition-colors text-sm">
                <FileText className="w-4 h-4" />
                查看每日简报
              </Link>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>最近任务状态</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {recentTasks?.map((task: any) => (
                  <div key={task.task_id} className="text-xs space-y-1.5 p-3 border border-os-border bg-os-surface2 rounded-lg">
                    <div className="flex justify-between items-center">
                      <span className="font-medium text-white truncate max-w-[150px]">{task.name || '即时任务'}</span>
                      <span className={cn(
                        "px-1.5 py-0.5 rounded text-[10px] font-bold uppercase",
                        task.status === 'completed' ? "bg-os-green/10 text-os-green" :
                        task.status === 'failed' ? "bg-os-red/10 text-os-red" :
                        "bg-os-yellow/10 text-os-yellow animate-pulse"
                      )}>
                        {task.status === 'completed' ? '已完成' : task.status === 'failed' ? '失败' : '进行中'}
                      </span>
                    </div>
                    <div className="flex justify-between text-os-text2">
                      <span>{task.created_at?.split('T')?.[1]?.slice(0, 5) || '—'}</span>
                      {task.status === 'failed' && (
                        <button onClick={() => handleRetryTask(task.task_id)} className="text-os-link hover:underline">重试</button>
                      )}
                    </div>
                  </div>
                ))}
                {(!recentTasks || recentTasks.length === 0) && (
                  <div className="text-center py-4 text-os-text2 text-xs">暂无最近任务</div>
                )}
              </div>
            </CardContent>
          </Card>
        </div>
      </div>

      {/* Task Creation Modal */}
      <Modal open={isTaskModalOpen} onOpenChange={setIsTaskModalOpen} title="按关键词抓取情报">
        <div className="space-y-5 py-4">
          <div className="space-y-2">
            <label className="text-sm font-medium text-os-text">搜索关键词</label>
            <input
              type="text"
              value={taskKeywords}
              onChange={(e) => setTaskKeywords(e.target.value)}
              placeholder="例如: ransomware, APT29, CVE-2026..."
              className="w-full px-3 py-2 bg-os-surface2 border border-os-border rounded-md text-sm outline-none focus:border-white/30 transition-colors text-white"
            />
            <p className="text-[11px] text-os-text2">支持逗号分隔多个关键词</p>
          </div>
          
          <div className="space-y-2">
            <label className="text-sm font-medium text-os-text">匹配逻辑</label>
            <div className="flex gap-4">
              <label className="flex items-center gap-2 cursor-pointer">
                <input type="radio" name="logic" value="any" checked={taskKeywordLogic === 'any'} onChange={() => setTaskKeywordLogic('any')} className="accent-os-green" />
                <span className="text-sm text-os-text2">满足任一词 (OR)</span>
              </label>
              <label className="flex items-center gap-2 cursor-pointer">
                <input type="radio" name="logic" value="all" checked={taskKeywordLogic === 'all'} onChange={() => setTaskKeywordLogic('all')} className="accent-os-green" />
                <span className="text-sm text-os-text2">满足所有词 (AND)</span>
              </label>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-2">
              <label className="text-sm font-medium text-os-text">时间范围</label>
              <select value={taskTimeRange} onChange={(e) => setTaskTimeRange(e.target.value)} className="w-full px-3 py-2 bg-os-surface2 border border-os-border rounded-md text-sm outline-none focus:border-white/30 transition-colors text-white appearance-none">
                <option value="6h">最近 6 小时</option>
                <option value="24h">最近 24 小时</option>
                <option value="7d">最近 7 天</option>
                <option value="30d">最近 30 天</option>
              </select>
            </div>
            <div className="space-y-2">
              <label className="text-sm font-medium text-os-text">数据目标</label>
              <select value={taskTargetType} onChange={(e) => setTaskTargetType(e.target.value)} className="w-full px-3 py-2 bg-os-surface2 border border-os-border rounded-md text-sm outline-none focus:border-white/30 transition-colors text-white appearance-none">
                <option value="all">全量采集</option>
                <option value="ioc">仅 IOC 指标</option>
                <option value="ttp">仅 TTP 手法</option>
                <option value="event">仅 攻击事件</option>
              </select>
            </div>
          </div>
        </div>
        <div className="flex justify-end gap-3 mt-6 pt-4 border-t border-os-border">
          <button onClick={() => setIsTaskModalOpen(false)} className="px-4 py-2 border border-os-border text-sm font-medium rounded-md hover:bg-os-surface2 transition-colors text-os-text2">取消</button>
          <button 
            onClick={handleCreateTask} 
            disabled={isCrawlLoading}
            className="px-4 py-2 bg-white hover:bg-zinc-200 text-black text-sm font-semibold rounded-md transition-colors disabled:opacity-50"
          >
            {isCrawlLoading ? '提交中...' : '开始抓取'}
          </button>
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
