#!/usr/bin/env python3
import argparse
import copy
import datetime
try:
    import fcntl
except ImportError:
    fcntl = None
import json
import logging
import os
import re
import shlex
import signal
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request

from webui import WebServerController


SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_CONFIG_PATH = os.environ.get(
    "STARMETEO_CONFIG", os.path.join(SCRIPT_DIR, "config.json")
)
WEATHER_CODE_TO_ICON = {
    0: 0, 1: 1, 2: 2, 3: 3,
    45: 25, 48: 32,
    51: 7, 53: 8, 55: 9,
    56: 18, 57: 19,
    61: 4, 63: 5, 65: 6,
    66: 34, 67: 35,
    71: 16, 73: 16, 75: 17, 77: 16,
    80: 10, 81: 11, 82: 12,
    85: 16, 86: 17,
    95: 13, 96: 14, 99: 15,
}


class ConfigError(ValueError):
    pass


class CronField(object):
    def __init__(self, expression, minimum, maximum, names=None, any_wildcard=None):
        self.expression = expression
        self.minimum = minimum
        self.maximum = maximum
        self.wildcard = expression == "*"
        self.values = set()
        normalized = expression.lower()
        if names:
            for name, value in names.items():
                normalized = re.sub(r"\b{}\b".format(name), str(value), normalized)
        for part in normalized.split(","):
            match = re.match(
                r"^(\*|\d+(?:-\d+)?)(?:/(\d+))?$", part.strip()
            )
            if not match:
                raise ConfigError("Champ cron invalide: {!r}".format(expression))
            base, step_text = match.groups()
            step = int(step_text or 1)
            if step <= 0:
                raise ConfigError("Le pas cron doit être supérieur à zéro")
            if base == "*":
                start, end = minimum, maximum
            elif "-" in base:
                start, end = [int(value) for value in base.split("-", 1)]
            else:
                start = end = int(base)
            if start < minimum or end > maximum or start > end:
                raise ConfigError(
                    "Champ cron hors limites {}-{}: {!r}".format(
                        minimum, maximum, expression
                    )
                )
            self.values.update(range(start, end + 1, step))
            if any_wildcard and any_wildcard in self.values:
                self.values.add(minimum)

    def matches(self, value):
        return value in self.values


class CronSchedule(object):
    MONTH_NAMES = {
        "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
        "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
    }
    WEEKDAY_NAMES = {
        "sun": 0, "mon": 1, "tue": 2, "wed": 3,
        "thu": 4, "fri": 5, "sat": 6,
    }

    def __init__(self, expression):
        parts = expression.split()
        if len(parts) != 5:
            raise ConfigError(
                "Une planification cron doit contenir cinq champs: {!r}".format(
                    expression
                )
            )
        self.expression = expression
        self.minute = CronField(parts[0], 0, 59)
        self.hour = CronField(parts[1], 0, 23)
        self.day = CronField(parts[2], 1, 31)
        self.month = CronField(parts[3], 1, 12, self.MONTH_NAMES)
        self.weekday = CronField(
            parts[4], 0, 7, self.WEEKDAY_NAMES, any_wildcard=7
        )

    def matches(self, moment):
        if not all((
            self.minute.matches(moment.minute),
            self.hour.matches(moment.hour),
            self.month.matches(moment.month),
        )):
            return False
        day_match = self.day.matches(moment.day)
        cron_weekday = (moment.weekday() + 1) % 7
        weekday_match = self.weekday.matches(cron_weekday)
        if self.day.wildcard:
            return weekday_match
        if self.weekday.wildcard:
            return day_match
        return day_match or weekday_match


def deep_merge(base, override):
    result = copy.deepcopy(base)
    for key, value in override.items():
        if (
            isinstance(value, dict)
            and isinstance(result.get(key), dict)
        ):
            result[key] = deep_merge(result[key], value)
        else:
            result[key] = value
    return result


