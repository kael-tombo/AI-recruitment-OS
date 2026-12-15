'use client';

import { useText } from '@/hooks/use-text';
import type { Text } from '@/lib/registry';

const ROWS: { shown: Text | null; proof: Text; need: Text }[] = [
  {
    shown: { en: '“Moved the billing service to PostgreSQL”', fr: '« Migration de la facturation vers PostgreSQL »' },
    proof: { en: 'Quoted from the resume', fr: 'Cité dans le CV' },
    need: { en: 'Runs PostgreSQL in production', fr: 'Exploite PostgreSQL en production' },
  },
  {
    shown: { en: 'A six-page guide for the on-call team', fr: 'Un guide d’astreinte de six pages' },
    proof: { en: 'Work sample attached', fr: 'Travail joint' },
    need: { en: 'Explains technical work clearly', fr: 'Explique clairement un travail technique' },
  },
  {
    shown: null,
    proof: { en: 'No evidence yet: ask in the interview', fr: 'Pas encore de preuve : à demander en entretien' },
    need: { en: 'Has led an incident', fr: 'A dirigé la gestion d’un incident' },
  },
];

const COLUMNS = 'md:grid-cols-[1fr_minmax(12rem,0.9fr)_1fr]';

/** The brand idea as a worked example: evidence spans the gap, or the gap stays visible. */
export function EvidenceBridge() {
  const text = useText();
  return (
    <figure>
      <div className="border-y border-site-line">
        <div className={`hidden border-b border-site-line py-3 text-sm font-semibold text-site-muted md:grid ${COLUMNS}`}>
          <span>{text({ en: 'What a person has shown', fr: 'Ce que la personne a montré' })}</span>
          <span className="text-center">{text({ en: 'The evidence', fr: 'La preuve' })}</span>
          <span className="text-right">{text({ en: 'What the role needs', fr: 'Ce que demande le poste' })}</span>
        </div>
        <ul className="divide-y divide-site-line">
          {ROWS.map((row) => (
            <li key={row.need.en} className={`grid gap-2 py-5 md:items-center md:gap-0 ${COLUMNS}`}>
              <span className={`font-display text-lg leading-snug ${row.shown ? '' : 'text-site-muted'}`}>
                {row.shown ? text(row.shown) : text({ en: 'Nothing shown', fr: 'Rien de montré' })}
              </span>
              <span className="flex items-center gap-3 text-sm md:flex-col md:gap-2 md:px-6">
                <span className="order-2 text-site-muted md:order-1 md:text-center">{text(row.proof)}</span>
                <span className="order-1 flex w-10 items-center md:order-2 md:w-full" aria-hidden="true">
                  <span className={`h-2.5 w-2.5 shrink-0 rounded-full border-2 ${row.shown ? 'border-site-accent bg-site-accent' : 'border-site-muted'}`} />
                  <span className={`flex-1 border-t-2 ${row.shown ? 'border-site-accent' : 'border-dashed border-site-muted'}`} />
                  <span className={`h-2.5 w-2.5 shrink-0 rounded-full border-2 ${row.shown ? 'border-site-accent bg-site-accent' : 'border-site-muted'}`} />
                </span>
              </span>
              <span className="font-display text-lg font-semibold leading-snug md:text-right">{text(row.need)}</span>
            </li>
          ))}
        </ul>
      </div>
      <figcaption className="mt-3 text-sm text-site-muted">
        {text({ en: 'An invented example of the employer review we are building.', fr: 'Un exemple inventé de la revue employeur que nous construisons.' })}
      </figcaption>
    </figure>
  );
}
