/**
 * Service API GuinéeCare — client HTTP avec gestion JWT + refresh automatique.
 *
 * Stockage sécurisé via expo-secure-store (Keychain iOS / Keystore Android).
 * Refresh automatique sur 401, avec queue des requêtes pendant le refresh.
 *
 * Endpoint backend : configuré via env `EXPO_PUBLIC_API_URL` ou défaut local.
 *
 * v2.7.0 — Phase 7 améliorations :
 * - Retry automatique sur erreurs réseau / 5xx (GET uniquement, 3 essais,
 *   backoff exponentiel 1s/2s/4s) — P0-4
 * - setOnSessionLost() callback pour synchroniser AuthContext quand la
 *   session est perdue (refresh failure) — P0-5
 */
import * as SecureStore from 'expo-secure-store';
import axios, { AxiosError, AxiosInstance, InternalAxiosRequestConfig } from 'axios';
import { AuthSession, User, Patient, DashboardKPIs } from '../types';

// Endpoints supportés par l'app mobile (sous-ensemble du backend)
const API_BASE_URL =
  (process.env.EXPO_PUBLIC_API_URL as string | undefined) ||
  'http://10.0.2.2:8000/api/v1'; // 10.0.2.2 = host loopback depuis l'émulateur Android

const TOKEN_KEY = 'guineecare_session';
const FACILITY_KEY = 'guineecare_active_facility';

let session: AuthSession | null = null;
let refreshPromise: Promise<string | null> | null = null;

// v2.7.0 — Phase 7 : callback appelé quand la session est perdue (refresh fail)
type SessionLostCallback = () => void;
let onSessionLost: SessionLostCallback | null = null;

export function setOnSessionLost(cb: SessionLostCallback | null): void {
  onSessionLost = cb;
}

const api: AxiosInstance = axios.create({
  baseURL: API_BASE_URL,
  timeout: 15000,
  headers: { 'Content-Type': 'application/json' },
});

// --- Session persistence ---

export async function loadSession(): Promise<AuthSession | null> {
  try {
    const raw = await SecureStore.getItemAsync(TOKEN_KEY);
    if (!raw) return null;
    session = JSON.parse(raw) as AuthSession;
    return session;
  } catch (e) {
    console.warn('loadSession failed:', e);
    return null;
  }
}

export async function saveSession(s: AuthSession): Promise<void> {
  session = s;
  await SecureStore.setItemAsync(TOKEN_KEY, JSON.stringify(s));
}

export async function clearSession(): Promise<void> {
  session = null;
  await SecureStore.deleteItemAsync(TOKEN_KEY);
  await SecureStore.deleteItemAsync(FACILITY_KEY);
}

export function getSession(): AuthSession | null {
  return session;
}

export function getCurrentUser(): User | null {
  return session?.user ?? null;
}

// --- Active facility (for multi-tenant context) ---

export async function setActiveFacility(facilityId: string): Promise<void> {
  await SecureStore.setItemAsync(FACILITY_KEY, facilityId);
}

export async function getActiveFacility(): Promise<string | null> {
  return await SecureStore.getItemAsync(FACILITY_KEY);
}

// --- Request interceptor : inject Authorization + X-Facility-ID ---

api.interceptors.request.use(async (config: InternalAxiosRequestConfig) => {
  if (session?.access_token) {
    config.headers = config.headers || ({} as any);
    config.headers.Authorization = `Bearer ${session.access_token}`;
  }
  // Multi-tenant header (sauf SUPER_ADMIN qui voit tout)
  if (session?.user && session.user.role !== 'SUPER_ADMIN' && session.user.facility_id) {
    config.headers = config.headers || ({} as any);
    config.headers['X-Facility-ID'] = session.user.facility_id;
  }
  return config;
});

// --- Refresh token with queue ---

async function refreshAccessToken(): Promise<string | null> {
  if (!session?.refresh_token) return null;
  if (refreshPromise) return refreshPromise;

  const originalSession = session;
  refreshPromise = (async () => {
    try {
      const resp = await axios.post(`${API_BASE_URL}/auth/refresh`, {
        refresh_token: originalSession.refresh_token,
      }, { timeout: 15000 });
      if (session !== originalSession) return null;
      const newSession: AuthSession = {
        ...originalSession,
        access_token: resp.data.access_token,
        refresh_token: resp.data.refresh_token || originalSession.refresh_token,
        user: resp.data.user || originalSession.user,
      };
      await saveSession(newSession);
      return newSession.access_token;
    } catch (e) {
      if (session !== originalSession) return null;
      if (axios.isAxiosError(e) && (!e.response || e.response.status >= 500)) return null;
      console.warn('Refresh failed, clearing session');
      await clearSession();
      // v2.7.0 — Phase 7 : notifier AuthContext pour synchroniser React state
      if (onSessionLost) {
        try { onSessionLost(); } catch {}
      }
      return null;
    } finally {
      refreshPromise = null;
    }
  })();

  return refreshPromise;
}

