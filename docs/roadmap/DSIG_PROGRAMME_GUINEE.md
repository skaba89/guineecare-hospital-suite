# GuinéeCare Hospital Suite — Programme Guinée de DSIG Consulting

GuinéeCare est conçu et développé par DSIG Consulting, DataSphere Innovation Guinée, pour les établissements de santé guinéens. L’offre associe le logiciel, la mise en service, la formation et le support local. Sa première référence commerciale doit être un établissement pilote capable de mesurer les résultats sur ses propres parcours.

## Offre pilote

Proposer à un établissement volontaire un périmètre comprenant l’identification du patient, l’admission, la consultation, le laboratoire, la pharmacie et la facturation. Désigner un référent par service, fixer les indicateurs avant le démarrage et convenir des engagements de support ainsi que des modalités de restitution des données.

| Offre | Périmètre | Modèle proposé |
| --- | --- | --- |
| Pilote établissement | Configuration, reprise initiale sur un périmètre convenu, formation, recette et assistance | Forfait de mise en service et abonnement de support. Devis en GNF après cadrage |
| Suite hospitalière | Extension aux urgences, à la maternité, à l’hospitalisation et aux autres services qualifiés | Abonnement par établissement avec modules et engagements de service explicites |
| Réseau hospitalier | Gouvernance des établissements, reporting agrégé et intégrations institutionnelles validées | Convention de déploiement par vagues, support et exploitation contractualisés |

Les coûts d’hébergement, d’équipement et de connectivité sont à chiffrer avec le site pilote. Les indicateurs incluent le temps d’enregistrement, les délais de mise à disposition des résultats, les écarts de stock, le rapprochement de caisse et la disponibilité pendant les heures de service.

## Conditions de passage à l’échelle

| Étape | Preuve attendue pour décider du passage |
| --- | --- |
| Qualification technique | Isolation PostgreSQL sur deux hôpitaux fictifs avec le rôle API du déploiement. Restauration isolée, RPO et RTO mesurés. Test de charge avec PostgreSQL et réseau dégradé |
| Premier pilote | Recette signée par les référents métier, règles d’accès et de traitement des données validées, exercice de continuité et support opérationnel |
| Offre commerciale reproductible | Mesures du pilote, procédures de mise en service, tarif et engagements de support, mécanisme de sortie et restitution des données |
| Extension régionale | Qualification sur un second site au profil différent, formation locale, procédure de mise à jour et de retour arrière répétable |
| Déploiement national | Gouvernance institutionnelle approuvée, capacité et reprise démontrées à l’échelle cible, profils d’interopérabilité et reporting DHIS2 validés avec les partenaires concernés |

La recette doit couvrir les coupures réseau et électriques, les postes partagés et une procédure de continuité papier avec réconciliation. Pour la gouvernance nationale, cadrer avec les parties prenantes la gestion des identités patients, les nomenclatures, la séparation entre reporting agrégé et dossier clinique, et les responsabilités de chaque établissement.

## Premier chantier technique

Le déploiement Compose de l’API utilise le rôle dédié `guineecare_app`. Définir `APP_DB_PASSWORD` dans le fichier de production et lancer le déploiement via `scripts/deploy.sh`, qui applique les migrations et provisionne le rôle, y compris sur une base existante. Le même SQL est utilisé en CI. Les services de maintenance et Render doivent faire l’objet d’une qualification distincte des rôles et privilèges avant la mise en service.
