import { BookOpen, Briefcase, ClipboardCheck, FileText, Globe2, IdCard, LineChart, MessagesSquare, Network, Plug, ShieldCheck, UsersRound, type LucideIcon } from 'lucide-react';

const ICONS: Record<string, LucideIcon> = {
  career: FileText,
  jobs: Briefcase,
  mobility: Globe2,
  hire: UsersRound,
  assess: ClipboardCheck,
  interview: MessagesSquare,
  passport: IdCard,
  learn: BookOpen,
  workforce: Network,
  market: LineChart,
  trust: ShieldCheck,
  cloud: Plug,
};

export function ProductIcon({ id, className }: { id: string; className?: string }) {
  const Icon = ICONS[id] ?? FileText;
  return <Icon className={className} strokeWidth={1.75} aria-hidden="true" />;
}
