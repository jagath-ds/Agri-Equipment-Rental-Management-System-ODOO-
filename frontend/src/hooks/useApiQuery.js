import { useQuery } from '@tanstack/react-query';
import { apiRequest } from '@/api/client';

// Thin TanStack Query wrapper for GET endpoints with optional live polling (refetchInterval).
export function useApiQuery({ queryKey, path, params, refetchInterval = false, enabled = true, ...options }) {
  return useQuery({
    queryKey: params ? [...queryKey, params] : queryKey,
    queryFn: () => apiRequest(path, { method: 'GET', params }),
    refetchInterval,
    enabled,
    ...options,
  });
}
