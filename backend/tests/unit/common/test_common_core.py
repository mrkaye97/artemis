from artemis.common.core import update_dict


def test_update_dict() -> None:
    assert update_dict({"a": 1, "b": 2}, {"b": 3, "c": 4}) == {"a": 1, "b": 3, "c": 4}
    assert update_dict({"a": 1, "b": 2}, {"c": 4}) == {"a": 1, "b": 2, "c": 4}
    assert update_dict({"a": 1, "b": 2}, {}) == {"a": 1, "b": 2}
    assert update_dict({}, {"c": 4}) == {"c": 4}
    assert update_dict({}, {}) == {}
    assert update_dict({"a": 1, "b": 2}, {"a": 3, "b": 4}) == {"a": 3, "b": 4}
