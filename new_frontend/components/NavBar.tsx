'use client';

import { useState } from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import useSWR from 'swr';
import { Shield, Activity, Search, FileText, Calendar, X } from 'lucide-react';
import { clsx, type ClassValue } from 'clsx';
import { twMerge } from 'tailwind-merge';

function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

const fetcher = (url: string) =>
  fetch(url, { signal: AbortSignal.timeout(8000) }).then((res) => res.json());

function StatusDot() {
  const { data } = useSWR('/health', fetcher, { refreshInterval: 30000 });
  const [showDetail, setShowDetail] = useState(false);

  let status = 'unknown';
  if (data?.status) {
    status = data.status;
  }

  const getDotStyle = () => {
    switch (status) {
      case 'ok': return 'bg-os-green shadow-[0_0_8px_var(--color-os-green)]';
      case 'degraded': return 'bg-os-yellow shadow-[0_0_8px_var(--color-os-yellow)]';
      case 'error': return 'bg-os-red shadow-[0_0_8px_var(--color-os-red)]';
      default: return 'bg-os-text2';
    }
  };

  const getStatusText = () => {
    switch (status) {
      case 'ok': return '系统正常';
      case 'degraded': return '部分降级';
      case 'error': return '后端未连接';
      default: return '检测中...';
    }
  };

  const sourceNames: Record<string, string> = {
    alienvault_otx: 'AlienVault OTX',
    github_security: 'GitHub Advisory',
    urlscan: 'urlscan.io',
    cisa_kev: 'CISA KEV',
    threatfox: 'ThreatFox',
    nvd: 'NVD',
    exploitdb: 'ExploitDB',
    freebuf_rss: 'FreeBuf RSS',
    anquanke_rss: '安全客 RSS',
    nsfocus_rss: '绿盟 RSS',
    sihou_rss: '嘶吼 RSS',
  };

  return (
    <div className="relative">
      <div
        className="flex items-center gap-2 px-3 py-1.5 rounded-full bg-os-surface/50 border border-os-border cursor-pointer hover:bg-os-surface transition-colors"
        onClick={() => setShowDetail(!showDetail)}
      >
        <div className={cn("w-2.5 h-2.5 rounded-full", status === 'unknown' && 'animate-pulse', getDotStyle())} />
        <span className="text-xs text-os-text2 font-medium">{getStatusText()}</span>
      </div>

      {showDetail && data && (
        <div className="absolute top-full right-0 mt-2 w-72 bg-os-surface border border-os-border rounded-xl shadow-2xl z-50 p-4">
          <div className="flex items-center justify-between mb-3">
            <span className="text-sm font-semibold text-os-text">系统状态</span>
            <button onClick={() => setShowDetail(false)} className="text-os-text2 hover:text-os-text">
              <X className="w-4 h-4" />
            </button>
          </div>
          <div className="space-y-2 text-xs">
            <div className="flex justify-between">
              <span className="text-os-text2">数据库</span>
              <span className={data.database === 'ok' ? 'text-os-green' : 'text-os-red'}>
                {data.database === 'ok' ? '正常' : '异常'}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-os-text2">LLM API</span>
              <span className={data.llm_api === 'ok' ? 'text-os-green' : 'text-os-red'}>
                {data.llm_api === 'ok' ? '正常' : data.llm_api === 'unknown' ? '未知' : '异常'}
              </span>
            </div>
            <div className="border-t border-os-border pt-2 mt-2">
              <span className="text-os-text2 block mb-2">情报源状态</span>
              {data.sources && Object.entries(data.sources).map(([key, ok]) => (
                <div key={key} className="flex justify-between py-0.5">
                  <span className="text-os-text2">{sourceNames[key] || key}</span>
                  <span className={ok ? 'text-os-green' : 'text-os-red'}>
                    {ok ? '●' : '○'}
                  </span>
                </div>
              ))}
            </div>
            <div className="border-t border-os-border pt-2 text-os-text2">
              Version: {data.version || 'unknown'}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export function NavBar() {
  const pathname = usePathname();

  const navLinks = [
    { href: '/', label: '仪表盘', icon: Activity },
    { href: '/intel', label: '情报列表', icon: Search },
    { href: '/briefing', label: '日报', icon: FileText },
    { href: '/schedules', label: '调度', icon: Calendar },
  ];

  return (
    <nav className="sticky top-0 z-50 h-14 w-full bg-os-bg border-b border-os-border flex items-center justify-between px-6">
      <div className="flex items-center gap-8 h-full">
        <Link href="/" className="flex items-center gap-2 group">
          <svg height="22" viewBox="0 0 75 65" fill="#fff" className="w-6 h-6">
            <path d="M37.59.25l36.95 64H.64l36.95-64z"></path>
          </svg>
          <span className="font-semibold text-lg tracking-tight ml-1 text-white">OSINT Hunter</span>
        </Link>
        <div className="flex items-center gap-4 h-full">
          {navLinks.map((link) => {
            const isActive = pathname === link.href || (link.href !== '/' && pathname.startsWith(link.href));
            
            return (
              <Link
                key={link.href}
                href={link.href}
                className={cn(
                  "relative flex items-center text-sm font-medium transition-colors h-full px-1",
                  isActive 
                    ? "text-white" 
                    : "text-os-text2 hover:text-white"
                )}
              >
                {link.label}
                {isActive && (
                  <div className="absolute bottom-[-1px] left-0 right-0 h-[2px] bg-white rounded-t-sm" />
                )}
              </Link>
            );
          })}
        </div>
      </div>
      <div>
        <StatusDot />
      </div>
    </nav>
  );
}
