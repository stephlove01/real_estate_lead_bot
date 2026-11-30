# n8n Workflows

n8n is the approved automation and orchestration layer for the Real Estate Lead Bot. **No workflow JSON has been implemented yet**; `workflows/` is currently a placeholder.

## Workflow Naming Convention

- `PRH-LEAD-PROCESS-MESSAGE`
- `PRH-LEAD-QUALIFY`
- `PRH-LEAD-NOTIFY-SALES`
- `PRH-FOLLOWUP-REMINDER`
- `PRH-ERROR-HANDLER`
- `PRH-SHEET-SYNC-LEAD` (optional)

## Approved Responsibilities

- Workflow orchestration
- Google Gemini processing through n8n Credentials (integration pending)
- Notifications
- Google Sheets synchronization (future secondary integration)
- Scheduled follow-up reminders
- Error handling and retries, subject to approved idempotency behavior

n8n is not the system of record. The application uses MySQL with exactly five MVP tables (`leads`, `conversations`, `messages`, `follow_ups`, `users`), accessed only through FastAPI. n8n must never connect directly to MySQL or duplicate FastAPI lead scoring.

## Integration Status

- Backend-to-n8n event dispatch, trigger path, event payload, and retry contract: not implemented / pending decision.
- Dedicated n8n-to-FastAPI service authentication: not implemented / pending decision.
- Global due-follow-up API and reminder delivery idempotency: missing.
- Website response delivery: mechanism pending decision.
- Gemini model selection and n8n Credential configuration: not confirmed.

See the root [n8n workflow specification](../n8n_workflow_specification_real_estate_lead_bot.md) for aligned future workflow proposals.
