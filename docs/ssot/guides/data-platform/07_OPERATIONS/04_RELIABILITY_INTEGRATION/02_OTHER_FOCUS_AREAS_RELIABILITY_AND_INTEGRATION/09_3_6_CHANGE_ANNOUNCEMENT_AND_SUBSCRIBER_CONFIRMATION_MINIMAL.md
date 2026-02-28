# 3.6 Change Announcement and Subscriber Confirmation (Minimal)

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**:
  [../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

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
