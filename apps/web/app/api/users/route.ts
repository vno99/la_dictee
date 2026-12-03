import { NextResponse } from 'next/server';
import { requireParentApi } from '@/lib/api-auth';
import { parseNewUser } from '@/lib/user-input';
import { createUser, listUsers } from '@/lib/users';

export async function GET() {
  if (!(await requireParentApi())) {
    return NextResponse.json({ error: 'accès refusé' }, { status: 401 });
  }
  return NextResponse.json(await listUsers());
}

export async function POST(req: Request) {
  if (!(await requireParentApi())) {
    return NextResponse.json({ error: 'accès refusé' }, { status: 401 });
  }

  let body: unknown;
  try {
    body = await req.json();
  } catch {
    return NextResponse.json({ error: 'champs requis' }, { status: 400 });
  }

  const parsed = parseNewUser(body);
  if (!parsed.ok) {
    return NextResponse.json({ error: parsed.error }, { status: 400 });
  }

  try {
    const user = await createUser(parsed.username, parsed.password);
    return NextResponse.json(user, { status: 201 });
  } catch (err) {
    if ((err as { code?: string }).code === '23505') {
      return NextResponse.json({ error: 'identifiant déjà utilisé' }, { status: 409 });
    }
    throw err;
  }
}