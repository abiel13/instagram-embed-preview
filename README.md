# Instagram Embed Preview

A polished, client-ready view of a public Instagram post or Reel. Run one command, then open the generated page to review the post in a calm, focused layout.

## Try it

Requires Python 3.11+ and an internet connection while generating and viewing the preview.

```console
python -m embed_preview "https://www.instagram.com/p/fA9uwTtkSN/"
```

This is the public post URL from Instagram's documentation. The command creates `preview.html` in the current directory. Open that file in a browser to view the post.

## Live example

[Open the deployed preview](https://instagram-embed-preview.vercel.app). The live site shows the documented sample post; the CLI can generate a local preview for another public post or Reel URL.

## What to expect

- The post is shown in Instagram's own embed format.
- The preview page is responsive and keeps attention on the content.
- Only public posts and Reels that allow embedding can be displayed.

## Run the tests

```console
python -m unittest discover -s tests -v
```

The project has no runtime dependencies. See [technical notes](TECHNICAL_NOTES.md) for implementation details.
