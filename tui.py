#!/usr/bin/env python3
import curses
import os
import subprocess
import sys
import textwrap

SCRIPT_DIR = os.path.dirname(os.path.realpath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from starmeteo_v2 import (
    ConfigError,
    DEFAULT_CONFIG_PATH,
    load_config,
    read_last_transmission_log,
    save_config,
)


PYTHON = sys.executable


def prompt_value(screen, label, current):
    height, width = screen.getmaxyx()
    line = max(1, height - 2)
    screen.move(line, 0)
    screen.clrtoeol()
    screen.addnstr(line, 0, "{} [{}]: ".format(label, current), width - 1)
    curses.echo()
    curses.curs_set(1)
    try:
        raw = screen.getstr(line, min(len(label) + len(str(current)) + 5, width - 2))
    finally:
        curses.noecho()
        curses.curs_set(0)
    value = raw.decode("utf-8").strip()
    return str(current) if value == "" else value


def prompt_password(screen, current):
    height, width = screen.getmaxyx()
    line = max(1, height - 2)
    screen.move(line, 0)
    screen.clrtoeol()
    label = "Mot de passe HTTP (vide = conserver)"
    screen.addnstr(line, 0, "{}: ".format(label), width - 1)
    curses.curs_set(1)
    try:
        raw = screen.getstr(line, min(len(label) + 2, width - 2))
    finally:
        curses.curs_set(0)
    value = raw.decode("utf-8")
    return current if value == "" else value


def pause(screen, lines):
    screen.clear()
    screen.addstr(0, 0, "StarMeteo V2 - résultat")
    height, width = screen.getmaxyx()
    wrapped = []
    for line in lines:
        for source_line in line.splitlines() or [""]:
            wrapped.extend(
                textwrap.wrap(
                    source_line,
                    max(20, width - 2),
                    replace_whitespace=False,
                    drop_whitespace=False,
                )
                or [""]
            )
    for row, line in enumerate(wrapped[:height - 3], start=2):
        screen.addnstr(row, 0, line, width - 1)
    screen.addnstr(height - 1, 0, "Appuyez sur une touche...", width - 1)
    screen.refresh()
    screen.getch()


def view_text(screen, title, text):
    offset = 0
    while True:
        height, width = screen.getmaxyx()
        wrapped = []
        for line in text.splitlines() or [""]:
            wrapped.extend(
                textwrap.wrap(
                    line,
                    max(20, width - 2),
                    replace_whitespace=False,
                    drop_whitespace=False,
                )
                or [""]
            )
        visible_lines = max(1, height - 3)
        max_offset = max(0, len(wrapped) - visible_lines)
        offset = min(offset, max_offset)

        screen.clear()
        screen.addnstr(0, 0, title, width - 1)
        for row, line in enumerate(
            wrapped[offset:offset + visible_lines], start=1
        ):
            screen.addnstr(row, 0, line, width - 1)
        screen.addnstr(
            height - 1,
            0,
            "Lignes {}-{}/{}  ↑/↓ PgUp/PgDn q: retour".format(
                offset + 1,
                min(offset + visible_lines, len(wrapped)),
                len(wrapped),
            ),
            width - 1,
        )
        screen.refresh()

        key = screen.getkey()
        if key in ("q", "Q", "\n", "\r"):
            return
        if key == "KEY_DOWN":
            offset = min(offset + 1, max_offset)
        elif key == "KEY_UP":
            offset = max(offset - 1, 0)
        elif key == "KEY_NPAGE":
            offset = min(offset + visible_lines, max_offset)
        elif key == "KEY_PPAGE":
            offset = max(offset - visible_lines, 0)
        elif key == "KEY_HOME":
            offset = 0
        elif key == "KEY_END":
            offset = max_offset


def run_command(command, timeout=150):
    try:
        completed = subprocess.run(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return "Commande interrompue: délai dépassé."
    return completed.stdout.decode("utf-8", "replace").strip() or (
        "Terminé avec le code {}".format(completed.returncode)
    )


def update_location(screen, config):
    location = config["location"]
    location["latitude"] = float(prompt_value(
        screen, "Latitude", location["latitude"]
    ))
    location["longitude"] = float(prompt_value(
        screen, "Longitude", location["longitude"]
    ))
    location["timezone"] = prompt_value(
        screen, "Fuseau horaire", location["timezone"]
    )
    location["model"] = prompt_value(
        screen, "Modèle Open-Meteo", location["model"]
    )


def update_schedule(screen, config):
    schedule = config["schedule"]
    schedule["time"] = prompt_value(
        screen, "Cron trame horaire (minute heure jour mois semaine)",
        schedule["time"],
    )
    schedule["forecast"] = prompt_value(
        screen, "Cron prévisions (minute heure jour mois semaine)",
        schedule["forecast"],
    )
    schedule["pause_seconds"] = int(prompt_value(
        screen, "Pause entre les deux trames (secondes)",
        schedule["pause_seconds"],
    ))


def update_station(screen, config):
    station = config["station"]
    station["area_id"] = int(prompt_value(
        screen, "Identifiant zone/département", station["area_id"]
    ))
    station["frequency_hz"] = int(prompt_value(
        screen, "Fréquence en Hz", station["frequency_hz"]
    ))
    station["baud_rate"] = int(prompt_value(
        screen, "Débit POCSAG (512/1200/2400)", station["baud_rate"]
    ))
    station["time_repeats"] = int(prompt_value(
        screen, "Répétitions trame horaire", station["time_repeats"]
    ))
    station["forecast_repeats"] = int(prompt_value(
        screen, "Répétitions prévisions", station["forecast_repeats"]
    ))


def update_http(screen, config):
    http = config["http"]
    enabled = prompt_value(
        screen,
        "Activer le serveur HTTP (oui/non)",
        "oui" if http["enabled"] else "non",
    ).lower()
    if enabled not in ("oui", "non", "o", "n", "yes", "no", "y"):
        raise ValueError("répondre par oui ou non")
    http["enabled"] = enabled in ("oui", "o", "yes", "y")
    http["port"] = int(prompt_value(screen, "Port HTTP", http["port"]))
    http["username"] = prompt_value(
        screen, "Nom d'utilisateur HTTP", http["username"]
    )
    http["password"] = prompt_password(screen, http["password"])


def save_and_message(screen, config, changed):
    try:
        save_config(config)
        pause(screen, ["Configuration enregistrée. Le service la prendra en charge."])
        return True
    except (ConfigError, OSError, ValueError) as exc:
        pause(screen, ["Configuration non enregistrée: {}".format(exc)])
        changed.clear()
        changed.update(load_config(DEFAULT_CONFIG_PATH))
        return False


def show_status(screen, config):
    service = run_command(
        ["systemctl", "is-active", "starmeteo-v2.service"], timeout=15
    )
    journal = run_command(
        ["journalctl", "-u", "starmeteo-v2.service", "-n", "12", "--no-pager"],
        timeout=15,
    )
    pause(screen, [
        "Service: {}".format(service),
        "Activé dans la configuration: {}".format(config["enabled"]),
        "",
        *journal.splitlines(),
    ])


def show_last_transmission(screen, config):
    view_text(
        screen,
        "StarMeteo V2 - dernière transmission",
        read_last_transmission_log(config),
    )


def preview(screen, frame_type):
    output = run_command([
        PYTHON, os.path.join(SCRIPT_DIR, "starmeteo_v2.py"),
        "--config", DEFAULT_CONFIG_PATH,
        "transmit", "--frame", frame_type, "--dry-run",
    ])
    pause(screen, output.splitlines())


def transmit_now(screen, frame_type):
    output = run_command([
        "sudo", "-n", PYTHON, os.path.join(SCRIPT_DIR, "starmeteo_v2.py"),
        "--config", DEFAULT_CONFIG_PATH,
        "transmit", "--frame", frame_type,
    ])
    pause(screen, output.splitlines())


def draw_menu(screen, config):
    screen.clear()
    location = config["location"]
    schedule = config["schedule"]
    station = config["station"]
    http = config["http"]
    lines = [
        "StarMeteo V2",
        "",
        "1  Localisation : {}, {} / {}".format(
            location["latitude"], location["longitude"], location["timezone"]
        ),
        "2  Planification : heure [{}] - prévisions [{}]".format(
            schedule["time"], schedule["forecast"]
        ),
        "3  Station : zone {}, {} Hz, {} bauds".format(
            station["area_id"], station["frequency_hz"], station["baud_rate"]
        ),
        "4  Serveur HTTP : {} sur le port {} ({})".format(
            "activé" if http["enabled"] else "désactivé",
            http["port"],
            http["username"],
        ),
        "5  Service automatique : {}".format(
            "activé" if config["enabled"] else "désactivé"
        ),
        "6  Prévisualiser l'heure (sans RF)",
        "7  Prévisualiser les prévisions (sans RF)",
        "8  Émettre maintenant",
        "9  État du service et journal",
        "0  Détails de la dernière transmission",
        "q  Quitter",
    ]
    height, width = screen.getmaxyx()
    for row, line in enumerate(lines):
        if row >= height - 1:
            break
        screen.addnstr(row, 0, line, width - 1)
    screen.refresh()


def main_loop(screen):
    curses.curs_set(0)
    config = load_config(DEFAULT_CONFIG_PATH)
    while True:
        draw_menu(screen, config)
        key = screen.getkey()
        try:
            if key == "1":
                update_location(screen, config)
                save_and_message(screen, config, config)
            elif key == "2":
                update_schedule(screen, config)
                save_and_message(screen, config, config)
            elif key == "3":
                update_station(screen, config)
                save_and_message(screen, config, config)
            elif key == "4":
                update_http(screen, config)
                save_and_message(screen, config, config)
            elif key == "5":
                config["enabled"] = not config["enabled"]
                save_and_message(screen, config, config)
            elif key == "6":
                preview(screen, "time")
            elif key == "7":
                preview(screen, "forecast")
            elif key == "8":
                choice = prompt_value(screen, "Trame à émettre (time/forecast/both)", "both")
                if choice not in ("time", "forecast", "both"):
                    pause(screen, ["Choix invalide."])
                else:
                    transmit_now(screen, choice)
            elif key == "9":
                show_status(screen, config)
            elif key == "0":
                show_last_transmission(screen, config)
            elif key.lower() == "q":
                return
        except (ValueError, KeyError, ConfigError) as exc:
            pause(screen, ["Valeur invalide: {}".format(exc)])
            config = load_config(DEFAULT_CONFIG_PATH)


def main():
    try:
        curses.wrapper(main_loop)
    except ConfigError as exc:
        print("Erreur de configuration: {}".format(exc), file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130
    return 0


if __name__ == "__main__":
    sys.exit(main())
