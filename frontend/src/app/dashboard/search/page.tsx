import { Suspense } from 'react';
import SearchClient from './search-client';

export default function SearchPage() {
  return (
    <Suspense
      fallback={
        <div className="p-6 text-sm text-gray-500 dark:text-gray-400" role="status">
          Loading search…
        </div>
      }
    >
      <SearchClient />
    </Suspense>
  );
}
