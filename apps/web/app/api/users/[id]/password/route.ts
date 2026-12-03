import { NextResponse } from 'next/server';
import { requireParentApi } from '@/lib/api-auth';
import { parsePassword } from '@/lib/user-input';
import { setPassword } from '@/lib/users';

export async function POST(
  req: Request,
  { params }: { params: Promise<{ id: string }> }
) {
  if (!(await requireParentApi())) {
    return NextResponse.json({ error: 'accès refusé' }, { status: 401 });
  }

  let body: unknown;
  try {
    body = await req.json();
  } catch {
    return NextResponse.json({ error: 'champs requis' }, { status: 400 });
  }

  const parsed = parsePassword(body);
  if (!parsed.ok) {
    return NextResponse.json({ error: parsed.error }, { status: 400 });
  }

  const { id } = await params;
  if (!(await setPassword(id, parsed.password))) {
    return NextResponse.json({ error: 'introuvable' }, { status: 404 });
  }

  return new NextResponse(null, { status: 204 });
}