"""
Ядро сканирования: файлы, процессы, хэши, цифровые подписи.
Собирает ТОЛЬКО техническую информацию — без паролей, cookies, личных данных.
"""
import os
import hashlib
import json
import psutil
import subprocess
import time
from pathlib import Path
from dataclasses import dataclass, field
from typing import List, Optional, Callable

# Загрузка баз данных подписей
BASE_DIR = Path(__file__).parent.parent.parent / "data"


def _load_json(filename: str) -> dict:
    path = BASE_DIR / filename
    if path.exists():
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


CHEAT_SIGNATURES: dict = _load_json("cheat_signatures.json")
SUSPICIOUS_PROCESSES: dict = _load_json("suspicious_processes.json")


@dataclass
class SuspiciousItem:
    item_type: str          # "file" | "process" | "hash"
    name: str
    path: str
    reason: str
    risk_level: str         # "low" | "medium" | "high" | "critical"
    details: dict = field(default_factory=dict)


@dataclass
class ScanResult:
    game: str
    scan_type: str          # "quick" | "full" | "folder"
    start_time: float = field(default_factory=time.time)
    end_time: float = 0.0
    files_scanned: int = 0
    processes_scanned: int = 0
    suspicious_items: List[SuspiciousItem] = field(default_factory=list)
    status: str = "ЧИСТО"   # "ЧИСТО" | "ПОДОЗРИТЕЛЬНО" | "ТРЕБУЕТСЯ ПРОВЕРКА"
    risk_score: int = 0

    @property
    def duration(self) -> float:
        return self.end_time - self.start_time if self.end_time else 0.0

    def compute_status(self):
        critical = sum(1 for i in self.suspicious_items if i.risk_level == "critical")
        high = sum(1 for i in self.suspicious_items if i.risk_level == "high")
        medium = sum(1 for i in self.suspicious_items if i.risk_level == "medium")

        self.risk_score = critical * 40 + high * 20 + medium * 5
        if critical > 0 or high >= 2:
            self.status = "ПОДОЗРИТЕЛЬНО"
        elif high > 0 or medium >= 3:
            self.status = "ТРЕБУЕТСЯ ПРОВЕРКА"
        else:
            self.status = "ЧИСТО"


