# Withings → Garmin Connect sync

<p align="center">
  <a href="https://github.com/Matt-uSk/withings-garmin-sync/releases/latest"><img src="https://img.shields.io/github/v/release/Matt-uSk/withings-garmin-sync?label=Release&color=2ea44f" alt="Release"></a>
  <a href="https://github.com/Matt-uSk/withings-garmin-sync/stargazers"><img src="https://img.shields.io/github/stars/Matt-uSk/withings-garmin-sync?label=Stars&color=f5a623&logo=github&logoColor=white" alt="Stars"></a>
  <a href="#installation"><img src="https://img.shields.io/badge/Docker-ready-2496ED?logo=docker&logoColor=white" alt="Docker"></a>
  <a href="CHANGELOG.md"><img src="https://img.shields.io/badge/Changelog-view-6f42c1" alt="Changelog"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-0075ca" alt="MIT"></a>
  <a href="https://ko-fi.com/mattusk"><img src="https://img.shields.io/badge/Ko--fi-Buy%20me%20a%20coffee-FF5E5B?logo=ko-fi&logoColor=white" alt="Ko-fi"></a>
</p>

Sends your Withings weigh-ins to Garmin Connect, with the full body composition. One small Docker container, no web page, no open port.

🇬🇧 English · [🇫🇷 Français](README.fr.md)

> [!IMPORTANT]
> Built mostly with **AI-assisted development** (Claude by Anthropic). Personal homelab tool, provided as-is, no warranty. Not affiliated with Withings or Garmin: it uses Garmin's unofficial API, which can change at any time.

**Synced:** weight, body fat %, body water %, bone mass, muscle mass, visceral fat, metabolic age (depending on your scale).

## Installation

1. Create an app on the [Withings developer portal](https://developer.withings.com), with the callback URL `http://localhost:5000/callback`. Note the client ID and secret.
2. Get [docker-compose.yml](docker-compose.yml), fill in both values, then start it:

   ```bash
   docker compose up -d
   ```

3. Connect Withings. Open the link shown, accept, then paste the full address of the page you land on (an error page is normal). Be quick, the code expires within about 30 seconds.

   ```bash
   docker exec -it withings-garmin-sync python connect_withings.py
   ```

4. Connect Garmin (email, password, MFA code). Your password is not stored.

   ```bash
   docker exec -it withings-garmin-sync python connect_garmin.py
   ```

5. Restart to sync right away:

   ```bash
   docker restart withings-garmin-sync
   docker logs -f withings-garmin-sync
   ```

The first run only looks at the last hour. To send older weigh-ins:

```bash
docker exec withings-garmin-sync python sync_daemon.py --since 2026-01-01T00:00:00+00:00 --limit 200
```

## Good to know

- `429` lines while connecting Garmin are fine as long as the MFA code is requested. Otherwise wait before trying again: insisting extends the block. A phone hotspot helps.
- Withings error `601`: two calls were too close. Wait about 2 minutes.
- Container `unhealthy`: no sync has succeeded for 3 cycles. The logs say which account to reconnect.
- The `data` folder gives access to your accounts: never share it.

## Support

This project is free. If it helps you, you can buy me a coffee on **[Ko-fi](https://ko-fi.com/mattusk)** ☕ — thank you!

## Credits

Based on [withings-garmin-webhook-sync](https://github.com/robburke/withings-garmin-webhook-sync) by Rob Burke (MIT) and [python-garminconnect](https://github.com/cyberjunky/python-garminconnect). MIT license.
