'use client';

import { useEffect } from 'react';
import { useAuthStore } from '@/stores';

let asked = false;

/** The signed-in person, loaded once and shared. Null until the API answers. */
export function useMe() {
  const user = useAuthStore((state) => state.user);
  const fetchMe = useAuthStore((state) => state.fetchMe);
  useEffect(() => {
    if (user || asked) return;
    asked = true;
    void fetchMe().finally(() => {
      asked = false;
    });
  }, [user, fetchMe]);
  return user;
}
