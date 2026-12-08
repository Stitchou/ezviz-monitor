# EZVIZ Monitor v0.2.0

Intégration personnalisée Home Assistant en lecture seule pour les appareils EZVIZ sur batterie. Basée sur `pyezvizapi==2.9.1` (Apache-2.0), maintenue indépendamment. Aucun Docker, MQTT ou flux vidéo.

## Mise à jour depuis v0.1.0

Remplacer le dossier de l'intégration via HACS (ou manuellement dans `/config/custom_components/ezviz_monitor`), puis redémarrer HA. Ne pas supprimer l'intégration ni recréer le compte : domaine, config entry et identifiants uniques historiques sont conservés. L'intervalle configuré reste inchangé (60 min par défaut). Le nouvel historique local commence à la première lecture après mise à jour ; les historiques Recorder existants ne sont ni effacés ni importés automatiquement.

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

Importer le contenu du ZIP à la racine du dépôt `Stitchou/ezviz-monitor` (pas de sous-dossier englobant). Commiter sur `main`, puis pousser le tag `v0.2.0` : le workflow GitHub Actions publie automatiquement la release. Dans HACS, ajouter le dépôt comme intégration personnalisée, télécharger et redémarrer. Le dépôt doit être créé manuellement ; le workflow publie les releases après un push de tag.

### Publication automatique

Le fichier `.github/workflows/release.yml` valide le tag, la version du manifeste, les notes du changelog et les tests hors ligne avant publication. Les tags `vX.Y.Z-beta.N`, `vX.Y.Z-alpha.N` et `vX.Y.Z-rc.N` créent une pré-release (sans devenir latest) ; les tags stables `vX.Y.Z` doivent pointer vers un commit de `main`. Le manifeste doit contenir exactement la version du tag sans le `v`. Les notes de pré-release utilisent la section dédiée ou, à défaut, celle de la future stable. Aucun tag n’est créé lors d’un simple commit.

```sh
git push origin main
git tag v0.2.0
git push origin v0.2.0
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

Ces identifiants sont proposés au registre HA ; ils peuvent recevoir un suffixe en cas de collision. Les appareils sont identifiés par numéro de série dans le registre. Les capteurs sans donnée sont indisponibles. Le SD7 ne donnait pas de `reportTime` lors du premier relevé. La source déclarée n'est pas une preuve de branchement. Le Wi-Fi est conservé brut, sans conversion en dBm ; le chemin `WIFI.signal` (valeur 0–100) est lu en priorité, avec le fallback historique. Les valeurs sont des mesures cloud possiblement anciennes, pas des mesures instantanées. HA Recorder peut les historiser si non exclues ; l'heure Recorder correspond à la réception HA, pas au relevé physique.

## Nouveautés v0.2.0 : autonomie et fraîcheur

Sept nouveaux capteurs par appareil (préfixes `sensor.ezviz_ep3x_pro_` et `sensor.ezviz_sd7_`) :

| Suffixe | Signification |
|---|---|
| `last_poll` | Date de la dernière lecture cloud réussie pour l'appareil (pas la date physique de mesure) |
| `report_age` | Âge du relevé physique en heures au moment de la lecture, inconnu sans horodatage |
| `freshness` | `recent` : moins de 24 h ; `stale` : 24 h ou plus ; `undated` : date non fournie ; `invalid_time` : horodatage futur |
| `history_basis` | `device_report` : temps fourni par EZVIZ ; `cloud_observation` : heure de lecture HA ; `invalid_report` : temps futur non exploitable |
| `battery_delta_24h` | Écart en points de pourcentage sur ~24 h |
| `battery_delta_7d` | Écart en points de pourcentage sur ~7 jours |
| `last_charging` | Dernier échantillon de recharge connu dans la série temporelle actuelle (date du rapport ou, sans horodatage, date d'observation HA) |

Le calcul utilise une mesure proche de la cible (tolérance de ±2 h) et la dernière mesure valide ; pas d'interpolation, de zéro de remplacement, ni de remontée de données antérieures à la mise à jour. Pour l'EP3x Pro, une répétition du même rapport n'ajoute pas une nouvelle mesure ; les rapports de plus de 24 h ne produisent pas de tendance actuelle. Pour le SD7 sans date constructeur, les variations décrivent uniquement les valeurs observées côté HA, pas une certitude sur l'heure réelle de la décharge. Les deux bases temporelles ne sont jamais mélangées. Les changements de charge entre deux consultations peuvent passer inaperçus ; une date de charge inconnue ne veut pas dire que l'appareil n'a jamais chargé. La source déclarée n'est pas une preuve de branchement. Le champ `report_age` est recalculé seulement lors d'une lecture réussie.

Le stockage HA (`.storage/ezviz_monitor.<entry_id>.history`) conserve jusqu'à neuf jours et 3 200 échantillons par série et appareil, ainsi que la dernière charge observée dans chaque série. Aucune base MariaDB supplémentaire, aucune requête cloud additionnelle ; la sauvegarde locale est effectuée à chaque consultation réussie. La suppression explicite de l'intégration efface ce stockage local, mais pas l'historique Recorder. Les nouveaux capteurs peuvent être historisés par Recorder s'ils ne sont pas exclus. L'historique peut comporter des lacunes en cas de panne ou de perte de stockage.

Le dossier `dashboard/` contient des exemples génériques sans données privées. Les fichiers personnels DomoStitch doivent rester hors du dépôt public. L'intégration native au JS DomoStitch nécessite sa source actuelle ; cette version ne modifie pas ce JS.

## Tests et limites

```sh
python -m unittest discover -s tests -v
python -m compileall -q custom_components
```

Tests unitaires de parsing hors ligne, à partir de données minimales reconstruites des deux relevés. La v0.1.0 a été validée sur une installation EP3x Pro + SD7 (14 entités et authentification). La v0.2.0 a des tests hors ligne supplémentaires sur le signal Wi-Fi, les tendances et la persistance JSON ; son installation réelle et la persistance sous HAOS restent à valider. Le SDK 2.9.1 a été vérifié sur PyPI et dans la documentation publique ; son téléchargement depuis le miroir de développement n'a pas abouti. Le Wi-Fi, la rotation de session, MFA, la fraîcheur de l'inventaire et les identifiants exacts sont à vérifier sous HA. Les champs privés du cloud peuvent changer. Pas de contrôles, alarmes, vidéos ou historique constructeur dans cette version.

Documentation SDK : https://github.com/RenierM26/pyEzvizApi
