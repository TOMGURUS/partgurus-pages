# partgurus-pages

Plain HTML pages for PartGurus shops: one company page and one page per video.

Shop details live in `data/`. Run `python3 build.py` to rebuild the pages in `shops/`.
Google may list the pages. Set `LISTED` in `build.py` to `False` to ask it not to. Each build also rewrites `sitemap.xml`.
