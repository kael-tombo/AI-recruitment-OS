import { AuthShell } from '@/components/auth/auth-shell';

export default function AuthLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="min-h-screen bg-site-page text-site-text">
      <AuthShell>{children}</AuthShell>
    </div>
  );
}
