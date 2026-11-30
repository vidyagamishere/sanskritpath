"""Keep a repo-root pytest run away from the live production suite.

CI runs pytest from backend/ (testpaths = app/tests). tests/sanity is opt-in:

    pytest tests/sanity -c tests/sanity/pytest.ini
"""

collect_ignore = ["tests/sanity"]
