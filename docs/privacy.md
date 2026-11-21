# Privacy and responsible use

Notice version: **2026-11-01** (shown at `/privacy`; consent is re-requested when it changes).

## What is collected and why

| Data | Why | Where | Kept until |
|---|---|---|---|
| Playback copy of the trimmed clip (H.264, no audio, container metadata stripped) | Replay with the overlay | `var/media/<session>/proxy.mp4` | Session deleted (or retention period) |
| Original upload | Only if the user turns on "Keep original uploads" | same folder | Session deleted |
| Poster frame | History thumbnails | same folder | Session deleted |
| Pose landmarks (`pose.npz`, `landmarks.json.gz`) and analysis JSON | Results, corrections, trends | same folder + SQLite | Session deleted |
| Optional camera position chosen at upload | Kept with the session; the analysis works the view out from the footage | SQLite | Session deleted |
| Preferences (batting hand, experience level, goals, AI coaching and keep-originals switches) | Interpretation and coaching tone | SQLite | Delete-all |
| Consent version + timestamp | Proof of the accepted notice | SQLite | Delete-all |

No names, emails or accounts are required in the single-user MVP. Clips are never used to train
models.

## Controls

* **Consent before upload.** The upload flow is blocked until the current notice is accepted.
* **AI coaching is opt-in** and off by default. When on, only computed values are sent to the
  configured provider (xAI Grok or Anthropic Claude): computed metric values and confidences, each
  metric's plain-language meaning and published reference values, event types and their times
  within the clip, the capture-quality grade, camera view, frame rate and warnings, batting hand, the
  reviewed drill list, and — if filled in — experience level and goal text. Video, frames,
  landmarks, file names, dates and identifiers are never sent. Without opt-in or without a key the
  deterministic coach is used.
* **Delete a session** removes its directory (proxy, original, poster, landmarks) and database rows
  in one operation.
* **Delete all data** (Settings) removes every session, artifact and preference and resets consent.
* **Retention**: `BATIQ_RETENTION_DAYS` auto-deletes older sessions at start-up.

## Security

* Media is served only via HMAC-SHA256 signed URLs that expire after 15 minutes
  (`BATIQ_SIGNED_URL_TTL_S`). The signing key comes from `BATIQ_MEDIA_SIGNING_SECRET` or is
  generated per install with `0600` permissions.
* Every query is scoped to the current user; `deps.current_user` is where real authentication
  (OIDC / session cookies) plugs in before a multi-user deployment.
* Secrets come only from environment variables or a git-ignored `.env`; `.env.example` holds
  placeholders only.
* Logs record job ids, stages and error codes — never video, landmarks, secrets or goal text.
* Uploads are size- and duration-limited before decoding, and processed with ffmpeg into a fresh
  container.

## Responsible language

* No injury diagnosis, injury-risk score or "safe"/"unsafe" labels.
* The X-factor is a reading, never a power score: no "more is better", no optimal or target value.
  Research values are shown as context with who was studied, never as a grade, and one sex's values
  are never applied to another.
* The app never claims to measure bat speed, ball speed or distance.
* When rotation values are shown, the coaching adds a general caution: with back pain, or pain that
  lasts after batting, don't chase a bigger turn; speak to a qualified sports physiotherapist or
  doctor.
* Generated coaching is rejected if it contains diagnostic or injury-prediction language, advice to
  bat or train through pain, "optimal" X-factor wording, claims that more separation adds power or
  distance, bat-speed or ball-speed claims, numbers not present in the measured data, or drills
  outside the reviewed library.

## Before a public launch

* TLS everywhere and an encrypted volume or object store for media (local dev uses neither).
* Real authentication and per-user access checks on media (already enforced by signature + scope).
* Age-appropriate consent and safeguarding review — junior cricketers are likely users.
* A data-processing agreement with any AI provider that is enabled.
* Backups must honour deletion within a stated window.
