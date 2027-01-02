# nodriver compatibility monitor

[![Daily nodriver compatibility check](https://github.com/YasakaH/nodriver-compat/actions/workflows/compat.yml/badge.svg)](https://github.com/YasakaH/nodriver-compat/actions/workflows/compat.yml)
![nodriver + stable Chrome](results/badge.svg)
![nodriver + Chrome Beta](results/badge-beta.svg)

A daily check that [nodriver](https://github.com/ultrafunkamsterdam/nodriver) still works with the latest nodriver release, the current stable Google Chrome and Chrome Beta. Chrome Beta is usually a few weeks ahead of stable, so a failure there is an early warning.

Every day at 09:00 IST, a GitHub Actions workflow installs the newest nodriver from PyPI, stable Chrome and Chrome Beta, runs a small smoke-test suite against a local test page, and commits the results to this README. Unofficial community project, not affiliated with the nodriver project.

**Subscribe to alerts:** when a result flips (pass to fail, or fail to pass) or a new nodriver or Chrome version is tested, an alert is posted on Bluesky and opened as an [alert issue](https://github.com/YasakaH/nodriver-compat/issues?q=label%3Aalert) here. To get them, follow [yasakahanini.bsky.social on Bluesky](https://bsky.app/profile/yasakahanini.bsky.social) and [watch this repository](https://github.com/YasakaH/nodriver-compat) on GitHub (Watch, then All Activity, or Custom and tick Issues).

## Latest results

<!-- RESULTS:START -->

### stable Chrome

![nodriver + stable Chrome status](results/badge.svg)

Last run: **2027-01-02 16:12 IST**. nodriver **0.50.99**, Google Chrome 159.0.8154.112, Python 3.12.16, Linux 7.0.0-1024-azure. Result: **12/12 checks passed**.

| Check | Result | Detail |
|---|---|---|
| launch (headless) | ✅ pass | browser started (headless) on attempt 2 |
| navigate (headless) | ✅ pass | title = 'Compat test page' |
| select (headless) | ✅ pass | #heading found, 3 li.item found, missing selector returned None |
| evaluate (headless) | ✅ pass | list length 3, JSON round-trip ok, user agent: Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) HeadlessChrome/159.0.0.0 Safari/537.36 |
| screenshot (headless) | ✅ pass | PNG written, 6995 bytes |
| cookies (headless) | ✅ pass | cookie 'compat=ok' read, cookies saved to file |
| launch (headed) | ✅ pass | browser started (headed) |
| navigate (headed) | ✅ pass | title = 'Compat test page' |
| select (headed) | ✅ pass | #heading found, 3 li.item found, missing selector returned None |
| evaluate (headed) | ✅ pass | list length 3, JSON round-trip ok, user agent: Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/159.0.0.0 Safari/537.36 |
| screenshot (headed) | ✅ pass | PNG written, 9444 bytes |
| cookies (headed) | ✅ pass | cookie 'compat=ok' read, cookies saved to file |

### Chrome Beta

![nodriver + Chrome Beta status](results/badge-beta.svg)

Last run: **2027-01-02 16:12 IST**. nodriver **0.50.99**, Google Chrome 161.0.8219.4 beta, Python 3.12.16, Linux 7.0.0-1024-azure. Result: **12/12 checks passed**.

| Check | Result | Detail |
|---|---|---|
| launch (headless) | ✅ pass | browser started (headless) |
| navigate (headless) | ✅ pass | title = 'Compat test page' |
| select (headless) | ✅ pass | #heading found, 3 li.item found, missing selector returned None |
| evaluate (headless) | ✅ pass | list length 3, JSON round-trip ok, user agent: Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) HeadlessChrome/161.0.0.0 Safari/537.36 |
| screenshot (headless) | ✅ pass | PNG written, 6995 bytes |
| cookies (headless) | ✅ pass | cookie 'compat=ok' read, cookies saved to file |
| launch (headed) | ✅ pass | browser started (headed) |
| navigate (headed) | ✅ pass | title = 'Compat test page' |
| select (headed) | ✅ pass | #heading found, 3 li.item found, missing selector returned None |
| evaluate (headed) | ✅ pass | list length 3, JSON round-trip ok, user agent: Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/161.0.0.0 Safari/537.36 |
| screenshot (headed) | ✅ pass | PNG written, 9444 bytes |
| cookies (headed) | ✅ pass | cookie 'compat=ok' read, cookies saved to file |

### History

| Date | Channel | nodriver | Chrome | Passed | Run |
|---|---|---|---|---|---|
| 2027-01-02 16:12 IST | beta | 0.50.99 | 161.0.8219.4 beta | ✅ 12/12 | [log](https://github.com/YasakaH/nodriver-compat/actions/runs/53286091405) |
| 2027-01-02 16:12 IST | stable | 0.50.99 | 159.0.8154.112 | ✅ 12/12 | [log](https://github.com/YasakaH/nodriver-compat/actions/runs/53286091405) |
| 2027-01-01 17:07 IST | beta | 0.50.99 | 161.0.8219.4 beta | ✅ 12/12 | [log](https://github.com/YasakaH/nodriver-compat/actions/runs/53133002634) |
| 2027-01-01 17:07 IST | stable | 0.50.99 | 159.0.8154.112 | ✅ 12/12 | [log](https://github.com/YasakaH/nodriver-compat/actions/runs/53133002634) |
| 2026-12-31 19:23 IST | beta | 0.50.99 | 161.0.8219.4 beta | ✅ 12/12 | [log](https://github.com/YasakaH/nodriver-compat/actions/runs/52976618508) |
| 2026-12-31 19:23 IST | stable | 0.50.99 | 159.0.8154.112 | ✅ 12/12 | [log](https://github.com/YasakaH/nodriver-compat/actions/runs/52976618508) |
| 2026-12-31 19:22 IST | beta | 0.50.99 | 161.0.8219.4 beta | ✅ 12/12 | [log](https://github.com/YasakaH/nodriver-compat/actions/runs/52976427325) |
| 2026-12-31 19:22 IST | stable | 0.50.99 | 159.0.8154.112 | ✅ 12/12 | [log](https://github.com/YasakaH/nodriver-compat/actions/runs/52976427325) |
| 2026-12-31 12:57 IST | stable | 0.50.99 | 159.0.8154.112 | ✅ 12/12 | [log](https://github.com/YasakaH/nodriver-compat/actions/runs/52923493483) |
| 2026-12-31 12:40 IST | stable | 0.50.99 | 159.0.8154.112 | ✅ 12/12 | [log](https://github.com/YasakaH/nodriver-compat/actions/runs/52921147820) |
<!-- RESULTS:END -->

## What is tested

Each check runs twice, once in headless mode and once headed (under Xvfb on the GitHub runner):

| Check | What it does |
|---|---|
| launch | starts Chrome with `uc.start()` |
| navigate | opens a local test page with `browser.get()` and checks the title |
| select | finds an element with `tab.select()`, counts items with `tab.select_all()`, and checks that a missing selector returns `None` |
| evaluate | runs JavaScript with `tab.evaluate()`, including a JSON round-trip, and checks the user agent |
| screenshot | saves a PNG with `tab.save_screenshot()` and checks the file |
| cookies | reads a cookie set by the page with `browser.cookies.get_all()` and saves cookies to a file |

The suite uses only the Python standard library besides nodriver, and does not contact any outside website.

## Run it yourself

```bash
pip install nodriver
python tests/smoke.py
```

On a Linux machine without a screen, use `xvfb-run -a python tests/smoke.py` so the headed checks can run.

To run the same check in your own repository, copy `tests/smoke.py` and add a workflow step that runs it.

## Schedule

The workflow [`.github/workflows/compat.yml`](.github/workflows/compat.yml) runs every day at 03:30 UTC (09:00 IST), tests stable Chrome and Chrome Beta, and can also be started by hand from the Actions tab. GitHub may start scheduled runs later than the planned time.

## If a check fails

A failed check means nodriver or Chrome changed something that the smoke tests rely on. The run log shows which check failed and why.

Things to try first:

1. Update nodriver (`pip install --upgrade nodriver`) and Chrome, then run the smoke test again.
2. If only the headed checks fail on a server, make sure a display is available (`xvfb-run -a python your_script.py`).
3. If only headless checks fail after a Chrome update, try headed mode, or the reverse.
4. Start Chrome with a fresh profile folder (`user_data_dir`) to rule out a profile left by an older Chrome version.
5. Compare the failing check with the history table above to see which version introduced the change.

For debugging compatibility problems in your own scripts, see Cookbook recipe 29 (Build Resilient Browser Automation) and Playbook recipe 40 (Diagnose Browser Compatibility):

- Python Browser Automation Cookbook: https://versatilesparks.qzz.io/books/cookbook/?ref=github
- Browser Automation Playbook: https://versatilesparks.qzz.io/books/playbook/?ref=github

## Learn more

- Free 4-page sample: https://haniniverse74.gumroad.com/l/nodriver-free-sample
- Python Browser Automation Cookbook: https://versatilesparks.qzz.io/books/cookbook/
- Browser Automation Playbook: https://versatilesparks.qzz.io/books/playbook/

## License

MIT
