# CLAUDE.md - HouseFlow-HACS

Intégration Home Assistant (HACS) pour HouseFlow. Le circuit des agents (états, labels, `hf-state`, revue, merge) est décrit dans `BarbeRouss/HouseFlow` (`CLAUDE.md`, `docs/architecture/hf-dispatch-states.md`) : il n'est pas recopié ici.

## Structure

- `custom_components/houseflow/` : l'intégration (`api.py` client HTTP, `config_flow.py`, `__init__.py`, `const.py`, `manifest.json`, `strings.json`, `translations/`, `brand/`).
- `tests/` : tests pytest (`pytest-homeassistant-custom-component`, version figée dans `requirements_test.txt`).
- `.github/workflows/ci.yml` : jobs `Tests`, `Hassfest`, `HACS`.
- `hacs.json` : la version HA minimale ne doit pas dépasser celle testée.

## Tests

Python 3.14 requis (la VM a 3.13) : conteneur jetable, à supprimer ensuite.

```
docker run --rm -v "$PWD":/w -w /w python:3.14 sh -c "pip install -q -r requirements_test.txt && pytest"
```

Aucun test n'appelle la vraie API (HTTP simulé avec `aioclient_mock`).

## Règles propres au dépôt

- Seul `api.py` parle à l'API HouseFlow (`X-API-Key`, pas de redirection suivie).
- La clé API n'apparaît jamais dans les logs, messages d'exception ou retours de formulaire : lever nos exceptions avec `from None` (le `repr` des erreurs aiohttp contient les en-têtes), ne jamais logger `entry.data`.
- Textes : `strings.json`, `translations/en.json` et `translations/fr.json` restent synchronisés.
- Actions GitHub épinglées par SHA.
- Contrat de l'API : `specs/openapi.yaml` dans `BarbeRouss/HouseFlow`.
