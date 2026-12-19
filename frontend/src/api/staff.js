// API helper functions for Staff screens (callbacks, farmers, schedule, rain alert, messaging, machines, tools, billing desk).
import { API_PATHS } from './config';
import { apiRequest } from './client';

/** Lists callbacks (pass ?status=open|closed|all). Open list is sorted oldest first. */
export function fetchCallbacks(params) {
  return apiRequest(API_PATHS.callbacks, { params });
}

/** Logs a new missed call or inbound phone call. */
export function createCallback(payload) {
  return apiRequest(API_PATHS.callbacks, { method: 'POST', body: payload });
}

/** Updates a callback: action is 'close' (no booking needed) or 'not_reachable' (increments tries). */
export function updateCallbackAction(id, action) {
  return apiRequest(`${API_PATHS.callbacks}/${id}/${action}`, { method: 'POST' });
}

/** Lists farmers (searchable by phone or name). */
export function fetchFarmers(params) {
  return apiRequest(API_PATHS.farmers, { params });
}

/** Quick-creates a farmer account with default PIN and optional first field (30-second desk flow). */
export function createFarmerQuick(payload) {
  return apiRequest(API_PATHS.farmers, { method: 'POST', body: payload });
}

/** Lists all machines with engine hours, service due status, and current state. */
export function fetchMachines() {
  return apiRequest(API_PATHS.machines);
}

/** Updates a machine's status (e.g. mark service done or repair done). */
export function updateMachine(id, payload) {
  return apiRequest(`${API_PATHS.machines}/${id}`, { method: 'PATCH', body: payload });
}

/** Lists operators with their on_leave flag for desk leave toggles. */
export function fetchOperators() {
  return apiRequest(`${API_PATHS.users}/operators`);
}

/** Toggles an operator's on_leave status. */
export function toggleOperatorLeave(id, onLeave) {
  return apiRequest(`${API_PATHS.users}/${id}/leave`, {
    method: 'PATCH',
    body: { on_leave: Boolean(onLeave) },
  });
}

/** Lists machine repairs and maintenance logs. */
export function fetchRepairs() {
  return apiRequest(API_PATHS.repairs);
}

/** Logs a breakdown or service repair (sets machine status to in_repair). */
export function createRepair(payload) {
  return apiRequest(API_PATHS.repairs, { method: 'POST', body: payload });
}

/** Marks an open repair done and returns machine to available. */
export function completeRepair(id, payload = {}) {
  return apiRequest(`${API_PATHS.repairs}/${id}/done`, { method: 'POST', body: payload });
}

/** Lists small tools and active/returned tool rentals. */
export function fetchToolsCounter() {
  return apiRequest(API_PATHS.tools);
}

/** Checks out a small tool with ₹1,000 deposit. */
export function checkoutTool(payload) {
  return apiRequest(`${API_PATHS.tools}/checkout`, { method: 'POST', body: payload });
}

/** Checks in a small tool with condition_in and damage_fee; returns API settlement. */
export function checkinTool(rentalId, payload) {
  return apiRequest(`${API_PATHS.tools}/rentals/${rentalId}/checkin`, { method: 'POST', body: payload });
}

/** Records a full or part payment (cash or upi) against a bill. */
export function recordPayment(payload) {
  return apiRequest(API_PATHS.payments, { method: 'POST', body: payload });
}

/** Sends payment reminder notifications to farmers with unpaid bills. */
export function sendPaymentReminders() {
  return apiRequest(`${API_PATHS.bills}/remind`, { method: 'POST' });
}

/** Sends a targeted in-app notification + sms_messages entry. */
export function sendTargetedMessage(payload) {
  return apiRequest(API_PATHS.sendMessage, { method: 'POST', body: payload });
}

/** Sends a rain alert for selected villages and date, creating Keep/Reschedule/Cancel prompts. */
export function sendRainAlert(payload) {
  return apiRequest(API_PATHS.rainAlert, { method: 'POST', body: payload });
}

/** Fetches the SMS log (sms_messages) for staff/admin visibility. */
export function fetchSmsMessages(params) {
  return apiRequest(API_PATHS.smsMessages, { params });
}
