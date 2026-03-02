# Change Announcement and Subscriber Confirmation (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Ensure downstream consumers acknowledge high-impact changes.

| Stage     | Action                   | Evidence           |
| --------- | ------------------------ | ------------------ |
| Announce  | publish change notice    | `change_notice_id` |
| Confirm   | collect acknowledgements | `subscriber_ack`   |
| Release   | promote after window     | `release.version`  |
| Follow-up | post-release summary     | release report     |

Notes:

- Announcements must include `dataset_id`, `release.version`, and impact radius.
- Auto-notify on tier changes or SLA adjustments.
