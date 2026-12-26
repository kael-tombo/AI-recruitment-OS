'use client';

import { useState, useRef, useEffect } from 'react';
import Link from 'next/link';
import { Search, Users, Briefcase, FileText, X, Loader2 } from 'lucide-react';
import { useClickOutside, useDebouncedValue } from '@/hooks';
import { useMe } from '@/hooks/use-me';
import { useText } from '@/hooks/use-text';
import { isCandidate, navFor, type Text } from '@/lib/registry';
import { api } from '@/services/api/client';

interface Result {
  type: 'candidate' | 'job' | 'page';
  label: string;
  sublabel?: string;
  href: string;
}

const ICON: Record<Result['type'], React.ComponentType<{ className?: string }>> = {
  candidate: Users,
  job: Briefcase,
  page: FileText,
};

const TYPE: Record<Result['type'], Text> = {
  candidate: { en: 'Candidate', fr: 'Candidat' },
  job: { en: 'Job', fr: 'Poste' },
  page: { en: 'Page', fr: 'Page' },
};

export function GlobalSearch() {
  const text = useText();
  const role = useMe()?.role ?? '';
  // A candidate has no access to other people or jobs, so there is nothing to ask for.
  const searchesRecords = role !== '' && !isCandidate(role);
  const pages: Result[] = navFor(role).flatMap((group) => group.items.map((item) => ({ type: 'page' as const, label: text(item.name), href: item.route })));
  const [value, setValue] = useState('');
  const [open, setOpen] = useState(false);
  const [searchResults, setSearchResults] = useState<Result[]>([]);
  const [searching, setSearching] = useState(false);
  const ref = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const debounced = useDebouncedValue(value, 250);

  useClickOutside(ref, () => setOpen(false));

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key === 'k') {
        e.preventDefault();
        inputRef.current?.focus();
        setOpen(true);
      }
      if (e.key === 'Escape') setOpen(false);
    };
    document.addEventListener('keydown', onKey);
    return () => document.removeEventListener('keydown', onKey);
  }, []);

  useEffect(() => {
    const q = debounced.trim();
    if (!q || !searchesRecords) {
      setSearchResults([]);
      setSearching(false);
      return;
    }
    let cancelled = false;
    setSearching(true);
    Promise.allSettled([
      api.candidates.list({ search: q, page_size: '4' }).catch(() => null),
      api.jobs.list({ search: q, page_size: '3' }).catch(() => null),
    ]).then(([c, j]) => {
      if (cancelled) return;
      const results: Result[] = [];
      const cData: any = c.status === 'fulfilled' ? c.value : null;
      const cands = (cData?.data || cData?.results || []) as any[];
      for (const cand of cands.slice(0, 4)) {
        results.push({
          type: 'candidate',
          label: cand.full_name || cand.name || 'Candidate',
          sublabel: cand.email,
          href: `/dashboard/candidates/${cand.id}`,
        });
      }
      const jData: any = j.status === 'fulfilled' ? j.value : null;
      const jobs = (jData?.data || []) as any[];
      for (const job of jobs.slice(0, 3)) {
        results.push({
          type: 'job',
          label: job.title || 'Job',
          sublabel: job.department || job.location,
          href: `/dashboard/jobs/${job.id}`,
        });
      }
      setSearchResults(results);
      setSearching(false);
    });
    return () => { cancelled = true; };
  }, [debounced, searchesRecords]);

  const query = debounced.trim().toLowerCase();
  const results: Result[] = query
    ? [...searchResults, ...pages.filter((page) => page.label.toLowerCase().includes(query)).slice(0, 4)]
    : pages.slice(0, 6);

  return (
    <div className="relative flex-1 max-w-md" ref={ref}>
      <div className="relative">
        <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-site-muted" aria-hidden="true" />
        <input
          ref={inputRef}
          type="search"
          role="searchbox"
          aria-label={text({ en: 'Search', fr: 'Rechercher' })}
          placeholder={text({ en: 'Search', fr: 'Rechercher' })}
          value={value}
          onChange={(e) => { setValue(e.target.value); setOpen(true); }}
          onFocus={() => setOpen(true)}
          className="h-11 w-full rounded-md border border-site-line bg-site-page pl-9 pr-3 text-base text-site-text placeholder:text-site-muted focus:border-site-accent focus:outline focus:outline-1 focus:outline-site-accent sm:pr-16"
        />
        {value ? (
          <button
            type="button"
            onClick={() => setValue('')}
            aria-label="Clear search"
            className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600"
          >
            <X className="h-4 w-4" />
          </button>
        ) : (
          <kbd className="hidden lg:flex absolute right-2 top-1/2 -translate-y-1/2 items-center gap-0.5 px-1.5 py-0.5 text-[10px] font-mono font-semibold text-site-muted rounded border border-site-line">
            Ctrl K
          </kbd>
        )}
      </div>

      {open && (results.length > 0 || searching) && (
        <div
          className="absolute top-full left-0 right-0 mt-2 rounded-lg border border-site-line bg-site-page shadow-elevation-3 z-40 max-h-80 overflow-y-auto scrollbar-thin"
        >
          {searching && (
            <p className="flex items-center gap-2 px-3 py-2 text-sm text-site-muted">
              <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
              {text({ en: 'Searching', fr: 'Recherche' })}
            </p>
          )}
          {results.map((r) => {
            const Icon = ICON[r.type];
            return (
              <Link
                key={r.href + r.label}
                href={r.href}
                onClick={() => { setOpen(false); setValue(''); }}
                className="flex min-h-11 items-center gap-3 px-3 py-2 hover:bg-site-panel focus-visible:bg-site-panel focus-visible:outline-none"
              >
                <Icon className="h-4 w-4 shrink-0 text-site-muted" aria-hidden="true" />
                <span className="min-w-0 flex-1">
                  <span className="block truncate font-medium">{r.label}</span>
                  {r.sublabel && <span className="block truncate text-sm text-site-muted">{r.sublabel}</span>}
                </span>
                <span className="text-sm text-site-muted">{text(TYPE[r.type])}</span>
              </Link>
            );
          })}
        </div>
      )}
    </div>
  );
}
