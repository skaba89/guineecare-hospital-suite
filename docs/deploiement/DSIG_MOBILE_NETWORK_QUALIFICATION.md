# Mobile — qualification des interruptions réseau

Scénarios à exécuter sur Android et iOS, avec comptes et données fictifs.
- GET hors connexion : erreur visible, aucun zéro de substitution, rétablissement après reconnexion.
- Refresh sans réponse ou HTTP 503 : conserver la session locale, ne pas autoriser de nouvelle action protégée sans réponse serveur.
- Refresh HTTP 401 : invalider la session et afficher la connexion.
- Déconnexion pendant refresh : une réponse tardive ne doit pas restaurer l'ancienne session.
- Changement de compte pendant refresh : aucun jeton ni dossier du compte précédent ne doit être restauré.
- POST sans réponse : résultat inconnu, réconciliation avant nouvelle tentative; aucune relance automatique réseau.
- MFA expiré ou interruption : nouvelle connexion requise si le serveur refuse le challenge.

Consigner version, SHA, appareil, état réseau, codes HTTP, résultat UI et preuve de l'état serveur.
Ne pas exporter de jetons, secrets ni données de santé. Tous les scénarios restent à exécuter.
Ce lot ne constitue pas une qualification offline-first ni une preuve d'idempotence serveur.
