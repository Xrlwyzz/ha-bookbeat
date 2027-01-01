# BookBeat for Home Assistant

[Deutsche Anleitung](README.md)

An unofficial, read-only integration for the [BookBeat](https://www.bookbeat.com/market). Sign in once to monitor listening time for all profiles on the account. The integration never changes playback or your subscription. Changes to BookBeat's website can affect data collection.

## Install and update

You need Home Assistant 2026.3 or later, internet access and a BookBeat account in a supported country with an email address and password.

1. [Open BookBeat in Marketplace](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Xrlwyzz&repository=ha-bookbeat&category=integration) on Home Assistant 2026.11 or later. You can also add `https://github.com/Xrlwyzz/ha-bookbeat` under **Settings → Marketplace → Add by link**. Connect GitHub if prompted. For earlier versions, [open BookBeat in HACS](https://my.home-assistant.io/redirect/hacs_repository/?owner=Xrlwyzz&repository=ha-bookbeat&category=integration) or add the URL as a custom repository of type **Integration**.
2. Install the latest stable release and restart Home Assistant Core.
3. [Set up BookBeat](https://my.home-assistant.io/redirect/config_flow_start/?domain=bookbeat) under **Settings → Devices & services → Add integration**. Select the country where the account was registered. Use a trusted connection. If BookBeat requires interactive verification, sign in on its website from the same network and try again.

Install future updates through Marketplace or HACS and restart Core. For a manual installation, copy `custom_components/bookbeat` into your Home Assistant configuration directory, check the configuration and restart Core. When switching to managed updates, back up your files first. The installer can overwrite local edits. Keep the existing BookBeat configuration entry.

## Account country in version 1.3

Select the country where you registered your BookBeat account, independently of the interface language. Home Assistant suggests its system country when supported. You can configure one account with all its profiles.

All 30 [BookBeat markets](https://www.bookbeat.com/market) are listed. The payment sensor displays the amount from BookBeat in the selected market’s billing currency without converting it.

| Currency | Account country |
| --- | --- |
| EUR | Austria, Belgium, Bulgaria, Croatia, Cyprus, Estonia, Finland, France, Germany, Greece, Hungary, Ireland, Italy, Latvia, Lithuania, Luxembourg, Malta, Netherlands, Portugal, Romania, Slovakia, Slovenia, Spain |
| CHF | Switzerland |
| CZK | Czechia |
| DKK | Denmark |
| GBP | United Kingdom |
| NOK | Norway |
| PLN | Poland |
| SEK | Sweden |

**Existing entries** keep using Germany regardless of the current Home Assistant country. Signing in again defaults to the last account country. Entity IDs and statistics are preserved.

Public login pages were checked for all 30 countries. Authenticated requests were verified with a German account and simulated responses for the other countries. Regional plans or sign-in methods may affect individual features.

## Languages

The sign-in flow, errors, sensors, attribute labels and status messages support English, German, French, Spanish, Italian, Dutch, Portuguese (Portugal and Brazil), Swedish, Danish, Norwegian Bokmål, Finnish, Polish, Czech, Turkish, Russian, Ukrainian, Simplified Chinese and Japanese. Home Assistant uses the system language for shared names. Profile names, subscription plans and book titles come directly from BookBeat.

## Upgrading from 1.1

Entity IDs and attribute keys stay the same. Update automations and templates that compare raw sensor states. Use `state_translated(entity_id)` to display a localized status in a template.

| Previous state | New state |
| --- | --- |
| Aktiv / Keine Verlängerung | `active` / `not_renewing` |
| Aufgebraucht / Bis Periodenende | `exhausted` / `through_period` |
| Estimated date | `YYYY-MM-DD` |

## What you can track

- Each profile has 11 sensors for remaining time, time used, allowance, percentage used, paid-through date, days left, daily average, daily budget, estimated coverage, renewal and audiobook count. Remaining time stops at zero and the percentage at 100%. Time used includes any overrun.
- The daily budget includes today and excludes the next billing day. The average includes all days since the start of the period, assuming a 30-day period if the start is missing. The estimate uses that average from tomorrow. It stays unknown until there is usage.
- The audiobook count includes unfinished books. The live `titel` attribute contains `name` and `dauer` for each audiobook. E-books are excluded from the list. Total usage includes all formats charged by BookBeat.
- Four shared sensors show the plan, renewal status, next payment date and total amount in the selected market’s billing currency. A missing amount stays unknown. The paid-through date does not confirm payment.

Hours refresh every 15 minutes. Subscription details are cached for up to two hours and titles for the current period. The remaining time can still update if a secondary request fails.

## Dashboard and privacy

[English](media.example.json) and [German](medien.example.json) examples each define one Sections view with built-in cards. Replace both profile names and all example entity IDs, including those in Markdown. Daily and monthly charts use changes in recorded consumption. Statistics start when you install the integration.

Home Assistant stores session data and profile identifiers. Protect your backups. Sessions may require signing in again. Anyone with access to the audiobook sensors can see their titles. Recorder excludes the title list.

## Development and removal

With Python 3.12 or later and `aiohttp` installed, run `python -m unittest discover -s tests -v`. Tests use sample data without signing in.

To uninstall, remove the dashboard cards and the configuration entry under Devices & services. Uninstall through Marketplace or HACS, or delete the manually installed `custom_components/bookbeat` directory. Restart Core.

[Report issues](https://github.com/Xrlwyzz/ha-bookbeat/issues) without passwords, cookies, personal details or unredacted logs. This independent project is distributed under the [MIT license](LICENSE) and has no affiliation with BookBeat.
