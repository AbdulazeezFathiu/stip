"""Every setting the Stip backend reads, from the environment (or api/.env in development).

Stip runs inside a shared host with other products, so its own settings are prefixed STIP_
(STIP_STRIPE_WEBHOOK_SECRET, STIP_INBOUND_WEBHOOK_TOKEN, ...). The host-wide ones are not:
DATABASE_URL, ANTHROPIC_API_KEY, POSTMARK_SERVER_TOKEN, SESSION_SECRET (and APP_ENV / LOG_LEVEL,
which also accept a STIP_ form). api/README.md documents each one. Nothing secret has a default.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

API_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="STIP_", env_file=str(API_DIR / ".env"), extra="ignore")

    # --- app ---
    # shared with the other products on the host (no prefix)
    app_env: str = Field("development", validation_alias=AliasChoices("STIP_APP_ENV", "APP_ENV"))
    log_level: str = Field("INFO", validation_alias=AliasChoices("STIP_LOG_LEVEL", "LOG_LEVEL"))
    session_secret: str = Field("dev-only-not-secret", validation_alias="SESSION_SECRET")  # signs cookies and links
    database_url: str = Field(f"sqlite:///{API_DIR / 'stip.db'}", validation_alias="DATABASE_URL")
    # Stip's own key first, so the shared host can give Stip a key no other product reads (and spends).
    anthropic_api_key: str = Field("", validation_alias=AliasChoices("STIP_ANTHROPIC_API_KEY", "ANTHROPIC_API_KEY"))
    postmark_server_token: str = Field("", validation_alias="POSTMARK_SERVER_TOKEN")
    # Outbound only (Postmark keeps inbound): Stip's own key first, like the Anthropic one.
    resend_api_key: str = Field("", validation_alias=AliasChoices("STIP_RESEND_API_KEY", "RESEND_API_KEY"))

    site_url: str = "http://localhost:3000"  # where the web app lives; magic links point here
    cors_origins: str = ""  # comma list; only needed if the form posts cross-origin
    admin_emails: str = ""  # comma list; these users get the admin role at sign-in

    # --- business details used in emails ---
    founder_name: str = "Stip"
    business_address: str = ""
    reply_email: str = "drafts@stiphq.com"
    from_email: str = "Stip <drafts@stiphq.com>"

    # --- inbound email ---
    inbound_domain: str = "in.stiphq.com"
    shared_intake_localparts: str = "drafts"  # the site's reply address, forwarded into the pipeline
    inbound_webhook_token: str = "dev-inbound-token"
    inbound_basic_user: str = ""
    inbound_basic_password: str = ""
    inbound_max_bytes: int = 10 * 1024 * 1024
    inbound_rate_per_minute: int = 60
    inbound_rate_per_sender_hour: int = 20

    # --- outbound email ---
    email_backend: str = "file"  # file | postmark | resend (outbound only; inbound is always Postmark)
    email_outbox_dir: str = str(API_DIR / "outbox")
    email_templates_dir: str = str(Path(__file__).resolve().parent / "emails")  # copies of web/emails
    postmark_message_stream: str = "outbound"

    # --- AI ---
    ai_backend: str = "stub"  # stub | anthropic
    # Sonnet-class: about half the price of Opus per token, and the drafts are structured, short replies that
    # the reviewer edits anyway. Opus only if review shows Sonnet drafts need heavy rewriting.
    draft_model: str = "claude-sonnet-5-5"
    ai_effort: str = "medium"  # low | medium | high; caps thinking spend per draft ("" leaves the model default)
    ai_timeout_seconds: float = 120.0
    ai_max_retries: int = 2  # SDK retries, with its own exponential backoff; worker retries are 10 min apart
    ai_max_tokens: int = 8000  # thinking + the JSON draft; a 15-item request needs about 3,000
    ai_server_fallbacks: bool = True  # server-side refusal fallback ("default" routing)

    # --- the review check (stip/ai/review.py): a second, smaller call per draft, on the same Stip key ---
    review_model: str = "claude-sonnet-5-5"  # Sonnet-class; Haiku 4.5 rejects the effort setting
    review_effort: str = "low"  # a checklist pass over a short draft
    review_max_tokens: int = 6000  # thinking + the verdict and any replaced fields
    ai_review_daily_cap: int = 30  # review calls per UTC day, apart from the 30 drafting calls
    review_fallback_minutes: int = 75  # Stip checks and acts itself this long before the due time (0 = off)
    review_checks_per_request: int = 4  # checks per request: the first, one after each revision, one retry
    review_revisions_per_request: int = 2  # fresh redrafts after a fixable check failure (stip/ai/review.py)

    # --- AI spend guard (UTC day; every model call counts, failed ones too) ---
    ai_daily_cap_per_account: int = 6  # model calls per appraiser per day
    ai_daily_cap_global: int = 30  # model calls across all appraisers per day (about $3 at most on Sonnet)

    # --- Stripe ---
    stripe_secret_key: str = ""
    stripe_webhook_secret: str = ""
    stripe_price_id: str = ""
    stripe_payment_link: str = ""  # public link; fallback when the API key is not set
    stripe_payment_link_id: str = ""  # plink_... of that link, so its checkouts are recognised offline
    stripe_product_tag: str = "stip"  # metadata product=... on our Stripe objects
    # Stripe's no-code customer portal login page (billing.stripe.com/p/login/...): where "manage billing" goes
    # while no secret key is set (payment-link mode). The appraiser signs in there with their email.
    stripe_portal_login_url: str = ""

    # --- same-day rule (US Central) ---
    cutoff_hour_ct: int = 14  # 2 pm
    same_day_due_hour_ct: int = 17  # end of the business day
    next_day_due_hour_ct: int = 12  # noon next business day
    holidays: str = ""  # comma list of YYYY-MM-DD with no same-day service

    # --- the agency's draft reviewer (stip/routes/agency.py) ---
    agency_token: str = ""  # bearer for /stip/agency/*; empty = that API is off
    agency_review_daily_cap: int = 30  # reviewer decisions per UTC day (approve, edit, escalate); same as the AI cap

    # --- reviewer alerts (stip/review_alerts.py; no AI) ---
    # comma list of who gets "drafts to review" emails; empty or "none" = nobody (the default: the agency's
    # reviewer picks drafts up itself, and STIP_ADMIN_EMAILS only grants /admin access, never email)
    review_alert_to: str = ""
    review_alert_tz: str = "Africa/Lagos"  # the reviewer's time zone for the times in the alert
    review_alert_batch_minutes: int = 10  # requests reaching the queue within this of the last alert share one email
    review_reminder_minutes: int = 90  # reminder this long before the same-day cutoff, if anything is unreviewed
    review_alert_interval_seconds: int = 60  # how often the scheduler checks

    # --- retention ---
    retention_days: int = 7
    retention_safety_minutes: int = 60  # delete this much before the 7-day mark
    job_interval_seconds: int = 900
    run_scheduler: bool = False  # run retention + retries inside the web process

    # --- rate limits ---
    form_rate_per_hour: int = 5
    magic_rate_per_hour: int = 5

    session_days: int = 30
    magic_link_minutes: int = 20
    email_link_days: int = 30

    @property
    def payment_link_mode(self) -> bool:
        return bool(self.stripe_payment_link and self.stripe_payment_link_id and self.stripe_portal_login_url)

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    def list_of(self, value: str) -> list[str]:
        return [v.strip() for v in value.split(",") if v.strip()]

    @property
    def admin_email_set(self) -> set[str]:
        return {e.lower() for e in self.list_of(self.admin_emails)}

    @property
    def shared_localparts(self) -> set[str]:
        return {e.lower() for e in self.list_of(self.shared_intake_localparts)}

    def problems(self) -> list[str]:
        """Settings that must be real before production traffic."""
        out = []
        if self.is_production:
            if self.session_secret.startswith("dev-") or len(self.session_secret) < 32:
                out.append("SESSION_SECRET")
            if self.inbound_webhook_token.startswith("dev-") or len(self.inbound_webhook_token) < 24:
                out.append("STIP_INBOUND_WEBHOOK_TOKEN")
            if self.email_backend == "postmark" and not self.postmark_server_token:
                out.append("POSTMARK_SERVER_TOKEN")
            if self.email_backend == "resend" and not self.resend_api_key:
                out.append("STIP_RESEND_API_KEY (or RESEND_API_KEY)")
            if self.email_backend not in ("file", "postmark", "resend"):
                out.append("STIP_EMAIL_BACKEND (file, postmark or resend)")
            if self.ai_backend == "anthropic" and not self.anthropic_api_key:
                out.append("STIP_ANTHROPIC_API_KEY (or ANTHROPIC_API_KEY)")
            # No business_address here: Stip's emails are transactional (drafts, sign-in, receipts), which CAN-SPAM
            # doesn't require an address on. Cold email is the seller's, and the hub gates it on STIP_BUSINESS_ADDRESS.
            for name in ("stripe_webhook_secret", "stripe_price_id"):
                if not getattr(self, name):
                    out.append("STIP_" + name.upper())
            if not self.stripe_secret_key and not self.payment_link_mode:
                # payment-link mode: the link carries metadata product=stip, the webhook links the payment to the
                # account, and billing changes go through Stripe's portal login page. No API key needed.
                out.append("STIP_STRIPE_SECRET_KEY (or STIP_STRIPE_PAYMENT_LINK + _PAYMENT_LINK_ID + _PORTAL_LOGIN_URL)")
            if not self.admin_emails:
                out.append("STIP_ADMIN_EMAILS")
        return out


@lru_cache
def get_settings() -> Settings:
    return Settings()
