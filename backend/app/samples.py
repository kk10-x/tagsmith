"""A demo script that deliberately trips several lint rules.

Used as the frontend's default content so the tool shows something meaningful
on first load, and as a fixture in the tests.
"""

SAMPLE_SCRIPT = """[cheerful] Welcome to Tagsmith, the linter for your voice scripts!
[WHISPERS] This line uses an uppercase tag by mistake.
[excited] I can't believe it [sad] but also this makes me want to cry.
[laughts] Wait, that tag is misspelled.
Here is a totally over-tagged line [happy] [loudly] [fast] [dramatically] you see?
And finally, a clean closing line. [sighs]
"""
