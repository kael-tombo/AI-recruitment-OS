import { notFound } from 'next/navigation';

/** Layout for developer tools: in a production build the route answers 404. */
export default function DevOnlyLayout({ children }: { children: React.ReactNode }) {
  if (process.env.NODE_ENV === 'production') notFound();
  return <>{children}</>;
}
