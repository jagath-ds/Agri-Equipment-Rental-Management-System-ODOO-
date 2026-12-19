// API helper functions for Owner reports/finances and Admin users/permissions/logs/status.
import { API_PATHS } from './config';
import { apiRequest } from './client';

/** Fetches Owner dashboard report bundle for a period ('today' | 'week' | 'season'). */
export function fetchOwnerReport(period = 'season') {
  return apiRequest(API_PATHS.reports, { params: { period } });
}

/** Lists Loans/EMIs and 40% harvester subsidy claims. */
export function fetchFinances() {
  return apiRequest(API_PATHS.finances);
}

/** Updates a finance item status ('pending' | 'paid' | 'received'). */
export function updateFinanceStatus(id, status) {
  return apiRequest(`${API_PATHS.finances}/${id}`, {
    method: 'PATCH',
    body: { status },
  });
}

/** Lists all users (Admin only). */
export function fetchUsers() {
  return apiRequest(API_PATHS.users);
}

/** Creates a new user account with a role assignment. */
export function createUser(payload) {
  return apiRequest(API_PATHS.users, { method: 'POST', body: payload });
}

/** Updates a user's role or active status. */
export function updateUser(id, payload) {
  return apiRequest(`${API_PATHS.users}/${id}`, { method: 'PATCH', body: payload });
}

/** Resets a user's password or PIN (Admin only). */
export function resetUserPassword(id, password) {
  return apiRequest(`${API_PATHS.users}/${id}/reset-password`, {
    method: 'POST',
    body: { password },
  });
}

/** Fetches the full roles x modules permissions matrix from the DB. */
export function fetchPermissionsMatrix() {
  return apiRequest(API_PATHS.permissions);
}

/** Saves updated permissions for a role; takes effect immediately on next /api/me. */
export function saveRolePermissions(roleName, permissions) {
  return apiRequest(`${API_PATHS.permissions}/${roleName}`, {
    method: 'PUT',
    body: { permissions },
  });
}

/** Fetches system audit logs (who changed what and when). */
export function fetchAuditLogs() {
  return apiRequest(API_PATHS.auditLogs);
}

/** Fetches system health & counts card data. */
export function fetchSystemStatus() {
  return apiRequest(API_PATHS.systemStatus);
}
