# Chauffage — pilotage à distance (PAC Mitsubishi + radiateurs Sauter)

Application web installable sur téléphone (PWA), sans dépendance (Node 18+).

## Essai immédiat (mode démo, aucun matériel)
```bash
APP_PASSWORD=monmotdepasse DRIVER=demo node server.js
# puis http://localhost:8080
```

## Mode réel
1. `cp config.example.json config.json` et adaptez-le (mettez `"driver": "real"`).
2. Variables d'environnement (jamais dans un fichier versionné) :
   - `APP_PASSWORD` : mot de passe de l'application (obligatoire)
   - `MELCLOUD_EMAIL`, `MELCLOUD_PASSWORD` : compte MELCloud
   - `HA_URL`, `HA_TOKEN` : Home Assistant (jeton d'accès longue durée)
3. `node server.js`

## Matériel nécessaire
- **PAC MSZ-HR35VF** : interface Wi-Fi Mitsubishi MAC-577IF-E / MAC-587IF-E (connecteur CN105), appairée à un compte MELCloud.
- **Radiateurs Sauter (code 585012)** : un module fil pilote connecté par radiateur, exposé dans Home Assistant (entité `climate`/`select`). Adaptez les blocs `ha` de `config.json` à vos entités. Modes : confort / éco / hors-gel / arrêt (pas de température exacte en degrés).

## Limites à connaître
- **L'Echo Show ne peut pas servir de passerelle à cette application** : Amazon ne propose pas d'API pour commander les appareils Zigbee d'un Echo. Pour que l'application pilote les radiateurs, il faut Home Assistant (par ex. sur Raspberry Pi avec une clé Zigbee) ou des modules Wi-Fi/cloud. Alexa peut en parallèle voir les mêmes appareils pour la voix.
- Le code MELCloud et Home Assistant **n'a pas été testé sur du matériel réel** (seul le mode démo l'est). L'API MELCloud non officielle peut changer ou exiger un captcha.
- À exposer sur Internet uniquement derrière HTTPS (reverse proxy, tunnel Cloudflare, Tailscale…).
