# nodriver compatibility monitor

A weekly check that [nodriver](https://github.com/ultrafunkamsterdam/nodriver) still works with the latest nodriver release and the current stable Google Chrome.

Every Monday, a GitHub Actions workflow installs the newest nodriver from PyPI and stable Chrome, runs a small smoke-test suite against a local test page, and commits the results to this README. Unofficial community project, not affiliated with the nodriver project.

## Latest results

<!-- RESULTS:START -->
No results yet.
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

The workflow [`.github/workflows/compat.yml`](.github/workflows/compat.yml) runs every Monday at 03:30 UTC (09:00 IST) and can also be started by hand from the Actions tab. GitHub may start scheduled runs later than the planned time.

## Learn more

- Free 4-page sample: https://haniniverse74.gumroad.com/l/nodriver-free-sample
- Python Browser Automation Cookbook: https://versatilesparks.qzz.io/books/cookbook/
- Browser Automation Playbook: https://versatilesparks.qzz.io/books/playbook/

## License

MIT
