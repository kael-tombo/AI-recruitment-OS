import { Unavailable } from '@/components/ui/unavailable';

/**
 * Closed until the API has a public application endpoint (HIRE-004).
 *
 * The form in ./apply-form.tsx never sent the job id or the resume file. It
 * still showed "Application submitted" with a reference code.
 */
export default function ApplyPage() {
  return (
    <section className="mx-auto max-w-2xl px-4 py-16 sm:px-6">
      <Unavailable
        title="Online applications are not open yet"
        description="AIROS cannot deliver an application to this employer yet, so it does not accept one. Please apply through the employer's own website."
      />
    </section>
  );
}
