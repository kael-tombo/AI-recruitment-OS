'use client';

import { STATUS_LABEL, type Status as StatusId } from '@/lib/registry';
import { useText } from '@/hooks/use-text';

const OPEN: StatusId[] = ['available', 'public_beta', 'private_pilot'];

/** The shape carries the meaning too: filled = usable, ring = being built, dash = not started. */
export function Status({ value, className = '' }: { value: StatusId; className?: string }) {
  const text = useText();
  const mark = OPEN.includes(value)
    ? 'h-2 w-2 rounded-full bg-site-accent'
    : value === 'in_development'
      ? 'h-2 w-2 rounded-full border-2 border-site-accent'
      : 'h-0.5 w-2 bg-site-muted';
  return (
    <span className={`inline-flex items-baseline gap-2 whitespace-nowrap text-sm text-site-muted ${className}`}>
      <span className={`self-center ${mark}`} aria-hidden="true" />
      {text(STATUS_LABEL[value])}
    </span>
  );
}
