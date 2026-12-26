# Synchro Withings → Garmin Connect

<p align="center">
  <a href="https://github.com/Matt-uSk/withings-garmin-sync/releases/latest"><img src="https://img.shields.io/github/v/release/Matt-uSk/withings-garmin-sync?label=Version&color=2ea44f" alt="Release"></a>
  <a href="https://github.com/Matt-uSk/withings-garmin-sync/stargazers"><img src="https://img.shields.io/github/stars/Matt-uSk/withings-garmin-sync?label=%C3%89toiles&color=f5a623&logo=github&logoColor=white" alt="Stars"></a>
  <a href="#installation"><img src="https://img.shields.io/badge/Docker-pr%C3%AAt-2496ED?logo=docker&logoColor=white" alt="Docker"></a>
  <a href="CHANGELOG.md"><img src="https://img.shields.io/badge/Historique-voir-6f42c1" alt="Changelog"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/Licence-MIT-0075ca" alt="MIT"></a>
  <a href="https://ko-fi.com/mattusk"><img src="https://img.shields.io/badge/Ko--fi-Offrir%20un%20caf%C3%A9-FF5E5B?logo=ko-fi&logoColor=white" alt="Ko-fi"></a>
</p>

Envoie tes pesées Withings vers Garmin Connect, avec toute la composition corporelle. Un petit conteneur Docker, sans page web ni port ouvert.

[🇬🇧 English](README.md) · 🇫🇷 Français

> [!IMPORTANT]
> Développé surtout **avec l'aide de l'IA** (Claude, d'Anthropic). Outil perso de homelab, fourni tel quel, sans garantie. Sans lien avec Withings ni Garmin : il utilise l'API non officielle de Garmin, qui peut changer à tout moment.

**Synchronisé :** poids, % de graisse, % d'hydratation, masse osseuse, masse musculaire, graisse viscérale, âge métabolique (selon ta balance).

## Installation

1. Crée une app sur le [portail développeur Withings](https://developer.withings.com), avec l'URL de callback `http://localhost:5000/callback`. Note le client ID et le secret.
2. Récupère [docker-compose.yml](docker-compose.yml), remplis ces deux valeurs, puis lance :

   ```bash
   docker compose up -d
   ```

3. Connecte Withings. Ouvre le lien affiché, accepte, puis colle l'adresse complète de la page où tu arrives (une page d'erreur, c'est normal). Fais vite, le code expire en 30 secondes environ.

   ```bash
   docker exec -it withings-garmin-sync python connect_withings.py
   ```

4. Connecte Garmin (email, mot de passe, code MFA). Le mot de passe n'est pas enregistré.

   ```bash
   docker exec -it withings-garmin-sync python connect_garmin.py
   ```

5. Redémarre pour synchroniser tout de suite :

   ```bash
   docker restart withings-garmin-sync
   docker logs -f withings-garmin-sync
   ```

Au premier lancement, seule la dernière heure est prise en compte. Pour envoyer les pesées plus anciennes :

```bash
docker exec withings-garmin-sync python sync_daemon.py --since 2026-01-01T00:00:00+00:00 --limit 200
```

## Bon à savoir

- Des lignes `429` pendant la connexion Garmin ne sont pas graves tant que le code MFA est demandé. Sinon, attends avant de réessayer : insister prolonge le blocage. Un partage de connexion 4G aide.
- Erreur Withings `601` : deux appels trop rapprochés. Attends environ 2 minutes.
- Conteneur `unhealthy` : aucune synchro réussie depuis 3 cycles. Les logs disent quel compte reconnecter.
- Le dossier `data` donne accès à tes comptes : ne le partage jamais.

## Soutenir

Ce projet est gratuit. S'il te rend service, tu peux m'offrir un café sur **[Ko-fi](https://ko-fi.com/mattusk)** ☕ — merci !

## Crédits

Basé sur [withings-garmin-webhook-sync](https://github.com/robburke/withings-garmin-webhook-sync) de Rob Burke (MIT) et [python-garminconnect](https://github.com/cyberjunky/python-garminconnect). Licence MIT.
