"""Tests for FieldInfo and MergeGroup dataclasses and public API importability."""


def test_fieldinfo_instantiation():
    """FieldInfo can be instantiated with all required fields."""
    from processor.models import FieldInfo

    fi = FieldInfo(
        bookmark_name="_Ref1",
        display_number=1,
        is_superscript=True,
        runs=[],
        paragraph_index=0,
    )
    assert fi.bookmark_name == "_Ref1"
    assert fi.display_number == 1
    assert fi.is_superscript is True
    assert fi.runs == []
    assert fi.paragraph_index == 0


def test_mergegroup_selected_default():
    """MergeGroup.selected defaults to True."""
    from processor.models import MergeGroup

    mg = MergeGroup(
        paragraph_index=0,
        paragraph_snippet="text [1][2]",
        fields=[],
        before="[1][2]",
        after="[1-2]",
    )
    assert mg.paragraph_index == 0
    assert mg.paragraph_snippet == "text [1][2]"
    assert mg.fields == []
    assert mg.before == "[1][2]"
    assert mg.after == "[1-2]"
    assert mg.selected is True


def test_mergegroup_deselected():
    """MergeGroup can be constructed with selected=False."""
    from processor.models import MergeGroup

    mg = MergeGroup(
        paragraph_index=0,
        paragraph_snippet="text [1][2]",
        fields=[],
        before="[1][2]",
        after="[1-2]",
        selected=False,
    )
    assert mg.selected is False


def test_public_api_importable():
    """analyze and apply_merges are importable and callable."""
    from processor import analyze, apply_merges

    assert callable(analyze)
    assert callable(apply_merges)


def test_models_importable():
    """FieldInfo and MergeGroup are importable from processor.models."""
    from processor.models import FieldInfo, MergeGroup

    assert FieldInfo is not None
    assert MergeGroup is not None
