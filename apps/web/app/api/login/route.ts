import { NextResponse } from 'next/server';
import { authenticate } from '@/lib/login';
import { COOKIE_NAME, MAX_AGE_SECONDS, createSession } from '@/lib/session';

export async function POST(req: Request) {
  let body: { username?: string; password?: string };
  try {
    body = await req.json();
  } catch {
    return NextResponse.json({ error: 'identifiants invalides' }, { status: 401 });
  }

  const username = body.username ?? '';
  const password = body.password ?? '';
  const session = await authenticate(username, password);

  // Message générique : ne révèle pas quel champ est en cause.
  if (!session) {
    return NextResponse.json({ error: 'identifiants invalides' }, { status: 401 });
  }

  const token = await createSession(session.userId, session.role);
  const res = NextResponse.json({ ok: true, role: session.role });
  res.cookies.set(COOKIE_NAME, token, {
    httpOnly: true,
    sameSite: 'lax',
    secure: process.env.NODE_ENV === 'production',
    path: '/',
    maxAge: MAX_AGE_SECONDS,
  });
  return res;
}