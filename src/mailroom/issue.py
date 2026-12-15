# The issue: reading an issue file into text.


def read_issue(path: str) -> str:
    with open(path) as file:
        return file.read()
