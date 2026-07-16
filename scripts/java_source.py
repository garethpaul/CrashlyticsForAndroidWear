"""Read Java source with comments blanked, for the static contract gates.

Every gate in this repo read Java source raw and asserted substrings, occurrence
counts and `find()`-index orderings against it. That makes a commented-out
statement satisfy its own assertion: the literal is byte-identical inside `//` or
`/* ... */`, so the count stays the same, the ordering stays the same, and the
gate passes while the code is dead.

Verified before this module existed -- commenting a single line:

    //CrashlyticsInitializer.initialize(this);

left `make check` at exit 0, printing both "Crashlytics Wear build baseline checks
passed." and, in the same run, "Rejected hostile cold-start mutation:
removed-application-registration". Crashlytics never initialised at all.

The mutation harnesses cannot catch this either: they use exact-whitespace
`str.replace()`, and commenting leaves the searched line byte-identical, so they
keep reporting mutations as rejected.

Comments are blanked to spaces rather than removed so that the index-based
ordering assertions (`source.index("super.onCreate();") > source.index(...)`)
stay meaningful -- every retained character keeps its original offset.

String and character literals are scanned, not just pattern-matched, because a
`//` inside a string is not a comment. A naive `//[^\n]*` regex blanks the rest of
the line for `String url = "https://example.com";`, which would fail a contract
against correct source. No live Java in this repo currently contains `//` inside a
string literal -- the only match sits inside a Javadoc block, where blanking is
correct -- so this is defensive rather than load-bearing today.

`ios-touch-id` in this account is the reference implementation of this idea for
Swift; this is the Java equivalent.
"""


def strip_java_comments(text):
    """Return `text` with Java comments replaced by spaces, preserving offsets.

    Newlines are kept so line numbers and index-based orderings are unchanged.
    String literals, character literals and their escapes are skipped, so a `//`
    or `/*` inside a literal is not mistaken for a comment.
    """
    out = []
    index = 0
    length = len(text)
    while index < length:
        char = text[index]

        # Line comment: blank to end of line, keeping the newline.
        if char == "/" and text.startswith("//", index):
            while index < length and text[index] != "\n":
                out.append(" ")
                index += 1
            continue

        # Block comment: blank through the terminator, keeping newlines.
        if char == "/" and text.startswith("/*", index):
            end = text.find("*/", index + 2)
            end = length if end == -1 else end + 2
            for inner in text[index:end]:
                out.append("\n" if inner == "\n" else " ")
            index = end
            continue

        # String or character literal: copy verbatim, honouring escapes, so that
        # a // or /* inside it is never treated as a comment.
        if char in ('"', "'"):
            quote = char
            out.append(char)
            index += 1
            while index < length:
                current = text[index]
                out.append(current)
                index += 1
                if current == "\\" and index < length:
                    out.append(text[index])
                    index += 1
                    continue
                if current == quote or current == "\n":
                    break
            continue

        out.append(char)
        index += 1

    return "".join(out)


def read_java(path, encoding="utf-8"):
    """Read a Java source file with its comments blanked out."""
    return strip_java_comments(path.read_text(encoding=encoding))
