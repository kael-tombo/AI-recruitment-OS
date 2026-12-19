'use client';

import { useEffect, useRef, type ReactNode } from 'react';
import { useText } from '@/hooks/use-text';
import type { Text } from '@/lib/registry';
import styles from './resume-story.module.css';
import { PrimaryLink } from './ui';

const t = (en: string, fr: string): Text => ({ en, fr });

type Line = { text: Text; proves?: 0 | 1 };

/** Invented. The page says so next to the sheet. */
const RESUME: { place: Text; lines: Line[] }[] = [
  {
    place: t('Payments team, 2021 to today', 'Équipe paiements, depuis 2021'),
    lines: [
      { text: t('Moved the billing service to PostgreSQL 15 with eleven minutes of downtime.', 'A migré la facturation vers PostgreSQL 15 avec onze minutes d’arrêt.'), proves: 0 },
      { text: t('Cut the nightly report run from four hours to thirty-five minutes.', 'A ramené les rapports de nuit de quatre heures à trente-cinq minutes.') },
      { text: t('Wrote the six-page guide the on-call team opens first.', 'A écrit le guide de six pages que l’équipe d’astreinte ouvre en premier.'), proves: 1 },
    ],
  },
  {
    place: t('Regional hospital network, 2017 to 2021', 'Réseau hospitalier régional, 2017 à 2021'),
    lines: [
      { text: t('Ran backups for nineteen sites and restored two of them for real.', 'A géré les sauvegardes de dix-neuf sites et en a restauré deux pour de vrai.') },
      { text: t('Taught three colleagues to read a query plan.', 'A appris à trois collègues à lire un plan de requête.') },
    ],
  },
  { place: t('Studies', 'Études'), lines: [{ text: t('Computer science, 2016. Malagasy, French, English.', 'Informatique, 2016. Malgache, français, anglais.') }] },
];

const NEEDS: { need: Text; shown: Text }[] = [
  { need: t('Runs PostgreSQL in production', 'Exploite PostgreSQL en production'), shown: t('The role needs it. One sentence in the resume shows it.', 'Le poste le demande. Une phrase du CV le montre.') },
  { need: t('Explains technical work clearly', 'Explique clairement un travail technique'), shown: t('Six pages that other people use at three in the morning.', 'Six pages que d’autres utilisent à trois heures du matin.') },
  { need: t('Has led an incident', 'A dirigé la gestion d’un incident'), shown: t('No sentence says so. The gap stays open, and someone asks about it in the interview.', 'Aucune phrase ne le dit. Le manque reste visible, et quelqu’un pose la question en entretien.') },
];

/** When each beat is fully on screen, as a share of the scroll. */
const BEATS = [[-1, 0.1], [0.2, 0.36], [0.43, 0.58], [0.65, 0.79], [0.88, 2]] as const;
const FADE = 0.045;

const clamp = (x: number) => Math.min(1, Math.max(0, x));
const smooth = (from: number, to: number, x: number) => {
  const k = clamp((x - from) / (to - from));
  return k * k * (3 - 2 * k);
};
const round = (n: number) => Math.round(n * 10) / 10;

