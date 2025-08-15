import pytest
from src.logger import Logger
import tempfile

def test_log(tmp_path):
    log_file = tmp_path / "log.txt"
    logger = Logger(logfile=str(log_file))
    logger.log("Test message")
    content = log_file.read_text()
    assert "Test message" in content
