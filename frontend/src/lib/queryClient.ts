/**
 * TanStack Query client configuration for TreatyLedger.
 *
 * Implements stale-while-revalidate behavior:
 * - Previous cached data remains available if a background refetch fails.
 * - Does not retry client errors (4xx), including auth errors (401/403).
 */

import { QueryClient } from '@tanstack/react-query'
import { ApiError } from '../api/client.ts'

export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 30_000,
      gcTime: 5 * 60_000,
      refetchOnWindowFocus: false,
      placeholderData: (previousData: unknown) => previousData,
      retry: (failureCount, error) => {
        if (error instanceof ApiError && error.status >= 400 && error.status < 500) {
          return false
        }
        return failureCount < 2
      },
    },
    mutations: {
      retry: false,
    },
  },
})

export const queryKeys = {
  reconciliation: (reconciliationId: string) => ['reconciliation', reconciliationId] as const,
} as const
