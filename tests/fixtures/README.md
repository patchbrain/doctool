# Test Fixtures

This directory holds real Word-generated `.docx` files for integration testing.
Programmatic fixtures in `tests/conftest.py` are sufficient for all unit tests.
The files below are required only for integration tests that verify real-Word
style inheritance and namespace behavior.

---

## Required Word-Generated Files

### `style_based_refs.docx`

**Purpose:** Verify that `FieldExtractor` detects superscript status via the
`FootnoteReference` character style (style-inherited path), not just inline
`w:vertAlign`.

**How to create (Microsoft Word):**

1. Open Microsoft Word and create a blank document.
2. Type `See references ` (with a trailing space).
3. Create a numbered list somewhere in the document with at least 3 items
   (e.g., in a second paragraph, type `1.`, `2.`, `3.` as a numbered list).
4. Place the cursor after `See references `.
5. Go to **Insert > Cross-reference**.
6. In the dialog, set **Reference type** to `Numbered item` and
   **Insert reference to** to `Paragraph number`.
7. Select item 1 and click **Insert**. Repeat for items 2 and 3.
8. Click **Close**.
9. Save the file as `style_based_refs.docx` in this directory
   (`tests/fixtures/style_based_refs.docx`).

**What it must contain:**

- At least 2 REF cross-reference fields whose result runs carry the
  `FootnoteReference` character style (or its localized equivalent).
- No inline `w:vertAlign w:val="superscript"` on those runs — the superscript
  status must come entirely from the character style in `styles.xml`.

---

### `consecutive_refs.docx`

**Purpose:** Word-native version of the `[1][2][3]` consecutive reference
pattern for namespace and style verification against real Word output.

**How to create (Microsoft Word):**

1. Open Microsoft Word and create a blank document.
2. Create a numbered list with at least 3 items.
3. In a separate paragraph, type `See `.
4. Insert 3 consecutive cross-references (Insert > Cross-reference) to the
   3 numbered list items, with no text between them.
5. Save as `consecutive_refs.docx` in this directory.

**What it must contain:**

- Exactly 3 REF fields in a single paragraph.
- Each field's result run is superscript (inline or via style).
- No visible text between the three fields.

---

## Locale Note

Word on Chinese-locale systems may use a different character style name than
`FootnoteReference`. The `build_style_map()` function in `extractor.py` scans
ALL character styles for `vertAlign=superscript` rather than matching by name,
so locale differences are handled automatically.

---

## Running Integration Tests

Run unit tests only (skips tests that require Word-generated fixtures):

```bash
pytest tests/test_extractor.py -x -q -m "not requires_word_fixture"
```

Run the full suite (Word-fixture tests are skipped if the file is absent):

```bash
pytest tests/test_extractor.py -x -q
```

The skip-marked test (`test_detects_style_inherited_superscript_from_word_file`)
uses `@pytest.mark.skipif` with a file-existence check, so it is counted as
`skipped` (not `failed`) when `style_based_refs.docx` is not present.
