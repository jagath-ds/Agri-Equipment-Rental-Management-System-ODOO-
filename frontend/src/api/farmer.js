// API helper functions for Farmer screens (fields, bookings, slots, notifications, bills).
import { API_PATHS } from './config';
import { apiRequest } from './client';

/** Lists villages (with backend bigha_to_acre metadata). */
export function fetchVillages() {
  return apiRequest(API_PATHS.villages);
}

/** Lists available machine types and their standard rates. */
export function fetchMachineTypes() {
  return apiRequest(API_PATHS.machineTypes);
}

/** Lists fields scoped by the caller's DB permissions (own for farmer, all for staff). */
export function fetchFields() {
  return apiRequest(API_PATHS.fields);
}

/** Creates a field; backend converts bigha -> acres when unit is 'bigha'. */
export function createField(payload) {
  return apiRequest(API_PATHS.fields, { method: 'POST', body: payload });
}

/** Updates an existing saved field. */
export function updateField(id, payload) {
  return apiRequest(`${API_PATHS.fields}/${id}`, { method: 'PATCH', body: payload });
}

/** Deletes a saved field. */
export function deleteField(id) {
  return apiRequest(`${API_PATHS.fields}/${id}`, { method: 'DELETE' });
}

export function fetchFreeTimes(params) {
  return apiRequest(API_PATHS.availability, { params });
}

export function checkTime(params) {
  return apiRequest(`${API_PATHS.availability}/check`, { params });
}

export function moveBooking(id) {
  return apiRequest(`${API_PATHS.bookings}/${id}/move`, { method: 'PATCH' });
}

/** Lists bookings scoped by DB permissions (own for farmer, all for staff/owner). */
export function fetchBookings() {
  return apiRequest(API_PATHS.bookings);
}

/** Fetches a single booking by ID (returns 404 if outside the user's "own" scope). */
export function fetchBookingById(id) {
  return apiRequest(`${API_PATHS.bookings}/${id}`);
}

/** Creates a booking; throws ApiError(409) with suggestedSlot if already taken. */
export function createBooking(payload) {
  return apiRequest(API_PATHS.bookings, { method: 'POST', body: payload });
}

/** Reschedules an existing booking to a new slot; throws ApiError(409) on conflict. */
export function rescheduleBooking(id, payload) {
  return apiRequest(`${API_PATHS.bookings}/${id}/reschedule`, { method: 'PATCH', body: payload });
}

/** Cancels an upcoming booking. */
export function cancelBooking(id) {
  return apiRequest(`${API_PATHS.bookings}/${id}/cancel`, { method: 'PATCH' });
}

export function fetchJobPhoto(id) {
  return apiRequest(`${API_PATHS.bookings}/${id}/photo`, { asBlob: true });
}

/** Lists notifications scoped to the current user (Hindi + English). */
export function fetchNotifications() {
  return apiRequest(API_PATHS.notifications);
}

/** Marks a notification as read. */
export function markNotificationRead(id) {
  return apiRequest(`${API_PATHS.notifications}/${id}/read`, { method: 'PATCH' });
}

/** Submits a farmer's Keep / Reschedule / Cancel response to a rain/conflict/repair alert. */
export function respondToNotification(id, response) {
  return apiRequest(`${API_PATHS.notifications}/${id}/respond`, {
    method: 'PATCH',
    body: { response },
  });
}

/** Lists bills and backend-calculated summary ({ summary: { total_due, total_paid, count }, items }). */
export function fetchBills() {
  return apiRequest(API_PATHS.bills);
}
