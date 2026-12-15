import { AuthShell } from '@/components/auth/auth-shell';
import { displayFont } from '@/lib/fonts';

export default function AuthLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className={`${displayFont.variable} min-h-screen bg-site-page text-site-text`}>
      <AuthShell>{children}</AuthShell>
    </div>
  );
}
