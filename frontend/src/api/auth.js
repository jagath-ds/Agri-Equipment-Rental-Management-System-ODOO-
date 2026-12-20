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

/** Fetches minimal public village list for farmer self-registration. */
export function fetchPublicVillages() {
  return apiRequest(API_PATHS.auth.villages, { method: 'GET', skipAuthRedirect: true });
}

/** Registers a new farmer account and returns { access_token, user, role }. */
export function registerFarmer(payload) {
  return apiRequest(API_PATHS.auth.register, {
    method: 'POST',
    body: payload,
    skipAuthRedirect: true,
  });
}
