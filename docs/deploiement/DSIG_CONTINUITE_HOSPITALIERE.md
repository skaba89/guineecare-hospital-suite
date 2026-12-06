# GuinéeCare — Continuité hospitalière et exercice de reprise

Statut : procédure candidate à valider avec les référents cliniques, DSI et responsables des données. Aucun exercice réel n'est attesté par ce document.

## Déclenchement
Le responsable de service confirme l'indisponibilité et ouvre un incident horodaté. En cas de coupure électrique ou réseau, basculer sur les procédures papier approuvées par l'établissement sans retarder les soins urgents. Ne jamais considérer un écran obsolète comme une source fiable de prescriptions ou de résultats.

## Continuité et réconciliation
- Identifier chaque événement papier par un identifiant local unique, établissement, auteur, date et heure. Conserver les documents en lieu sécurisé.
- Vérifier l'identité patient selon le protocole local; ne pas créer un nouveau dossier automatiquement en cas de doute.
- Après rétablissement, vérifier santé API, base, accès par rôle, horloge et intégrité des données.
- Un référent habilité saisit les événements manquants; un second contrôle les prescriptions, dispensations, résultats et paiements sensibles. Comparer les identifiants avant saisie; ne pas rejouer en masse les requêtes ambiguës.
- Tenir un registre des doublons, conflits et anomalies jusqu'à résolution; ne pas écraser automatiquement une information clinique.
- Clôturer après validation par les responsables métier et exploitation. Éviter les données médicales dans les journaux techniques et preuves CI.

## Exercice sur environnement REC isolé
Utiliser exclusivement des patients fictifs et une sauvegarde vérifiée. Aucune interruption de production.
 
| Cas | Simulation | Critère d'acceptation |
|---|---|---|
| C01 | Perte réseau pendant consultation | Continuité papier, reprise contrôlée, aucun doublon |
| C02 | Réponse perdue après écriture | Recherche de l'opération existante avant nouvelle saisie |
| C03 | Coupure électrique simulée | Redémarrage isolé et contrôle des données |
| C04 | Restauration séparée | Révision, données, permissions et RLS vérifiés |
| C05 | Reconnexion d'un autre établissement | Aucun accès inter-tenant |
| C06 | Réconciliation laboratoire/pharmacie/caisse | Contrôle indépendant et aucun écart non résolu |

Mesurer l'heure de la dernière donnée récupérable et le délai jusqu'à la reprise métier validée. Cibles provisoires à approuver avec le pilote : RPO 15 minutes et RTO 60 minutes. Ne pas les présenter comme des engagements acquis.

## Gate
NO-GO si un cas échoue, si une donnée réelle est exposée, si une opération sensible reste ambiguë, ou si les responsables métier n'ont pas signé la recette. Enregistrer résultats, durées, preuves non sensibles, actions correctives et décision. Aucun basculement automatique en production.
