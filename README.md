# sebastiandziadzio.com

Minimal static personal site.

- **Static pages** live in `src/` as HTML fragments with a small frontmatter block.
- **Posts** live in `posts/` as Markdown and are converted by **pandoc**.
- Everything is wrapped in `templates/layout.html` — the only copy of the header, nav and footer.
- `build.py` writes `dist/`. `check_links.py` verifies URLs.

**LaTeX renders at build time.** `pandoc --mathml` turns `$...$` and `$$...$$` into MathML,
which browsers typeset natively.

## Requirements

- `pandoc` (`brew install pandoc`)
- Python 3

## Use

```bash
make serve            # build + preview at http://localhost:8000
make build            # build into dist/
make new SLUG=my-post # scaffold posts/YYYY-MM-DD-my-post.md
make clean
```

## Writing a post

Create `posts/YYYY-MM-DD-slug.md`:

```markdown
---
title: How to Merge Models Over Time
date: 2026-09-01
summary: One line, used on /blog/ and in the RSS feed.
---

Prose. Inline math like $\mathcal{L}(\theta)$ and display math:

$$
\mathcal{L}_{\text{total}} = \sum_{t=1}^{T} \lambda_t \mathcal{L}_t(\theta)
$$

Footnotes work.[^1]

[^1]: Like this.
```

Then `make`. It appears at `/blog/slug/`, on `/blog/`, and in `feed.xml`.
`title` and `date` are required; the build fails loudly if either is missing or malformed.

Images go in `static/assets/<post-slug>/` and are referenced as
`/assets/<post-slug>/name.png`. Always set `width` and `height` so the page
doesn't reflow while they load.

## Deployment

`.github/workflows/deploy.yml` installs pandoc, builds, runs the link check, and
publishes to GitHub Pages on every push to `main`. GitHub's built-in Pages builder
only runs Jekyll, which is why the build goes through Actions instead.

The workflow installs whatever pandoc the runner's Ubuntu ships. To pin an exact
version, replace the apt step with a download of a specific `.deb` from
<https://github.com/jgm/pandoc/releases>.

### Pointing the domain here

A custom domain can only be claimed by one repository at a time, so the order matters:

1. In the **old** repo (`sebastiandziadzio.github.io`): Settings → Pages → clear the
   custom domain, and delete its `CNAME` file. Then archive the repo — don't delete it,
   or the name becomes claimable by someone else.
2. In **this** repo: Settings → Pages → Source = GitHub Actions, then set the custom
   domain to `sebastiandziadzio.com`. The `CNAME` file here is already correct.
3. Wait for the Let's Encrypt certificate (minutes, occasionally up to an hour), then
   confirm **Enforce HTTPS** is ticked — it often needs re-ticking after a domain move.

**No DNS changes are needed.** The apex A records already point at GitHub's Pages IPs
and `www` already CNAMEs to `sebastiandziadzio.github.io`; GitHub routes by `Host`
header, so the domain follows whichever repo claims it.

Two optional DNS improvements, both purely additive:

- **IPv6** — add AAAA records for `2606:50c0:8000::153` … `:8003::153`. There are none today.
- **Domain verification** — add the `_github-pages-challenge-sebastiandziadzio` TXT record
  that GitHub shows under Settings → Pages. Prevents anyone else claiming the domain later.

## Still to do

- **Four talk decks need off-site URLs.** They're marked `TODO` in `src/talks.html`,
  with the original file sizes noted. The two YouTube talks already link out.
- **Confirm the Twitter handle.** The old site disagreed with itself: `sbdzdz` in
  `_config.yml` and `sebadzia` in `index.md`. `sbdzdz` is used here because it matches
  the GitHub account, but it's unverified. (The old site's GitHub link,
  `github.com/sebastiandziadzio`, was a 404; the real account is `github.com/sbdzdz`.)
