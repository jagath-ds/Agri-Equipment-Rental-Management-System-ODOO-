import { useQuery, useQueryClient } from '@tanstack/react-query';
import { fetchMe, logoutApi } from '@/api/auth';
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

// Hook returning a sign-out function that notifies the server, clears JWT, and resets cache.
export function useSignOut() {
  const queryClient = useQueryClient();
  return async () => {
    try {
      if (getToken()) await logoutApi();
    } catch {
      // Ignore network/401 errors so the user can always sign out locally
    } finally {
      setToken(null);
      queryClient.clear();
    }
  };
}
