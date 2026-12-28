# Changelog

## v0.2.1-rc.2
- Deuxième essai de validation de la prérelease GitHub Actions.

## v0.2.1-rc.1
- Prérelease de validation du workflow GitHub Actions et de sa publication automatique.

## v0.2.0
- Lecture de `WIFI.signal` et `WIFI.ssid` avec fallback historique, signal brut sans conversion en dBm.
- Sept nouveaux capteurs par appareil : dernière lecture cloud, âge du rapport, fraîcheur, base temporelle, variations 24 h et 7 j, dernière recharge observée.
- Historique local persistant limité à neuf jours / 3 200 points par série, sans requête cloud supplémentaire.
- Séparation stricte des rapports EZVIZ datés et des observations HA sans horodatage ; aucune tendance inventée si référence manquante.
- Les entités existantes, la configuration, le SDK 2.9.1 et le polling par défaut de 60 minutes sont conservés.
- Dashboard générique mis à jour ; tests hors ligne étendus.
- Authentification et découverte de 14 entités de la v0.1.0 confirmées sur EP3x Pro + SD7 ; installation v0.2.0 et Wi-Fi réel à confirmer.

## v0.1.0
- Première intégration native HA, configuration graphique et réauthentification.
- Inventaire groupé en lecture seule, session réutilisée, fréquence réglable.
- Batterie, état de charge, source déclarée, horodatage réel, signal Wi-Fi brut et SSID.
- Détection des appareils sur batterie, dont EP3x Pro et SD7 si présents dans l'inventaire.
- Tests unitaires de parsing, distinction des valeurs inconnues et zéro réel.
- Fréquence par défaut : 60 minutes.
- Publication GitHub automatique sur tag, pré-release ou stable, avec contrôles de version et tests.
- Installation réelle sous HAOS restant à valider.
