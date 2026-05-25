'use client';

import { use } from 'react';
import useSWR from 'swr';
import Link from 'next/link';
import { ChevronLeft, ExternalLink, Copy, CheckCircle2 } from 'lucide-react';
import { Card, CardContent } from '@/components/ui/Card';
import { SeverityBadge, IocTypeBadge, cn } from '@/components/ui/Badges';
import { formatDateTime } from '@/lib/utils';
import * as Tabs from '@radix-ui/react-tabs';
import { useState } from 'react';

const fetcher = async (url: string) => {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`API ${res.status}`);
  return res.json();
};

export default function IntelDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const resolvedParams = use(params);
  const { data: intel, isLoading } = useSWR(`/api/v1/intel/${resolvedParams.id}`, fetcher);
  
  const [copiedIndex, setCopiedIndex] = useState<number | null>(null);

  const handleCopy = (text: string, index: number) => {
    navigator.clipboard.writeText(text);
    setCopiedIndex(index);
    setTimeout(() => setCopiedIndex(null), 2000);
  };

  if (isLoading) {
    return (
      <div className="space-y-6 flex flex-col items-center justify-center h-[50vh]">
        <div className="w-12 h-12 rounded-full border-4 border-os-border border-t-os-cyan animate-spin"></div>
        <p className="text-os-text2">加载中...</p>
      </div>
    );
  }

  if (!intel) {
    return (
      <div className="flex flex-col items-center justify-center p-12 text-center text-os-text2 bg-os-surface border border-os-border rounded-xl">
        <h3 className="text-lg font-medium text-os-text mb-2">情报不存在</h3>
        <p>该情报可能已被删除或ID有误。</p>
        <Link href="/intel" className="mt-4 px-4 py-2 bg-os-surface2 rounded-lg text-os-text hover:bg-os-border transition-colors">
          返回列表
        </Link>
      </div>
    );
  }

  return (
    <div className="max-w-5xl mx-auto space-y-6">
      <Link href="/intel" className="inline-flex items-center gap-2 text-os-text2 hover:text-os-cyan transition-colors text-sm font-medium">
        <ChevronLeft className="w-4 h-4" /> 返回列表
      </Link>

      <div className="space-y-4">
        <div>
          <SeverityBadge level={intel.severity} />
        </div>
        <h1 className="text-2xl sm:text-3xl font-bold leading-snug">{intel.title}</h1>
        
        <div className="flex flex-wrap items-center gap-x-6 gap-y-3 text-sm text-os-text2 bg-os-surface p-4 rounded-xl border border-os-border">
          <div className="flex items-center gap-2">
            <span className="font-medium text-os-border">来源:</span>
            <span className="text-os-text font-medium">{intel.source_name}</span>
          </div>
          <div className="w-px h-4 bg-os-border hidden sm:block"></div>
          <a href={intel.source_url} target="_blank" rel="noopener noreferrer" className="flex items-center gap-1 text-os-blue hover:underline">
            查看原文 <ExternalLink className="w-3 h-3" />
          </a>
          <div className="w-px h-4 bg-os-border hidden sm:block"></div>
          <div>发布: {formatDateTime(intel.published_at)}</div>
          <div className="w-px h-4 bg-os-border hidden sm:block"></div>
          <div>采集: {formatDateTime(intel.created_at)}</div>
          <div className="w-px h-4 bg-os-border hidden sm:block"></div>
          <div className="flex gap-2">
            <span className="px-2 py-0.5 rounded border border-os-border bg-os-surface2">
              置信度: <span className={cn("font-bold", intel.confidence === 'high' ? 'text-os-green' : intel.confidence === 'medium' ? 'text-os-yellow' : 'text-os-red')}>{intel.confidence?.toUpperCase()}</span>
            </span>
            {intel.attack_type && (
              <span className="px-2 py-0.5 rounded border border-os-border bg-os-surface2 font-mono">
                {intel.attack_type.toUpperCase()}
              </span>
            )}
          </div>
        </div>
      </div>

      <Tabs.Root defaultValue="translation" className="flex flex-col w-full bg-os-surface border border-os-border rounded-xl overflow-hidden">
        <Tabs.List className="flex shrink-0 border-b border-os-border bg-os-surface2/50 overflow-x-auto">
          <Tabs.Trigger value="translation" className="px-6 py-3.5 text-sm font-medium text-os-text2 hover:text-os-text data-[state=active]:text-os-cyan data-[state=active]:border-b-2 data-[state=active]:border-os-cyan transition-all outline-none whitespace-nowrap">
            翻译
          </Tabs.Trigger>
          <Tabs.Trigger value="original" className="px-6 py-3.5 text-sm font-medium text-os-text2 hover:text-os-text data-[state=active]:text-os-cyan data-[state=active]:border-b-2 data-[state=active]:border-os-cyan transition-all outline-none whitespace-nowrap">
            原文
          </Tabs.Trigger>
          <Tabs.Trigger value="analysis" className="px-6 py-3.5 text-sm font-medium text-os-text2 hover:text-os-text data-[state=active]:text-os-cyan data-[state=active]:border-b-2 data-[state=active]:border-os-cyan transition-all outline-none whitespace-nowrap">
            分析
          </Tabs.Trigger>
        </Tabs.List>
        <div className="p-6">
          <Tabs.Content value="translation" className="outline-none">
            <div className="prose prose-invert max-w-none text-os-text leading-relaxed whitespace-pre-wrap">
              {intel.content_zh || "暂无翻译内容。"}
            </div>
          </Tabs.Content>
          <Tabs.Content value="original" className="outline-none">
            <div className="prose prose-invert max-w-none text-os-text2 leading-relaxed whitespace-pre-wrap font-mono text-sm">
              {intel.content || "暂无原文内容。"}
            </div>
          </Tabs.Content>
          <Tabs.Content value="analysis" className="outline-none">
            <div className="space-y-4">
              <h3 className="text-lg font-semibold border-b border-os-border pb-2">自动分析摘要</h3>
              <p className="text-os-text leading-relaxed">{intel.summary}</p>
            </div>
          </Tabs.Content>
        </div>
      </Tabs.Root>

      <Card>
        <CardContent className="p-0">
          <div className="p-4 border-b border-os-border bg-os-surface2/30">
            <h3 className="font-semibold flex items-center gap-2">
              提取的关键指标 (IOC)
              <span className="bg-os-cyan/20 text-os-cyan text-xs px-2 py-0.5 rounded-full">{intel.iocs?.length || 0}</span>
            </h3>
          </div>
          {intel.iocs && intel.iocs.length > 0 ? (
            <div className="overflow-x-auto">
              <table className="w-full text-sm text-left">
                <thead className="text-xs text-os-text2 uppercase bg-os-surface2/10 border-b border-os-border">
                  <tr>
                    <th className="px-6 py-4 font-medium w-[120px]">类型</th>
                    <th className="px-6 py-4 font-medium">值</th>
                    <th className="px-6 py-4 font-medium min-w-[200px]">上下文</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-os-border">
                  {intel.iocs.map((ioc: any, index: number) => (
                    <tr key={index} className="hover:bg-os-surface2/30 transition-colors">
                      <td className="px-6 py-4 align-top">
                        <IocTypeBadge type={ioc.type} />
                      </td>
                      <td className="px-6 py-4">
                        <div className="flex items-start gap-3">
                          <code className="font-mono text-os-text bg-os-bg px-2 py-1 rounded border border-os-border break-all max-w-[300px] sm:max-w-md">
                            {ioc.value}
                          </code>
                          <button 
                            onClick={() => handleCopy(ioc.value, index)}
                            className="text-os-text2 hover:text-os-cyan shrink-0 transition-colors"
                            title="复制"
                          >
                            {copiedIndex === index ? <CheckCircle2 className="w-4 h-4 text-os-green" /> : <Copy className="w-4 h-4" />}
                          </button>
                        </div>
                      </td>
                      <td className="px-6 py-4 text-os-text2 align-top">{ioc.context}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <div className="p-8 text-center text-os-text2">没有提取到相关的 IOC 信息。</div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
