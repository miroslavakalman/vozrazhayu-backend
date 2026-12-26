# Data map (draft for the lawyer)
| Data | Where | Why | Personal data? | Retention |
|---|---|---|---|---|
| Letter text | Browser only | Build the appeal | Not received by us | Not stored |
| Join counter | DB (number per act) | Show support | No | Permanent |
| Abuse-limit key | Cache | Rate limit | OPEN (ADR-002) | Throttle window (<= 24 h) |
| Reminder email | DB, encrypted (TODO) | Optional reminder | Yes | Until reminder + deletion date |
| Consent record | DB | Prove consent | Linked to reminder | As long as the reminder |
| Staff accounts | DB | Admin access | Yes (team) | While in the team |
| Audit log | DB | Accountability | Staff identifiers | Permanent, append-only |
| ОРВ conclusions | DB | Registry | No (public data) | Permanent |

Act and argument records in PostgreSQL are the source of truth. `export_static` creates JSON snapshots for the static
frontend build; these files are generated delivery artifacts, not the database or an editing interface. The live join
counter is read from the backend API. Letter text stays in the browser and is not included in the export.

In the act admin, `topic` controls the catalog category pill, and `effective_date` controls the optional “Действует с”
date. Official SOZD bill URLs in `sources` appear as external bill pills. `similar_acts` is an editor-selected
many-to-many relation; only published related acts are exported, and an empty relation produces an empty similar-acts
page. After editing these fields, export the published acts and sync the generated JSON into the frontend before building.
