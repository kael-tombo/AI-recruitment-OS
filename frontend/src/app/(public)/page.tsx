import Link from 'next/link';
import {
  ArrowRight,
  CheckCircle2,
  FileCheck2,
  ShieldCheck,
  Users,
  UserRound,
} from 'lucide-react';
import {
  PRODUCT_AVAILABILITY,
  STATUS_LABEL,
  type Availability,
} from '@/lib/availability';

const PAINS = [
  {
    title: 'Listings go stale',
    body: 'Roles stay online after they close, and applicants cannot see when a job was last checked.',
  },
  {
    title: 'Applications vanish',
    body: 'Candidates send many applications and hear nothing. Recruiters cannot reply to everyone well.',
  },
  {
    title: 'Skills are hard to prove',
    body: 'A CV claims skills. A short test proves some of them. Neither shows the work itself.',
  },
  {
    title: 'Interviews differ by interviewer',
    body: 'No shared criteria means decisions are hard to compare or explain.',
  },
  {
    title: 'Assessments feel unrealistic',
    body: 'Puzzle tests rarely match the work. Candidates practise puzzles, not the job.',
  },
];

const JOURNEY = [
  {
    step: 'Discover',
    body: 'Find a real opportunity and see its source, freshness and known pay.',
  },
  {
    step: 'Demonstrate',
    body: 'Show capability with a job-related task, not a personality guess.',
  },
  {
    step: 'Review',
    body: 'A person reviews evidence against agreed criteria and records the reason.',
  },
  {
    step: 'Grow',
    body: 'See which skills are proven, which are missing, and what to build next.',
  },
];

const TRUST = [
  {
    title: 'People decide',
    body: 'No model makes or automates a hiring rejection. A named person records each decision.',
  },
  {
    title: 'Evidence over inference',
    body: 'We show the artifact behind a claim. We do not score emotion, personality or protected traits.',
  },
  {
    title: 'Candidate data stays private',
    body: 'Employers see only what a candidate shares. Private preparation is never shown to employers.',
  },
  {
    title: 'Honest states',
    body: 'When a capability is unavailable, the product says so. It does not invent a result.',
  },
];

const FAQ = [
  {
    q: 'Can I sign up and use every product today?',
    a: 'No. Only the employer workspace is in development. Assessment execution is blocked until an isolated runner exists. Career, Passport, Learn, Workforce and Market are planned. Pilot access is manual.',
  },
  {
    q: 'Does AIROS reject candidates automatically?',
    a: 'No. Models may help summarise evidence. A person makes every adverse decision and records the reason. Candidates can correct facts and ask for a review.',
  },
  {
    q: 'Where do job listings come from?',
    a: 'From manual entry and permitted source APIs, with the source link and last-checked time stored. We do not bypass site restrictions.',
  },
  {
    q: 'Is candidate code executed on your servers?',
    a: 'Not yet. Execution is disabled until a verified isolated runner is available. A submission can be stored, but it is not scored.',
  },
];

function statusClasses(status: Availability): string {
  switch (status) {
    case 'verified':
    case 'pilot':
      return 'bg-emerald-50 text-emerald-800 border-emerald-200';
    case 'implemented':
      return 'bg-amber-50 text-amber-900 border-amber-200';
    case 'blocked':
      return 'bg-rose-50 text-rose-900 border-rose-200';
    case 'planned':
    case 'deprecated':
    default:
      return 'bg-slate-100 text-slate-700 border-slate-200';
  }
}

