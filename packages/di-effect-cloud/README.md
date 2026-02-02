# di-effect-cloud

Cloud environment helpers for di-effect.

Focus:
- Resolve provider credentials from environment
- Normalize cloud region inputs

Public API notes:
- `di_effect_cloud.credentials.load_aws_credentials`
- `di_effect_cloud.credentials.resolve_aws_region`
- `di_effect_cloud.credentials.create_boto3_session` (optional boto3 integration)
- `di_effect_cloud.oss.load_oss_credentials`
- `di_effect_cloud.oss.create_oss_auth` (optional oss2 integration)
- `di_effect_cloud.oss.create_oss_bucket` (optional oss2 integration)
