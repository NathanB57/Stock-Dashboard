# Closebook
Public US stock dashboard. Edit tickers.json on main to add public symbols. This list is deliberately independent of private research. The Daily close workflow rebuilds data at 4:37 PM Chicago time on weekdays and on pushes to main. Quotes are dated closing prices from Stock Analysis, excluding dividends. A failed refresh leaves the prior deployment live. GitHub can disable scheduled jobs after 60 days of public repository inactivity. Check Actions if dates stop advancing.

Choose Settings → Pages → Source → GitHub Actions, then run Daily close. No secrets or paid services required. To preview locally run python refresh.py followed by python -m http.server --directory site.
