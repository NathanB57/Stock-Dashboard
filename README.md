# Closebook
Public US stock dashboard. Edit tickers.json on main to add public symbols. This list is deliberately independent of private research. The Daily close workflow rebuilds data at 4:37 PM Chicago time on weekdays and on pushes to main. Quotes are dated closing prices from Stock Analysis, excluding dividends. A failed refresh leaves the prior deployment live. GitHub can disable scheduled jobs after 60 days of public repository inactivity. Check Actions if dates stop advancing.

Choose Settings → Pages → Source → GitHub Actions, then run Daily close. No secrets or paid services required. To preview locally run python refresh.py followed by python -m http.server --directory site.

Monday builds also generate a public brief using Qwen through Ollama on the runner. It summarizes seven days of public headlines and shows dated source links. The brief is stored in site/brief.json and Git history, separate from the private email. Other daily builds reuse it. For new tickers, run Daily close with Regenerate weekly summaries checked. If that step fails, prices can still publish alongside the previous dated brief.

Run pip install beautifulsoup4 and python market.py after refresh.py for the event calendar, financial panels and index overlay. Stock Analysis supplies published dates and financial metrics. The S&P 500 price index comes from FRED (SP500). The comparison uses matching closes and excludes dividends. A delayed index can shorten the displayed period.
