// Auth and /api/me helper functions for phone + password login.
import { API_PATHS } from './config';
import { apiRequest } from './client';

/** Fetches { user, role, permissions } for the signed-in user. */
export function fetchMe() {
  return apiRequest(API_PATHS.me, { method: 'GET' });
}

/** Authenticates any role using phone number and password. */
export function loginWithPhonePassword({ phone, password }) {
  return apiRequest(API_PATHS.auth.login, {
    method: 'POST',
    body: { phone, password },
    skipAuthRedirect: true,
  });
}

/** Calls the logout endpoint (best effort). */
export function logoutApi() {
  return apiRequest(API_PATHS.auth.logout, {
    method: 'POST',
    skipAuthRedirect: true,
  });
}

/** Returns seeded users for the dev-only login picker. */
export function fetchDevUsers() {
  return apiRequest(API_PATHS.auth.devUsers, {
    method: 'GET',
    skipAuthRedirect: true,
  });
}
