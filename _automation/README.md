# Ads SL automation
Actions → Ads SL daily audit and approved posts → Run workflow. Keep publish unchecked for an audit. Daily target 08:47 Asia/Colombo. Read the run summary. No external AI, paid runner, or website deployment required. Review failed checks against live HTML. Never share contact details in logs or commits.

## Enable only channels you control
Settings → Secrets and variables → Actions. Never put credentials in this public repo. Restrict write access to trusted maintainers before enabling. Review all changes to workflows, scripts and queue.
* Facebook Page: variables FB_PAGE (numeric ID), FB_VERSION (supported version such as vXX.0 with XX replaced), secret FB_TOKEN (Page access token with approved publishing permissions).
* Optional Telegram: variable TG_CHANNEL (channel ID or @handle), secret TG_TOKEN (BotFather token for a bot with posting rights).
* Edit _automation/queue.json. Use unique reviewed plain English copy and YYYY-MM-DD in Sri Lanka time. Only evergreen safety-tips, posting-rules and blog destinations are supported. Each approved entry is for ALL configured channels. Confirm landing pages and posts comply with each platform. Never queue private data, individual ads or sensitive material. Public drafts are visible even when disabled.
* Set approved true for chosen items and set variable ADS_SL_LIVE to yes after review. Remove the variable to stop future sending. Cancel running jobs separately.
* One per enabled channel per run. Items more than two days late expire. No repeat for identical copy and destination. Git tag ads-sl-sent-CHANNEL-HASH reserves before sending. After an ambiguous failure inspect destination before manually removing a reservation. No automatic retry. Tag creation requires write access. No automated outreach, fabricated metrics or link placements.
* To earn links, share original research or safety resources with relevant audiences. Measure referral visits and new referring domains separately. No Google or social analytics credentials are read.
