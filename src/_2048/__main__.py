"""Launch FUSE, a 2048 demo with drawn artwork, generated sound and Metal effects.

Start with Game.slide in game.py for the rules. Console in content_view.py
connects those rules to swipe gestures and animates the result.
"""

from views import Window

from _2048.content_view import content

app = Window(content)
app.show()
