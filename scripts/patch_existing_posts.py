"""Bring blog posts generated from an older s3/blog/template.html up to date.

Every blog/{date}.html has the template's markup and CSS baked in at
generation time, so a later template change only reaches new posts. This
applies the template changes made since then to existing posts:

  1. Inserts the template's "KaiOS-sized screens" @media block right before
     the post's </style>.
  2. Removes the "Back to today's puzzle" link and its a.back-link CSS rule
     (dropped from the template -- inside the KaiOS app it led to the
     website, not back into the app).

Nothing else in the post (Gemini copy, words, chart script) is touched, and
nothing is regenerated. Safe to re-run: each change is skipped on posts that
already have it.

Local files only, no AWS calls. Typical use, from this directory:

    aws s3 sync s3://<bucket>/blog/ blog-posts/ --exclude "*" --include "20*.html"
    python3 patch_existing_posts.py ../s3/blog/template.html blog-posts/
    aws s3 cp blog-posts/ s3://<bucket>/blog/ --recursive --exclude "*" \\
        --include "20*.html" --content-type "text/html; charset=utf-8"
"""

import re
import sys
from pathlib import Path

BLOCK_START = "  /* KaiOS-sized screens."
HAS_BLOCK = "@media (max-width: 240px)"
BACK_LINK = '    <a class="back-link" href="../index.html">&larr; Back to today\'s puzzle</a>\n'
BACK_LINK_CSS = "  a.back-link {\n    color: #0474ba;\n    text-decoration: none;\n    font-size: 0.9rem;\n  }\n"
DATED_POST = re.compile(r"^\d{4}-\d{2}-\d{2}\.html$")


def extract_block(template_text):
    start = template_text.find(BLOCK_START)
    end = template_text.find("</style>", start)
    if start == -1 or end == -1:
        sys.exit(f"Couldn't find the block starting with {BLOCK_START!r} in the template")
    return template_text[start:end]


def main():
    if len(sys.argv) != 3:
        sys.exit("usage: python3 patch_existing_posts.py <template.html> <posts-dir>")
    block = extract_block(Path(sys.argv[1]).read_text(encoding="utf-8"))
    posts = sorted(p for p in Path(sys.argv[2]).iterdir() if DATED_POST.match(p.name))

    added_block = removed_link = unchanged = 0
    for post in posts:
        text = post.read_text(encoding="utf-8")
        original = text
        if HAS_BLOCK not in text:
            if text.count("</style>") != 1:
                print(f"WARNING: {post.name} doesn't have exactly one </style>, CSS block not added")
            else:
                text = text.replace("</style>", block + "</style>")
                added_block += 1
        if BACK_LINK in text:
            text = text.replace(BACK_LINK, "").replace(BACK_LINK_CSS, "")
            removed_link += 1
        if text == original:
            unchanged += 1
        else:
            post.write_text(text, encoding="utf-8")

    print(
        f"{added_block} got the CSS block, {removed_link} had the back link removed, "
        f"{unchanged} already up to date, {len(posts)} dated posts total"
    )


if __name__ == "__main__":
    main()