// v2.7.0 — Phase 7 : helper pour déterminer si une erreur est retry-able
function isRetryableError(error: AxiosError): boolean {
  // Erreur réseau (pas de réponse serveur)
  if (!error.response && (error.code === 'ERR_NETWORK' || error.code === 'ECONNABORTED')) {
    return true;
  }
  // 5xx serveur
  if (error.response && error.response.status >= 500 && error.response.status < 600) {
    return true;
  }
  return false;
}

// v2.7.0 — Phase 7 : helper pour backoff exponentiel (1s, 2s, 4s)
function backoffDelay(retryCount: number): number {
  return Math.min(4000, 1000 * Math.pow(2, retryCount));
}

// --- Response interceptor : refresh on 401 + retry on network/5xx ---

api.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const originalRequest = error.config as InternalAxiosRequestConfig & {
      _retried?: boolean;
      _networkRetried?: number;
    };

    if (!originalRequest) return Promise.reject(error);
    // 1. Refresh token sur 401 (une seule fois)
    if (error.response?.status === 401 && !originalRequest._retried && session?.refresh_token) {
      originalRequest._retried = true;
      const newToken = await refreshAccessToken();
      if (newToken) {
        originalRequest.headers = originalRequest.headers || ({} as any);
        originalRequest.headers.Authorization = `Bearer ${newToken}`;
        return api(originalRequest);
      }
      // Refresh failed → session perdue, propager l'erreur
      return Promise.reject(error);
    }

    // 2. v2.7.0 — Phase 7 : retry sur erreurs réseau / 5xx (GET uniquement)
    // On ne retry que les requêtes idempotentes (GET) pour éviter les
    // doubles écritures. Max 3 essais avec backoff exponentiel.
    const method = (originalRequest.method || 'get').toLowerCase();
    if (method === 'get' && isRetryableError(error)) {
      const retryCount = originalRequest._networkRetried || 0;
      if (retryCount < 3) {
        originalRequest._networkRetried = retryCount + 1;
        const delay = backoffDelay(retryCount);
        await new Promise(resolve => setTimeout(resolve, delay));
        return api(originalRequest);
      }
    }

    return Promise.reject(error);
  }
);

// --- Auth API ---

export type MfaChallenge = { requires_2fa: true; user_id: string; challenge_token: string };

export function isMfaChallenge(value: AuthSession | MfaChallenge): value is MfaChallenge {
  return 'requires_2fa' in value && value.requires_2fa === true;
}

async function persistAuthenticatedResponse(data: any): Promise<AuthSession> {
  if (!data.access_token || !data.refresh_token || !data.user?.id) {
    throw new Error('Réponse de connexion invalide.');
  }
  const newSession: AuthSession = {
    access_token: data.access_token,
    refresh_token: data.refresh_token,
    token_type: data.token_type || 'bearer',
    user: data.user,
  };
  await saveSession(newSession);
  return newSession;
}

export async function login(email: string, password: string): Promise<AuthSession | MfaChallenge> {
  const resp = await axios.post(`${API_BASE_URL}/auth/login`, { email, password }, { timeout: 15000 });
  if (resp.data.requires_2fa === true) {
    if (!resp.data.user_id || !resp.data.challenge_token) throw new Error('Challenge MFA invalide.');
    return { requires_2fa: true, user_id: resp.data.user_id, challenge_token: resp.data.challenge_token };
  }
  return persistAuthenticatedResponse(resp.data);
}

export async function completeMfa(challenge: MfaChallenge, code: string): Promise<AuthSession> {
  const resp = await axios.post(`${API_BASE_URL}/auth/2fa/challenge`, {
    user_id: challenge.user_id, challenge_token: challenge.challenge_token, code,
  }, { timeout: 15000 });
  return persistAuthenticatedResponse(resp.data);
}

export async function logout(): Promise<void> {
  try {
    if (session?.access_token) {
      await api.post('/auth/logout', { refresh_token: session.refresh_token });
    }
  } catch (e) {
    // ignore — server-side logout may fail if token already expired
  } finally {
    await clearSession();
  }
}

export async function getProfile(): Promise<User> {
  const resp = await api.get('/auth/me');
  return resp.data;
}

// --- Patients API ---

export async function listPatients(params: {
  page?: number;
  page_size?: number;
  search?: string;
} = {}): Promise<{ data: Patient[]; total: number; page: number; total_pages: number }> {
  const resp = await api.get('/patients', { params });
  return resp.data;
}

export async function getPatient(id: string): Promise<{ data: Patient }> {
  const resp = await api.get(`/patients/${id}`);
  return resp.data;
}

export async function getPatientByQr(qrContent: string): Promise<{ data: Patient }> {
  // qrContent peut être un ID ou un patient_number (PAT-...)
  const resp = await api.get(`/patients/${qrContent}`);
  return resp.data;
}

/**
 * Crée un nouveau patient.
 *
 * Seuls first_name et last_name sont obligatoires côté backend.
 * facility_id est auto-rempli depuis l'utilisateur courant.
 * patient_number est auto-généré au format PAT-YYYYMMDDHHMMSS.
 *
 * Champs médicaux (v1.7.1) : tous ont une valeur par défaut "Non renseigné"
 * côté backend si non fournis. Le soignant peut les laisser tels quels à
 * la création et les mettre à jour ultérieurement.
 *
 * Retourne le patient créé (avec son id) pour navigation vers PatientDetail.
 */
