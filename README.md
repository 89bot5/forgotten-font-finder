# forgotten-font-finder

Find free fonts that are old, rarely used and still readable.

The site is two static files in `site/`, hosted on GitHub Pages. On the 2nd of each month, a GitHub Action rebuilds `site/fonts.json` and redeploys. To refresh sooner, open **Actions > Site > Run workflow**.

## Run it locally

```
python3 -m http.server -d site
```

Then open http://localhost:8000.

## Change the legibility ratings

Edit `READABLE` and `HARD_TO_READ` in `scripts/build.py`, push, then run the workflow by hand.

## Where the data comes from

- Dates, licences and style tags: [google/fonts](https://github.com/google/fonts)
- Usage: [google-fonts-analytics-archive](https://github.com/radames/google-fonts-analytics-archive), a daily copy of [Google Fonts analytics](https://fonts.google.com/analytics)

Previews load from Google Fonts, so Google sees visitors' IP addresses.
