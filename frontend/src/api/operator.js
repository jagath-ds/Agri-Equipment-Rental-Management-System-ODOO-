// API helper functions for Operator phone screens (day plan, job lifecycle, diesel, breakdown).
import { API_PATHS } from './config';
import { apiRequest } from './client';

/** Lists today's assigned jobs for the signed-in operator (scoped to own rows). */
export function fetchOperatorJobs() {
  return apiRequest(API_PATHS.jobs);
}

/** Fetches a single assigned job by ID (returns 404 if outside own scope). */
export function fetchOperatorJobById(id) {
  return apiRequest(`${API_PATHS.jobs}/${id}`);
}

/** Starts a job with the starting hour meter reading. */
export function startJob(id, payload) {
  return apiRequest(`${API_PATHS.jobs}/${id}/start`, { method: 'POST', body: payload });
}

/** Pauses a running job (reason: 'stuck' | 'breakdown'). */
export function pauseJob(id, payload) {
  return apiRequest(`${API_PATHS.jobs}/${id}/pause`, { method: 'POST', body: payload });
}

/** Resumes a paused job. */
export function resumeJob(id, payload) {
  return apiRequest(`${API_PATHS.jobs}/${id}/resume`, { method: 'POST', body: payload });
}

export function uploadJobPhoto(id, file) {
  return apiRequest(`${API_PATHS.jobs}/${id}/photo`, { method: 'POST', body: file });
}

/** Ends a job with end hour meter, acres covered, and farmer's 4-digit job code. */
export function endJob(id, payload) {
  return apiRequest(`${API_PATHS.jobs}/${id}/end`, { method: 'POST', body: payload });
}

/** Lists diesel entries (scoped by permissions). */
export function fetchDieselEntries() {
  return apiRequest(API_PATHS.diesel);
}

/** Records a diesel fill (litres + cost) against a machine and optional active booking. */
export function createDieselEntry(payload) {
  return apiRequest(API_PATHS.diesel, { method: 'POST', body: payload });
}

/** Reports a machine breakdown (marks machine in_repair and alerts staff & owner). */
export function reportBreakdown(payload) {
  return apiRequest(API_PATHS.repairs, { method: 'POST', body: payload });
}
