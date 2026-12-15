# The issue: one newsletter issue, read from a file.


class Issue:
    def __init__(self, text: str) -> None:
        self.text = text
        # Split once here, so no check has to split the text again.
        self.lines = text.splitlines()

    @property
    def subject(self) -> str:
        # The text after "Subject:" on the first Subject line, or "" if there is none.
        for line in self.lines:
            if line.startswith("Subject:"):
                return line[8:].strip()
        return ""

    @property
    def preview(self) -> str:
        # The text after "Preview:" on line 2, or "" if line 2 is not a Preview line.
        if len(self.lines) < 2 or not self.lines[1].startswith("Preview:"):
            return ""
        return self.lines[1][8:].strip()

    @property
    def body(self) -> str:
        # Everything after the Subject and Preview lines.
        return "\n".join(self.lines[2:]).strip()

    @property
    def links(self) -> list[str]:
        # Every address written as [text](http...).
        found = []
        for part in self.text.split("](")[1:]:
            if part.startswith("http"):
                found = found + [part.split(")")[0]]
        return found

    def personalize(self, first_name: str) -> str:
        # The issue text with the reader's name in place of {{first_name}}.
        return self.text.replace("{{first_name}}", first_name)


def read_issue(path: str) -> Issue:
    with open(path) as file:
        return Issue(file.read())
