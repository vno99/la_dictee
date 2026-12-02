'use client';

import { useState } from 'react';
import { useRouter } from 'next/navigation';

export default function LoginPage() {
  const router = useRouter();
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function onSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    const form = new FormData(e.currentTarget);
    const res = await fetch('/api/login', {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({
        username: form.get('username'),
        password: form.get('password'),
      }),
    });
    setLoading(false);
    if (!res.ok) {
      setError('identifiants invalides');
      return;
    }
    const data = await res.json();
    router.push(data.role === 'parent' ? '/parent' : '/eleve');
  }

  return (
    <main style={{ maxWidth: 320, margin: '4rem auto', display: 'grid', gap: '1rem' }}>
      <h1>Connexion</h1>
      <form onSubmit={onSubmit} style={{ display: 'grid', gap: '0.5rem' }}>
        <input name="username" placeholder="identifiant" autoComplete="username" required />
        <input
          name="password"
          type="password"
          placeholder="mot de passe"
          autoComplete="current-password"
          required
        />
        <button type="submit" disabled={loading}>
          {loading ? '...' : 'Se connecter'}
        </button>
      </form>
      {error && <p role="alert" style={{ color: 'crimson' }}>{error}</p>}
    </main>
  );
}