export default function PublicLandingPage() {
  return (
    <div className="bg-white text-airos-navy">
      {/* Hero */}
      <section className="border-b border-slate-200 bg-airos-paper">
        <div className="mx-auto max-w-6xl px-4 py-20 sm:px-6 sm:py-28 lg:px-8">
          <p className="inline-flex items-center gap-2 rounded-full border border-airos-teal/30 bg-white px-3.5 py-1.5 text-xs font-semibold text-airos-teal">
            AIROS — Talent &amp; Work Intelligence
          </p>
          <h1 className="mt-6 max-w-3xl text-4xl font-bold tracking-tight sm:text-5xl lg:text-6xl">
            Opportunity meets capability.
          </h1>
          <p className="mt-6 max-w-2xl text-lg leading-relaxed text-airos-slate">
            Discover genuine opportunities, demonstrate real skills and build better hiring
            workflows with evidence-first AI.
          </p>
          <div className="mt-9 flex flex-col gap-3 sm:flex-row">
            <Link
              href="#products"
              className="inline-flex h-12 items-center justify-center gap-2 rounded-xl bg-airos-navy px-6 text-sm font-semibold text-white transition hover:bg-airos-teal focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-airos-teal"
            >
              Explore hiring &amp; assessments
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </Link>
            <Link
              href="#career-workspace"
              className="inline-flex h-12 items-center justify-center rounded-xl border border-airos-navy/20 bg-white px-6 text-sm font-semibold text-airos-navy transition hover:border-airos-teal hover:text-airos-teal focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-airos-teal"
            >
              Explore career workspace
            </Link>
          </div>
          <p className="mt-4 text-sm text-airos-slate">
            This is a working product in development. Pilot access is manual and limited.
          </p>
        </div>
      </section>

      {/* Pain narrative */}
      <section className="border-b border-slate-200 py-20">
        <div className="mx-auto max-w-6xl px-4 sm:px-6 lg:px-8">
          <h2 className="text-3xl font-bold tracking-tight sm:text-4xl">
            Hiring and job search are still hard for honest reasons
          </h2>
          <p className="mt-4 max-w-2xl text-airos-slate">
            These are the problems we build against. Each one is tracked in our backlog with a
            clear acceptance test.
          </p>
          <ul className="mt-12 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {PAINS.map((pain) => (
              <li key={pain.title} className="rounded-2xl border border-slate-200 p-6">
                <h3 className="text-base font-semibold">{pain.title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-airos-slate">{pain.body}</p>
              </li>
            ))}
          </ul>
        </div>
      </section>

      {/* Audiences */}
      <section className="border-b border-slate-200 bg-airos-paper py-20">
        <div className="mx-auto grid max-w-6xl gap-6 px-4 sm:px-6 md:grid-cols-2 lg:px-8">
          <div className="rounded-2xl border border-slate-200 bg-white p-8">
            <UserRound className="h-8 w-8 text-airos-teal" aria-hidden="true" />
            <h2 className="mt-4 text-xl font-semibold">For candidates</h2>
            <p className="mt-2 text-sm leading-relaxed text-airos-slate">
              Keep one private profile, prove skills with real work, and see what an employer can
              see. You approve every share and every send.
            </p>
          </div>
          <div className="rounded-2xl border border-slate-200 bg-white p-8">
            <Users className="h-8 w-8 text-airos-teal" aria-hidden="true" />
            <h2 className="mt-4 text-xl font-semibold">For employers</h2>
            <p className="mt-2 text-sm leading-relaxed text-airos-slate">
              Agree criteria first, review evidence in one place, and give every applicant a
              status. Assessment results stay attached to the work that produced them.
            </p>
          </div>
        </div>
      </section>

      {/* Journey */}
      <section id="how-it-works" className="border-b border-slate-200 py-20">
        <div className="mx-auto max-w-6xl px-4 sm:px-6 lg:px-8">
          <h2 className="text-3xl font-bold tracking-tight sm:text-4xl">
            Discover. Demonstrate. Review. Grow.
          </h2>
          <ol className="mt-12 grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
            {JOURNEY.map((item, index) => (
              <li key={item.step} className="rounded-2xl border border-slate-200 p-6">
                <span className="text-xs font-bold uppercase tracking-widest text-airos-teal">
                  Step {index + 1}
                </span>
                <h3 className="mt-3 text-lg font-semibold">{item.step}</h3>
                <p className="mt-2 text-sm leading-relaxed text-airos-slate">{item.body}</p>
              </li>
            ))}
          </ol>
        </div>
      </section>

      {/* Conceptual evidence preview */}
      <section className="border-b border-slate-200 bg-airos-paper py-20">
        <div className="mx-auto max-w-6xl px-4 sm:px-6 lg:px-8">
          <div className="grid gap-10 lg:grid-cols-2 lg:items-center">
            <div>
              <h2 className="text-3xl font-bold tracking-tight sm:text-4xl">
                Evidence you can inspect
              </h2>
              <p className="mt-4 text-airos-slate">
                A result is only useful if a reviewer can check it. Every item links to the
                artifact, the rubric version and the reviewer who signed it.
              </p>
              <ul className="mt-6 space-y-3 text-sm text-airos-slate">
                <li className="flex gap-2">
                  <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-airos-teal" aria-hidden="true" />
                  Test output from a pinned, isolated runner. No score without a real run.
                </li>
                <li className="flex gap-2">
                  <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-airos-teal" aria-hidden="true" />
                  Rubric version and criteria agreed before the task.
                </li>
                <li className="flex gap-2">
                  <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-airos-teal" aria-hidden="true" />
                  Candidate can correct facts and ask for a review.
                </li>
              </ul>
            </div>
            <figure className="rounded-2xl border border-slate-200 bg-white p-6">
              <figcaption className="mb-4 text-xs font-semibold uppercase tracking-widest text-airos-slate">
                Labelled concept preview — not live data
              </figcaption>
              <div className="space-y-3">
                <div className="flex items-center justify-between rounded-xl border border-slate-200 p-3 text-sm">
                  <span className="flex items-center gap-2 font-medium">
                    <FileCheck2 className="h-4 w-4 text-airos-teal" aria-hidden="true" />
                    Hidden tests, version 3
                  </span>
                  <span className="rounded-full border border-emerald-200 bg-emerald-50 px-2.5 py-1 text-xs font-semibold text-emerald-800">
                    8 of 8 pass
                  </span>
                </div>
                <div className="flex items-center justify-between rounded-xl border border-slate-200 p-3 text-sm">
                  <span className="font-medium">Rubric: API design</span>
                  <span className="text-xs text-airos-slate">Reviewer signed</span>
                </div>
                <div className="flex items-center justify-between rounded-xl border border-slate-200 p-3 text-sm">
                  <span className="font-medium">Candidate correction</span>
                  <span className="text-xs text-airos-slate">Applied 2 days ago</span>
                </div>
              </div>
            </figure>
          </div>
        </div>
      </section>

      {/* Product map with availability */}
      <section id="products" className="border-b border-slate-200 py-20">
        <div className="mx-auto max-w-6xl px-4 sm:px-6 lg:px-8">
          <h2 className="text-3xl font-bold tracking-tight sm:text-4xl">Product map</h2>
          <p className="mt-4 max-w-2xl text-airos-slate">
            We label every product with its real status. Only verified or pilot capabilities are
            offered as available.
          </p>
          <ul className="mt-12 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {PRODUCT_AVAILABILITY.map((product) => (
              <li
                key={product.id}
                id={product.id === 'career' ? 'career-workspace' : undefined}
                className="flex h-full flex-col rounded-2xl border border-slate-200 p-6"
              >
                <div className="flex items-start justify-between gap-3">
                  <h3 className="text-lg font-semibold">{product.name}</h3>
                  <span
                    className={`shrink-0 rounded-full border px-2.5 py-1 text-[11px] font-semibold ${statusClasses(
                      product.status,
                    )}`}
                  >
                    {STATUS_LABEL[product.status]}
                  </span>
                </div>
                <p className="mt-3 text-sm leading-relaxed text-airos-slate">{product.summary}</p>
                {product.note ? (
                  <p className="mt-3 text-xs leading-relaxed text-airos-slate">{product.note}</p>
                ) : null}
              </li>
            ))}
          </ul>
        </div>
      </section>

      {/* Trust */}
      <section id="trust" className="border-b border-slate-200 bg-airos-paper py-20">
        <div className="mx-auto max-w-6xl px-4 sm:px-6 lg:px-8">
          <div className="flex items-center gap-3">
            <ShieldCheck className="h-7 w-7 text-airos-teal" aria-hidden="true" />
            <h2 className="text-3xl font-bold tracking-tight sm:text-4xl">Trust commitments</h2>
          </div>
          <ul className="mt-12 grid gap-6 sm:grid-cols-2">
            {TRUST.map((item) => (
              <li key={item.title} className="rounded-2xl border border-slate-200 bg-white p-6">
                <h3 className="text-base font-semibold">{item.title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-airos-slate">{item.body}</p>
              </li>
            ))}
          </ul>
        </div>
      </section>

      {/* Pilot */}
      <section className="border-b border-slate-200 py-20">
        <div className="mx-auto max-w-3xl px-4 text-center sm:px-6 lg:px-8">
          <h2 className="text-3xl font-bold tracking-tight sm:text-4xl">
            Join a small design partnership
          </h2>
          <p className="mt-4 text-airos-slate">
            We work with a few teams on one role family at a time. You get direct access to the
            team; we learn from real work. Tell us what you need and where it hurts.
          </p>
          <Link
            href="/contact"
            className="mt-8 inline-flex h-12 items-center gap-2 rounded-xl bg-airos-navy px-6 text-sm font-semibold text-white transition hover:bg-airos-teal focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-airos-teal"
          >
            Talk to the team
            <ArrowRight className="h-4 w-4" aria-hidden="true" />
          </Link>
        </div>
      </section>

      {/* FAQ */}
      <section id="faq" className="py-20">
        <div className="mx-auto max-w-3xl px-4 sm:px-6 lg:px-8">
          <h2 className="text-3xl font-bold tracking-tight sm:text-4xl">Questions</h2>
          <dl className="mt-8 divide-y divide-slate-200 border-y border-slate-200">
            {FAQ.map((item) => (
              <div key={item.q} className="py-5">
                <dt className="text-base font-semibold">{item.q}</dt>
                <dd className="mt-2 text-sm leading-relaxed text-airos-slate">{item.a}</dd>
              </div>
            ))}
          </dl>
        </div>
      </section>
    </div>
  );
}
