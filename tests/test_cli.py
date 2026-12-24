from cli import main


def test_cli_demo(capsys):
    assert main(["--type", "caption", "--topic", "coffee"]) == 0
    captured = capsys.readouterr()
    assert "#" in captured.out
    assert "words" in captured.err


def test_cli_writes_file(tmp_path):
    out = tmp_path / "post.md"
    assert main(["--type", "blog", "--topic", "gardening", "--output", str(out)]) == 0
    assert out.read_text().startswith("# ")


def test_cli_empty_topic_returns_error(capsys):
    assert main(["--topic", "  "]) == 1
    assert "error" in capsys.readouterr().err


def test_cli_missing_key(monkeypatch, capsys):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    assert main(["--topic", "x", "--provider", "openai"]) == 1
    assert "OPENAI_API_KEY" in capsys.readouterr().err
