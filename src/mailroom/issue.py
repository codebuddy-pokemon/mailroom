# The issue: reading an issue file into text.


def read_issue(path):
    with open(path) as file:
        return file.read()
