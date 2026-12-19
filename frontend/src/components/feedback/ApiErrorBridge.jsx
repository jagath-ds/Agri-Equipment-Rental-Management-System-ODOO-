import { useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { useQueryClient } from '@tanstack/react-query';
import { registerApiErrorHandlers, setToken } from '@/api/client';
import { ME_QUERY_KEY } from '@/hooks/useMe';
import { useToast } from '@/hooks/useToast';
import { useI18n } from '@/i18n';

// Bridges api/client.js global 401 and 403 errors to login redirect, toast, and /api/me refresh.
export function ApiErrorBridge() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { pushToast } = useToast();
  const { t } = useI18n();
  const redirectingRef = useRef(false);

  useEffect(() => {
    registerApiErrorHandlers({
      onUnauthorized: () => {
        if (redirectingRef.current) return;
        redirectingRef.current = true;
        setToken(null);
        queryClient.clear();
        pushToast({ variant: 'warning', title: t('errors.401') });
        navigate('/login', { replace: true });
        window.setTimeout(() => {
          redirectingRef.current = false;
        }, 1000);
      },
      onForbidden: (err) => {
        pushToast({
          variant: 'error',
          title: t('errors.403Title'),
          description: err.message || t('errors.403Default'),
        });
        // Refresh /api/me so newly revoked controls disappear automatically
        queryClient.invalidateQueries({ queryKey: ME_QUERY_KEY });
      },
    });
    return () => registerApiErrorHandlers({});
  }, [navigate, queryClient, pushToast, t]);

  return null;
}
