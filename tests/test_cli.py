import unittest

from embed_preview.cli import render_page


class RenderPageTests(unittest.TestCase):
    def test_wraps_embed_in_the_responsive_preview_layout(self):
        embed_html = '<blockquote class="instagram-media">real API embed</blockquote>'

        page = render_page(embed_html)

        self.assertTrue(page.startswith("<!doctype html>"))
        self.assertIn('<meta name="viewport"', page)
        self.assertIn("Your post,", page)
        self.assertIn("Client review", page)
        self.assertNotIn("Official API", page)
        self.assertNotIn("No access token", page)
        self.assertNotIn("oEmbed", page)
        self.assertIn(embed_html, page)
        self.assertEqual(page.count(embed_html), 1)


if __name__ == "__main__":
    unittest.main()