def read_default_config():
    path = os.path.join(SCRIPT_DIR, "config.default.json")
    with open(path, "r") as handle:
        return json.load(handle)


def validate_config(config):
    if not isinstance(config, dict):
        raise ConfigError("La configuration JSON doit être un objet")
    required_sections = ("location", "schedule", "logging", "station", "paths")
    for section in required_sections:
        if not isinstance(config.get(section), dict):
            raise ConfigError("Section de configuration manquante: {}".format(section))

    try:
        latitude = float(config["location"]["latitude"])
        longitude = float(config["location"]["longitude"])
    except (KeyError, TypeError, ValueError):
        raise ConfigError("Latitude ou longitude invalide")
    if not -90 <= latitude <= 90:
        raise ConfigError("La latitude doit être comprise entre -90 et 90")
    if not -180 <= longitude <= 180:
        raise ConfigError("La longitude doit être comprise entre -180 et 180")
    timezone = config["location"].get("timezone", "")
    if not isinstance(timezone, str) or not re.match(
        r"^[A-Za-z0-9_+.-]+(?:/[A-Za-z0-9_+.-]+)+$", timezone
    ):
        raise ConfigError("Fuseau horaire invalide (exemple: Europe/Paris)")

    for frame_type in ("time", "forecast"):
        expression = config["schedule"].get(frame_type)
        if not isinstance(expression, str):
            raise ConfigError("Planification {!r} manquante".format(frame_type))
        CronSchedule(expression)

    pause_seconds = config["schedule"].get("pause_seconds")
    if not isinstance(pause_seconds, int) or not 0 <= pause_seconds <= 300:
        raise ConfigError("pause_seconds doit être un entier entre 0 et 300")

    station = config["station"]
    numeric_limits = {
        "area_id": (1, 127),
        "frequency_hz": (50000, 1500000000),
        "baud_rate": (512, 2400),
        "time_repeats": (1, 20),
        "forecast_repeats": (1, 20),
    }
    for key, (minimum, maximum) in numeric_limits.items():
        value = station.get(key)
        if not isinstance(value, int) or not minimum <= value <= maximum:
            raise ConfigError(
                "{} doit être un entier entre {} et {}".format(
                    key, minimum, maximum
                )
            )
    if station["baud_rate"] not in (512, 1200, 2400):
        raise ConfigError("baud_rate doit être 512, 1200 ou 2400")

    for key in ("encoder", "pocsag"):
        path = config["paths"].get(key)
        if not isinstance(path, str) or not path:
            raise ConfigError("Le chemin {!r} est requis".format(key))
        if not os.path.isabs(path):
            config["paths"][key] = os.path.normpath(
                os.path.join(SCRIPT_DIR, path)
            )

    last_transmission = config["logging"].get("last_transmission")
    if not isinstance(last_transmission, str) or not last_transmission:
        raise ConfigError("Le chemin last_transmission est requis")
    if not os.path.isabs(last_transmission):
        config["logging"]["last_transmission"] = os.path.normpath(
            os.path.join(SCRIPT_DIR, last_transmission)
        )

    if not isinstance(config.get("enabled"), bool):
        raise ConfigError("enabled doit être vrai ou faux")
    http = config.get("http")
    if not isinstance(http, dict):
        raise ConfigError("Section de configuration manquante: http")
    if not isinstance(http.get("enabled"), bool):
        raise ConfigError("http.enabled doit être vrai ou faux")
    port = http.get("port")
    if not isinstance(port, int) or not 1 <= port <= 65535:
        raise ConfigError("http.port doit être un entier entre 1 et 65535")
    username = http.get("username")
    if not isinstance(username, str) or not re.match(
        r"^[A-Za-z0-9_.@-]{1,64}$", username
    ):
        raise ConfigError(
            "http.username doit contenir 1 à 64 lettres, chiffres, '.', '_', '@' ou '-'"
        )
    password = http.get("password")
    if not isinstance(password, str) or len(password) > 256:
        raise ConfigError("http.password doit être un texte de 256 caractères maximum")
    if http["enabled"] and not password:
        raise ConfigError("http.password est requis lorsque le serveur HTTP est activé")
    return config


