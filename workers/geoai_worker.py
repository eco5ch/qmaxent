"""GeoAI setup/inference jobs. Never import the AI stack into QGIS."""

import hashlib
import json
import os
import platform
import shutil
import tempfile
import threading
import urllib.request
import zipfile
from pathlib import Path

from qgis.PyQt.QtCore import QProcess, QProcessEnvironment, QThread, pyqtSignal

ROOT = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "QMaxent" / "GeoAI"
ENGINE = Path(__file__).resolve().parents[1] / "geoai"
LOCK = ENGINE / "windows-cpu.lock"
PYTHON_VERSION = "3.12.15"
UV_VERSION = "0.13.7"
UV_SHA256 = "0cdc5b38fe5a8168ed6a25814f5ba43c21d313dd3187314fccb37b7cec46e021"
UV_ARCHIVE = "uv-x86_64-pc-windows-msvc.zip"


def _packages(device):
    if device == "cpu":
        return LOCK.read_bytes()
    if device != "cuda":
        raise ValueError("Unknown GeoAI device")
    lines = LOCK.read_text(encoding="utf8").splitlines()
    for package, version, digest in (
        ("torch", "2.10.0", "fbde8f6a9ec8c76979a0d14df21c10b9e5cab6f0d106a73ca73e2179bc597cae"),
        (
            "torchvision",
            "0.25.0",
            "068e519838b4a8b32a09521244b170edd8c2ac9eeb6538b7bf492cd70e57ebf5",
        ),
    ):
        idx = next(i for i, line in enumerate(lines) if line.startswith(package + " @ "))
        lines[idx] = (
            f"{package} @ https://download-r2.pytorch.org/whl/cu128/{package}-{version}%2Bcu128-cp312-cp312-win_amd64.whl "
            + chr(92)
        )
        lines[idx + 1] = "    --hash=sha256:" + digest
    return ("\n".join(lines) + "\n").encode()


def geoai_status(device="cpu"):
    supported = os.name == "nt" and platform.machine().lower() in ("amd64", "x86_64")
    ready = False
    python = None
    if supported:
        try:
            marker = json.loads(
                (ROOT / ("cuda.json" if device == "cuda" else "ready.json")).read_text(
                    encoding="utf-8"
                )
            )
            environment = (ROOT / marker["environment"]).resolve()
            exe = environment / "Scripts" / "python.exe"
            ready = (
                environment.parent == ROOT.resolve()
                and exe.is_file()
                and marker["lock_sha256"] == hashlib.sha256(_packages(device)).hexdigest()
                and marker["python_version"] == PYTHON_VERSION
            )
            python = str(exe) if ready else None
        except (OSError, ValueError, KeyError, TypeError):
            pass
    return dict(
        supported=supported,
        ready=ready,
        python=python,
        directory=str(ROOT),
        device=device,
        python_version=PYTHON_VERSION,
    )


