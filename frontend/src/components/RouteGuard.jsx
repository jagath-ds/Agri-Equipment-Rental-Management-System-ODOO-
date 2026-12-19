import { Navigate, useLocation } from 'react-router-dom';
import { getToken } from '@/api/client';
import { useMe } from '@/hooks/useMe';
import { usePermissions } from '@/hooks/usePermissions';
import { NetworkErrorState } from '@/components/feedback/ErrorState';
import { PageSkeleton } from '@/components/feedback/LoadingSkeleton';

// Route guard ensuring auth and redirecting to the user's landing page when a module lacks can_read.
export function RouteGuard({ module, requireAction, requireAllScope = false, children }) {
  const location = useLocation();
  const token = getToken();
  const { isLoading, isError, error, refetch } = useMe();
  const { can, isAllScope, landingPath } = usePermissions();

  if (!token) {
    return <Navigate to="/login" state={{ from: location.pathname }} replace />;
  }

  if (isLoading) return <PageSkeleton />;

  if (isError) {
    if (error?.status === 401) return <Navigate to="/login" replace />;
    return (
      <div className="flex min-h-screen items-center justify-center p-4">
        <NetworkErrorState message={error?.message} onRetry={() => refetch()} />
      </div>
    );
  }

  if (module) {
    if (!can(module, 'read')) return <Navigate to={landingPath} replace />;
    if (requireAction && !can(module, requireAction)) return <Navigate to={landingPath} replace />;
    if (requireAllScope && !isAllScope(module)) return <Navigate to={landingPath} replace />;
  }

  return children;
}