def load_config(path=DEFAULT_CONFIG_PATH):
    defaults = read_default_config()
    if not os.path.exists(path):
        return validate_config(defaults)
    try:
        with open(path, "r") as handle:
            saved = json.load(handle)
    except json.JSONDecodeError as exc:
        raise ConfigError("JSON invalide dans {}: {}".format(path, exc))
    except OSError as exc:
        raise ConfigError("Impossible de lire {}: {}".format(path, exc))
    return validate_config(deep_merge(defaults, saved))


def save_config(config, path=DEFAULT_CONFIG_PATH):
    validate_config(config)
    directory = os.path.dirname(path) or "."
    existing_mode = None
    if os.path.exists(path):
        existing_mode = os.stat(path).st_mode & 0o777
    file_descriptor, temporary_path = tempfile.mkstemp(
        prefix=".starmeteo-", suffix=".json", dir=directory
    )
    try:
        with os.fdopen(file_descriptor, "w") as handle:
            json.dump(config, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        if existing_mode is not None:
            os.chmod(temporary_path, existing_mode)
        else:
            os.chmod(temporary_path, 0o640)
        os.replace(temporary_path, path)
    except Exception:
        if os.path.exists(temporary_path):
            os.unlink(temporary_path)
        raise


def require_executable(path, label):
    if not os.path.isfile(path):
        raise ConfigError("{} introuvable: {}".format(label, path))
    if not os.access(path, os.X_OK):
        raise ConfigError("{} non exécutable: {}".format(label, path))


def set_process_timezone(timezone):
    os.environ["TZ"] = timezone
    if hasattr(time, "tzset"):
        time.tzset()


def fetch_weather(config, forecast_days=5):
    location = config["location"]
    parameters = {
        "latitude": location["latitude"],
        "longitude": location["longitude"],
        "daily": "weather_code,temperature_2m_min,temperature_2m_max",
        "models": location["model"],
        "timezone": location["timezone"],
        "forecast_days": str(forecast_days),
        "temperature_unit": "celsius",
    }
    url = "https://api.open-meteo.com/v1/forecast?" + urllib.parse.urlencode(
        parameters
    )
    request = urllib.request.Request(
        url, headers={"User-Agent": "starmeteoV2/1.0"}
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            data = json.load(response)
    except Exception as exc:
        raise RuntimeError("Échec de récupération Open-Meteo: {}".format(exc))
    return data


def forecast_arguments(weather, expected_days=5, details=None):
    try:
        daily = weather["daily"]
        dates = daily["time"][:expected_days]
        codes = daily["weather_code"][:expected_days]
        minimums = daily["temperature_2m_min"][:expected_days]
        maximums = daily["temperature_2m_max"][:expected_days]
    except (KeyError, TypeError) as exc:
        raise RuntimeError("Réponse Open-Meteo incomplète: {}".format(exc))
    if not all(
        len(values) == expected_days
        for values in (dates, codes, minimums, maximums)
    ):
        raise RuntimeError(
            "Open-Meteo a retourné moins de {} jours".format(expected_days)
        )
    arguments = []
    for date, code, minimum, maximum in zip(dates, codes, minimums, maximums):
        weather_code = int(code)
        icon = WEATHER_CODE_TO_ICON.get(weather_code, 1)
        low = int(round(float(minimum)))
        high = int(round(float(maximum)))
        icon_hex = "0x{:x}".format(icon)
        arguments.append(
            "-forecast:{},{},{},{},{},{},{}".format(
                low, high, icon_hex, icon_hex, icon_hex, icon_hex, icon_hex
            )
        )
        message = "Prévision {}: code={} min={} max={} icône=0x{:x}".format(
            date, weather_code, low, high, icon
        )
        if details is None:
            logging.info("%s", message)
        else:
            details.append(message)
    return arguments


def encoder_command(config, frame_type, forecast_args=None):
    station = config["station"]
    command = [
        config["paths"]["encoder"],
        "-quiet",
    ]
    if frame_type == "time":
        command.extend([
            "-time",
            "-areas:{}".format(station["area_id"]),
            "-rpitx",
        ])
    elif frame_type == "forecast":
        if not forecast_args:
            raise ValueError("Les arguments de prévision sont requis")
        command.extend(forecast_args)
        command.extend([
            "-areaid:{}".format(station["area_id"]),
            "-norain",
            "-rpitx",
        ])
    else:
        raise ValueError("Type de trame inconnu: {}".format(frame_type))
    return command


def pocsag_command(config, frame_type):
    station = config["station"]
    repeats = (
        station["time_repeats"]
        if frame_type == "time"
        else station["forecast_repeats"]
    )
    return [
        config["paths"]["pocsag"],
        "-f", str(station["frequency_hz"]),
        "-r", str(station["baud_rate"]),
        "-t", str(repeats),
    ]


def generate_frame(config, frame_type, details=None):
    require_executable(config["paths"]["encoder"], "Encodeur starmeteo")
    forecast_args = None
    if frame_type == "forecast":
        forecast_args = forecast_arguments(
            fetch_weather(config), 5, details=details
        )
    command = encoder_command(config, frame_type, forecast_args)
    environment = os.environ.copy()
    environment["TZ"] = config["location"]["timezone"]
    try:
        result = subprocess.run(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=environment,
            timeout=30,
        )
    except subprocess.TimeoutExpired:
        raise RuntimeError("Délai dépassé pendant l'encodage de la trame")
    if result.returncode != 0:
        detail = result.stderr.decode("utf-8", "replace").strip()
        raise RuntimeError(
            "Encodeur starmeteo en échec (code {}): {}".format(
                result.returncode, detail
            )
        )
    if not result.stdout:
        raise RuntimeError("L'encodeur starmeteo n'a produit aucune trame")
    return result.stdout, command


def emit_frame(config, frame_type, dry_run=False):
    return emit_frame_with_details(config, frame_type, dry_run=dry_run)


def emit_frame_with_details(config, frame_type, dry_run=False, details=None):
    frame, encoder = generate_frame(config, frame_type, details=details)
    transmitter = pocsag_command(config, frame_type)
    if dry_run:
        logging.info("Encodeur: %s", " ".join(encoder))
        logging.info("Émetteur: %s", " ".join(transmitter))
        logging.info("Trame: %r", frame)
        return
    if details is not None:
        details.append("Type de trame: {}".format(frame_type))
        details.append(
            "Encodeur: {}".format(
                " ".join(shlex.quote(argument) for argument in encoder)
            )
        )
        details.append("Trame: {!r}".format(frame))
        details.append(
            "Transmetteur: {}".format(
                " ".join(shlex.quote(argument) for argument in transmitter)
            )
        )
    require_executable(config["paths"]["pocsag"], "Transmetteur pocsag")
    try:
        result = subprocess.run(
            transmitter,
            input=frame,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=120,
        )
    except subprocess.TimeoutExpired:
        if details is not None:
            details.append("Erreur: délai dépassé pendant la transmission RF")
        raise RuntimeError("Délai dépassé pendant la transmission RF")
    if result.returncode != 0:
        detail = (
            result.stderr.decode("utf-8", "replace").strip()
            or result.stdout.decode("utf-8", "replace").strip()
        )
        if details is not None:
            details.append(detail)
        raise RuntimeError(
            "Transmission pocsag en échec (code {}): {}".format(
                result.returncode, detail
            )
        )
    stdout = result.stdout.decode("utf-8", "replace").strip()
    stderr = result.stderr.decode("utf-8", "replace").strip()
    if details is not None:
        details.append("Code retour pocsag: {}".format(result.returncode))
        details.append("Sortie pocsag:\n{}".format(stdout or "(aucune)"))
        details.append("Journal pocsag:\n{}".format(stderr or "(aucun)"))


def write_last_transmission_log(config, started_at, frame_types, details, success):
    path = config["logging"]["last_transmission"]
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, mode=0o755, exist_ok=True)
        os.chmod(directory, 0o755)
    content = [
        "StarMeteo V2 - dernière transmission",
        "Début: {}".format(started_at.strftime("%Y-%m-%d %H:%M:%S")),
        "Trames: {}".format(", ".join(frame_types)),
        "Résultat: {}".format("succès" if success else "échec"),
        "",
    ]
    content.extend(details)
    content.append("")
    content.append("Fin: {}".format(datetime.datetime.now().strftime(
        "%Y-%m-%d %H:%M:%S"
    )))
    temporary_path = path + ".tmp"
    try:
        with open(temporary_path, "w") as handle:
            handle.write("\n".join(content))
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(temporary_path, 0o644)
        os.replace(temporary_path, path)
    finally:
        if os.path.exists(temporary_path):
            os.unlink(temporary_path)


def read_last_transmission_log(config):
    path = config["logging"]["last_transmission"]
    try:
        with open(path, "r") as handle:
            return handle.read()
    except FileNotFoundError:
        return "Aucune transmission détaillée n'a encore été enregistrée."
    except OSError as exc:
        return "Impossible de lire {}: {}".format(path, exc)


def transmit(config, frame_types, dry_run=False):
    pause_seconds = config["schedule"]["pause_seconds"]
    details = []
    started_at = datetime.datetime.now()
    try:
        for index, frame_type in enumerate(frame_types):
            if dry_run:
                logging.info("Traitement de la trame %s", frame_type)
            emit_frame_with_details(
                config,
                frame_type,
                dry_run=dry_run,
                details=None if dry_run else details,
            )
            if index + 1 < len(frame_types) and pause_seconds:
                time.sleep(pause_seconds)
    except Exception as exc:
        if not dry_run:
            details.append("Erreur: {}".format(exc))
            write_last_transmission_log(
                config, started_at, frame_types, details, success=False
            )
        raise
    if not dry_run:
        write_last_transmission_log(
            config, started_at, frame_types, details, success=True
        )
        logging.info(
            "Transmission du %s terminée: %s",
            started_at.strftime("%Y-%m-%d %H:%M:%S"),
            ", ".join(frame_types),
        )


def preview_transmissions(config, frame_types):
    lines = []
    for frame_type in frame_types:
        frame, encoder = generate_frame(
            config, frame_type, details=lines if frame_type == "forecast" else None
        )
        lines.extend([
            "Type de trame: {}".format(frame_type),
            "Encodeur: {}".format(
                " ".join(shlex.quote(argument) for argument in encoder)
            ),
            "Transmetteur: {}".format(
                " ".join(
                    shlex.quote(argument)
                    for argument in pocsag_command(config, frame_type)
                )
            ),
            "Trame: {!r}".format(frame),
            "",
        ])
    return "\n".join(lines).rstrip()


def read_service_status(config):
    active = " ".join((
        "Démon en cours d'exécution.",
        "Émissions automatiques: {}.".format(
            "activées" if config["enabled"] else "désactivées"
        ),
        "Serveur HTTP: {}.".format(
            "activé" if config["http"]["enabled"] else "désactivé"
        ),
    ))
    try:
        result = subprocess.run(
            [
                "journalctl", "-u", "starmeteo-v2.service",
                "-n", "12", "--no-pager",
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=15,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return "{}\nJournal indisponible: {}".format(active, exc)
    journal = result.stdout.decode("utf-8", "replace").strip()
    return "{}\n\n{}".format(active, journal or "Aucun journal disponible.")


def acquire_lock():
    lock_path = "/tmp/starmeteo-update.lock"
    lock_file = open(lock_path, "w")
    if fcntl is None:
        return lock_file
    try:
        fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        lock_file.close()
        raise RuntimeError("Une autre transmission starmeteoV2 est déjà en cours")
    return lock_file


def run_daemon(config_path):
    running = True
    last_signature = {}
    last_mtime = None
    config = None
    web_controller = WebServerController(config_path, {
        "load": load_config,
        "save": save_config,
        "transmit": transmit,
        "preview": preview_transmissions,
        "last_log": read_last_transmission_log,
        "service_status": read_service_status,
        "set_timezone": set_process_timezone,
        "lock": acquire_lock,
        "log": logging.info,
    })

    def stop(_signum, _frame):
        nonlocal running
        running = False

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    logging.info("Démon starmeteoV2 démarré")
    while running:
        try:
            current_mtime = (
                os.path.getmtime(config_path)
                if os.path.exists(config_path)
                else None
            )
            if config is None or current_mtime != last_mtime:
                config = load_config(config_path)
                last_mtime = current_mtime
                set_process_timezone(config["location"]["timezone"])
                web_controller.update(config)
                logging.info("Configuration chargée depuis %s", config_path)

            current_time = datetime.datetime.now()
            now = current_time.replace(second=0, microsecond=0)
            minute_key = now.strftime("%Y-%m-%dT%H:%M")
            due = []
            if config["enabled"] and current_time.second <= 10:
                for frame_type in ("time", "forecast"):
                    if (
                        CronSchedule(config["schedule"][frame_type]).matches(now)
                        and last_signature.get(frame_type) != minute_key
                    ):
                        due.append(frame_type)
                        last_signature[frame_type] = minute_key
            if due:
                lock_file = acquire_lock()
                try:
                    transmit(config, due)
                finally:
                    lock_file.close()
        except (ConfigError, RuntimeError, OSError) as exc:
            logging.error("%s", exc)
        except Exception:
            logging.exception("Erreur inattendue dans le démon")
        for _ in range(5):
            if not running:
                break
            time.sleep(1)
    web_controller.stop()
    logging.info("Démon starmeteoV2 arrêté")


def parse_arguments(argv):
    parser = argparse.ArgumentParser(description="Service StarMeteo V2")
    parser.add_argument("--config", default=DEFAULT_CONFIG_PATH)
    subparsers = parser.add_subparsers(dest="action", required=True)
    subparsers.add_parser("daemon", help="Exécuter le planificateur")
    transmit_parser = subparsers.add_parser("transmit", help="Émettre une trame")
    transmit_parser.add_argument(
        "--frame", choices=("time", "forecast", "both"), required=True
    )
    transmit_parser.add_argument(
        "--dry-run", action="store_true", help="Générer sans émettre en RF"
    )
    subparsers.add_parser("validate", help="Valider la configuration")
    return parser.parse_args(argv)


def main(argv=None):
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )
    arguments = parse_arguments(argv)
    try:
        config = load_config(arguments.config)
        if arguments.action == "validate":
            print("Configuration valide: {}".format(arguments.config))
            return 0
        if arguments.action == "daemon":
            run_daemon(arguments.config)
            return 0
        frame_types = {
            "time": ("time",),
            "forecast": ("forecast",),
            "both": ("time", "forecast"),
        }[arguments.frame]
        set_process_timezone(config["location"]["timezone"])
        lock_file = None
        if not arguments.dry_run:
            lock_file = acquire_lock()
        try:
            transmit(config, frame_types, dry_run=arguments.dry_run)
        finally:
            if lock_file is not None:
                lock_file.close()
        return 0
    except (ConfigError, RuntimeError, OSError) as exc:
        logging.error("%s", exc)
        return 1


if __name__ == "__main__":
    sys.exit(main())
