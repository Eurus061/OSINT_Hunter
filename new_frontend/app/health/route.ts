import { NextResponse } from 'next/server';

const BACKEND = process.env.BACKEND_URL || 'http://localhost:8000';

export async function GET() {
  try {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 8000);

    try {
      const res = await fetch(`${BACKEND}/health`, { signal: controller.signal });
      const data = await res.json();
      return NextResponse.json(data);
    } finally {
      clearTimeout(timer);
    }
  } catch (err) {
    console.error('[health] GET failed:', err);
    return NextResponse.json({
      status: 'error',
      database: 'unknown',
      llm_api: 'unknown',
      sources: {},
      version: '0.0.0',
    });
  }
}