class GeoAIWorker(QThread):
    progress = pyqtSignal(int, str)
    log = pyqtSignal(str)
    result = pyqtSignal(bool, str, dict)

    def __init__(self, config):
        super().__init__()
        self.config = config
        self._stop = threading.Event()

    @property
    def _cancelled(self):
        return self._stop.is_set()

    def cancel(self):
        self._stop.set()

    def _check(self):
        if self._cancelled:
            raise InterruptedError("Cancelled")

    def _environment(self):
        env = QProcessEnvironment()
        # Do not inherit QGIS/OSGeo's PATH, Qt, Python, GDAL or PROJ overrides.
        for key in (
            "SYSTEMROOT",
            "WINDIR",
            "COMSPEC",
            "TEMP",
            "TMP",
            "USERPROFILE",
            "USERNAME",
            "USERDOMAIN",
            "HOMEDRIVE",
            "HOMEPATH",
            "NUMBER_OF_PROCESSORS",
            "LOCALAPPDATA",
            "APPDATA",
            "PROGRAMDATA",
            "SYSTEMDRIVE",
            "HTTPS_PROXY",
            "HTTP_PROXY",
            "ALL_PROXY",
            "NO_PROXY",
            "SSL_CERT_FILE",
        ):
            if key in os.environ:
                env.insert(key, os.environ[key])
        system = os.environ.get("SystemRoot", r"C:\Windows")
        if not env.contains("USERNAME"):
            env.insert("USERNAME", Path.home().name or "QMaxent")
        env.insert("PATH", os.pathsep.join((str(Path(system) / "System32"), system)))
        for key, value in {
            "UV_CACHE_DIR": str(ROOT / "package-cache"),
            "UV_PYTHON_INSTALL_DIR": str(ROOT / "python"),
            "UV_NO_CONFIG": "1",
            "UV_NO_PROGRESS": "1",
            "UV_SYSTEM_CERTS": "1",
            "PYTHONUTF8": "1",
            "PYTHONNOUSERSITE": "1",
            "HF_HOME": str(ROOT / "models" / "huggingface"),
            "TORCH_HOME": str(ROOT / "models" / "torch"),
        }.items():
            env.insert(key, value)
        return env

    def _command(self, exe, args):
        self._check()
        process = QProcess()
        process.setProcessEnvironment(self._environment())
        process.setWorkingDirectory(str(ROOT))
        process.setProcessChannelMode(QProcess.MergedChannels)
        process.start(str(exe), list(map(str, args)))
        if not process.waitForStarted(5000):
            raise RuntimeError(process.errorString())
        pending = b""
        tail = ""

        def report(line):
            nonlocal tail
            line = line.decode("utf-8", "replace").strip()
            if not line:
                return
            if line.startswith("QMAXENT_PROGRESS "):
                _, value, message = line.split(" ", 2)
                self.progress.emit(int(value), message)
            else:
                tail = line[-500:]
                self.log.emit(line[:2000])

        try:
            while process.state() != QProcess.NotRunning:
                self._check()
                process.waitForReadyRead(150)
                lines = (
                    (pending + bytes(process.readAllStandardOutput()))
                    .replace(b"\r", b"\n")
                    .split(b"\n")
                )
                pending = lines.pop()
                for line in lines:
                    report(line)
            for line in (pending + bytes(process.readAllStandardOutput())).splitlines():
                report(line)
            self._check()
            if process.exitStatus() != QProcess.NormalExit or process.exitCode() != 0:
                raise RuntimeError(f"GeoAI process failed ({process.exitCode()}): {tail}")
        finally:
            if process.state() != QProcess.NotRunning:
                process.kill()
                process.waitForFinished(5000)

    def _install(self):
        device = self.config.get("device", "cpu")
        cuda = device == "cuda"
        status = geoai_status(device)
        if not status["supported"]:
            raise RuntimeError("This GeoAI installer supports Windows x64 only.")
        if status["ready"]:
            return status
        ROOT.mkdir(parents=True, exist_ok=True)
        self.progress.emit(5, "Downloading and verifying the Python setup tool…")
        url = f"https://github.com/astral-sh/uv/releases/download/{UV_VERSION}/{UV_ARCHIVE}"
        with tempfile.TemporaryDirectory(prefix="setup-", dir=ROOT) as directory:
            archive = Path(directory) / UV_ARCHIVE
            digest = hashlib.sha256()
            with urllib.request.urlopen(url, timeout=30) as response, archive.open("wb") as stream:
                while True:
                    self._check()
                    chunk = response.read(256 * 1024)
                    if not chunk:
                        break
                    digest.update(chunk)
                    stream.write(chunk)
            if digest.hexdigest() != UV_SHA256:
                raise RuntimeError("GeoAI installer checksum mismatch.")
            uv = Path(directory) / "uv.exe"
            with zipfile.ZipFile(archive) as package:
                (member,) = [name for name in package.namelist() if name.split("/")[-1] == "uv.exe"]
                uv.write_bytes(package.read(member))
            self.progress.emit(20, "Preparing the managed Python runtime…")
            self._command(uv, ["python", "install", PYTHON_VERSION, "--no-bin", "--no-registry"])
            # uv venv must stay at the path at which it was built.
            env_path = Path(tempfile.mkdtemp(prefix="env-", dir=ROOT)).resolve()
            try:
                self._command(
                    uv, ["venv", "--managed-python", "--python", PYTHON_VERSION, env_path]
                )
                python = env_path / "Scripts" / "python.exe"
                self.progress.emit(35, f"Installing {device.upper()} packages…")
                requirements = Path(directory) / "requirements.txt"
                requirements.write_bytes(_packages(device))
                self._command(
                    uv,
                    [
                        "pip",
                        "sync",
                        "--python",
                        python,
                        "--only-binary",
                        ":all:",
                        "--no-binary",
                        "antlr4-python3-runtime",
                        "--build-constraints",
                        ENGINE / "build-constraints.txt",
                        "--require-hashes",
                        "--default-index",
                        "https://pypi.org/simple",
                        requirements,
                    ],
                )
                self.progress.emit(90, "Checking both models in the isolated Python process…")
                self._command(
                    python,
                    [
                        "-I",
                        "-X",
                        "utf8",
                        "-u",
                        ENGINE / "runner.py",
                        "--check-cuda" if cuda else "--check",
                    ],
                )
                self._check()
                marker = Path(directory) / "ready.json"
                marker.write_text(
                    json.dumps(
                        dict(
                            environment=env_path.name,
                            python_version=PYTHON_VERSION,
                            lock_sha256=hashlib.sha256(requirements.read_bytes()).hexdigest(),
                        )
                    ),
                    encoding="utf-8",
                )
                os.replace(marker, ROOT / ("cuda.json" if cuda else "ready.json"))
            except Exception:
                # Only remove the fresh staging directory we own, not the active environment.
                if env_path.parent == ROOT.resolve() and env_path.name.startswith("env-"):
                    shutil.rmtree(env_path, ignore_errors=True)
                raise
        return geoai_status(device)

    def _infer(self):
        python = geoai_status(self.config.get("device", "cpu"))["python"]
        if not python:
            raise RuntimeError("Install GeoAI first.")
        with tempfile.TemporaryDirectory(prefix="inference-", dir=ROOT) as directory:
            cfg = Path(directory) / "request.json"
            cfg.write_text(json.dumps(self.config), encoding="utf-8")
            self._command(
                python,
                ["-I", "-X", "utf8", "-u", ENGINE / "runner.py", cfg, directory, ROOT / "models"],
            )
            self._check()
            result = json.loads((Path(directory) / "result.json").read_text(encoding="utf-8"))
            output = Path(self.config["output"])
            # Publish only after inference and copying have succeeded.
            staged = Path(directory) / ("output" + output.suffix.lower())
            with tempfile.NamedTemporaryFile(
                prefix=".qmaxent-", suffix=output.suffix, dir=output.parent, delete=False
            ) as temporary:
                pending = Path(temporary.name)
            try:
                with staged.open("rb") as source, pending.open("wb") as destination:
                    while True:
                        self._check()
                        chunk = source.read(1024 * 1024)
                        if not chunk:
                            break
                        destination.write(chunk)
                self._check()
                if self.config["model"] == "omniwatermask" and self.config.get("overwrite", True):
                    if output.resolve() == Path(self.config["input"]).resolve():
                        raise ValueError("Input and output must differ.")
                    pending.replace(output)
                else:
                    pending.rename(output)  # Windows rejects an existing destination.
            finally:
                pending.unlink(missing_ok=True)
            result["path"] = str(output)
            return result

    def run(self):
        try:
            result = self._install() if self.config.get("install") else self._infer()
            self.result.emit(
                True,
                "GeoAI installation ready."
                if self.config.get("install")
                else "GeoAI result saved.",
                result,
            )
        except InterruptedError:
            self.result.emit(False, "Cancelled", {})
        except Exception as exc:
            self.result.emit(False, str(exc), {})
