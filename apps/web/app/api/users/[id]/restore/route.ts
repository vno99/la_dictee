import { NextResponse } from 'next/server';
import { requireParentApi } from '@/lib/api-auth';
import { setArchived } from '@/lib/users';

export async function POST(
  _req: Request,
  { params }: { params: Promise<{ id: string }> }
) {
  if (!(await requireParentApi())) {
    return NextResponse.json({ error: 'accès refusé' }, { status: 401 });
  }

  const { id } = await params;
  if (!(await setArchived(id, false))) {
    return NextResponse.json({ error: 'introuvable' }, { status: 404 });
  }

  return new NextResponse(null, { status: 204 });
}