"""
Fixtures de Pytest para inicializar el navegador, cargar la configuración
y gestionar el inicio de sesión en el CMS. Al centralizar estas tareas en
`conftest.py` evitamos duplicar código en cada prueba.
"""

import os
import glob
import ssl
from urllib.parse import urldefrag
from urllib.request import Request, urlopen
from datetime import datetime
from pathlib import Path
from typing import Generator

import pytest
from pytest_html import extras
import yaml
from dotenv import load_dotenv
from playwright.sync_api import BrowserContext, Page

from cms_automation.utils.evidence import resolve_evidence_root
from cms_automation.utils.execution_policy import mutation_guard_reason


def _load_yaml(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def _probe_cms_reachable(
    base_url: str,
    *,
    timeout: int = 10,
    ignore_https_errors: bool = True,
    urlopen_func=urlopen,
) -> tuple[bool, str]:
    """Verifica que el shell web del CMS responda antes de abrir Playwright."""
    probe_base = urldefrag(base_url.strip())[0].rstrip("/")
    probe_url = f"{probe_base}/"
    context = ssl._create_unverified_context() if ignore_https_errors else None
    request = Request(probe_url, headers={"User-Agent": "cms-automation-preflight"})
    try:
        with urlopen_func(request, timeout=timeout, context=context):
            return True, ""
    except Exception as exc:
        return False, str(exc)


@pytest.fixture(scope="session")
def config() -> dict:
    """
    Carga la configuración desde un archivo YAML en la carpeta `config/`.
    El entorno se define mediante la variable de entorno `CMS_ENV` (qa, prod).
    Por defecto se utiliza qa.
    """
    load_dotenv()  # Permite overrides del runner y de .env.
    env = os.getenv("CMS_ENV", "qa").lower()
    config_path = Path(__file__).parent / "config" / f"{env}.yaml"
    if not config_path.exists():
        raise FileNotFoundError(f"No se encontró el archivo de configuración para el entorno '{env}'.")
    loaded_config = _load_yaml(config_path)
    base_url_env = os.getenv("CMS_BASE_URL")
    if base_url_env:
        loaded_config["base_url"] = base_url_env.rstrip("/")
    return loaded_config


@pytest.fixture(scope="session")
def creds(config: dict) -> dict:
    """
    Carga credenciales de usuario desde variables de entorno o del archivo YAML.
    Prioriza variables de entorno definidas en el archivo `.env`.
    """
    load_dotenv()  # Carga variables desde .env si existe
    users = config.get("users", {})
    result = {}
    for user_key, info in users.items():
        username_env = os.getenv(f"{user_key.upper()}_USER")
        password_env = os.getenv(f"{user_key.upper()}_PASS")
        office_env = os.getenv(f"{user_key.upper()}_OFFICE")
        module_env = os.getenv(f"{user_key.upper()}_MODULE")
        result[user_key] = {
            "username": username_env or info.get("username"),
            "password": password_env or info.get("password"),
            "office": office_env or info.get("office", ""),
            "module": module_env or info.get("module", ""),
        }
    return result


@pytest.fixture(scope="session")
def cms_preflight(config: dict) -> None:
    """Omite los E2E con una razon clara si el ambiente CMS no responde."""
    enabled = os.getenv("CMS_PREFLIGHT", "1").strip().lower()
    if enabled in {"0", "false", "no", "off"}:
        return

    timeout = int(os.getenv("CMS_PREFLIGHT_TIMEOUT", "10"))
    ok, reason = _probe_cms_reachable(
        config["base_url"],
        timeout=timeout,
        ignore_https_errors=bool(config.get("ignore_https_errors", True)),
    )
    if not ok:
        pytest.skip(f"CMS no disponible en {config['base_url']}: {reason}")


@pytest.fixture(autouse=True)
def cms_mutation_guard(request) -> None:
    """Bloquea flujos que cambian estado salvo habilitacion QA explicita."""
    marker_names = {marker.name for marker in request.node.iter_markers()}
    reason = mutation_guard_reason(
        marker_names,
        os.getenv("CMS_ALLOW_MUTATIONS", ""),
    )
    if reason:
        pytest.skip(reason)


# ----------------- Lanzamiento del browser -----------------

@pytest.fixture(scope="session")
def browser_type_launch_args(pytestconfig, browser_type_launch_args: dict) -> dict:
    """
    Lógica de headless robusta:
      - Si se usa --headed: ventana visible (sin headless).
      - Si NO se usa --headed:
          * HEADLESS_MODE=auto|new -> forzar 'new headless' (evita problemas TLS en Chromium).
          * HEADLESS_MODE=old      -> headless clásico (no recomendado).
          * HEADLESS_MODE=off      -> sin headless (equivalente a headed).
    Además: flags TLS relajados y canal opcional (chrome/chromium) por env.
    """
    args = list(browser_type_launch_args.get("args", []))

    headed = bool(pytestconfig.getoption("--headed"))
    headless_mode = os.getenv("HEADLESS_MODE", "auto").lower()  # auto|new|old|off

    use_new_headless = (not headed) and (headless_mode in {"auto", "new"})
    use_old_headless = (not headed) and (headless_mode == "old")

    # Flags TLS y otros
    extra_args = [
        "--ignore-certificate-errors",
        "--reduce-security-for-testing",
        "--allow-insecure-localhost",
        "--disable-features=CertificateTransparencyEnforcement",
    ]
    for a in extra_args:
        if a not in args:
            args.append(a)

    # Canal opcional (Chrome suele manejar mejor el trust store corporativo)
    channel = os.getenv("BROWSER_CHANNEL", "").strip().lower()  # "chrome" o "chromium"

    launch = dict(browser_type_launch_args)
    launch["args"] = args

    if use_new_headless:
        launch["headless"] = False
        if "--headless=new" not in launch["args"]:
            launch["args"].append("--headless=new")
    elif use_old_headless:
        launch["headless"] = True
    else:
        launch["headless"] = False  # ventana visible

    if channel:
        launch["channel"] = channel

    print(
        f"[PW LAUNCH] headed={headed} mode={headless_mode} "
        f"channel={launch.get('channel','<default>')} "
        f"headless={launch['headless']} args={' '.join(launch['args'])}"
    )
    return launch


def _runner_evidence_base() -> Path:
    return resolve_evidence_root()


def _evidence_dir(kind: str | None = None) -> Path:
    base = _runner_evidence_base()
    if kind:
        base = base / kind
    base.mkdir(parents=True, exist_ok=True)
    return base


# -------------- Contexto del browser y vídeo --------------

@pytest.fixture(scope="session")
def browser_context_args(config: dict, browser_context_args: dict) -> dict:
    videos_dir = _evidence_dir("videos") if os.getenv("RUN_ID") else Path("videos")
    videos_dir.mkdir(parents=True, exist_ok=True)
    return {
        **browser_context_args,
        "ignore_https_errors": bool(config.get("ignore_https_errors", True)),
        "record_video_dir": str(videos_dir),
        "record_video_size": {"width": 1280, "height": 720},
        "viewport": {"width": 1366, "height": 768},
    }


# -------------- Evidencias HTML (screenshots y vídeo) --------------


@pytest.hookimpl(tryfirst=True, hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """
    Después de la ejecución de cada test, mueve evidencias recientes a `evidencias`
    y las adjunta al reporte HTML (pytest-html).
    """
    outcome = yield
    rep = outcome.get_result()
    if rep.when != "call":
        return

    rep.extra = getattr(rep, "extra", [])

    patrones = ["screenshot_*.png", "screenshot_*.jpg", "video_*.webm", "video_*.mp4"]
    ahora = datetime.now().timestamp()

    for patron in patrones:
        for archivo in glob.glob(patron):
            if ahora - os.path.getmtime(archivo) < 300:  # últimos 5 minutos
                kind = "imagenes" if Path(archivo).suffix.lower() in {".png", ".jpg", ".jpeg"} else "videos"
                destino = _evidence_dir(kind) / os.path.basename(archivo)
                if not destino.exists():
                    Path(archivo).rename(destino)
                    target = destino
                else:
                    # Si ya existe en evidencias, adjunta el archivo original
                    target = Path(archivo)

                if target.suffix.lower() in {".png", ".jpg", ".jpeg"}:
                    rep.extra.append(extras.image(target, name=target.name))
                else:
                    rep.extra.append(extras.video(target, name=target.name))


# ----------------- Fixture page única -----------------

@pytest.fixture(scope="function")
def page(cms_preflight: None, context: BrowserContext) -> Generator[Page, None, None]:
    """
    Abre una nueva página a partir del contexto (que ya ignora HTTPS).
    Toma screenshot al finalizar para el reporte.
    """
    page = context.new_page()

    # Smoke opcional (activar con SSL_SMOKE=1)
    if os.getenv("SSL_SMOKE", "0") == "1":
        page.goto("https://expired.badssl.com/", wait_until="domcontentloaded", timeout=10_000)

    yield page

    try:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        page.screenshot(path=f"screenshot_{ts}.png", full_page=True)
    except Exception:
        pass
    finally:
        page.close()


# ----------------- Login helper -----------------

@pytest.fixture(scope="function")
def login(page: Page, config: dict, creds: dict):
    """
    Inicia sesion en el CMS usando las credenciales configuradas.
    Devuelve una funcion para permitir multiples logins con distintos usuarios.
    """
    from cms_automation.pages.login_page import LoginPage
    from cms_automation.pages.menu_page import MenuPage

    def _do_login(user_key: str = "admin") -> MenuPage:
        base_url: str = config["base_url"]
        credentials = creds.get(user_key)
        if not credentials:
            raise KeyError(f"No hay credenciales para el usuario '{user_key}' en la configuracion.")
        login_page = LoginPage(page, base_url)
        login_page.open()
        login_page.login(
            credentials["username"],
            credentials["password"],
            credentials.get("office", ""),
            credentials.get("module") or None,
        )
        return MenuPage(page)

    return _do_login


# ----------------- Datos de prueba dinamicos -----------------

@pytest.fixture(scope="session")
def test_data(tmp_path_factory):
    """
    Lee datos de prueba de variables de entorno y crea CSVs temporales.
    Prioridad: env vars > CSV en tests/data/ > valores por defecto.

    Variables de entorno soportadas:
    - TEST_CARDS: numeros de tarjeta separados por coma (ej: "4232163170206518,4232162290117332")
    - TEST_ACCOUNTS: cuentas separadas por coma, formato "cuenta:tipo" (ej: "010102004625:AH,011002002873:CC")
    - TEST_CLIENTS: identificaciones separadas por coma (ej: "0301888046,0301295663")
    """
    import csv
    from pathlib import Path

    tmp = tmp_path_factory.mktemp("test_data")
    result = {}

    # --- Tarjetas ---
    cards_env = os.getenv("TEST_CARDS", "").strip()
    if cards_env:
        cards_csv = tmp / "cards.csv"
        with open(cards_csv, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["card_number"])
            for card in cards_env.split(","):
                card = card.strip()
                if card:
                    w.writerow([card])
        result["cards_csv"] = str(cards_csv)
    else:
        default = Path(__file__).parent / "tests" / "data" / "cards.csv"
        result["cards_csv"] = str(default) if default.exists() else None

    # --- Cuentas ---
    accounts_env = os.getenv("TEST_ACCOUNTS", "").strip()
    if accounts_env:
        acc_csv = tmp / "accounts.csv"
        with open(acc_csv, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["cuenta", "tipo"])
            for acc in accounts_env.split(","):
                acc = acc.strip()
                if ":" in acc:
                    cuenta, tipo = acc.split(":", 1)
                    w.writerow([cuenta.strip(), tipo.strip()])
                elif acc:
                    w.writerow([acc, "AH"])
        result["accounts_csv"] = str(acc_csv)
    else:
        default = Path(__file__).parent / "tests" / "data" / "accounts_corrected.csv"
        result["accounts_csv"] = str(default) if default.exists() else None

    # --- Clientes / Identificaciones ---
    clients_env = os.getenv("TEST_CLIENTS", "").strip()
    result["clients"] = [c.strip() for c in clients_env.split(",") if c.strip()] if clients_env else []

    return result
