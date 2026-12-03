import { NextResponse, type NextRequest } from 'next/server';
import { matcherFor } from './lib/routing';
import { COOKIE_NAME, verifyToken } from './lib/session';

/**
 * Protège /parent/* (rôle parent) et /eleve/* (rôle élève).
 * Redirige vers /login si la session est absente ou du mauvais rôle.
 */
export async function middleware(req: NextRequest) {
  const needed = matcherFor(req.nextUrl.pathname);
  if (!needed) return NextResponse.next();

  const token = req.cookies.get(COOKIE_NAME)?.value;
  const session = token ? await verifyToken(token) : null;

  if (!session || session.role !== needed) {
    const url = req.nextUrl.clone();
    url.pathname = '/login';
    url.search = '';
    return NextResponse.redirect(url);
  }
  return NextResponse.next();
}

export const config = {
  matcher: ['/parent/:path*', '/eleve/:path*'],
};