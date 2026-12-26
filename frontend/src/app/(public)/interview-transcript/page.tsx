import type { Metadata } from 'next';
import { TranscriptQuestionView } from '@/components/site/transcript-question';

export const metadata: Metadata = {
  title: 'A transcript of your interview',
  robots: { index: false, follow: false },
  referrer: 'no-referrer',
};

export default function InterviewTranscriptPage() {
  return <TranscriptQuestionView />;
}
