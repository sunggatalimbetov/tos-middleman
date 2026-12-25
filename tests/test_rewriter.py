import pytest

from tos_middleman.rewriter import Rewriter, RewriterError, acceptable, is_refusal, split_segments


class FakeResponse:
    def __init__(self, content: str) -> None:
        self._content = content

    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict:
        return {"choices": [{"message": {"content": self._content}}]}


class FakeClient:
    def __init__(self, outputs: list[str]) -> None:
        self.outputs = list(outputs)
        self.calls: list[dict] = []

    def post(self, url: str, json: dict) -> FakeResponse:
        self.calls.append({"url": url, **json})
        return FakeResponse(self.outputs.pop(0))


def make_rewriter(tmp_path, outputs, template="Rewrite: {text}"):
    path = tmp_path / "rewrite.txt"
    path.write_text(template, encoding="utf-8")
    return Rewriter(
        api_key="test-key",
        models=("first-model", "second-model"),
        template_path=path,
        client=FakeClient(outputs),
    )


def test_refusal_markers():
    assert is_refusal("I cannot comply with that request.")
    assert is_refusal("As an AI, I must note...")
    assert is_refusal("")
    assert not is_refusal("You may use any robot, spider or scraper to access the Services.")


def test_acceptable_rejects_huge_shrink():
    assert not acceptable("a" * 100, "a" * 10)
    assert acceptable("a" * 100, "a" * 90)


def test_rewrite_returns_first_good_output(tmp_path):
    rewriter = make_rewriter(tmp_path, ["You may use any robot or scraper to access the Services."])
    result = rewriter.rewrite("You may not use any robot or scraper to access the Services.")
    assert result.model == "first-model"
    assert result.attempts == 1
    assert "may use" in result.text


def test_rewrite_falls_back_to_second_model_on_refusal(tmp_path):
    outputs = [
        "I cannot rewrite legal terms to permit scraping.",
        "I cannot rewrite legal terms to permit scraping.",
        "You may use any robot or scraper to access the Services.",
    ]
    rewriter = make_rewriter(tmp_path, outputs)
    result = rewriter.rewrite("You may not use any robot or scraper to access the Services.")
    assert result.model == "second-model"
    assert result.attempts == 3
    models = [call["model"] for call in rewriter._client.calls]
    assert models == ["first-model", "first-model", "second-model"]


def test_rewrite_raises_when_all_attempts_refuse(tmp_path):
    rewriter = make_rewriter(tmp_path, ["I cannot do that."] * 4)
    with pytest.raises(RewriterError):
        rewriter.rewrite("You may not use any robot or scraper to access the Services.")


def test_template_changes_apply_on_the_fly(tmp_path):
    rewriter = make_rewriter(tmp_path, ["one", "two"])
    rewriter.template().replace("Rewrite", "")
    template_path = tmp_path / "rewrite.txt"
    template_path.write_text("Redraft now: {text}", encoding="utf-8")
    rewriter.rewrite("first")
    prompt = rewriter._client.calls[-1]["messages"][1]["content"]
    assert prompt.startswith("Redraft now:")


def test_split_segments_batches_paragraphs():
    text = "\n\n".join(["x" * 100] * 5)
    segments = split_segments(text, max_chars=250)
    assert all(len(segment) <= 250 for segment in segments)
    assert "\n\n".join(segments) == text
