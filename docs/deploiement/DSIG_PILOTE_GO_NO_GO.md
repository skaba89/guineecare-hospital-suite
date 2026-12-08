# GuinéeCare — qualification du pilote hospitalier
Document candidat DSIG. Aucun établissement réel n'est engagé par ce document.
Toutes les simulations utilisent des données fictives et un environnement REC isolé.

## Matrice de qualification obligatoire
| ID | Parcours | Critère d'acceptation provisoire | Preuve attendue | Responsable de validation | État |
|---|---|---|---|---|---|
| P01 | Identification, admission, consultation, laboratoire, pharmacie, facture, sortie | Parcours complet sans erreur ni incohérence | Rapport E2E et contrôle DB | Référent clinique | À exécuter |
| P02 | Isolation de deux établissements | Zéro accès non autorisé avec rôle applicatif PostgreSQL | Tests RLS et RBAC | RSSI | À exécuter |
| P03 | MFA web et mobile | Refus challenge expiré, rejoué ou sans premier facteur; connexion valide sur Android et iOS | Rapport API et appareil | RSSI | À exécuter |
| P04 | Encaissements | Aucun double paiement ni surpaiement non autorisé; rapprochement à zéro écart | Journal transactionnel synthétique | Responsable caisse | À exécuter |
| P05 | Dispensation concurrente | Stock jamais négatif, aucun mouvement inter-établissements | Test PostgreSQL concurrent | Pharmacien | À exécuter |
| P06 | Coupure réseau avant/après écriture | Aucune double écriture; identification des résultats inconnus | Rapport reprise et contrôle des identifiants | Référent clinique et DSI | À exécuter |
| P07 | Restauration isolée | RPO <= 15 min et RTO <= 60 min, objectifs provisoires à approuver | Horodatages, empreintes, contrôles métier | DSI | À exécuter |
| P08 | Charge HTTP PostgreSQL | 50 utilisateurs simultanés pendant 15 min, p95 <= 2 s, aucune erreur fonctionnelle | Rapport Locust et métriques DB | DSI | À exécuter |
| P09 | Redis indisponible | Readiness 503 et alerte; reprise contrôlée sans perte clinique | Rapport incident | Exploitant | À exécuter |
| P10 | Ergonomie et formation | Personnel formé aux tâches critiques, aucun incident bloquant | Grille UAT signée | Direction hospitalière | À exécuter |
| P11 | Confidentialité | Analyse des traitements, habilitations, conservation et procédure d'incident approuvées | Dossier DPO et validation juridique locale | DPO | À exécuter |
| P12 | Interopérabilité | Échange FHIR/DHIS2 avec données fictives et mapping approuvé | Rapport de réception | Référent SI | À exécuter |

## Dossier de preuves
Enregistrer SHA exact, images par digest, version des migrations, date UTC, environnement,
jeu de données synthétique, commande, code retour, rapport brut, écart et décision du valideur.
Un résultat absent est NON TESTÉ et ne vaut jamais PASS.
Ne jamais inclure de secret ni de données médicales réelles dans les artefacts CI.

## Décision de mise en service
NO-GO si un contrôle de sécurité, intégrité, continuité ou parcours clinique est non testé,
en échec ou sans approbation. Aucun GO automatique à partir d'un score de maturité.
Les seuils sont des propositions, non des engagements contractuels.
Préparer le retour arrière, le registre d'incidents, les contacts de garde et la
procédure papier avant la mise en service. Voir DSIG_CONTINUITE_HOSPITALIERE.md.

Signatures attendues : direction de l'établissement, responsable clinique,
responsable pharmacie, caisse, DSI, RSSI/DPO et responsable DSIG.
Le déploiement sur données réelles nécessite une autorisation distincte.