export function ResumeStory() {
  const text = useText();
  const track = useRef<HTMLElement>(null);

  useEffect(() => {
    const root = track.current;
    const moves = window.matchMedia('(scripting: enabled) and (prefers-reduced-motion: no-preference)');
    if (!root) return;
    const one = <T extends Element>(selector: string) => root.querySelector<T>(selector)!;
    const all = <T extends Element>(selector: string) => Array.from(root.querySelectorAll<T>(selector));
    const stage = one<HTMLElement>('[data-stage]');
    const sheet = one<HTMLElement>('[data-sheet]');
    const beats = all<HTMLElement>('[data-beat]');
    const hits = all<HTMLElement>('[data-hit]');
    const dots = all<HTMLElement>('[data-dot]');
    const lastDots = all<HTMLElement>('[data-last-dot]');
    const paths = all<SVGPathElement>('[data-thread]');
    const signature = one<SVGPathElement>('[data-signature]');

    let shown = -1;
    let last = 0;
    let frame = 0;
    let onScreen = true;

    const draw = (p: number) => {
      const box = stage.getBoundingClientRect();
      const wide = box.width >= 1024;
      const flat = smooth(0.08, 0.19, p);

      // Slide the sheet so that the sentence in question sits in view.
      const aim = (index: number) => {
        const target = box.height * (wide ? 0.46 : 0.68);
        return Math.min(0, target - sheet.offsetTop - hits[index].offsetTop - hits[index].offsetHeight / 2);
      };
      // On a phone the text sits above the sheet, so the sheet never rises past it.
      const below = (beat: HTMLElement) => (wide ? -Infinity : beat.offsetTop + beat.offsetHeight + 20 - sheet.offsetTop);
      const stops = [0, aim(0), aim(1), 0, 0].map((stop, i) => Math.max(stop, below(beats[i])));
      let y = stops[0];
      for (let i = 1; i < stops.length; i += 1) y += (stops[i] - stops[i - 1]) * smooth(BEATS[i - 1][1], BEATS[i][0], p);
      const tilt = 1 - flat;
      sheet.style.transform = `translate3d(0, ${round(y)}px, 0) rotateX(${round(tilt * (wide ? 10 : 18))}deg) rotateY(${round(tilt * (wide ? -24 : -16))}deg) rotateZ(${round(tilt * 4)}deg)`;

      const seen = BEATS.map(([from, to]) => smooth(from - FADE, from, p) * (1 - smooth(to, to + FADE, p)));
      beats.forEach((beat, i) => {
        beat.style.opacity = String(round(seen[i] * 100) / 100);
        beat.style.visibility = seen[i] > 0.01 ? 'visible' : 'hidden';
      });

      const end = smooth(BEATS[4][0] - 0.02, BEATS[4][0] + 0.05, p);
      hits.forEach((hit, i) => {
        const on = Math.max(smooth(BEATS[i + 1][0] - 0.05, BEATS[i + 1][0], p) * seen[i + 1], end);
        hit.style.setProperty('--hit', String(round(on * 100) / 100));
      });

      const sheetBox = sheet.getBoundingClientRect();
      paths.forEach((path, i) => {
        const closing = p > BEATS[3][1] + FADE;
        // On a phone three threads would share one line, so the filled and open dots say it alone.
        const visible = closing ? (wide ? seen[4] : 0) : seen[i + 1];
        path.style.opacity = String(visible);
        if (visible < 0.01) return;
        const grown = closing ? end : smooth(BEATS[i + 1][0] - 0.01, BEATS[i + 1][0] + 0.08, p);
        const dot = (closing ? lastDots : dots)[i].getBoundingClientRect();
        const ax = dot.left - box.left + dot.width / 2;
        const ay = dot.top - box.top + dot.height / 2;
        const hit = hits[i]?.getClientRects()[0];
        if (!hit) {
          // Nothing in the resume answers this need: the thread leaves and never arrives.
          const reach = (wide ? (sheetBox.left - box.left - ax) * 0.62 : (sheetBox.top - box.top - ay) * 0.7) * grown;
          path.setAttribute('d', wide ? `M${round(ax)} ${round(ay)}h${round(reach)}` : `M${round(ax)} ${round(ay)}v${round(reach)}`);
          return;
        }
        const sx = hit.left - box.left - 6;
        const sy = hit.top - box.top + hit.height / 2;
        const mid = (sx + ax) / 2;
        path.setAttribute(
          'd',
          wide
            ? `M${round(sx)} ${round(sy)}C${round(mid)} ${round(sy)} ${round(mid)} ${round(ay)} ${round(ax)} ${round(ay)}`
            : `M${round(sx)} ${round(sy)}Q${round(ax)} ${round(sy)} ${round(ax)} ${round(sy - 28)}V${round(ay)}`,
        );
        path.style.strokeDashoffset = String(1 - grown);
      });
      signature.style.strokeDashoffset = String(1 - smooth(0.92, 0.99, p));
    };

    const tick = (now: number) => {
      const distance = root.offsetHeight - window.innerHeight;
      const target = clamp(-root.getBoundingClientRect().top / distance);
      const dt = Math.min((now - last) / 1000, 1 / 30);
      last = now;
      const next = shown < 0 ? target : shown + (target - shown) * (1 - Math.exp(-dt * 11));
      shown = Math.abs(target - next) < 0.0004 ? target : next;
      draw(shown);
      frame = shown === target ? 0 : requestAnimationFrame(tick);
    };
    const wake = () => {
      if (frame || !onScreen || document.hidden || !moves.matches) return;
      last = performance.now();
      frame = requestAnimationFrame(tick);
    };
    const reset = () => {
      cancelAnimationFrame(frame);
      frame = 0;
      if (moves.matches) wake();
      else {
        [sheet, signature, ...beats, ...paths].forEach((element) => element.removeAttribute('style'));
        hits.forEach((hit) => hit.style.removeProperty('--hit'));
      }
    };

    const watcher = new IntersectionObserver(([entry]) => {
      onScreen = entry.isIntersecting;
      wake();
    });
    const sizes = new ResizeObserver(wake);
    watcher.observe(root);
    sizes.observe(stage);
    sizes.observe(sheet);
    window.addEventListener('scroll', wake, { passive: true });
    document.addEventListener('visibilitychange', wake);
    moves.addEventListener('change', reset);
    void document.fonts.ready.then(wake);
    wake();
    return () => {
      cancelAnimationFrame(frame);
      watcher.disconnect();
      sizes.disconnect();
      window.removeEventListener('scroll', wake);
      document.removeEventListener('visibilitychange', wake);
      moves.removeEventListener('change', reset);
    };
  }, []);

  const beat = (children: ReactNode, key: string) => (
    <div key={key} data-beat className={styles.beat}>
      {children}
    </div>
  );

  return (
    <section ref={track} className={`dark bg-site-page text-site-text ${styles.track}`}>
      <div data-stage className={styles.stage}>
        <div>
          {beat(
            <>
              <h1 className="text-[clamp(3rem,7.2vw,7.5rem)] font-semibold leading-[0.92] tracking-[-0.04em]">
                {text(t('Opportunity meets capability.', 'L’opportunité rencontre la compétence.'))}
              </h1>
              <p className="mt-6 max-w-md text-lg leading-relaxed text-site-muted sm:text-xl">
                {text(t('AIROS links what a role needs to what a person has shown. It is still being built, and nothing is on sale yet.', 'AIROS relie ce que demande un poste à ce qu’une personne a montré. Il est encore en construction, et rien n’est en vente.'))}
              </p>
              <div className="mt-7">
                <PrimaryLink href="/contact?intent=pilot">{text(t('Ask for a pilot', 'Demander un pilote'))}</PrimaryLink>
              </div>
            </>,
            'hero',
          )}
          {NEEDS.map((item, i) =>
            beat(
              <div className={styles.need}>
                <h2 className="max-w-[13ch] text-[clamp(2.4rem,5.2vw,5.25rem)] font-semibold leading-[0.96] tracking-[-0.035em]">
                  {text(item.need)}
                  <span data-dot aria-hidden="true" className={`${styles.dot} ${i === 2 ? styles.open : ''}`} />
                </h2>
                <p className="mt-5 max-w-sm text-lg leading-relaxed text-site-muted sm:text-xl">{text(item.shown)}</p>
              </div>,
              item.need.en,
            ),
          )}
          {beat(
            <>
              <h2 className="text-[clamp(2.4rem,5.2vw,5.25rem)] font-semibold leading-[0.96] tracking-[-0.035em]">{text(t('Then a person decides.', 'Puis une personne décide.'))}</h2>
              <ul className="mt-6 max-w-md">
                {NEEDS.map((item, i) => (
                  <li key={item.need.en} className={`border-b border-site-line py-2 sm:text-lg ${styles.need} ${styles.row}`}>
                    {text(item.need)}
                    <span data-last-dot aria-hidden="true" className={`${styles.dot} ${i === 2 ? styles.open : ''}`} />
                  </li>
                ))}
              </ul>
              <p className="mt-5 max-w-md font-voice text-lg leading-snug sm:text-2xl">
                {text(t('Offer. The database work and the guide are solid. No incident led yet, so the first two will be shared with a colleague.', 'Offre. Le travail sur les bases et le guide sont solides. Aucun incident dirigé à ce jour : les deux premiers seront partagés avec un collègue.'))}
              </p>
              <svg viewBox="0 0 220 60" className="mt-2 h-12 w-44 text-site-accent" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" aria-hidden="true">
                <path data-signature pathLength={1} strokeDasharray="1 1" d="M8 44C20 8 34 6 32 26S14 52 26 48 50 22 56 26 48 46 58 44 72 26 80 28 74 46 86 42 98 12 108 10 96 46 108 46 122 28 132 30 128 46 140 42 160 30 212 34" />
              </svg>
            </>,
            'decision',
          )}
        </div>

        <figure data-sheet className={styles.sheetWrap}>
          <div className={`${styles.sheet} rounded-sm px-7 py-9 font-voice text-[1.05rem] leading-relaxed sm:px-11 sm:py-12 sm:text-xl`}>
            <p className="text-4xl leading-none sm:text-5xl">Soa R.</p>
            <p className="mt-2 italic text-airos-slate">{text(t('Systems engineer, nine years', 'Ingénierie système, neuf ans'))}</p>
            {RESUME.map((block) => (
              <div key={block.place.en} className="mt-7">
                <p className="border-b border-airos-navy/25 pb-1 italic">{text(block.place)}</p>
                {block.lines.map((line) => (
                  <p key={line.text.en} className="mt-2.5">
                    {line.proves === undefined ? text(line.text) : <span data-hit className={styles.hit}>{text(line.text)}</span>}
                  </p>
                ))}
              </div>
            ))}
          </div>
          <figcaption className="mt-4 text-[0.95rem] text-site-muted">
            {text(t('An invented resume. In AIROS today, reviewers write the evidence in by hand.', 'Un CV inventé. Dans AIROS aujourd’hui, les preuves sont saisies à la main.'))}
          </figcaption>
        </figure>

        <svg className={styles.threads} aria-hidden="true" fill="none" strokeWidth="2.5" strokeLinecap="round">
          <path data-thread pathLength={1} strokeDasharray="1 1" className="stroke-site-accent" />
          <path data-thread pathLength={1} strokeDasharray="1 1" className="stroke-site-accent" />
          <path data-thread strokeDasharray="3 10" className="stroke-site-muted" />
        </svg>
      </div>
    </section>
  );
}
