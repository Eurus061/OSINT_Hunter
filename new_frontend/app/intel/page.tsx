'use client';

import { useState, useMemo } from 'react';
import useSWR from 'swr';
import Link from 'next/link';
import { Search, Filter, AlertCircle, ChevronLeft, ChevronRight } from 'lucide-react';
import { Card, CardContent } from '@/components/ui/Card';
import { SeverityBadge } from '@/components/ui/Badges';
import { formatDate } from '@/lib/utils';

const fetcher = async (url: string) => {
  const res = await fetch(url);
  if (!res.ok) throw new Error(`API ${res.status}`);
  return res.json();
};

export default function IntelListPage() {
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedSeverity, setSelectedSeverity] = useState('');
  const [selectedSource, setSelectedSource] = useState('');
  const [currentPage, setCurrentPage] = useState(1);
  const itemsPerPage = 20;

  const queryParams = new URLSearchParams({ limit: '200' });
  if (searchTerm) queryParams.set('search', searchTerm);
  if (selectedSeverity) queryParams.set('severity', selectedSeverity);
  if (selectedSource) queryParams.set('source', selectedSource);

  const { data: intelList, isLoading } = useSWR(`/api/v1/intel?${queryParams.toString()}`, fetcher);
  const { data: stats } = useSWR('/api/v1/stats/sources', fetcher);

  const sources = useMemo(() => {
    if (!stats) return [];
    return stats.map((s: any) => s.source);
  }, [stats]);

  const totalItems = intelList?.length || 0;
  const totalPages = Math.max(1, Math.ceil(totalItems / itemsPerPage));
  const currentItems = useMemo(() => {
    if (!intelList) return [];
    const start = (currentPage - 1) * itemsPerPage;
    return intelList.slice(start, start + itemsPerPage);
  }, [intelList, currentPage]);

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    setCurrentPage(1);
  };

  return (
    <div className="space-y-6 flex flex-col h-full mx-auto max-w-5xl">
      <div className="bg-v-canvas border border-v-hairline rounded-lg p-2 sticky top-[80px] z-40 shadow-sm flex flex-col sm:flex-row gap-2">
        <form onSubmit={handleSearch} className="flex flex-1 flex-col sm:flex-row gap-2 items-center">
          <div className="relative flex-1 w-full">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-v-mute" />
            <input
              type="text"
              placeholder="搜索 CVE, IP, 域名, 哈希..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="w-full pl-9 pr-4 py-2 border-none bg-transparent text-sm focus:outline-none focus:ring-0 placeholder:text-v-mute text-v-ink h-10"
            />
          </div>
          
          <div className="w-px h-6 bg-v-hairline hidden sm:block"></div>

          <select 
            value={selectedSeverity} 
            onChange={(e) => { setSelectedSeverity(e.target.value); setCurrentPage(1); }}
            className="w-full sm:w-[140px] px-3 py-2 bg-transparent text-sm focus:outline-none appearance-none cursor-pointer text-v-body"
          >
            <option value="">所有严重度</option>
            <option value="critical">严重 (Critical)</option>
            <option value="high">高危 (High)</option>
            <option value="medium">中危 (Medium)</option>
            <option value="low">低危 (Low)</option>
            <option value="unknown">未知 (Unknown)</option>
          </select>

          <div className="w-px h-6 bg-v-hairline hidden sm:block"></div>

          <select 
            value={selectedSource} 
            onChange={(e) => { setSelectedSource(e.target.value); setCurrentPage(1); }}
            className="w-full sm:w-[140px] px-3 py-2 bg-transparent text-sm focus:outline-none appearance-none cursor-pointer text-v-body"
          >
            <option value="">所有情报源</option>
            {sources.map((src: string) => (
              <option key={src} value={src}>{src}</option>
            ))}
          </select>

          <button type="submit" className="hidden" />
        </form>
      </div>
      <div className="text-[13px] text-v-mute font-mono uppercase tracking-wider">
        共找到 {totalItems} 条记录
      </div>

      <div className="flex-1 flex flex-col gap-3">
        {isLoading ? (
          Array.from({ length: 5 }).map((_, i) => (
            <Card key={i} className="animate-pulse">
              <CardContent className="p-5 flex flex-col gap-3">
                 <div className="h-5 bg-v-canvas-soft-2 rounded w-16"></div>
                 <div className="h-6 bg-v-canvas-soft-2 rounded w-3/4"></div>
                 <div className="h-4 bg-v-canvas-soft-2 rounded w-1/3"></div>
              </CardContent>
            </Card>
          ))
        ) : currentItems.length === 0 ? (
          <div className="flex flex-col items-center justify-center p-12 text-center text-v-mute bg-v-canvas border border-v-hairline rounded-[8px] flex-1">
            <AlertCircle className="w-8 h-8 mb-4 opacity-50" />
            <h3 className="text-base text-v-ink mb-1">未找到相关情报</h3>
            <p className="text-sm">尝试调整过滤条件或搜索关键词。</p>
          </div>
        ) : (
          currentItems.map((intel: any) => (
            <Link key={intel.id} href={`/intel/${intel.id}`} className="block group">
              <Card className="hover:border-v-hairline-strong transition-all rounded-[8px]">
                <CardContent className="p-5">
                  <div className="flex items-start justify-between gap-4 mb-2">
                    <SeverityBadge level={intel.severity} />
                    <span className="text-[13px] text-v-mute font-mono shrink-0">
                      {formatDate(intel.published_at)}
                    </span>
                  </div>
                  <h3 className="font-semibold text-lg mb-2 group-hover:underline decoration-v-hairline-strong underline-offset-4 text-v-ink">{intel.title}</h3>
                  <p className="text-sm text-v-body line-clamp-2 leading-relaxed mb-4">
                    {intel.summary}
                  </p>
                  <div className="flex items-center justify-between text-xs text-v-mute font-mono">
                    <span className="flex items-center gap-1">来源: {intel.source_name}</span>
                    {intel.attack_type && (
                      <span className="px-2 py-0.5 bg-v-canvas-soft border border-v-hairline rounded font-mono text-[11px]">
                        {intel.attack_type.toUpperCase()}
                      </span>
                    )}
                  </div>
                </CardContent>
              </Card>
            </Link>
          ))
        )}
      </div>

      {totalPages > 1 && (
        <div className="flex items-center justify-between py-4">
          <button
            onClick={() => setCurrentPage(p => Math.max(1, p - 1))}
            disabled={currentPage === 1}
            className="flex items-center gap-1 px-4 py-2 border border-v-hairline rounded-[6px] text-sm bg-v-canvas hover:bg-v-canvas-soft disabled:opacity-50 disabled:cursor-not-allowed transition-colors text-v-ink"
          >
            <ChevronLeft className="w-4 h-4" /> 上一页
          </button>
          <span className="text-sm text-v-body">
            第 <span className="text-v-ink font-medium">{currentPage}</span> 页 / 共 {totalPages} 页
          </span>
          <button
            onClick={() => setCurrentPage(p => Math.min(totalPages, p + 1))}
            disabled={currentPage === totalPages}
            className="flex items-center gap-1 px-4 py-2 border border-v-hairline rounded-[6px] text-sm bg-v-canvas hover:bg-v-canvas-soft disabled:opacity-50 disabled:cursor-not-allowed transition-colors text-v-ink"
          >
            下一页 <ChevronRight className="w-4 h-4" />
          </button>
        </div>
      )}
    </div>
  );
}
