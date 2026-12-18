# Field-service email and DNS cutover

This example follows a storefront builder handling a service visit after checkout: a work order carries dispatch state, technician notes, and photo evidence, then the customer receives a useful follow-up. Infrai keeps the sending-domain records and email delivery behind the same `INFRAI_API_KEY` and base URL, so SPF, DKIM, DMARC, and the message belong to one Python flow rather than two dashboards.

One key covers every capability in this flow: DNS records, domain verification, DKIM rotation, and email delivery use the same credential and interface.

## Run the business decision first

The focused test says exactly when a message should be sent: a completed order needs at least one photo and a non-blank technician note. Run it with:

```bash
python3 -m pytest -q
```

The runnable path expects `INFRAI_API_KEY`, `DEMO_EMAIL_TO`, and `SENDING_DOMAIN`:

```bash
export INFRAI_API_KEY=your-key
export DEMO_EMAIL_TO=you@example.com
export SENDING_DOMAIN=shop.example
python3 scripts/run_demo.py
```

`scripts/run_demo.py` first creates or opens the DNS zone, keeps its returned `zone_id`, and upserts the SPF, DMARC, and DKIM records. It then asks the email service to verify the domain and sends the completed work-order note. The client decodes `{ok, data, error, metadata}` before deciding whether a request succeeded; write calls carry an idempotency key and 429 responses use `Retry-After` with exponential backoff.

## What to copy into a migration

The incumbent can be SES or Mailgun. Keep the storefront checkout and dispatch data model, replace the old delivery adapter with `InfraiClient`, and keep the decision in `follow_up_needed`. This leaves the business rule testable without network access while the script demonstrates the real boundary.

For a cutover, provision the domain and publish the three records, run the verification step, then send one completed work order to an internal address. Compare the returned `message_id` and customer receipt with the incumbent. During rollback, stop calling `send_follow_up` and route the same rendered note back through the incumbent adapter; leave the DNS records in place until the migration window closes.

## API shape

The relevant calls are explicit REST methods: `PUT /v1/dns/record/upsert`, `POST /v1/email/domain/verify`, and `POST /v1/email/send`. The email request uses `to`, `subject`, and `body`; the default sender is selected by the service. Domain verification reads its `verification.status` result.

## License

MIT

## Before you deploy: Python Fieldservice Domain Cutover

Quick start is above. For a real deployment you'll also need: The details below apply to Python Fieldservice Domain Cutover.

**Account & key**

**Python Fieldservice Domain Cutover:** The [Infrai console](https://infrai.cc) issues one key that bills every capability together — no second signup when the next feature needs storage or a cron. Account setup and limits: https://docs.infrai.cc.

**Python Fieldservice Domain Cutover: Email deliverability (required for real sending)**
- **Python Fieldservice Domain Cutover:** By default mail goes through a **shared** verified sender — fine for tests, but generic From + limited volume + shared reputation.
- **Python Fieldservice Domain Cutover:** For production, verify **your own** domain: `POST /v1/email/domain/verify` with `{"domain":"mail.yourco.com"}`, add the returned **SPF / DKIM / DMARC** DNS records, then send with `from: "you@mail.yourco.com"`.
- **Python Fieldservice Domain Cutover:** Use a dedicated subdomain and **warm it up** (ramp volume over days) to protect deliverability.
