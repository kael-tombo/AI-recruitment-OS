'use client';

import { CandidateHome } from '@/components/app/home-candidate';
import { OperatorHome } from '@/components/app/home-operator';
import { StaffHome } from '@/components/app/home-staff';
import { Rows } from '@/components/app/ui';
import { useMe } from '@/hooks/use-me';
import { isCandidate } from '@/lib/registry';

export default function HomePage() {
  const me = useMe();
  if (!me) return <Rows />;
  if (isCandidate(me.role)) return <CandidateHome name={me.full_name} />;
  if (me.role === 'super_admin') return <OperatorHome />;
  return <StaffHome />;
}
