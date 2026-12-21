from click.testing import CliRunner

from veritas.backends.base import Attestation
from veritas.cli import main
from veritas.log import TamperEvidentLog


def test_status_on_an_empty_log_reports_the_path_and_the_count_and_no_root(tmp_path):
    log = tmp_path / "log.jsonl"
    result = CliRunner().invoke(main, ["status", "--log", str(log)])
    assert result.exit_code == 0, result.output
    assert "Veritas Log Status" in result.output
    assert "Log Path" in result.output
    assert "Entries" in result.output
    assert "Merkle Root" not in result.output


def test_status_on_a_log_with_entries_reports_a_merkle_root_and_the_models(tmp_path):
    log_path = tmp_path / "log.jsonl"
    log = TamperEvidentLog(log_path)
    log.append(Attestation(commitment=b"\x01" * 32, model_id="model-alpha", backend_type="commit-only"))
    result = CliRunner().invoke(main, ["status", "--log", str(log_path)])
    assert result.exit_code == 0, result.output
    assert "Merkle Root" in result.output
    assert "model-alpha" in result.output
