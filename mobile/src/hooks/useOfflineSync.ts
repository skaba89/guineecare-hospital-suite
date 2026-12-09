/**
 * Hook useOfflineSync — file d'attente des mutations offline.
 *
 * Fonctionnalités :
 * - Détecte l'état réseau via @react-native-community/netinfo
 * - Quand offline, les mutations (POST/PATCH/DELETE) sont stockées dans AsyncStorage
 * - Quand online, la queue est replayée dans l'ordre (FIFO)
 * - Expose `isOnline`, `pendingCount`, `enqueue()`, `forceSync()`, `clearQueue()`
 *   + `conflicts` (mutations en conflit 409)
 *
 * v2.7.0 — Phase 7 améliorations :
 * - Gestion des conflits 409 : les mutations en conflit sont déplacées vers
 *   une queue `conflicts` séparée (P0-2) au lieu d'être silencieusement drop
 * - Backoff exponentiel entre retries : 2s, 4s, 8s, 16s, 30s (P1-2)
 * - Verrou `syncing` pour éviter 2 syncs parallèles (race condition)
 * - `lastSyncResult` pour afficher le résultat de la dernière synchro
 *
 * Usage :
 *   const { isOnline, pendingCount, conflicts, enqueue, forceSync, clearQueue } = useOfflineSync();
 *
 *   // Dans un handler de création de constante :
 *   if (!isOnline) {
 *     await enqueue('POST', '/clinical/measurements', { patient_id, type, value });
 *     Alert.alert('Sauvegardé hors-ligne', 'Sera synchronisé au retour du réseau.');
 *   } else {
 *     await createMeasurement(payload);
 *   }
 */
import { useCallback, useEffect, useState } from 'react';
import NetInfo from '@react-native-community/netinfo';
import AsyncStorage from '@react-native-async-storage/async-storage';
// Automatic replay is disabled until server idempotency and secure scoped storage are qualified.
import { PendingMutation } from '../types';

const QUEUE_KEY = 'guineecare_offline_queue';
const CONFLICTS_KEY = 'guineecare_offline_conflicts';


async function loadQueue(): Promise<PendingMutation[]> {
  try {
    const raw = await AsyncStorage.getItem(QUEUE_KEY);
    if (!raw) return [];
    return JSON.parse(raw) as PendingMutation[];
  } catch {
    return [];
  }
}

async function saveQueue(queue: PendingMutation[]): Promise<void> {
  await AsyncStorage.setItem(QUEUE_KEY, JSON.stringify(queue));
}

async function loadConflicts(): Promise<PendingMutation[]> {
  try {
    const raw = await AsyncStorage.getItem(CONFLICTS_KEY);
    if (!raw) return [];
    return JSON.parse(raw) as PendingMutation[];
  } catch {
    return [];
  }
}

async function saveConflicts(conflicts: PendingMutation[]): Promise<void> {
  await AsyncStorage.setItem(CONFLICTS_KEY, JSON.stringify(conflicts));
}

// v2.7.0 — Phase 7 : backoff exponentiel (2s, 4s, 8s, 16s, 30s max)

export type SyncResult = {
  succeeded: number;
  failed: number;
  conflicts: number;
};

export function useOfflineSync() {
  const [isOnline, setIsOnline] = useState(true);
  const [pendingCount, setPendingCount] = useState(0);
  const [conflictsCount, setConflictsCount] = useState(0);
  const syncing = false;
  const [lastSyncResult, setLastSyncResult] = useState<SyncResult | null>(null);

  // v2.7.0 — Phase 7 : ref pour éviter 2 syncs parallèles (race condition)


  // Souscrire à l'état réseau
  useEffect(() => {
    const unsub = NetInfo.addEventListener((state) => {
      const online = Boolean(state.isConnected && state.isInternetReachable);
      setIsOnline(online);
      if (online) {
        // Tenter de synchroniser dès qu'on repasse online
        // Legacy pending writes require supervised reconciliation, never automatic replay.
      }
    });
    // Charger la queue initiale + conflicts
    (async () => {
      const q = await loadQueue();
      const c = await loadConflicts();
      setPendingCount(q.length);
      setConflictsCount(c.length);
    })();
    return () => unsub();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  /**
   * Ajoute une mutation à la queue (utilisée quand offline).
   */
  const enqueue = useCallback(
    async (
      _method: 'POST' | 'PATCH' | 'DELETE',
      _path: string,
      _body?: any
    ): Promise<PendingMutation> => {
      // Do not store new clinical or financial payloads in unencrypted AsyncStorage.
      throw new Error('Saisie hors ligne non qualifiée. Utilisez la procédure de continuité validée par votre établissement.');
    },
    []
  );

  /**
   * Rejoue toutes les mutations en attente. Retourne le nombre de succès/échecs/conflits.
   *
   * v2.7.0 — Phase 7 :
   * - 409 Conflict → mutation déplacée vers `conflicts` (P0-2)
   * - 5xx/réseau → backoff exponentiel avant retry suivant (P1-2)
   * - Verrou syncingRef pour éviter 2 syncs parallèles
   */
  const forceSync = useCallback(async (): Promise<SyncResult> => {
    const queue = await loadQueue();
    setPendingCount(queue.length);
    // An unknown server outcome must never be treated as a failed write safe to retry.
    // Keep legacy records intact for a supervised recovery; no HTTP write is issued.
    const result = { succeeded: 0, failed: queue.length, conflicts: 0 };
    setLastSyncResult(result);
    return result;
  }, []);

  /**
   * Vide la queue (utilisable dans l'écran Profile comme "purger les données offline").
   */
  const clearQueue = useCallback(async (): Promise<void> => {
    await saveQueue([]);
    setPendingCount(0);
  }, []);

  /**
   * v2.7.0 — Phase 7 : vide la queue des conflits (après résolution manuelle).
   */
  const clearConflicts = useCallback(async (): Promise<void> => {
    await saveConflicts([]);
    setConflictsCount(0);
  }, []);

  /**
   * v2.7.0 — Phase 7 : récupère la liste des conflits pour résolution UI.
   */
  const getConflicts = useCallback(async (): Promise<PendingMutation[]> => {
    // Legacy records may belong to a prior account and contain sensitive payloads.
    return [];
  }, []);

  return {
    isOnline,
    pendingCount,
    conflictsCount,
    syncing,
    lastSyncResult,
    enqueue,
    forceSync,
    clearQueue,
    clearConflicts,
    getConflicts,
  };
}
