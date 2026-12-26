import type { Metadata } from 'next';
import { SolutionView } from '@/components/site/solution-view';
import { SOLUTIONS } from '@/content/solutions';

type Props = { params: Promise<{ slug: string }> };

export const dynamicParams = false;
export const generateStaticParams = () => SOLUTIONS.map(({ slug }) => ({ slug }));

export async function generateMetadata(props: Props): Promise<Metadata> {
  const { slug } = await props.params;
  const solution = SOLUTIONS.find((item) => item.slug === slug);
  return solution ? { title: solution.name.en, description: solution.lead.en } : {};
}

export default async function SolutionPage(props: Props) {
  const { slug } = await props.params;
  return <SolutionView slug={slug} />;
}
