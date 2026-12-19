import { useLocation, useNavigate } from 'react-router-dom';
import { getToken } from '@/api/client';
import { usePermissions } from '@/hooks/usePermissions';
import { NotFoundState } from '@/components/feedback/ErrorState';

// Standalone 404 page shown for unknown URLs or records outside the user's "own" scope.
export function NotFoundPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const { landingPath } = usePermissions();

  return (
    <div className="flex min-h-[75vh] items-center justify-center p-4">
      <NotFoundState
        message={location.state?.message}
        onBack={window.history.length > 1 ? () => navigate(-1) : undefined}
        onHome={() => navigate(getToken() ? landingPath : '/login', { replace: true })}
      />
    </div>
  );
}
