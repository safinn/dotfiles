# pstack snapshot

`pstack-skills/` contains the Codex-adapted skills from the original mise migration. The repository revision pins the exact files, including the licences. The public Cursor checkout supplies separate skills and cannot reproduce these local adaptations.

Update the snapshot independently of machine setup. Compare upstream changes against the customised files, retain licences and Codex routing, then preview the changes with `mise dot apply --dry-run`. Keep the snapshot update in its own commit so it can be reviewed and reverted independently. No network checkout is needed to deploy this snapshot.
