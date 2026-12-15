import type { Metadata } from 'next';
import { SolutionView } from '@/components/site/solution-view';
import { SOLUTIONS } from '@/content/solutions';

type Props = { params: { slug: string } };

export const dynamicParams = false;
export const generateStaticParams = () => SOLUTIONS.map(({ slug }) => ({ slug }));

export function generateMetadata({ params }: Props): Metadata {
  const solution = SOLUTIONS.find((item) => item.slug === params.slug);
  return solution ? { title: solution.name.en, description: solution.lead.en } : {};
}

export default function SolutionPage({ params }: Props) {
  return <SolutionView slug={params.slug} />;
}
