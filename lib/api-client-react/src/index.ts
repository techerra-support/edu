/**
 * @workspace/api-client-react - React hooks and utilities for API client
 * Provides React Query hooks and API communication utilities
 */

import { useQuery } from "@tanstack/react-query";

/**
 * Hook for fetching data from the API
 */
export function useApiQuery(key: unknown[], fn: () => Promise<any>, options?: any) {
  return useQuery({
    queryKey: Array.isArray(key) ? key : [key],
    queryFn: fn,
    ...options,
  });
}

/**
 * Hook for mutations to the API
 */
export function useApiMutation(fn: (data: any) => Promise<any>, options?: any) {
  return useQuery({
    queryKey: ["mutation"],
    queryFn: async () => {
      return fn({});
    },
    ...options,
  });
}

export default { useApiQuery, useApiMutation };
