# alexpadraic.github.io

My personal site. Plain HTML and CSS, with no build step.

- `index.html`: the page, with a short script at the end for the job buttons and folding sections
- `styles.css`: the look. Colors, type sizes and spacing are named at the top, for light and dark
- `images/`: the portrait (light and dark) and symbols. `alex.jpg` is the photo the portrait was drawn from
- `alex-pellas-resume.pdf`: the resume the page links to
- `_scripts/github_activity.py`: draws the GitHub section of the page from GitHub's own contribution counts. Run `python3 _scripts/github_activity.py` from here to refresh it (needs the `gh` CLI, logged in). The underscore keeps the folder off the published site

Changes go to `development` first. Merging `development` into `main` publishes the site.
