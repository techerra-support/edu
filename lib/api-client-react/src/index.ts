/**
 * @workspace/api-client-react - React hooks and utilities for API client
 * Provides React Query hooks and API communication utilities
 */

import { useQuery, type UseQueryOptions, type UseQueryResult } from "@tanstack/react-query";

/**
 * Hook for fetching data from the API
 */
export function useApiQuery<T = any>(
  key: unknown[],
  fn: () => Promise<T>,
  options?: Omit<UseQueryOptions<T>, 'queryKey' | 'queryFn'>
): UseQueryResult<T> {
  return useQuery({
    queryKey: Array.isArray(key) ? key : [key],
    queryFn: fn,
    ...options,
  });
}

/**
 * Hook for mutations to the API
 */
export function useApiMutation<TData = any, TVariables = any>(
  fn: (data: TVariables) => Promise<TData>,
  options?: any
): any {
  // Placeholder mutation hook - actual useMutation would be implemented here
  return {
    mutate: (vars: TVariables) => fn(vars),
    isPending: false,
    data: null,
    error: null,
  };
}

export const hooks = { useApiQuery, useApiMutation } as const;
export default hooks;
