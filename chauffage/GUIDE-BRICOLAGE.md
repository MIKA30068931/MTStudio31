# Mode bricolage : ESP32 sur la pompe à chaleur (≈ 15 €)

> ⚠️ Non testé sur du matériel réel. Vous intervenez à l'intérieur de l'unité intérieure :
> **coupez le disjoncteur de la PAC** avant d'ouvrir. En cas de doute, faites appel à un frigoriste/électricien.
> Une intervention non conforme peut remettre en cause la garantie.

## Achats
- 1 carte **ESP32 DevKit** (ex. ESP32-WROOM-32, ~6 €)
- 1 **câble CN105 prêt à l'emploi** (connecteur JST PA 5 broches, 2,0 mm) avec fils Dupont, ~5–8 €. Évitez de sertir vous-même.
- Une alimentation USB 5 V n'est **pas** nécessaire si vous alimentez l'ESP32 par la broche 5 V du CN105.

## Points à vérifier avant de commander (recherches du 8 déc. 2026)
- **Niveau de tension :** des utilisateurs signalent que les broches d'un ESP32 supportent mal le 5 V. Si la ligne TX de la pompe à chaleur sort en 5 V, ajoutez un **adaptateur de niveau logique** (environ 2 €) ou un pont diviseur sur cette ligne avant de la brancher à l'ESP32. Vérifiez la tension de votre unité avec un multimètre.
- **Firmware :** le composant `geoffdavis/esphome-mitsubishiheatpump` utilisé dans `esp32/pac.yaml` est indiqué comme **plus maintenu** par son auteur. ESPHome propose maintenant un composant natif `mitsubishi_cn105` (https://esphome.io/components/climate/mitsubishi_cn105/). Je n'ai pas pu lire sa documentation depuis cet environnement : `esp32/pac.yaml` n'a donc pas été migré. À faire avant de flasher.
- **Compatibilité MSZ-HR35VF :** non confirmée. Les modèles testés par les projets sont surtout MSZ-SF, GL, AP ; seul un dépôt cite un MSZ-HR (HR25VF). Une unité compatible avec l'interface Mitsubishi Kumo Cloud utilise le même connecteur et protocole : c'est un bon indice.

## Branchement (connecteur CN105, repère 5 broches, vérifiez avec votre unité)
| CN105 | Rôle | ESP32 |
|---|---|---|
| Broche 1 | 12 V | non connecté |
| Broche 2 | GND | GND |
| Broche 3 | 5 V | VIN / 5V |
| Broche 4 | TX de la PAC | GPIO16 (RX2) |
| Broche 5 | RX de la PAC | GPIO17 (TX2) |

Le connecteur CN105 est sur la carte électronique de l'unité intérieure, derrière le capot (souvent repéré « CN105 », il peut déjà être occupé par une interface Wi-Fi).

## Flash du firmware
1. Installez ESPHome (`pip install esphome`).
2. `cd esp32 && cp secrets.example.yaml secrets.yaml` puis éditez les valeurs.
3. Branchez l'ESP32 à l'ordinateur en USB, puis : `esphome run pac.yaml` (la 1re fois en USB, ensuite en Wi-Fi).
4. Contrôle : ouvrez `http://pac.local` (identifiants `web_user` / `web_password`) : la page doit afficher la PAC.
5. Branchez l'ESP32 sur le CN105 (disjoncteur coupé), rallumez, vérifiez que les valeurs remontent.

## Brancher l'application
Dans `config.json` (copie de `config.example.json`), gardez le bloc de la PAC :
```json
{ "id": "pac", "name": "Pompe à chaleur", "type": "hvac", "driver": "esphome",
  "esphome": { "url": "http://pac.local", "entity": "pompe_a_chaleur" } }
```
Puis, avec les identifiants de l'étape 4 :
```bash
APP_PASSWORD=... ESPHOME_USER=pac ESPHOME_PASSWORD=... node server.js
```
Si l'URL `/climate/pompe_a_chaleur` répond 404, regardez la page `http://pac.local` : l'entité peut s'appeler autrement (utilisez ce nom dans `entity`).

## Limites
- L'application doit tourner **sur votre réseau local** (PC, Raspberry Pi…), car l'ESP32 n'est pas exposé à Internet. Pour y accéder de l'extérieur : Tailscale (gratuit).
- Le firmware vient d'un projet communautaire (geoffdavis/esphome-mitsubishiheatpump) ; la compatibilité exacte avec le MSZ-HR35VF n'est pas garantie.
- Les radiateurs ne sont pas concernés par ce guide.
