import type {Metadata} from 'next';
import { Inter, JetBrains_Mono } from 'next/font/google';
import './globals.css';
import { NavBar } from '@/components/NavBar';

const inter = Inter({
  subsets: ['latin'],
  variable: '--font-sans',
});

const jetbrainsMono = JetBrains_Mono({
  subsets: ['latin'],
  variable: '--font-mono',
});

export const metadata: Metadata = {
  title: 'OSINT Hunter - Threat Intelligence',
  description: 'Automated threat intelligence collection, analysis, and reporting system.',
};

export default function RootLayout({children}: {children: React.ReactNode}) {
  return (
    <html lang="zh-CN" className={`${inter.variable} ${jetbrainsMono.variable}`}>
      <body suppressHydrationWarning className="min-h-screen bg-v-canvas-soft text-v-ink flex flex-col">
        <NavBar />
        <main className="flex-1 max-w-[1400px] w-full mx-auto px-4 sm:px-6 py-12">
          {children}
        </main>
      </body>
    </html>
  );
}
