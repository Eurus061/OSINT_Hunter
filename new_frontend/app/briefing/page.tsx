'use client';

import { useState } from 'react';
import useSWR from 'swr';
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/Card';
import { Calendar, Send, ShieldAlert, AlertTriangle, FileText, CheckCircle, Database } from 'lucide-react';
import { format } from 'date-fns';
import { ToastProvider, ToastViewport, Toast } from '@/components/ui/Toast';

const fetcher = async (url: string) => {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`API ${res.status}`);
  return res.json();
};

export default function DailyBriefingPage() {
  const [selectedDate, setSelectedDate] = useState<string>(format(new Date(), 'yyyy-MM-dd'));
  const { data: briefing, isLoading } = useSWR(`/api/v1/daily-briefing?date=${selectedDate}`, fetcher);
  const [isPushing, setIsPushing] = useState(false);
  const [toastMessage, setToastMessage] = useState<{ title: string; variant: 'success' | 'error' } | null>(null);

  const handlePush = async () => {
    setIsPushing(true);
    try {
      const res = await fetch('/api/v1/daily-briefing/send', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ date: selectedDate })
      });
      const data = await res.json();
      if (res.ok) {
        setToastMessage({ title: '操作成功: ' + data.message, variant: 'success' });
      } else {
        setToastMessage({ title: '推送失败: ' + (data.detail || data.message || '未知错误'), variant: 'error' });
      }
    } catch (e) {
      setToastMessage({ title: '推送失败: 网络错误', variant: 'error' });
    } finally {
      setIsPushing(false);
      setTimeout(() => setToastMessage(null), 3000);
    }
  };

  return (
    <ToastProvider>
      <div className="space-y-8 max-w-5xl mx-auto h-full flex flex-col pt-6">
        <div className="flex flex-col sm:flex-row items-start sm:items-end justify-between gap-4 border-b border-v-hairline pb-6">
          <div>
            <h1 className="text-3xl font-semibold tracking-tight text-v-ink">
              威胁情报日报
            </h1>
            <p className="text-v-body text-sm mt-2">自动化情报汇总与飞书推送管理。</p>
          </div>
          
          <div className="flex items-center gap-3">
            <div className="relative">
              <Calendar className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-v-mute pointer-events-none" />
              <input 
                type="date" 
                value={selectedDate}
                onChange={(e) => setSelectedDate(e.target.value)}
                className="pl-9 pr-3 py-2 bg-v-canvas border border-v-hairline focus:border-v-hairline-strong outline-none rounded-[6px] text-sm text-v-ink transition-colors cursor-pointer shadow-sm"
              />
            </div>
            <button 
              onClick={handlePush}
              disabled={isPushing}
              className="flex items-center gap-2 px-4 py-2 bg-v-primary hover:bg-v-primary/90 disabled:opacity-50 disabled:cursor-not-allowed text-v-on-primary font-medium rounded-[6px] text-sm transition-colors shadow-sm"
            >
              <Send className="w-4 h-4" /> 
              {isPushing ? '推送中...' : '推送至飞书'}
            </button>
          </div>
        </div>

        {isLoading ? (
          <div className="flex-1 space-y-6">
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4 animate-pulse">
              {Array.from({ length: 4 }).map((_, i) => (
                <div key={i} className="h-24 bg-v-canvas-soft-2 rounded-[8px] border border-v-hairline"></div>
              ))}
            </div>
            <div className="h-64 bg-v-canvas-soft-2 rounded-[12px] border border-v-hairline animate-pulse"></div>
          </div>
        ) : !briefing?.data ? (
          <div className="flex-1 flex items-center justify-center border border-v-hairline bg-v-canvas rounded-[12px] border-dashed">
            <p className="text-v-mute py-20">未找到 {selectedDate} 的日报数据。</p>
          </div>
        ) : (
          <>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              <Card className="bg-v-canvas-soft">
                <CardContent className="p-4 flex flex-col justify-center">
                  <div className="flex items-center gap-2 text-v-body mb-2 font-mono text-[11px] uppercase">
                    <Database className="w-3.5 h-3.5" /> <span>情报总数</span>
                  </div>
                  <span className="text-3xl font-semibold">{briefing.data.total_intel}</span>
                </CardContent>
              </Card>
              <Card className="bg-[#fff5f5] border-v-error-soft/50">
                <CardContent className="p-4 flex flex-col justify-center">
                  <div className="flex items-center gap-2 text-v-error-deep mb-2 font-mono text-[11px] uppercase">
                    <ShieldAlert className="w-3.5 h-3.5" /> <span>严重级别</span>
                  </div>
                  <span className="text-3xl font-semibold text-v-error-deep">{briefing.data.critical_count}</span>
                </CardContent>
              </Card>
              <Card className="bg-v-warning-soft/30 border-v-warning-soft">
                <CardContent className="p-4 flex flex-col justify-center">
                  <div className="flex items-center gap-2 text-v-warning-deep mb-2 font-mono text-[11px] uppercase">
                    <AlertTriangle className="w-3.5 h-3.5" /> <span>高危风险</span>
                  </div>
                  <span className="text-3xl font-semibold text-v-warning-deep">{briefing.data.high_count}</span>
                </CardContent>
              </Card>
              <Card className="bg-v-canvas-soft">
                <CardContent className="p-4 flex flex-col justify-center">
                  <div className="flex items-center gap-2 text-v-body mb-2 font-mono text-[11px] uppercase">
                    <CheckCircle className="w-3.5 h-3.5 text-v-cyan" /> <span>核心指标 (IOC)</span>
                  </div>
                  <div className="flex gap-2">
                    {briefing.data.top_iocs?.slice(0, 2).map((ioc: any, idx: number) => (
                      <span key={idx} className="bg-v-canvas border border-v-hairline text-[11px] px-2 py-0.5 rounded font-mono text-v-ink">
                        {ioc.type.toUpperCase()}
                      </span>
                    ))}
                  </div>
                </CardContent>
              </Card>
            </div>

            <div className="border border-v-hairline bg-v-canvas shadow-v-card rounded-[12px] overflow-hidden flex-1">
              <div className="border-b border-v-hairline bg-v-canvas-soft px-6 py-4">
                <h3 className="text-lg font-medium text-v-ink tracking-tight">详细简报内容</h3>
              </div>
              <div>
                {briefing.briefing_html ? (
                  <div 
                    className="prose prose-v max-w-none p-8 text-v-body leading-relaxed prose-headings:text-v-ink prose-headings:font-medium prose-a:text-v-link"
                    dangerouslySetInnerHTML={{ __html: briefing.briefing_html }} 
                  />
                ) : (
                  <div className="p-8 text-v-mute text-center">
                    该日期暂无 HTML 报告。
                  </div>
                )}
              </div>
            </div>
          </>
        )}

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
