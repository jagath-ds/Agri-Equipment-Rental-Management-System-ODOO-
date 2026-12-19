import { useQuery, useQueryClient } from '@tanstack/react-query';
import { fetchMe } from '@/api/auth';
import { getToken, setToken } from '@/api/client';

export const ME_QUERY_KEY = ['me'];

// Hook fetching { user, role, permissions } from GET /api/me via TanStack Query.
export function useMe() {
  const token = getToken();
  return useQuery({
    queryKey: ME_QUERY_KEY,
    queryFn: fetchMe,
    enabled: Boolean(token),
    staleTime: 60 * 1000,
    retry: (failureCount, error) => {
      if ([401, 403, 404].includes(error?.status)) return false;
      return failureCount < 1;
    },
  });
}

// Hook returning a sign-out function that clears JWT and resets query cache.
export function useSignOut() {
  const queryClient = useQueryClient();
  return () => {
    setToken(null);
    queryClient.clear();
  };
}
