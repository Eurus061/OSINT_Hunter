import { NextRequest, NextResponse } from 'next/server';

const BACKEND = process.env.BACKEND_URL || 'http://localhost:8000';
const FETCH_TIMEOUT_MS = 30_000;

export async function GET(request: NextRequest) {
  return proxy(request);
}

export async function POST(request: NextRequest) {
  return proxy(request);
}

export async function PUT(request: NextRequest) {
  return proxy(request);
}

export async function DELETE(request: NextRequest) {
  return proxy(request);
}

async function proxy(request: NextRequest) {
  const backendUrl = `${BACKEND}${request.nextUrl.pathname}${request.nextUrl.search}`;

  try {
    const headers: Record<string, string> = {};
    request.headers.forEach((value, key) => {
      if (!['host', 'connection'].includes(key.toLowerCase())) {
        headers[key] = value;
      }
    });

    const body = ['GET', 'HEAD'].includes(request.method) ? undefined : await request.text();

    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), FETCH_TIMEOUT_MS);

    try {
      const res = await fetch(backendUrl, {
        method: request.method,
        headers,
        body,
        signal: controller.signal,
      });

      const contentType = res.headers.get('content-type') || '';
      let data: unknown;

      if (contentType.includes('application/json')) {
        try {
          data = await res.json();
        } catch {
          const text = await res.text();
          data = { detail: text };
        }
      } else {
        data = await res.text();
      }

      return NextResponse.json(data, { status: res.status });
    } finally {
      clearTimeout(timer);
    }
  } catch (err: unknown) {
    const message = err instanceof Error && err.name === 'AbortError'
      ? '后端响应超时'
      : `后端服务不可用: ${BACKEND}`;

    console.error(`[proxy] ${request.method} ${backendUrl} failed:`, err);
    return NextResponse.json(
      { detail: message },
      { status: err instanceof Error && err.name === 'AbortError' ? 504 : 502 }
    );
  }
}
