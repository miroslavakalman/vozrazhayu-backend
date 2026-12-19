# ADR-001: Two contours, static public site
Status: proposed. Contour A (public): static site built from exported JSON, no personal data. Contour B: API + DB + admin, behind the team and the optional email feature. Public pages never call B for content; B publishes JSON artifacts. Reason: small attack surface, cheap mirrors, easy migration, resilience to blocking.
Consequences: needs an export step and a rebuild of the static site; counters update with a delay (scheduled export).
