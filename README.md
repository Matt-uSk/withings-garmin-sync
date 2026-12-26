# Withings → Garmin Connect sync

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

## Credits

Based on [withings-garmin-webhook-sync](https://github.com/robburke/withings-garmin-webhook-sync) by Rob Burke (MIT) and [python-garminconnect](https://github.com/cyberjunky/python-garminconnect). MIT license.
