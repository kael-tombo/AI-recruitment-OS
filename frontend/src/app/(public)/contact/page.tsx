import type { Metadata } from 'next';
import { ContactForm } from '@/components/site/contact-form';

export const metadata: Metadata = {
  title: 'Contact',
  description: 'Ask for a pilot, make a privacy request or report a security problem.',
};

export default async function ContactPage(props: { searchParams: Promise<{ intent?: string | string[] }> }) {
  const searchParams = await props.searchParams;
  const intent = Array.isArray(searchParams.intent) ? searchParams.intent[0] : searchParams.intent;
  return <ContactForm key={intent} intent={intent} />;
}
