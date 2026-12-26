# ADR-002: Anonymous join counter and abuse protection
Status: OPEN, needs the lawyer. The counter stores one number per act. To limit abuse without accounts, the throttle can key on an HMAC of the client address with a daily-rotating salt, held only in the cache for the throttle window (`JOIN_RATE_MODE=salted_hash`), or on one global limit with no identifier (`JOIN_RATE_MODE=global`).

The join API rejects rapid repeats from the same hashed address and act for five seconds using an atomic cache add, then applies the configured hourly DRF throttle. The public page also prevents duplicate submissions while a request is pending and after it succeeds in the current page. Use a shared cache (Redis in production) so limits apply across workers.

After a successful join, the browser stores a per-act flag in local storage so the same browser continues to show the joined state after reloads and in other tabs. This flag is never sent to the server and is not an identity check; clearing browser storage or using another browser/device bypasses it.

Risk: even a salted hash of an address may be treated as personal data processing. Until the lawyer decides, deploy with `global` (also the default); its global per-act limit is weaker against one abuser, and the per-address burst rule is disabled in that mode. `JOIN_TRUSTED_PROXY_COUNT` defaults to `0`, so forwarded client-address headers are ignored. Set it only to the exact number of trusted proxies that sanitize/append `X-Forwarded-For`.
