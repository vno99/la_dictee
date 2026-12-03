import { requireRole } from '@/lib/guard';
import { listUsers } from '@/lib/users';
import { UsersTable } from './users-table';

export default async function Page() {
  await requireRole('parent');
  const users = await listUsers();

  return (
    <main>
      <h1>Comptes élèves</h1>
      <UsersTable users={users} />
    </main>
  );
}