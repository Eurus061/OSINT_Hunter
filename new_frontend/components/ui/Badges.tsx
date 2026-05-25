import { clsx, type ClassValue } from 'clsx';
import { twMerge } from 'tailwind-merge';

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function SeverityBadge({ level }: { level: string }) {
  const styles: Record<string, string> = {
    critical: "text-os-red border-os-border bg-os-surface font-medium",
    high: "text-os-orange border-os-border bg-os-surface font-medium",
    medium: "text-os-yellow border-os-border bg-os-surface font-medium",
    low: "text-os-green border-os-border bg-os-surface font-medium",
    unknown: "text-os-text2 border-os-border bg-os-surface font-medium",
  };
  
  const labels: Record<string, string> = {
    critical: "严重 (Critical)",
    high: "高危 (High)",
    medium: "中危 (Medium)",
    low: "低危 (Low)",
    unknown: "未知"
  };

  const style = styles[level?.toLowerCase()] || styles.unknown;
  const label = labels[level?.toLowerCase()] || level?.charAt(0).toUpperCase() + level?.slice(1).toLowerCase() || "Unknown";

  return (
    <span className={cn("px-2.5 py-0.5 text-xs rounded-full border", style)}>
      <span className={cn("inline-block w-1.5 h-1.5 rounded-full mr-1.5", 
        level?.toLowerCase() === 'critical' ? 'bg-os-red' :
        level?.toLowerCase() === 'high' ? 'bg-os-orange' :
        level?.toLowerCase() === 'medium' ? 'bg-os-yellow' :
        level?.toLowerCase() === 'low' ? 'bg-os-green' : 'bg-os-text2'
      )}></span>
      {label}
    </span>
  );
}

export function IocTypeBadge({ type }: { type: string }) {
  const styles: Record<string, string> = {
    ip: "text-white border-zinc-700 bg-zinc-900",
    domain: "text-white border-zinc-700 bg-zinc-900",
    url: "text-white border-zinc-700 bg-zinc-900",
    hash_md5: "text-white border-zinc-700 bg-zinc-900",
    hash_sha1: "text-white border-zinc-700 bg-zinc-900",
    hash_sha256: "text-white border-zinc-700 bg-zinc-900",
    email: "text-white border-zinc-700 bg-zinc-900",
    cve: "text-white border-red-900 bg-red-950",
  };

  const labels: Record<string, string> = {
    ip: "IP",
    domain: "域名",
    url: "URL",
    hash_md5: "MD5",
    hash_sha1: "SHA1",
    hash_sha256: "SHA256",
    email: "邮箱",
    cve: "CVE"
  };

  const style = styles[type?.toLowerCase()] || "bg-os-text2/15 text-os-text2";
  const label = labels[type?.toLowerCase()] || type?.toUpperCase();

  return (
    <span className={cn("px-2 py-0.5 text-xs font-medium rounded-md border", style)}>
      {label}
    </span>
  );
}
