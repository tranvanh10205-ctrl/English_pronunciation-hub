import { NextResponse } from "next/server";

export async function GET() {
  const aiBase = (process.env.AI_API_BASE_URL || "http://127.0.0.1:8000").replace(
    /\/+$/,
    ""
  );
  try {
    const res = await fetch(`${aiBase}/api/health`, {
      cache: "no-store",
      signal: AbortSignal.timeout(6000),
    });
    if (!res.ok) {
      return NextResponse.json(
        { status: "degraded", ai_status: res.status },
        { status: 502 }
      );
    }
    const data = await res.json();
    return NextResponse.json({ status: "ok", ai_backend: data });
  } catch (err) {
    return NextResponse.json(
      {
        status: "offline",
        detail:
          err instanceof Error
            ? err.message
            : "Cannot reach FastAPI AI backend",
      },
      { status: 503 }
    );
  }
}
