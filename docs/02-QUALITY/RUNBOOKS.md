# Runbooks

## Failed Processing Job
1. Identify failed stage.
2. Preserve original file.
3. Retry with safe limits.
4. Mark job failed if repeated.
5. Surface actionable error to user.

## Vendor Model Outage
Fallback to local metadata extraction and queue AI analysis for retry.
