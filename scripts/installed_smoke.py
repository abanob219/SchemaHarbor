"""Verify public CLI, embedded dashboard, and Python retrieval from an installed wheel.

Run from an unrelated directory with the installed schemaharbor CLI on PATH.
Uses only synthetic records and a temporary SQLite file; no native build required.
"""
import json
from pathlib import Path
import shutil
import socket
import subprocess
import tempfile
import time
from urllib.request import Request, urlopen

from schemaharbor import __version__


def main():
    cli = shutil.which("schemaharbor")
    assert cli, "Install a wheel or use pip install . first"
    assert subprocess.check_output([cli, "--version"], text=True).strip() == f"SchemaHarbor {__version__}"
    with tempfile.TemporaryDirectory() as tmp:
        bad = subprocess.run([cli, "demo", "--ranker", "does-not-exist"], cwd=tmp,
                             capture_output=True, text=True)
        assert bad.returncode == 2 and "built executable" in bad.stderr
        bad = subprocess.run([cli, "seed", "--rows", "0"], cwd=tmp,
                             capture_output=True, text=True)
        assert bad.returncode == 2 and "1–5000" in bad.stderr
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    url = f"http://127.0.0.1:{port}"
    with tempfile.TemporaryDirectory() as folder:
        log = Path(folder) / "server.log"
        with log.open("w") as output:
            server = subprocess.Popen(
                [cli, "demo", "--rows", "14", "--python-only", "--port", str(port), "--db", "test.db"],
                cwd=folder, stdout=output, stderr=subprocess.STDOUT
            )
            try:
                for _ in range(150):
                    if server.poll() is not None:
                        raise RuntimeError("Installed server exited unexpectedly")
                    try:
                        with urlopen(url + "/health", timeout=1) as response:
                            assert json.load(response)["version"] == __version__
                            break
                    except OSError:
                        time.sleep(.1)
                else:
                    raise RuntimeError("Installed server not ready")
                lines = log.read_text().splitlines()
                key = next(line.split(": ", 1)[1] for line in lines if line.startswith("LOCAL demo key"))
                assert "Retrieval engine: Python" in lines
                with urlopen(url + "/", timeout=5) as response:
                    assert "SchemaHarbor" in response.read().decode("utf-8")
                def get(path):
                    with urlopen(Request(url + path, headers={"Authorization": f"Bearer {key}"}), timeout=5) as response:
                        return json.load(response)
                assert len(get("/api/tickets/documents")["items"]) == 14
                result = get("/api/tickets/search?q=gateway%20timeout&k=3")
                assert result["engine"] == "python"
                assert "Gateway" in result["hits"][0]["data"]["title"]
                assert "customer_email" not in json.dumps(result)
            finally:
                server.terminate()
                try:
                    server.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    server.kill()
                    server.wait(timeout=5)
    print(f"Installed SchemaHarbor {__version__} smoke test passed: CLI, loopback HTTP, package dashboard, data and Python retrieval.")


if __name__ == "__main__":
    main()
