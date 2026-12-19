# ADR-002: Anonymous join counter and abuse protection
Status: OPEN, needs the lawyer. The counter stores one number per act. To limit abuse without accounts, the throttle can key on an HMAC of the client address with a daily-rotating salt, held only in the cache for the throttle window (JOIN_RATE_MODE=salted_hash), or on one global limit with no identifier (JOIN_RATE_MODE=global).
Risk: even a salted hash of an address may be treated as personal data processing. Until the lawyer decides, deploy with `global`. Trade-off: global limit is weaker against one abuser.