class Scanner:
    """Основной класс сканирования."""

    # Расширения, которые НИКОГДА не проверяем (личные данные)
    SKIP_EXTENSIONS = {
        ".db", ".sqlite", ".sqlite3",  # базы браузеров
        ".json",                        # cookies/данные браузера (если не в игровых путях)
    }
    # Папки, которые полностью пропускаем
    SKIP_DIRS = {
        "AppData\\Local\\Google", "AppData\\Local\\Mozilla",
        "AppData\\Local\\Microsoft\\Edge", "AppData\\Roaming\\Mozilla",
        "AppData\\Roaming\\Google", "Documents", "Pictures",
        "Videos", "Music", "Downloads",
    }

    def __init__(self, game: str, scan_type: str = "quick",
                 progress_callback: Optional[Callable] = None,
                 custom_folder: Optional[str] = None):
        self.game = game.lower()
        self.scan_type = scan_type
        self.progress_callback = progress_callback
        self.custom_folder = custom_folder
        self.result = ScanResult(game=game, scan_type=scan_type)
        self._cancelled = False

    def cancel(self):
        self._cancelled = True

    def _emit_progress(self, current: int, total: int, current_file: str = "", speed: float = 0.0):
        if self.progress_callback:
            self.progress_callback(current, total, current_file, speed)

    def _get_file_hash(self, filepath: str) -> Optional[str]:
        try:
            h = hashlib.sha256()
            with open(filepath, "rb") as f:
                for chunk in iter(lambda: f.read(65536), b""):
                    h.update(chunk)
            return h.hexdigest()
        except (PermissionError, OSError):
            return None

    def _check_digital_signature(self, filepath: str) -> dict:
        """Проверка цифровой подписи через sigcheck / PowerShell (Windows)."""
        result = {"signed": None, "signer": None, "verified": None}
        try:
            cmd = [
                "powershell", "-Command",
                f"Get-AuthenticodeSignature '{filepath}' | Select-Object -Property Status,SignerCertificate | ConvertTo-Json"
            ]
            out = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
            if out.returncode == 0 and out.stdout.strip():
                import json as _json
                data = _json.loads(out.stdout)
                status = data.get("Status", "")
                result["verified"] = (status == "Valid")
                result["signed"] = (status != "NotSigned")
                cert = data.get("SignerCertificate")
                if cert and isinstance(cert, dict):
                    result["signer"] = cert.get("Subject", "")
        except Exception:
            pass
        return result

    def _is_suspicious_filename(self, filename: str, game_key: str) -> Optional[str]:
        """Возвращает причину подозрения или None."""
        name_lower = filename.lower()
        game_data = CHEAT_SIGNATURES.get(game_key, {})
        for cheat in game_data.get("known_cheats", []):
            if cheat.lower() in name_lower:
                return f"Совпадение с известным читом: '{cheat}'"
        # Универсальные ключевые слова
        universal_keywords = [
            "cheat", "hack", "aimbot", "wallhack", "esp", "triggerbot",
            "injector", "loader", "bypass", "spoofer", "hwid_bypass",
            "bhop", "spinbot", "radar", "norecoil", "speedhack", "flyhack"
        ]
        for kw in universal_keywords:
            if kw in name_lower:
                return f"Подозрительное ключевое слово в имени: '{kw}'"
        return None

    def _should_skip_path(self, path_str: str) -> bool:
        path_lower = path_str.lower()
        for skip in self.SKIP_DIRS:
            if skip.lower() in path_lower:
                return True
        return False

    def _get_scan_paths(self) -> List[str]:
        """Возвращает пути для сканирования в зависимости от режима."""
        if self.custom_folder:
            return [self.custom_folder]

        game_data = CHEAT_SIGNATURES.get(self.game, {})
        suspicious_paths = game_data.get("suspicious_paths", [])

        user_home = Path.home()
        paths = []

        if self.scan_type == "quick":
            # Только игровые папки
            for sp in suspicious_paths:
                for drive in ["C:\\", "D:\\"]:
                    candidate = Path(drive) / sp
                    if candidate.exists():
                        paths.append(str(candidate))
            # + Desktop и Downloads (быстрая проверка)
            for folder in ["Desktop", "Downloads"]:
                p = user_home / folder
                if p.exists():
                    paths.append(str(p))

        elif self.scan_type == "full":
            # Игровые папки + весь AppData + Program Files
            for sp in suspicious_paths:
                for drive in ["C:\\", "D:\\"]:
                    candidate = Path(drive) / sp
                    if candidate.exists():
                        paths.append(str(candidate))
            appdata = user_home / "AppData"
            if appdata.exists():
                paths.append(str(appdata))
            for pf in ["C:\\Program Files", "C:\\Program Files (x86)"]:
                if Path(pf).exists():
                    paths.append(pf)

        return paths

    def scan_files(self) -> List[SuspiciousItem]:
        found = []
        game_data = CHEAT_SIGNATURES.get(self.game, {})
        suspicious_exts = set(game_data.get("suspicious_extensions", []))
        known_hashes = game_data.get("known_hashes", {})

        scan_paths = self._get_scan_paths()
        all_files = []

        # Сначала соберём все файлы
        for scan_path in scan_paths:
            if not os.path.exists(scan_path):
                continue
            for root, dirs, files in os.walk(scan_path):
                if self._should_skip_path(root):
                    dirs.clear()
                    continue
                for fname in files:
                    ext = Path(fname).suffix.lower()
                    if ext in suspicious_exts or self.scan_type == "full":
                        all_files.append(os.path.join(root, fname))

        total = len(all_files)
        start_time = time.time()

        for i, filepath in enumerate(all_files):
            if self._cancelled:
                break

            elapsed = time.time() - start_time
            speed = (i + 1) / elapsed if elapsed > 0 else 0
            self._emit_progress(i + 1, total, filepath, speed)

            try:
                fname = os.path.basename(filepath)
                ext = Path(fname).suffix.lower()

                # Проверка имени
                reason = self._is_suspicious_filename(fname, self.game)
                if reason:
                    sig_info = self._check_digital_signature(filepath)
                    risk = "high" if not sig_info.get("signed") else "medium"
                    found.append(SuspiciousItem(
                        item_type="file",
                        name=fname,
                        path=filepath,
                        reason=reason,
                        risk_level=risk,
                        details={"signature": sig_info, "extension": ext}
                    ))
                    self.result.files_scanned += 1
                    continue

                # Проверка хэша
                if known_hashes and ext in suspicious_exts:
                    file_hash = self._get_file_hash(filepath)
                    if file_hash and file_hash in known_hashes:
                        found.append(SuspiciousItem(
                            item_type="hash",
                            name=fname,
                            path=filepath,
                            reason=f"Хэш совпадает с известным читом: {known_hashes[file_hash]}",
                            risk_level="critical",
                            details={"sha256": file_hash}
                        ))

                self.result.files_scanned += 1

            except (PermissionError, OSError):
                self.result.files_scanned += 1
                continue

        return found

    def scan_processes(self) -> List[SuspiciousItem]:
        found = []
        universal = SUSPICIOUS_PROCESSES.get("universal", [])
        game_procs = SUSPICIOUS_PROCESSES.get(self.game, [])
        all_suspicious = {p["name"].lower(): p["reason"] for p in universal + game_procs}

        for proc in psutil.process_iter(["pid", "name", "exe", "cmdline", "create_time"]):
            if self._cancelled:
                break
            try:
                pname = (proc.info["name"] or "").lower().replace(".exe", "")
                self.result.processes_scanned += 1

                if pname in all_suspicious:
                    details = {
                        "pid": proc.info["pid"],
                        "exe": proc.info.get("exe") or "н/д",
                        "cmdline": " ".join(proc.info.get("cmdline") or [])[:200],
                        "create_time": proc.info.get("create_time")
                    }
                    found.append(SuspiciousItem(
                        item_type="process",
                        name=proc.info["name"],
                        path=proc.info.get("exe") or "н/д",
                        reason=all_suspicious[pname],
                        risk_level="high",
                        details=details
                    ))
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue

        return found

    def run(self) -> ScanResult:
        self.result.start_time = time.time()

        file_items = self.scan_files()
        proc_items = self.scan_processes()

        self.result.suspicious_items = file_items + proc_items
        self.result.end_time = time.time()
        self.result.compute_status()

        return self.result
