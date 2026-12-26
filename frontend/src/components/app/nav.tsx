'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { Bell, Briefcase, CalendarDays, CircleHelp, FileCheck2, FileText, House, KanbanSquare, Settings, Share2, ShieldCheck, Users, UsersRound, type LucideIcon } from 'lucide-react';
import { useMe } from '@/hooks/use-me';
import { useText } from '@/hooks/use-text';
import { navFor } from '@/lib/registry';
import { cn } from '@/lib/utils';

const ICONS: Record<string, LucideIcon> = {
  '/dashboard': House,
  '/dashboard/my-resume': FileCheck2,
  '/dashboard/sharing': Share2,
  '/dashboard/shared': Share2,
  '/dashboard/jobs': Briefcase,
  '/dashboard/candidates': Users,
  '/dashboard/pipeline': KanbanSquare,
  '/dashboard/offers': FileText,
  '/dashboard/interviews': CalendarDays,
  '/dashboard/team': UsersRound,
  '/dashboard/admin': ShieldCheck,
  '/dashboard/notifications': Bell,
  '/dashboard/settings': Settings,
  '/dashboard/help': CircleHelp,
};

function isActive(route: string, pathname: string) {
  if (route === '/dashboard') return pathname === route;
  // A review is opened from the pipeline and belongs to it.
  if (route === '/dashboard/pipeline' && pathname.startsWith('/dashboard/reviews')) return true;
  // Workspaces has a menu entry of its own.
  if (route === '/dashboard/admin' && pathname.startsWith('/dashboard/admin/workspaces')) return false;
  return pathname === route || pathname.startsWith(`${route}/`);
}

export function AppNav({ onNavigate }: { onNavigate?: () => void }) {
  const text = useText();
  const pathname = usePathname();
  const me = useMe();
  return (
    <div className="space-y-6" aria-busy={!me}>
      {me &&
        navFor(me.role).map((group) => (
          <div key={group.id}>
            {group.name && <p className="px-3 pb-1.5 text-sm text-site-muted">{text(group.name)}</p>}
            <ul className="space-y-0.5">
              {group.items.map((item) => {
                const Icon = ICONS[item.route] ?? FileText;
                const active = isActive(item.route, pathname);
                return (
                  <li key={item.id}>
                    <Link
                      href={item.route}
                      onClick={onNavigate}
                      aria-current={active ? 'page' : undefined}
                      className={cn(
                        'flex min-h-10 items-center gap-3 rounded-md px-3 text-[0.95rem] font-medium focus-visible:outline focus-visible:outline-2 focus-visible:outline-site-accent',
                        active ? 'bg-site-accent text-site-onaccent' : 'text-site-text hover:bg-site-line/60',
                      )}
                    >
                      <Icon className="h-[18px] w-[18px] shrink-0" strokeWidth={1.75} aria-hidden="true" />
                      {text(item.name)}
                    </Link>
                  </li>
                );
              })}
            </ul>
          </div>
        ))}
    </div>
  );
}
