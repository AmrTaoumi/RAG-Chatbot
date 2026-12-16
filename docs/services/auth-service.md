Service Name: auth (port 8006)

Responsibility:
  Creates accounts, logs users in and issues JWT access tokens (RS256, valid 15 minutes). Keeps users logged in with refresh tokens in an `HttpOnly` cookie, rotates them on every refresh, and revokes them on logout. Tier 1 (`docs/features/design-tier1-auth-sessions.md`).

Data Owned:
  - `users` table (`id`, lowercased `email`, `password_hash`; passwords are stored only as Argon2 hashes, never in plain text)
  - `refresh_tokens` table (`user_id`, `token_hash`, `expires_at`, `revoked_at`; only the SHA-256 hash of each refresh token is stored)
  - The JWT private key (Docker secret `jwt_private_key`, from `keys/jwt_private.pem`). Only auth can sign tokens.

API Endpoints:
  - [GET] /health - checks Postgres (`503` when down)
  - [POST] /auth/register - create an account from `email` and `password` (8–128 characters); returns `user_id` and `email`. Errors: `409` email already registered, `422` invalid email or password length, `503` database unavailable (any auth endpoint)
  - [POST] /auth/login - check `email` and `password`; returns `access_token`, `token_type` and `expires_in`, and sets the `refresh_token` cookie (`HttpOnly; SameSite=Strict; Path=/auth`, 7 days). Publishes `UserLoggedIn`. Errors: `401` invalid email or password (same message and timing for every cause), `422` missing or too long fields
  - [POST] /auth/refresh - read the `refresh_token` cookie and return a new access token and a new cookie; the old refresh token is revoked (rotation). Sending a revoked token again revokes every session of that user. Errors: `401` invalid refresh token
  - [POST] /auth/logout - revoke the refresh token in the cookie and clear the cookie; always `204`. Publishes `UserLoggedOut` when a token was revoked
  - [GET] /auth/me - return `user_id` and `email` for the `Authorization: Bearer` access token. Errors: `401` no token, invalid token or user no longer exists

Communicates With:
  - Web UI (REST, register, login, refresh, logout and `/auth/me`; the browser calls auth from the chat origin with `credentials: "include"`, allowed by CORS for the origins in `CORS_ALLOWED_ORIGINS` only)
  - postgres (SQL, reads and writes `users` and `refresh_tokens`; creates both tables on startup)
  - RabbitMQ (Events, publishes `UserLoggedIn` and `UserLoggedOut`; no consumer yet. If RabbitMQ is down, login and logout still succeed)
  - chat (no network call; chat checks access tokens itself with the matching public key, Docker secret `jwt_public_key` from `keys/jwt_public.pem`)
