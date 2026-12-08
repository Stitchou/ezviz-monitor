# EZVIZ Monitor v0.1.0

Intégration personnalisée Home Assistant en lecture seule pour les appareils EZVIZ sur batterie. Basée sur `pyezvizapi==2.9.1` (Apache-2.0), maintenue indépendamment. Aucun Docker, MQTT ou flux vidéo.

## Installation manuelle avant publication GitHub

1. Décompresser le ZIP. Copier le dossier `custom_components/ezviz_monitor` dans `/config/custom_components/` de Home Assistant. Le fichier final doit être `/config/custom_components/ezviz_monitor/manifest.json`.
2. Redémarrer Home Assistant. Paramètres → Appareils et services → Ajouter une intégration → **EZVIZ Monitor**.
3. Entrer le compte européen EZVIZ dans HA et, si demandé, le code reçu par e-mail. Les données de session sensibles sont conservées dans le stockage interne des config entries de HA. Ne jamais partager ce stockage ni le mettre sur GitHub.
4. Ne pas faire tourner Cloud Plus simultanément : risque de double polling et de conflit de dépendance. Si une autre intégration utilise une version incompatible de `pyezvizapi`, traiter ce conflit avant de poursuivre.
5. Vérifier les entités dans Outils de développement → Modèle :

```jinja
{% for e in integration_entities('ezviz_monitor') | sort %}
{{ e }} = {{ states(e) }}
{% endfor %}
```

## Publication et installation HACS

Importer le contenu du ZIP à la racine du dépôt `Stitchou/ezviz-monitor` (pas de sous-dossier englobant). Commiter sur `main`, puis pousser le tag `v0.1.0` : le workflow GitHub Actions publie automatiquement la release. Dans HACS, ajouter le dépôt comme intégration personnalisée, télécharger et redémarrer. Le dépôt doit être créé manuellement ; le workflow publie les releases après un push de tag.

### Publication automatique

Le fichier `.github/workflows/release.yml` valide le tag, la version du manifeste, les notes du changelog et les tests hors ligne avant publication. Les tags `vX.Y.Z-beta.N`, `vX.Y.Z-alpha.N` et `vX.Y.Z-rc.N` créent une pré-release (sans devenir latest) ; les tags stables `vX.Y.Z` doivent pointer vers un commit de `main`. Le manifeste doit contenir exactement la version du tag sans le `v`. Les notes de pré-release utilisent la section dédiée ou, à défaut, celle de la future stable. Aucun tag n’est créé lors d’un simple commit.

```sh
git push origin main
git tag v0.1.0
git push origin v0.1.0
```

Les workflows doivent être activés dans GitHub. Les releases existantes ne sont pas modifiées par une relance. HACS utilise l’archive source GitHub du tag (pas d’asset ZIP spécifique requis).

## Fonctionnement

Une lecture groupée de l'inventaire cloud toutes les 60 minutes (paramètre modifiable de 5 à 1440 minutes), session réutilisée et jeton actualisé conservé. Pas d'appel volontaire au direct vidéo, ni commande de réveil, ni modification de configuration. L'absence réelle de réveil reste à vérifier sur matériel.

Pour les appareils nommés `Visio entrée` et `SD7` :

| Entité | EP3x Pro | SD7 |
|---|---|---|
| Batterie (%) | `sensor.ezviz_ep3x_pro_battery` | `sensor.ezviz_sd7_battery` |
| Recharge (booléen) | `binary_sensor.ezviz_ep3x_pro_charging` | `binary_sensor.ezviz_sd7_charging` |
| État de charge | `sensor.ezviz_ep3x_pro_charge_state` | `sensor.ezviz_sd7_charge_state` |
| Source déclarée | `sensor.ezviz_ep3x_pro_source` | `sensor.ezviz_sd7_source` |
| Dernier relevé réel | `sensor.ezviz_ep3x_pro_report_time` | `sensor.ezviz_sd7_report_time` |
| Wi-Fi brut | `sensor.ezviz_ep3x_pro_wifi_signal` | `sensor.ezviz_sd7_wifi_signal` |
| SSID | `sensor.ezviz_ep3x_pro_wifi_ssid` | `sensor.ezviz_sd7_wifi_ssid` |

Ces identifiants sont proposés au registre HA ; ils peuvent recevoir un suffixe en cas de collision. Les appareils sont identifiés par numéro de série dans le registre. Les capteurs sans donnée sont indisponibles. Le SD7 ne donnait pas de `reportTime` lors du premier relevé. La source déclarée n'est pas une preuve de branchement. Le Wi-Fi est conservé brut, sans supposer son unité. Les valeurs sont des mesures cloud possiblement anciennes, pas des mesures instantanées. HA Recorder peut les historiser si non exclues ; l'heure Recorder correspond à la réception HA, pas au relevé physique.

## Tests et limites

```sh
python -m unittest discover -s tests -v
python -m compileall -q custom_components
```

Tests unitaires de parsing hors ligne, à partir de données minimales reconstruites des deux relevés. Pas de test d'intégration sous HAOS ni de connexion réelle effectué dans l'environnement de développement. Le SDK 2.9.1 a été vérifié sur PyPI et dans la documentation publique ; son téléchargement depuis le miroir de développement n'a pas abouti. Le Wi-Fi, la rotation de session, MFA, la fraîcheur de l'inventaire et les identifiants exacts sont à vérifier sous HA. Les champs privés du cloud peuvent changer. Pas de contrôles, alarmes, vidéos ou historique constructeur dans cette version.

Documentation SDK : https://github.com/RenierM26/pyEzvizApi