export async function createPatient(payload: {
  first_name: string;
  last_name: string;
  date_of_birth?: string; // YYYY-MM-DD
  gender?: string; // M | F | O
  phone?: string;
  address?: string;
  national_id?: string;
  insurance_number?: string;
  emergency_contact_name?: string;
  emergency_contact_phone?: string;
  // Champs médicaux (v1.7.1) — defaults "Non renseigné" si non fournis
  blood_type?: string; // NON_RENSEIGNE | A+ | A- | B+ | B- | AB+ | AB- | O+ | O-
  allergies?: string;
  medical_history?: string;
  current_medication?: string;
  chronic_conditions?: string;
}): Promise<{ data: Patient; message: string }> {
  const resp = await api.post('/patients', payload);
  return resp.data;
}

// --- Admissions API ---

export async function listPatientAdmissions(patientId: string): Promise<{ data: any[] }> {
  const resp = await api.get('/admissions', {
    params: { patient_id: patientId, page_size: 50 },
  });
  return resp.data;
}

// --- Measurements (constantes vitales) API ---

export async function listPatientMeasurements(patientId: string): Promise<{ data: any[] }> {
  const resp = await api.get('/clinical/measurements', {
    params: { patient_id: patientId, page_size: 50 },
  });
  return resp.data;
}

export async function createMeasurement(payload: {
  patient_id: string;
  measurement_type: string;
  value: string;
  unit?: string;
}): Promise<{ data: any }> {
  const resp = await api.post('/clinical/measurements', payload);
  return resp.data;
}

// --- Lab orders / results ---

export async function listPatientLabOrders(patientId: string): Promise<{ data: any[] }> {
  const resp = await api.get('/laboratory/orders', {
    params: { patient_id: patientId, page_size: 50 },
  });
  return resp.data;
}

// --- Clinical notes (prescriptions) ---

export async function listPatientClinicalNotes(patientId: string): Promise<{ data: any[] }> {
  const resp = await api.get('/clinical/notes', {
    params: { patient_id: patientId, page_size: 50 },
  });
  return resp.data;
}

// --- Notifications ---

export async function listNotifications(params: {
  page?: number;
  page_size?: number;
  unread_only?: boolean;
} = {}): Promise<{ data: any[]; unread_count: number; total: number }> {
  const resp = await api.get('/notifications', { params });
  return resp.data;
}

export async function markNotificationRead(id: string): Promise<void> {
  await api.patch(`/notifications/${id}/read`);
}

// --- Dashboard KPIs (via /reporting/dashboard ou agrégat custom) ---

export async function getDashboardKPIs(): Promise<DashboardKPIs> {
  const count = async (path: string): Promise<number | undefined> => {
    try {
      const { data } = await api.get(path);
      return typeof data.total === 'number' && Number.isFinite(data.total) ? data.total : undefined;
    } catch { return undefined; }
  };
  const sumCounts = async (paths: string[]) => {
    const values = await Promise.all(paths.map(count));
    return values.every(v => v !== undefined) ? values.reduce<number>((sum, v) => sum + (v ?? 0), 0) : undefined;
  };
  const finance = async () => {
    try {
      const { data } = await api.get('/billing/dashboard');
      const value = data.data;
      return {
        revenue_today: Number.isFinite(value?.revenue_today) ? value.revenue_today as number : undefined,
        outstanding_balance: Number.isFinite(value?.outstanding_total) ? value.outstanding_total as number : undefined,
      };
    } catch { return {}; }
  };
  const [patients, admissions, beds, emergencies, lab, imaging, money] = await Promise.all([
    count('/patients?page_size=1'),
    count('/admissions?status=OPEN&page_size=1'),
    count('/hospitalization/beds?bed_status=OCCUPIED&page_size=1'),
    count('/emergency/queue?page_size=1'),
    sumCounts(['ORDERED', 'SAMPLE_COLLECTED', 'RESULT_ENTERED'].map(status => '/laboratory/orders?page_size=1&status=' + status)),
    count('/imaging/orders?status=PENDING&page_size=1'),
    finance(),
  ]);
  return { patients_total: patients, admissions_active: admissions, beds_occupied: beds,
    emergencies_in_progress: emergencies, pending_lab_results: lab, pending_imaging: imaging, ...money };
}

// --- Push notification registration ---

export async function registerPushToken(token: string): Promise<void> {
  try {
    await api.post('/user-profile/devices', {
      device_token: token,
      device_type: Platform.OS === 'ios' ? 'ios' : 'android',
    });
  } catch (e) {
    // Endpoint peut ne pas exister encore — silencieux en v1.7
    console.debug('Push token registration skipped:', e);
  }
}

import { Platform } from 'react-native';

// --- Export the configured axios instance for advanced use ---

export { api, API_BASE_URL };
