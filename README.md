# HouseFlow-HACS

Intégration Home Assistant pour [HouseFlow](https://houseflow.cloud), installable via HACS.

Cette première version connecte Home Assistant à l'API HouseFlow. Elle ne crée pas encore d'entités (capteurs, calendrier) : elles arrivent dans les versions suivantes.

## Prérequis

- Home Assistant 2026.10.0 ou plus récent.
- [HACS](https://hacs.xyz) installé.
- Un compte HouseFlow.

## Installation (dépôt personnalisé HACS)

1. Dans HACS, ouvrez le menu (trois points) puis « Dépôts personnalisés ».
2. Ajoutez `https://github.com/BarbeRouss/HouseFlow-HACS` avec la catégorie « Intégration ».
3. Recherchez « HouseFlow » dans HACS, téléchargez-la, puis redémarrez Home Assistant.
4. Dans « Paramètres » > « Appareils et services » > « Ajouter une intégration », choisissez « HouseFlow ».

## Créer la clé API

1. Dans HouseFlow, ouvrez les paramètres et la section des clés API.
2. Créez une clé. La portée `ReadOnly` suffit pour cette version ; `ReadWrite` sera utile pour enregistrer des interventions plus tard.
3. Copiez la clé : elle n'est affichée qu'à la création.

## Configuration

Le formulaire demande :

- **URL de l'API** : `https://api.houseflow.cloud` par défaut (changez-la pour une instance auto-hébergée ; un éventuel `/api/v1` final est ignoré).
- **Clé API** : la clé créée ci-dessus. Elle est stockée dans Home Assistant et n'apparaît jamais dans les logs.

Si la clé est révoquée, supprimez l'entrée puis recréez-la.

## Licence

MIT, voir [LICENSE](LICENSE).
