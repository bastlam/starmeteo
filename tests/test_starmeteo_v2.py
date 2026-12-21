import base64
import copy
import datetime
import http.client
import os
import sys
import tempfile
import threading
import unittest
import urllib.parse
from unittest import mock


SOURCE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SOURCE_DIR)

import starmeteo_v2  # noqa: E402
from webui import StarMeteoWebServer  # noqa: E402


class CronScheduleTests(unittest.TestCase):
    def test_hourly_minutes(self):
        schedule = starmeteo_v2.CronSchedule("0,1 * * * *")
        self.assertTrue(schedule.matches(datetime.datetime(2026, 12, 9, 11, 0)))
        self.assertTrue(schedule.matches(datetime.datetime(2026, 12, 9, 11, 1)))
        self.assertFalse(schedule.matches(datetime.datetime(2026, 12, 9, 11, 2)))

    def test_steps_and_weekdays(self):
        schedule = starmeteo_v2.CronSchedule("*/15 6-18 * * mon-fri")
        self.assertTrue(schedule.matches(datetime.datetime(2026, 12, 7, 6, 30)))
        self.assertFalse(schedule.matches(datetime.datetime(2026, 12, 6, 6, 30)))

    def test_day_of_week_and_day_of_month_use_cron_or_semantics(self):
        schedule = starmeteo_v2.CronSchedule("0 0 13 * mon")
        monday = datetime.datetime(2026, 12, 7, 0, 0)
        thirteenth = datetime.datetime(2026, 12, 13, 0, 0)
        self.assertTrue(schedule.matches(monday))
        self.assertTrue(schedule.matches(thirteenth))


class ForecastTests(unittest.TestCase):
    def setUp(self):
        self.config = starmeteo_v2.read_default_config()

    def test_weather_codes_are_formatted_as_hex_for_new_upstream(self):
        weather = {
            "daily": {
                "time": ["2026-12-{:02d}".format(day) for day in range(9, 14)],
                "weather_code": [0, 80, 3, 95, 61],
                "temperature_2m_min": [-1.6, 2.4, 3.5, 4.1, 0],
                "temperature_2m_max": [5.1, 8.8, 10.4, 12.0, 4.9],
            }
        }
        arguments = starmeteo_v2.forecast_arguments(weather, 5)
        self.assertEqual(len(arguments), 5)
        self.assertIn("0x0,0x0,0x0,0x0,0x0", arguments[0])
        self.assertIn("0xa,0xa,0xa,0xa,0xa", arguments[1])

    def test_encoder_commands_preserve_legacy_frame_defaults(self):
        time_command = starmeteo_v2.encoder_command(self.config, "time")
        self.assertEqual(
            time_command,
            [
                self.config["paths"]["encoder"],
                "-quiet", "-time", "-areas:75", "-rpitx",
            ],
        )
        forecast_command = starmeteo_v2.encoder_command(
            self.config,
            "forecast",
            ["-forecast:1,2,0x3"],
        )
        self.assertIn("-norain", forecast_command)
        self.assertIn("-areaid:75", forecast_command)

    def test_default_config_uses_portable_relative_binary_paths(self):
        self.assertEqual(
            self.config["paths"],
            {"encoder": "bin/starmeteo", "pocsag": "bin/pocsag"},
        )
        validated = starmeteo_v2.validate_config(copy.deepcopy(self.config))
        self.assertTrue(os.path.isabs(validated["paths"]["encoder"]))
        self.assertTrue(os.path.isabs(validated["paths"]["pocsag"]))

    def test_transmitter_repeats_match_current_cron_installation(self):
        time_command = starmeteo_v2.pocsag_command(self.config, "time")
        forecast_command = starmeteo_v2.pocsag_command(self.config, "forecast")
        self.assertEqual(time_command[-1], "1")
        self.assertEqual(forecast_command[-1], "4")
        self.assertIn("466206250", forecast_command)

    def test_invalid_config_is_rejected(self):
        config = copy.deepcopy(self.config)
        config["schedule"]["time"] = "70 * * * *"
        with self.assertRaises(starmeteo_v2.ConfigError):
            starmeteo_v2.validate_config(config)

    def test_http_config_requires_safe_values_and_password_when_enabled(self):
        config = copy.deepcopy(self.config)
        config["http"]["enabled"] = True
        config["http"]["port"] = 70000
        with self.assertRaises(starmeteo_v2.ConfigError):
            starmeteo_v2.validate_config(config)
        config["http"]["port"] = 8080
        with self.assertRaises(starmeteo_v2.ConfigError):
            starmeteo_v2.validate_config(config)
        config["http"]["password"] = "secret"
        starmeteo_v2.validate_config(config)

    def test_last_transmission_log_is_replaced_and_readable(self):
        config = copy.deepcopy(self.config)
        with tempfile.TemporaryDirectory() as directory:
            config["logging"]["last_transmission"] = os.path.join(
                directory, "last-transmission.log"
            )
            started = datetime.datetime(2026, 12, 10, 9, 40)
            starmeteo_v2.write_last_transmission_log(
                config, started, ("time",), ["première émission"], True
            )
            starmeteo_v2.write_last_transmission_log(
                config, started, ("forecast",), ["dernière émission"], True
            )
            output = starmeteo_v2.read_last_transmission_log(config)
            self.assertNotIn("première émission", output)
            self.assertIn("dernière émission", output)
            self.assertIn("Résultat: succès", output)
            self.assertIn("Trames: forecast", output)

    @unittest.skipUnless(os.name == "posix", "permissions Unix requises")
    def test_last_transmission_log_directory_is_readable_despite_umask(self):
        config = copy.deepcopy(self.config)
        with tempfile.TemporaryDirectory() as directory:
            log_directory = os.path.join(directory, "logs")
            config["logging"]["last_transmission"] = os.path.join(
                log_directory, "last-transmission.log"
            )
            previous_umask = os.umask(0o027)
            try:
                starmeteo_v2.write_last_transmission_log(
                    config,
                    datetime.datetime(2026, 12, 11, 14, 45),
                    ("time",),
                    ["test permissions"],
                    True,
                )
            finally:
                os.umask(previous_umask)
            self.assertEqual(os.stat(log_directory).st_mode & 0o777, 0o755)
            self.assertEqual(
                os.stat(config["logging"]["last_transmission"]).st_mode & 0o777,
                0o644,
            )

    def test_transmit_keeps_detailed_output_out_of_service_log(self):
        config = copy.deepcopy(self.config)
        with tempfile.TemporaryDirectory() as directory:
            config["logging"]["last_transmission"] = os.path.join(
                directory, "last-transmission.log"
            )

            def fake_emit(_config, frame_type, dry_run=False, details=None):
                details.append("Journal pocsag détaillé pour {}".format(frame_type))

            with mock.patch(
                "starmeteo_v2.emit_frame_with_details", side_effect=fake_emit
            ):
                with self.assertLogs(level="INFO") as captured:
                    starmeteo_v2.transmit(config, ("time",))

            service_log = "\n".join(captured.output)
            self.assertNotIn("Journal pocsag", service_log)
            self.assertIn("Transmission du", service_log)
            self.assertIn(
                "Journal pocsag détaillé",
                starmeteo_v2.read_last_transmission_log(config),
            )


class WebConfigurationTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.config_path = os.path.join(self.directory.name, "config.json")
        self.config = starmeteo_v2.read_default_config()
        self.config["http"].update({
            "enabled": True,
            "username": "weather",
            "password": "secret",
        })
        starmeteo_v2.save_config(self.config, self.config_path)
        callbacks = {
            "load": starmeteo_v2.load_config,
            "save": starmeteo_v2.save_config,
            "transmit": mock.Mock(),
            "preview": mock.Mock(return_value="aperçu"),
            "last_log": mock.Mock(return_value="aucune transmission"),
            "service_status": mock.Mock(return_value="service actif"),
            "set_timezone": mock.Mock(),
            "lock": mock.Mock(),
            "log": mock.Mock(),
        }
        self.server = StarMeteoWebServer(
            ("127.0.0.1", 0), self.config_path, callbacks
        )
        self.thread = threading.Thread(
            target=self.server.serve_forever, daemon=True
        )
        self.thread.start()
        self.port = self.server.server_address[1]
        token = base64.b64encode(b"weather:secret").decode("ascii")
        self.authorization = "Basic " + token

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)
        self.directory.cleanup()

    def request(self, method, path, body=None, authenticated=True):
        connection = http.client.HTTPConnection("127.0.0.1", self.port)
        headers = {}
        if authenticated:
            headers["Authorization"] = self.authorization
        if body is not None:
            encoded = urllib.parse.urlencode(body)
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        else:
            encoded = None
        connection.request(method, path, body=encoded, headers=headers)
        response = connection.getresponse()
        result = response.status, response.read().decode("utf-8"), dict(response.getheaders())
        connection.close()
        return result

    def test_page_requires_basic_authentication(self):
        status, _body, headers = self.request("GET", "/", authenticated=False)
        self.assertEqual(status, 401)
        self.assertIn("Basic", headers["WWW-Authenticate"])

        status, body, _headers = self.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn("StarMeteo V2", body)
        self.assertNotIn("secret", body)

    def test_web_form_updates_tui_settings_without_exposing_http_config(self):
        body = {
            "enabled": "on",
            "latitude": "48.1",
            "longitude": "2.2",
            "timezone": "Europe/Paris",
            "model": "best_match",
            "schedule_time": "5 * * * *",
            "schedule_forecast": "10 * * * *",
            "pause_seconds": "4",
            "area_id": "76",
            "frequency_hz": "466200000",
            "baud_rate": "1200",
            "time_repeats": "2",
            "forecast_repeats": "5",
            "http.port": "1234",
            "http.password": "changed",
        }
        status, response, _headers = self.request("POST", "/config", body)
        self.assertEqual(status, 200)
        self.assertIn("Configuration enregistrée", response)
        saved = starmeteo_v2.load_config(self.config_path)
        self.assertEqual(saved["location"]["latitude"], 48.1)
        self.assertEqual(saved["station"]["area_id"], 76)
        self.assertEqual(saved["http"]["port"], 8080)
        self.assertEqual(saved["http"]["password"], "secret")


if __name__ == "__main__":
    unittest.main()
